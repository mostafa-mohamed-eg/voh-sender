#!/usr/bin/env python3
"""Auto-reply follow-up queue for the Virgin One Herbs sender.

Rule (Darsh, Jan 1 2027): a company that answers with an automatic reply or an
out-of-office message gets a follow-up on the same thread two days later, unless
a real reply arrives first.

Every run:
  1. Send History -> the domains we emailed: company, country, mailbox, our Message-ID
  2. the three INBOXes -> messages from those domains (automatic vs real)
  3. every automatic reply is queued in the "Auto-Reply Queue" tab, deduped by Message-ID
  4. a real reply from the same domain cancels the queued follow-up
  5. due follow-ups go out in-thread (In-Reply-To / References) from the mailbox that
     received the auto-reply, are written to Send History so the 90/day per-mailbox cap
     still holds, and are marked sent
"""

import argparse
import datetime as dt
import email
import imaplib
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

import sender as S

TAB_QUEUE = os.getenv("AR_TAB", "Auto-Reply Queue")
AR_DUE_DAYS = int(os.getenv("AR_DUE_DAYS", "2"))
AR_HOUR = int(os.getenv("AR_HOUR", "9"))
AR_SCAN_DAYS = int(os.getenv("AR_SCAN_DAYS", "14"))
AR_COOLDOWN_DAYS = int(os.getenv("AR_COOLDOWN_DAYS", "14"))
AR_MAX_PER_RUN = int(os.getenv("AR_MAX_PER_RUN", "1"))
AR_SINCE = os.getenv("AR_SINCE", "2027-01-01")   # ignore auto-replies older than this
AR_LIVE = os.getenv("AR_LIVE", "0") == "1"

HEADER = ["Detected", "Company", "Email", "Mailbox", "Subject", "Auto Message-ID",
          "Our Message-ID", "Due", "Status", "Done at", "Note"]

NO_REPLY = ("no-reply", "noreply", "do-not-reply", "donotreply", "postmaster",
            "mailer-daemon", "bounce", "notifications@")


# --------------------------------------------------------------------------- inbox scan

def _parse_date(value):
    try:
        t = email.utils.parsedate_to_datetime(value or "")
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def is_auto(msg, subject):
    """Automatic reply / out-of-office detection, same signals the main scan uses."""
    if msg.get("Auto-Submitted", "").strip().lower() not in ("", "no"):
        return True
    for h in ("X-Autoreply", "X-Autorespond", "X-Auto-Response-Suppress"):
        if msg.get(h):
            return True
    if "auto_reply" in (msg.get("Precedence", "") or "").lower():
        return True
    if (msg.get("X-Mailer", "") or "").lower().find("autoreply") >= 0:
        return True
    return any(h in (subject or "").lower() for h in S.AUTO_REPLY_HINTS)


def inbox_messages(mailbox, password, days, wanted_domains):
    """Messages in one INBOX from the given domains, newest last."""
    out = []
    if not password:
        return out
    M = None
    try:
        M = imaplib.IMAP4_SSL(S.IMAP_HOST, timeout=30)
        M.login(f"{mailbox}@{S.MAIL_DOMAIN}", password)
        M.select("INBOX", readonly=True)
        since = (S.now_utc() - dt.timedelta(days=days)).strftime("%d-%b-%Y")
        typ, data = M.search(None, f"(SINCE {since})")
        if typ != "OK" or not data:
            return out
        for uid in (data[0] or b"").split()[-400:]:
            typ, parts = M.fetch(uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID "
                                       "IN-REPLY-TO AUTO-SUBMITTED PRECEDENCE X-AUTOREPLY "
                                       "X-AUTORESPOND)])")
            if typ != "OK" or not parts or not parts[0]:
                continue
            msg = email.message_from_bytes(parts[0][1])
            name, addr = email.utils.parseaddr(msg.get("From", ""))
            addr = addr.lower()
            if "@" not in addr:
                continue
            dom = S.norm_domain(addr.split("@")[-1])
            if dom not in wanted_domains:
                continue
            raw_subject = msg.get("Subject", "") or ""
            pieces = email.header.decode_header(raw_subject)
            subject = "".join(p.decode(c or "utf-8", "replace") if isinstance(p, bytes) else str(p)
                              for p, c in pieces).strip()
            out.append({
                "mailbox": mailbox,
                "from_name": name,
                "from_addr": addr,
                "domain": dom,
                "subject": subject,
                "message_id": (msg.get("Message-ID", "") or "").strip().strip("<>"),
                "in_reply_to": (msg.get("In-Reply-To", "") or "").strip().strip("<>"),
                "date": _parse_date(msg.get("Date", "")),
                "auto": is_auto(msg, subject),
            })
    except Exception as e:
        print(f"  ! IMAP scan failed for {mailbox}: {e}")
    finally:
        if M is not None:
            try:
                M.logout()
            except Exception:
                pass
    return out


# --------------------------------------------------------------------------- decisions

def history_map(history_rows):
    """domain -> {company, country, mailbox, mid, sent} from Send History."""
    out = {}
    for r in history_rows[1:]:
        cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
        addr = cell(3).lower()
        if "@" not in addr:
            continue
        dom = S.norm_domain(cell(4)) or S.norm_domain(addr.split("@")[-1])
        if not dom:
            continue
        day = S._sheet_date(cell(0))
        try:
            sent = dt.date.fromisoformat(day) if day else None
        except Exception:
            sent = None
        sent_dt = None
        try:
            hh, mm = (cell(1).split(":") + ["0"])[:2]
            if sent:
                sent_dt = dt.datetime.combine(sent, dt.time(int(hh), int(mm)),
                                              tzinfo=ZoneInfo(S.USER_TZ))
        except Exception:
            sent_dt = None
        mid = S.thread_of(cell(9))
        prev = out.get(dom)
        if prev and prev["sent"] and sent and prev["sent"] > sent:
            continue
        out[dom] = {"company": cell(2) or (prev or {}).get("company", dom), "country": cell(5),
                    "mailbox": cell(6).split("@")[0].lower() or "export",
                    "mid": mid or (prev or {}).get("mid"), "sent": sent,
                    "sent_dt": sent_dt or (prev or {}).get("sent_dt")}
    return out


def queue_rows(raw):
    """Rows of the queue tab as dicts with their 1-based sheet row."""
    out = []
    for i, r in enumerate(raw[1:], start=2):
        if not r or not any(str(x).strip() for x in r if x is not None):
            continue
        cell = lambda j: (str(r[j]).strip() if j < len(r) and r[j] is not None else "")
        addr = cell(2).lower()
        dom = S.norm_domain(addr.split("@")[-1]) if "@" in addr else ""
        out.append({"row": i, "detected": cell(0), "company": cell(1), "email": addr, "domain": dom,
                    "mailbox": cell(3), "subject": cell(4), "message_id": cell(5),
                    "our_mid": cell(6), "due": cell(7), "status": cell(8).lower(), "note": cell(10)})
    return out


def plan(hist, msgs, rows, now, cap_counts, dnc, blocked):
    """Pure decision step.

    Returns (new_rows, updates, sends):
      new_rows  queue rows to append
      updates   [(row, status, done_at, note)]
      sends     queue rows that are due and should go out now
    """
    cairo = now.astimezone(ZoneInfo(S.USER_TZ))
    today = cairo.date()

    seen_ids = {r["message_id"] for r in rows if r["message_id"]}
    open_doms = {r["domain"]: r for r in rows if r["status"] == "queued"}
    last_seen = {}
    for r in rows:
        d = _as_date(r["detected"])
        if d and (r["domain"] not in last_seen or d > last_seen[r["domain"]]):
            last_seen[r["domain"]] = d

    new_rows = []
    for m in sorted(msgs, key=lambda x: x["date"] or now):
        if not m["auto"] or not m["date"]:
            continue
        if m["date"].astimezone(ZoneInfo(S.USER_TZ)).date() < _as_date(AR_SINCE):
            continue                                  # only auto-replies from the rule's start on
        dom = m["domain"]
        h = hist.get(dom)
        if not h:
            continue
        local_dt = m["date"].astimezone(ZoneInfo(S.USER_TZ))
        if h["sent"] and local_dt.date() < h["sent"]:
            continue                                  # arrived before we wrote to them
        if h.get("sent_dt") and local_dt <= h["sent_dt"]:
            continue                                  # our reply is the last message: closed thread
        if any(k in m["from_addr"] for k in NO_REPLY):
            continue                                  # replying there reaches nobody
        key = m["message_id"] or f'{m["from_addr"]}|{m["subject"]}|{m["date"].date()}'
        if key in seen_ids:
            continue
        if dom in open_doms:
            continue                                  # one open follow-up per company
        if dom in last_seen and (today - last_seen[dom]).days < AR_COOLDOWN_DAYS:
            continue                                  # already followed up recently
        seen_ids.add(key)
        detected = m["date"].astimezone(ZoneInfo(S.USER_TZ)).date()
        new_rows.append({
            "detected": detected.isoformat(), "company": h["company"], "email": m["from_addr"],
            "domain": dom, "mailbox": m["mailbox"], "subject": m["subject"],
            "message_id": m["message_id"], "our_mid": h["mid"] or "",
            "due": (detected + dt.timedelta(days=AR_DUE_DAYS)).isoformat(),
            "status": "queued", "note": "auto-reply in " + m["mailbox"] + "@",
        })
        open_doms[dom] = new_rows[-1]

    updates, sends = [], []
    real_by_dom = {}
    for m in msgs:
        if m["auto"] or not m["date"]:
            continue
        d = m["date"].astimezone(ZoneInfo(S.USER_TZ)).date()
        real_by_dom.setdefault(m["domain"], d)
        if d > real_by_dom[m["domain"]]:
            real_by_dom[m["domain"]] = d

    for r in rows:
        if r["status"] != "queued":
            continue
        dom = r["domain"]
        if dom in dnc or dom in blocked:
            updates.append((r["row"], "canceled", "", "dnc / blocked"))
            continue
        auto_day = _as_date(r["detected"])
        real_day = real_by_dom.get(dom)
        if real_day and (not auto_day or real_day >= auto_day):
            updates.append((r["row"], "canceled", "", f"real reply {real_day.isoformat()}"))
            continue
        due = _as_date(r["due"])
        if not due or due > today or cairo.hour < AR_HOUR:
            continue
        mb = (r["mailbox"] or "export").split("@")[0].lower()
        if cap_counts.get(mb, 0) >= S.MAX_PER_MAILBOX:
            continue                                  # capped until midnight; try again later
        sends.append(r)

    for r in new_rows:
        due = _as_date(r["due"])
        if due and due <= today and cairo.hour >= AR_HOUR:
            mb = (r["mailbox"] or "export").split("@")[0].lower()
            if cap_counts.get(mb, 0) < S.MAX_PER_MAILBOX:
                sends.append(r)

    sends = sends[:AR_MAX_PER_RUN]
    return new_rows, updates, sends


def _as_date(value):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except Exception:
        return None


# --------------------------------------------------------------------------- io

def ensure_tab(src):
    """Create the queue tab (with its header) the first time it is needed."""
    try:
        vals = src._get(f"{TAB_QUEUE}!A1:K1")
        if not vals:
            src.batch_update([(f"{TAB_QUEUE}!A1:K1", [HEADER])])
        return True
    except Exception:
        pass
    try:
        url = f"{src.API}/{src.sheet_id}:batchUpdate"
        body = {"requests": [{"addSheet": {"properties": {"title": TAB_QUEUE}}}]}
        r = src.session.post(url, json=body, timeout=60)
        if r.status_code not in (200, 400):
            raise RuntimeError(f"addSheet: HTTP {r.status_code} {r.text[:200]}")
        src.batch_update([(f"{TAB_QUEUE}!A1:K1", [HEADER])])
        return True
    except Exception as e:
        print(f"  ! could not create the {TAB_QUEUE} tab: {e}")
        return False


def send_followup(src, lib, meta, row, now, live, hist):
    """Send one in-thread follow-up and record it."""
    mb = (row["mailbox"] or "export").split("@")[0].lower()
    addr = f"{mb}@{S.MAIL_DOMAIN}"
    company = row["company"] or row["domain"]
    country = (hist.get(row["domain"]) or {}).get("country", "")
    lang = (meta.get(country) or {}).get("lang", "EN")
    seed = (row["email"] or row["domain"]).lower()
    mail = lib.build_reminder(lang, company, seed, addr, which=1)
    mail["subject"] = "Re: " + lib.build_first(lang, company, seed, addr)["subject"]
    pw = S.password_for(mb)
    if live and not pw:
        raise SystemExit(f"password for {addr} is not set")
    mid, raw, smtp_resp = S.smtp_send(mb, pw, row["email"], mail["subject"], mail["body"],
                                      mail["plain_sig"], mail["html_sig"], company,
                                      dry=not live,
                                      in_reply_to=row["message_id"] or row["our_mid"] or None,
                                      references=row["our_mid"] or None)
    out = {"mailbox": mb, "to": row["email"], "message_id": mid, "subject": mail["subject"],
           "company": company, "lang": lang}
    if live:
        out["smtp"] = smtp_resp
        out["sent_copy"] = S.imap_append_sent(mb, pw, raw, mid)
        d = now.astimezone(ZoneInfo(S.USER_TZ))
        src.append(S.TAB_HISTORY, [[d.strftime("%Y-%m-%d"), d.strftime("%H:%M"), company,
                                    row["email"], S.norm_domain(row["domain"]), country, addr,
                                    "Auto-reply follow-up", "Sent",
                                    "auto AR · " + S.send_note(smtp_resp, out.get("sent_copy"), mid)
                                    + f" · thread:<{row['message_id'] or row['our_mid']}>"]])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="send for real")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    ap.add_argument("--selftest", action="store_true", help="run the decision tests offline")
    ap.add_argument("--test-to", help="send due follow-ups to this address instead")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    live = args.live and not args.dry_run
    now = S.now_utc()
    meta = json.loads((S.DATA / "country_meta.json").read_text())
    lib = S.Library()
    src = S.Sheets(S.SHEET_ID)

    ensure_tab(src)
    hist = history_map(src.history())
    rows = queue_rows(src._get(f"{TAB_QUEUE}!A1:K2000"))
    dnc = set()
    try:
        _, dnc = src.ops()
    except Exception as e:
        print(f"  ! could not read Ops lists: {e}")
    try:
        blocked = src.blocked()
    except Exception as e:
        blocked = set()
        print(f"  ! could not read Blocked Domains: {e}")

    passwords = {mb: S.password_for(mb) for mb in ("sales", "export", "info")}
    msgs = []
    for mb, pw in passwords.items():
        msgs.extend(inbox_messages(mb, pw, AR_SCAN_DAYS, set(hist)))

    caps = S.sends_today_by_mailbox(src, now) if live else {}
    new_rows, updates, sends = plan(hist, msgs, rows, now, caps, dnc, blocked)

    report = {"utc": now.isoformat(timespec="seconds"), "live": live,
              "scanned_messages": len(msgs), "new_rows": new_rows,
              "updates": [{"row": u[0], "status": u[1], "note": u[3]} for u in updates],
              "due": [{"company": r["company"], "email": r["email"], "mailbox": r["mailbox"],
                       "due": r["due"], "subject": r["subject"]} for r in sends], "sent": []}

    if live:
        if new_rows:
            src.append(TAB_QUEUE, [[r["detected"], r["company"], r["email"], r["mailbox"],
                                    r["subject"], r["message_id"], r["our_mid"], r["due"],
                                    r["status"], "", r["note"]] for r in new_rows])
        if updates:
            src.batch_update([(f"{TAB_QUEUE}!I{u[0]}:K{u[0]}", [[u[1], u[2], u[3]]]) for u in updates])
        d = now.astimezone(ZoneInfo(S.USER_TZ))
        for r in sends:
            try:
                out = send_followup(src, lib, meta, r, now, True, hist)
                report["sent"].append(out)
                if r.get("row"):
                    src.batch_update([(f"{TAB_QUEUE}!I{r['row']}:K{r['row']}",
                                       [["sent", d.strftime("%Y-%m-%d %H:%M"),
                                         "sent " + str(out["message_id"])]])])
            except Exception as e:
                report["sent"].append({"company": r["company"], "error": str(e)[:300]})
                if r.get("row"):
                    src.batch_update([(f"{TAB_QUEUE}!K{r['row']}", [["error " + str(e)[:200]]])])

    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


# --------------------------------------------------------------------------- tests

def selftest():
    now = dt.datetime(2027, 1, 3, 10, 30, tzinfo=dt.timezone.utc)   # 12:30 Cairo, Jan 3
    hist = {"burlapandbarrel.com": {"company": "Burlap & Barrel", "country": "India",
                                    "mailbox": "export", "mid": "orig-1@virginoneherbs.com",
                                    "sent": dt.date(2027, 1, 1)}}
    auto = {"mailbox": "export", "from_addr": "care@burlapandbarrel.com",
            "domain": "burlapandbarrel.com", "subject": "Automatic reply: Dried herbs",
            "message_id": "auto-1@burlapandbarrel.com", "date": dt.datetime(2027, 1, 1, 10, 8,
                                                                           tzinfo=dt.timezone.utc),
            "auto": True}
    # 1. an auto-reply is queued with a due date two days out
    same_day = dt.datetime(2027, 1, 1, 10, 30, tzinfo=dt.timezone.utc)
    new, upd, sends = plan(hist, [auto], [], same_day, {}, set(), set())
    assert len(new) == 1 and new[0]["due"] == "2027-01-03", new
    assert sends == [] and upd == [], (sends, upd)

    # 2. the same auto-reply is not queued twice
    queued = [{"row": 2, "detected": "2027-01-01", "company": "Burlap & Barrel",
               "email": "care@burlapandbarrel.com", "domain": "burlapandbarrel.com",
               "mailbox": "export", "subject": auto["subject"], "message_id": auto["message_id"],
               "our_mid": "orig-1@virginoneherbs.com", "due": "2027-01-03",
               "status": "queued", "note": ""}]
    new, upd, sends = plan(hist, [auto], queued, now, {}, set(), set())
    assert new == [] and upd == [] and len(sends) == 1, (new, upd, sends)

    # 3. a real reply cancels it
    real = dict(auto, auto=False, message_id="real-1@burlapandbarrel.com",
                date=dt.datetime(2027, 1, 2, 9, 0, tzinfo=dt.timezone.utc))
    new, upd, sends = plan(hist, [auto, real], queued, now, {}, set(), set())
    assert upd and upd[0][1] == "canceled" and sends == [], (upd, sends)

    # 4. nothing goes out before the due day
    early = dt.datetime(2027, 1, 2, 10, 30, tzinfo=dt.timezone.utc)
    new, upd, sends = plan(hist, [auto], queued, early, {}, set(), set())
    assert sends == [], sends

    # 5. the per-mailbox cap holds it back
    new, upd, sends = plan(hist, [auto], queued, now, {"export": 90}, set(), set())
    assert sends == [], sends

    # 6. before the send hour nothing goes out
    dawn = dt.datetime(2027, 1, 3, 4, 0, tzinfo=dt.timezone.utc)     # 06:00 Cairo
    new, upd, sends = plan(hist, [auto], queued, dawn, {}, set(), set())
    assert sends == [], sends

    # 7. do-not-contact and no-reply addresses are left alone
    new, upd, sends = plan(hist, [auto], queued, now, {}, {"burlapandbarrel.com"}, set())
    assert upd and upd[0][1] == "canceled", upd
    nr = dict(auto, from_addr="no-reply@burlapandbarrel.com")
    new, upd, sends = plan(hist, [nr], [], now, {}, set(), set())
    assert new == [], new

    # 8. a reply that predates our email is ignored
    old = dict(auto, date=dt.datetime(2026, 12, 20, 9, 0, tzinfo=dt.timezone.utc))
    new, upd, sends = plan(hist, [old], [], now, {}, set(), set())
    assert new == [], new

    # 9. when our own message is the last one in the thread, the auto-reply is stale
    closed = dict(hist, **{"burlapandbarrel.com": dict(hist["burlapandbarrel.com"],
                    sent_dt=dt.datetime(2027, 1, 1, 13, 0, tzinfo=dt.timezone.utc))})
    new, upd, sends = plan(closed, [auto], [], same_day, {}, set(), set())
    assert new == [], new

    print("selftest OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
