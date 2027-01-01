#!/usr/bin/env python3
"""Offline checks: eligibility rules, domain matching, plan math, sheet write shapes."""
import datetime as dt, json, re, sys
sys.path.insert(0, '.')
import sender as S

class FakeSrc:
    def __init__(self):
        self.calls = []
    def contacted(self): return {"already.com"}
    def ops(self): return ({"bounce.com"}, {"optout.com"})
    def blocked(self): return {"blocked.com"}
    def batch_update(self, data): self.calls.append(("batch_update", data))
    def append(self, tab, values): self.calls.append(("append", tab, values))

meta = json.loads((S.DATA / 'country_meta.json').read_text())
sel = S.Selector(FakeSrc(), S.Library(), meta)
ok = fail = 0
def check(name, got, want):
    global ok, fail
    if got == want: ok += 1
    else:
        fail += 1
        print(f"FAIL {name}: got {got!r} want {want!r}")

def row(**kw):
    r = [""] * 13
    r[0] = kw.get("company", "Acme Foods")
    r[1] = kw.get("country", "Germany")
    r[2] = kw.get("email", "info@acme.de")
    r[3] = kw.get("site", "https://www.acme.de/")
    r[5] = kw.get("f", "")
    r[11] = kw.get("l", "VERIFIED — importer wording on site")
    return r

check("clean row", sel.reason(row()), None)
check("not verified", sel.reason(row(l="NEEDS CHECK")), "not VERIFIED")
check("do-not-email tag", sel.reason(row(l="VERIFIED — importer | do-not-email")), "tagged do-not-email")
check("already sent F", sel.reason(row(f="Sent Dec 2, 2026")), "already handled (F=Sent Dec 2, 2026)")
check("F = No is eligible", sel.reason(row(f="No")), None)
check("F = Not checked eligible", sel.reason(row(f="Not checked")), None)
check("gmail rejected", sel.reason(row(email="acme@gmail.com")), "free mailbox")
check("other domain rejected", sel.reason(row(email="info@other.com")), "email not on company domain")
check("subdomain ok", sel.reason(row(email="info@mail.acme.de")), None)
check("contacted domain", sel.reason(row(email="info@already.com", site="already.com")), "domain in Contacted")
check("dnr domain", sel.reason(row(email="info@bounce.com", site="bounce.com")), "dnr")
check("unknown country", sel.reason(row(country="Atlantis")), "no timezone for country")
check("bad email", sel.reason(row(email="not-an-email")), "no usable email")

lib = S.Library()
m = lib.build_first("DE", "Acme GmbH", "seed-1", "sales@virginoneherbs.com")
check("DE subject has company or is generic", isinstance(m["subject"], str) and len(m["subject"]) > 3, True)
check("DE signature retargeted", "sales@virginoneherbs.com" in m["plain_sig"], True)
check("DE html signature retargeted", "sales@virginoneherbs.com" in m["html_sig"], True)
check("no {Company} left", "{Company}" in m["body"], False)
m2 = lib.build_first("DE", "Acme GmbH", "seed-1", "sales@virginoneherbs.com")
check("deterministic per company", m2["code"], m["code"])
m3 = lib.build_first("DE", "Other GmbH", "seed-2", "sales@virginoneherbs.com")
check("different company different code", m3["code"] != m["code"], True)
check("EN fallback for Arabic country", sel.language("Saudi Arabia"), "EN")
check("NL for Belgium", sel.language("Belgium"), "NL")
check("DE for Germany", sel.language("Germany"), "DE")
check("PT for Brazil", sel.language("Brazil"), "PT")

# plan math: never above the per-mailbox cap
def plan(runs=288, cap=96, n_new=2, epr=1):
    slots = min((cap * n_new) // max(epr, 1), runs)
    per = {}
    for r in range(runs):
        a, b = (r * slots) // runs, ((r + 1) * slots) // runs
        if b > a:
            mb = S.MAILBOXES_NEW[a % n_new]
            per[mb] = per.get(mb, 0) + epr
    return sum(per.values()), per
tot, per = plan()
check("192 first emails a day", tot, 192)
check("96 per mailbox", sorted(per.values()), [96, 96])
tot2, per2 = plan(epr=2)
check("EPR=2 still 96 per mailbox", sorted(per2.values()), [96, 96])

# record() write shapes
src = FakeSrc()
now = dt.datetime(2026, 12, 31, 12, 5, tzinfo=dt.timezone.utc)
S.record(src, {"kind": "first", "row": 42, "company": "Acme Foods", "email": "info@acme.de",
               "site": "https://acme.de/", "country": "Germany"},
         {"code": "DE-S1/DE-A1/DE-PB1/DE-C1/DE-D1"}, "sales", now)
check("first send writes F:G", src.calls[0][1][0][0], "Prospects!F42:G42")
check("F value", src.calls[0][1][0][1][0][0], "Sent")
check("G starts with Sent", src.calls[0][1][0][1][0][1].startswith("Sent "), True)
check("followups appended", src.calls[1][1], "FollowUps")
check("followup row", src.calls[1][2][0][:6], ["Acme Foods", "info@acme.de", "acme.de", "2026-12-31", "2027-01-07", ""])
check("followup source auto", src.calls[1][2][0][7], "auto")
check("history appended", src.calls[2][1], "Send History")

src2 = FakeSrc()
S.record(src2, {"kind": "followup", "row": 7, "which": 1, "company": "Acme", "email": "a@acme.de",
                "domain": "acme.de", "country": ""}, {"code": "DE-RS1"}, "info", now)
check("FU1 update range", src2.calls[0][1][0][0], "FollowUps!E7:G7")
check("FU1 marks result", src2.calls[0][1][0][1][0][2], "fu1 sent")

# --- Sent-folder picking from an IMAP LIST response
LIST_HOSTINGER = [
    b'(\\HasNoChildren) "." "INBOX"',
    b'(\\HasNoChildren) "." "INBOX.Drafts"',
    b'(\\Sent \\HasNoChildren) "." "INBOX.Sent"',
    b'(\\Trash \\HasNoChildren) "." "INBOX.Trash"',
]
check("sent folder by flag", S.sent_folder_from_list(LIST_HOSTINGER), "INBOX.Sent")
check("sent folder without flag",
      S.sent_folder_from_list([b'(\\HasNoChildren) "." "INBOX"',
                               b'(\\HasNoChildren) "." "INBOX.Sent Items"']), "INBOX.Sent Items")
check("sent folder quoted name",
      S.sent_folder_from_list([b'(\\HasNoChildren) "/" "Sent Messages"']), "Sent Messages")
check("sent folder fallback", S.sent_folder_from_list([]), "INBOX.Sent")
check("sent folder ignores drafts",
      S.sent_folder_from_list([b'(\\HasNoChildren) "." "INBOX.Drafts"',
                               b'(\\HasNoChildren) "." "INBOX.Sent"']), "INBOX.Sent")

# --- send note (Send History proof line)
check("note keeps queue id", S.send_note("MAIL 250 ok | RCPT 250 ok | DATA 250 2.0.0 Ok: queued as 4XyZ9", {"ok": True, "folder": "INBOX.Sent", "verified": True}), "queued:4XyZ9 · copy:INBOX.Sent")
check("note flags failed copy", S.send_note("DATA 250 Ok: queued as ABC", {"ok": False, "error": "nope"})[:24], "queued:ABC · copy:FAILED")
check("note without queue id", S.send_note("MAIL 250 ok | RCPT 250 ok | DATA 250 Ok: message accepted", None), "server:DATA 250 Ok: message accepted")
check("note with no response", S.send_note("", None), "accepted")

# --- follow-up threading (In-Reply-To / References)
check("thread_of reads the recorded mid",
      S.thread_of("server:DATA 250 ok · copy:INBOX.Sent · mid:<abc.1@virginoneherbs.com>"),
      "abc.1@virginoneherbs.com")
check("thread_of is None without a mid", S.thread_of("server:DATA 250 ok"), None)

_mid, _raw, _ = S.smtp_send("info", "", "buyer@example.com", "Re: Herbs", "body", "sig",
                            "<div>sig</div>", "Buyer Co", dry=True,
                            in_reply_to="orig.9@virginoneherbs.com")
check("follow-up sets In-Reply-To", b"In-Reply-To: <orig.9@virginoneherbs.com>" in _raw, True)
check("follow-up sets References", b"References: <orig.9@virginoneherbs.com>" in _raw, True)
_mid2, _raw2, _ = S.smtp_send("info", "", "buyer@example.com", "Herbs", "body", "sig",
                              "<div>sig</div>", "Buyer Co", dry=True)
check("first email has no In-Reply-To", b"In-Reply-To:" in _raw2, False)
check("first email has no References", b"References:" in _raw2, False)


class FakeHist(FakeSrc):
    def __init__(self, rows):
        super().__init__()
        self.rows = rows
    def history(self): return self.rows
    def replies(self): return (set(), set())
    def bounces(self): return (set(), set())


HDR = ["Date", "Time", "Company", "Email", "Domain", "Country", "From", "Type", "Status", "Note"]
_hrows = [HDR,
          ["2026-12-17", "10:00", "Old Co", "info@old.com", "old.com", "Germany",
           "sales@virginoneherbs.com", "Send", "Sent", "server:x · copy:INBOX.Sent"],
          ["2026-12-31", "20:00", "New Co", "info@new.com", "new.com", "Germany",
           "export@virginoneherbs.com", "Send", "Sent", "server:x · mid:<abc@virginoneherbs.com>"]]
_now = dt.datetime(2027, 1, 5, 10, 0, tzinfo=dt.timezone.utc)
_cands, _n = S.history_candidates(FakeHist(_hrows), sel, _now)
_byc = {c["email"]: c for c in _cands}
check("follow-up carries the original row number", _byc["info@old.com"]["orig_row"], 2)
check("follow-up carries the original mailbox", _byc["info@old.com"]["orig_mailbox"], "sales")
check("no thread id when the row has no mid", _byc["info@old.com"]["thread"], None)


# --- wording pools and the same-day rule
import collections
import email_render as ER
import template_i18n as T

check("EN openings pool", len(T.OPENINGS["EN"]), 60)
check("EN closings pool", len(T.AWAIT["EN"]), 60)
check("EN intros pool", len(T.INTROS["EN"]), 20)
check("EN expanding pool", len(T.EXPANDING["EN"]), 20)
_short = [l for l in T.SUPPORTED if l != "EN"
          and min(len(T.OPENINGS[l]), len(T.AWAIT[l]), len(T.INTROS[l]), len(T.EXPANDING[l])) < 20]
check("every other language has 20 per component", _short, [])
_lab = [l for l in T.SUPPORTED for sec in ("Herbs & Spices", "Seeds", "Herbal Teas (Tea Bag Cut)",
                                           "Dehydrated Vegetables")
        if len(T.LABELS[l].get(sec, [])) < 20]
check("every language has 20 heading phrasings per section", _lab, [])
_dups = []
for _l in T.SUPPORTED:
    for _name, _pool in (("openings", T.OPENINGS[_l]), ("await", T.AWAIT[_l]),
                         ("intros", T.INTROS[_l]), ("expanding", T.EXPANDING[_l])):
        if len(set(_pool)) != len(_pool):
            _dups.append((_l, _name))
    for _sec, _pool in T.LABELS[_l].items():
        if len(set(_pool)) != len(_pool):
            _dups.append((_l, _sec))
check("no duplicate wording inside any pool", _dups, [])

_pool = ["a", "b", "c", "d"]
_al = ER.allowed(_pool, "seed1", "opening", "EN")
check("allowed is deterministic", ER.allowed(_pool, "seed1", "opening", "EN"), _al)
check("allowed lists every variant when nothing is used", sorted(_al), [0, 1, 2, 3])
check("allowed drops the previous variant",
      ER.component_id("EN", 2) in [ER.component_id("EN", i) for i in ER.allowed(_pool, "seed1", "opening", "EN", last="EN-02")],
      False)
check("allowed drops variants at the day cap",
      sorted(ER.component_id("EN", i) for i in ER.allowed(_pool, "seed1", "opening", "EN", usage={"op:EN-01": 6}, cap=6)),
      ["EN-00", "EN-02", "EN-03"])
check("openings and closings are counted apart",
      ER.allowed(_pool, "seed1", "opening", "EN", usage={"aw:EN-01": 6}, cap=6).__len__(), 4)
check("allowed gives up when every variant is capped",
      ER.allowed(_pool, "seed1", "opening", "EN", usage={ER.usage_key("op", "EN", k): 6 for k in range(4)}, cap=6),
      [])

# a full day of English sends: 276 emails, cap 6 per variant, no immediate repeats, all bodies distinct
tb, ts = set(), set()
usage, last_o, last_a = {}, None, None
seen_o, seen_a, repeats, over_cap, failures = [], [], 0, 0, 0
for k in range(276):
    seed = f"lead{k}@example.com"
    r = ER.unique(f"Lead {k}", "importer of spices", seed, "EN", tb, ts,
                  usage=usage, last_open=last_o, last_await=last_a, cap=6)
    if r is None:
        failures += 1
        continue
    o, a = r[5], r[6]
    if o == last_o or a == last_a:
        repeats += 1
    usage["op:" + o] = usage.get("op:" + o, 0) + 1
    usage["aw:" + a] = usage.get("aw:" + a, 0) + 1
    if usage["op:" + o] > 6 or usage["aw:" + a] > 6:
        over_cap += 1
    last_o, last_a = o, a
    seen_o.append(o)
    seen_a.append(a)
check("276 English sends all go out", failures, 0)
check("no opening/closing repeats back to back", repeats, 0)
check("no variant used more than 6 times", over_cap, 0)
check("bodies all distinct", len(tb), 276)
check("subjects all distinct", len(ts), 276)
check("openings spread over the whole pool", len(set(seen_o)), 60)

# the recorded code carries the variant ids
_c = "auto EN-S1/EN-A2/EN-PB1/EN-C1/EN-D5 bh:aaaaaaaa sh:bbbbbbbb op:EN-07 aw:EN-42"
check("code carries the opening id", re.search(r"op:([A-Z]{2}-\d{2})", _c).group(1), "EN-07")
check("code carries the closing id", re.search(r"aw:([A-Z]{2}-\d{2})", _c).group(1), "EN-42")


# --- duplicate-run guard
_now2 = dt.datetime(2027, 1, 2, 0, 55, tzinfo=dt.timezone.utc)
check("no history means no block", S.duplicate_run(None, _now2), False)
check("a send one minute ago blocks the run",
      S.duplicate_run(dt.datetime(2027, 1, 2, 2, 54, tzinfo=dt.timezone(dt.timedelta(hours=2))), _now2), True)
check("a send three minutes ago does not block",
      S.duplicate_run(dt.datetime(2027, 1, 2, 2, 52, tzinfo=dt.timezone(dt.timedelta(hours=2))), _now2), False)
check("exactly at the window edge does not block",
      S.duplicate_run(dt.datetime(2027, 1, 2, 2, 53, tzinfo=dt.timezone(dt.timedelta(hours=2))), _now2), False)
check("a future stamp does not block",
      S.duplicate_run(dt.datetime(2027, 1, 2, 3, 10, tzinfo=dt.timezone(dt.timedelta(hours=2))), _now2), False)

_hist = [HDR,
         ["2027-01-02", "00:47", "A", "a@a.com", "a.com", "Egypt", "sales@virginoneherbs.com", "Send", "Sent", ""],
         ["2027-01-02", "00:52", "B", "b@b.com", "b.com", "Egypt", "export@virginoneherbs.com", "Send", "Sent", ""],
         ["", "", "", "", "", "", "", "", "", ""]]
_last = S.last_send_at(FakeHist(_hist))
check("last send time is the newest row", _last.strftime("%H:%M"), "00:52")
check("duplicate guard uses that row",
      S.duplicate_run(_last, dt.datetime(2027, 1, 2, 0, 53, 30, tzinfo=dt.timezone(dt.timedelta(hours=2)))), True)
check("five minutes later it sends again",
      S.duplicate_run(_last, dt.datetime(2027, 1, 2, 0, 57, 30, tzinfo=dt.timezone(dt.timedelta(hours=2)))), False)


print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
