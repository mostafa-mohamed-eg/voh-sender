#!/usr/bin/env python3
"""
Virgin One Herbs - automated outreach sender.

One run = one cycle of the cron (every 5 minutes):
  1. read the Global Herbs Buyers sheet (Prospects + exclusions + FollowUps)
  2. pick the next eligible company whose local time is inside business hours
  3. send ONE email from the mailbox whose turn it is (sales -> export -> info)
  4. record the send (Prospects F/G, FollowUps, Send History)

Eligibility (all must hold):
  L  starts with "VERIFIED" and carries no do-not-email / dnc / dnr / bounce tag
  F  is empty, "No" or "Not checked"
  C  is a real address on the company's own domain (same as the site in D);
     free mailboxes (gmail, yahoo, hotmail, ISP mail...) are skipped
  domain is not in "Contacted (do not email)", "Ops lists (sender)" dnr/dnc,
     or "Blocked Domains"
  the company's country resolves to a timezone and its local time is 08:00-14:00

Run with --dry-run to print what it would do without sending or writing.
"""

import argparse
import base64
import datetime as dt
import email.utils
import hashlib
import imaplib
import json
import os
import random
import re
import smtplib
import ssl
import sys
import time
import unicodedata
from email.message import EmailMessage
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

try:
    import holidays_gate as HG          # public-holiday gate (rule: skip a country on its holidays)
except Exception as _hg_err:            # never let a missing calendar stop the sender
    HG = None
    print(f"  ! holiday gate unavailable: {_hg_err}")

try:
    import email_render as ER           # the owner's own template, nine languages, uniqueness check
except Exception as _er_err:
    ER = None
    print(f"  ! email template unavailable: {_er_err}")

EMAIL_TEMPLATE = os.getenv("EMAIL_TEMPLATE", "1") == "1"

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"

SHEET_ID = os.getenv("SHEET_ID", "1RnOvhKeFihHAppZvoSirQume04CyHztnac1WDdLBgzo")
TPL_SHEET_ID = os.getenv("TPL_SHEET_ID", "1UJLkgD7KKVCe_ib87DMJIBCu_O_3jWma3LKpjTyh1Vw")

TAB_PROSPECTS = "Prospects"
TAB_CONTACTED = "Contacted (do not email)"
TAB_OPS = "Ops lists (sender)"
TAB_BLOCKED = "Blocked Domains"
TAB_FOLLOWUPS = "FollowUps"
TAB_HISTORY = "Send History"
TAB_COVERAGE = "Coverage"
TAB_REPLIES = "Replies"
TAB_BOUNCES = "Bounces"

MAILBOXES_NEW = [m for m in os.getenv("ROTATION", "sales,export").split(",") if m.strip()]
MAIL_DOMAIN = "virginoneherbs.com"
FOLLOWUP_MAILBOX = os.getenv("FOLLOWUP_MAILBOX", "info")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.hostinger.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
IMAP_HOST = os.getenv("IMAP_HOST", "imap.hostinger.com")

BIZ_START = int(os.getenv("BIZ_START", "8"))
BIZ_END = int(os.getenv("BIZ_END", "14"))          # send only when local hour < BIZ_END
HONOR_LOCAL_HOURS = os.getenv("HONOR_LOCAL_HOURS", "0") == "1"
EMAILS_PER_RUN = int(os.getenv("EMAILS_PER_RUN", "1"))
MAX_PER_MAILBOX = int(os.getenv("MAX_PER_MAILBOX", "90"))
SCAN_ROWS = int(os.getenv("SCAN_ROWS", "3000"))
MAX_WINDOWS = int(os.getenv("MAX_WINDOWS", "8"))
FU_DAYS = int(os.getenv("FU_DAYS", "7"))
FU_PER_RUN = int(os.getenv("FU_PER_RUN", "1"))
FU_MAX = int(os.getenv("FU_MAX", "2"))
COMPONENT_DAY_CAP = int(os.getenv("COMPONENT_DAY_CAP", "6"))
DUPLICATE_RUN_MINUTES = float(os.getenv("DUPLICATE_RUN_MINUTES", "2"))   # skip a run that starts this soon after a send   # each opening/closing variant, per day
FU_PER_DAY = int(os.getenv("FU_PER_DAY", "96"))
FU_SLOT_EVERY = int(os.getenv("FU_SLOT_EVERY", "2"))
FU_FROM_HISTORY = os.getenv("FU_FROM_HISTORY", "1") == "1"
USER_TZ = os.getenv("USER_TZ", "Africa/Cairo")
RUN_MINUTES = int(os.getenv("RUN_MINUTES", "5"))

FREE_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.uk", "yahoo.co.in", "yahoo.fr",
    "yahoo.es", "yahoo.de", "yahoo.it", "yahoo.com.br", "yahoo.com.mx", "yahoo.com.tr",
    "ymail.com", "rocketmail.com", "hotmail.com", "hotmail.co.uk", "hotmail.fr", "hotmail.it",
    "hotmail.es", "hotmail.de", "outlook.com", "outlook.fr", "live.com", "live.co.uk",
    "msn.com", "aol.com", "aol.fr", "icloud.com", "me.com", "mac.com", "mail.com",
    "gmx.de", "gmx.net", "gmx.at", "web.de", "t-online.de", "freenet.de", "posteo.de",
    "mail.ru", "inbox.ru", "list.ru", "bk.ru", "yandex.ru", "yandex.com", "yandex.ua",
    "protonmail.com", "proton.me", "tutanota.com", "zoho.com", "gmail.co.uk",
    "orange.fr", "wanadoo.fr", "free.fr", "sfr.fr", "laposte.net", "bbox.fr", "aliceadsl.fr",
    "libero.it", "virgilio.it", "tiscali.it", "alice.it", "tin.it", "fastwebnet.it",
    "telefonica.net", "terra.es", "telefonica.es", "hotmail.es", "ya.com",
    "sapo.pt", "clix.pt", "mail.pt", "uol.com.br", "bol.com.br", "terra.com.br",
    "ig.com.br", "globo.com", "hotmail.com.br", "outlook.com.br",
    "wp.pl", "o2.pl", "interia.pl", "op.pl", "onet.pl", "gazeta.pl", "poczta.onet.pl",
    "seznam.cz", "email.cz", "centrum.cz", "atlas.cz", "abv.bg", "mail.bg",
    "naver.com", "daum.net", "hanmail.net", "nate.com", "qq.com", "163.com", "126.com",
    "sina.com", "sohu.com", "aliyun.com", "rediffmail.com", "rediff.com", "sify.com",
    "bigpond.com", "bigpond.net.au", "optusnet.com.au", "iinet.net.au", "singnet.com.sg",
    "pacifc.net.sg", "pacific.net.sg", "netvigator.com", "hkbn.net", "skynet.be",
    "telenet.be", "tele2.nl", "kpnmail.nl", "ziggo.nl", "xs4all.nl", "planet.nl",
    "hetnet.nl", "home.nl", "chello.nl", "bluewin.ch", "hispeed.ch", "sunrise.ch",
    "gmx.ch", "blueyonder.co.uk", "btinternet.com", "sky.com", "virginmedia.com",
    "ntlworld.com", "talktalk.net", "ntl.com", "hotmail.gr", "otenet.gr", "forthnet.gr",
    "vodafone.it", "vodafone.de", "vodafone.com.tr", "ttnet.com.tr", "superonline.com",
    "turk.net", "mynet.com", "e-kolay.net", "pars.com.tr", "yahoo.com.ar", "yahoo.com.co",
    "hotmail.com.ar", "ciudad.com.ar", "speedy.com.ar", "fibertel.com.ar",
    "yahoo.com.sg", "yahoo.com.my", "hotmail.my", "yahoo.com.ph", "hotmail.ph",
    "gmail.com.my", "yahoo.co.id", "hotmail.co.id", "yahoo.co.th", "hotmail.co.th",
    "yahoo.com.vn", "gmail.com.vn", "hotmail.com.vn", "yahoo.com.pk", "hotmail.com.pk",
    "yahoo.co.jp", "hotmail.co.jp", "docomo.ne.jp", "ezweb.ne.jp", "softbank.ne.jp",
    "yahoo.com.tw", "hotmail.com.tw", "gmail.com.tw", "yahoo.com.hk", "hotmail.com.hk",
    "yahoo.com.au", "hotmail.com.au", "yahoo.co.nz", "hotmail.co.nz",
    "gmail.com.au", "outlook.com.au", "yahoo.com.br", "hotmail.co.uk",
}


# --------------------------------------------------------------------------- utils

def norm_domain(value: str) -> str:
    s = (value or "").strip().lower()
    s = re.sub(r"^[a-z]+://", "", s)
    s = s.split("/")[0].split("?")[0].split("#")[0]
    s = re.sub(r"^www\.", "", s)
    s = s.strip(". ")
    return s


def email_domain(addr: str) -> str:
    addr = (addr or "").strip().lower()
    return addr.split("@")[-1].strip() if "@" in addr else ""


EMAIL_RE = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$", re.I)


def valid_email(addr: str) -> bool:
    return bool(EMAIL_RE.match((addr or "").strip()))


def same_domain(mail_dom: str, site_dom: str) -> bool:
    if not mail_dom or not site_dom:
        return False
    return mail_dom == site_dom or mail_dom.endswith("." + site_dom) or site_dom.endswith("." + mail_dom)


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def stamp(d: dt.datetime) -> str:
    try:
        tz = ZoneInfo(USER_TZ)
    except Exception:
        tz = dt.timezone(dt.timedelta(hours=2))
    return d.astimezone(tz).strftime("%Y-%m-%d %H:%M")


# --------------------------------------------------------------------------- data sources

class Snapshot:
    """Offline data source used by the dry run: reads JSON files captured from the sheet."""

    def __init__(self, folder: Path):
        self.folder = folder

    def _json(self, name):
        return json.loads((self.folder / name).read_text())

    def prospects_window(self, start_row, rows):
        chunks = sorted(self.folder.glob("p*.jsonl"))
        out = []
        for f in chunks:
            for line in f.read_text().splitlines():
                d = json.loads(line)
                for i, r in enumerate(d["values"]):
                    row_no = d["start"] + i
                    if start_row <= row_no < start_row + rows:
                        out.append((row_no, r))
        return sorted(out)

    def contacted(self):
        doms = set()
        for name in ("contacted1.json", "contacted2.json"):
            p = self.folder / name
            if p.exists():
                for r in self._json(name).get("values", [])[1:]:
                    if r and r[0]:
                        doms.add(norm_domain(str(r[0])))
        return doms

    def ops(self):
        dnr, dnc = set(), set()
        for r in self._json("ops.json").get("values", [])[1:]:
            if not r or len(r) < 2:
                continue
            kind, dom = str(r[0]).strip().lower(), norm_domain(str(r[1]))
            if kind == "dnr":
                dnr.add(dom)
            elif kind == "dnc":
                dnc.add(dom)
        return dnr, dnc

    def blocked(self):
        out = set()
        for r in self._json("blocked.json").get("values", [])[1:]:
            if r and r[0]:
                out.add(norm_domain(str(r[0])))
        return out

    def followups(self):
        vals = self._json("followups.json").get("values", [])
        return [(i + 1, r) for i, r in enumerate(vals)]

    def history(self):
        return self._json("history.json").get("values", [])

    def column(self, tab, col, limit=4000):
        vals = self._json("history.json").get("values", [])
        return [[r[0]] if r else [""] for r in vals[:limit]]

    def _get(self, rng):
        return self._json("history.json").get("values", [])

    def replies(self):
        return replies_from_rows(self._json("replies.json").get("values", []))

    def replies_raw(self):
        return self._json("replies.json").get("values", [])

    def bounces(self):
        return bounces_from_rows(self._json("bounces.json").get("values", []))

    def total_rows(self):
        hi = 0
        for f in self.folder.glob("p*.jsonl"):
            for line in f.read_text().splitlines():
                d = json.loads(line)
                hi = max(hi, d["start"] + len(d["values"]) - 1)
        return hi or 136745


class Sheets:
    """Live Google Sheets source.

    Auth: Application Default Credentials. In GitHub Actions the workflow signs in with
    Workload Identity Federation (no key file); locally a service-account JSON works too
    (GOOGLE_SA_JSON / GOOGLE_SA_FILE / GOOGLE_APPLICATION_CREDENTIALS).
    """

    API = "https://sheets.googleapis.com/v4/spreadsheets"
    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

    def __init__(self, sheet_id: str):
        import google.auth
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2 import service_account

        raw = os.getenv("GOOGLE_SA_JSON") or ""
        if not raw and os.getenv("GOOGLE_SA_FILE"):
            raw = Path(os.getenv("GOOGLE_SA_FILE")).read_text()
        if raw:
            self.creds = service_account.Credentials.from_service_account_info(
                json.loads(raw), scopes=self.SCOPES)
        else:
            self.creds, _ = google.auth.default(scopes=self.SCOPES)
        self.sheet_id = sheet_id
        self.session = AuthorizedSession(self.creds)
        self.reads = 0

    def _get(self, rng, value_render="UNFORMATTED_VALUE", tries=4):
        import requests
        url = f"{self.API}/{self.sheet_id}/values/{requests.utils.quote(rng, safe='')}"
        for attempt in range(tries):
            try:
                r = self.session.get(url, params={"valueRenderOption": value_render}, timeout=60)
                self.reads += 1
                if r.status_code == 200:
                    return r.json().get("values", [])
                if r.status_code in (429, 500, 503):
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"GET {rng}: HTTP {r.status_code} {r.text[:200]}")
            except Exception:
                if attempt == tries - 1:
                    raise
                time.sleep(2 ** attempt)
        return []

    def _quote(self, tab):
        import requests
        return requests.utils.quote(tab, safe="")

    def prospects_window(self, start_row, rows):
        import requests
        tab = TAB_PROSPECTS
        out, row = [], start_row
        end = start_row + rows - 1
        step = 300
        while row <= end:
            e = min(row + step - 1, end)
            vals = self._get(f"{tab}!A{row}:L{e}")
            for i, r in enumerate(vals):
                out.append((row + i, r))
            row = e + 1
        return out

    def column(self, tab, col, limit=4000):
        vals = self._get(f"{tab}!{col}1:{col}{limit}")
        return vals

    def contacted(self):
        vals = self._get(f"{TAB_CONTACTED}!A1:A6000")
        return {norm_domain(str(r[0])) for r in vals[1:] if r and r[0]}

    def ops(self):
        vals = self._get(f"{TAB_OPS}!A1:B600")
        dnr, dnc = set(), set()
        for r in vals[1:]:
            if not r or len(r) < 2:
                continue
            kind, dom = str(r[0]).strip().lower(), norm_domain(str(r[1]))
            if kind == "dnr":
                dnr.add(dom)
            elif kind == "dnc":
                dnc.add(dom)
        return dnr, dnc

    def blocked(self):
        vals = self._get(f"{TAB_BLOCKED}!A1:A4000")
        return {norm_domain(str(r[0])) for r in vals[1:] if r and r[0]}

    def followups(self):
        vals = self._get(f"{TAB_FOLLOWUPS}!A1:H6000")
        return [(i + 1, r) for i, r in enumerate(vals)]

    def history(self):
        vals = self._get(f"{TAB_HISTORY}!A1:J6000")
        return vals

    def replies(self):
        return replies_from_rows(self._get(f"{TAB_REPLIES}!A1:F2000"))

    def replies_raw(self):
        return self._get(f"{TAB_REPLIES}!A1:L4000")

    def bounces(self):
        return bounces_from_rows(self._get(f"{TAB_BOUNCES}!A1:I2000"))

    def total_rows(self):
        vals = self._get(f"{TAB_COVERAGE}!A1:C300")
        for r in vals:
            if r and str(r[0]).strip().upper() == "TOTAL" and len(r) > 1:
                try:
                    return int(r[1])
                except Exception:
                    pass
        return 136745

    # ---- writes
    def batch_update(self, data):
        url = f"{self.API}/{self.sheet_id}/values:batchUpdate"
        body = {"valueInputOption": "USER_ENTERED",
                "data": [{"range": r, "values": v} for r, v in data]}
        r = self.session.post(url, json=body, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"batchUpdate: HTTP {r.status_code} {r.text[:300]}")
        return r.json()

    def append(self, tab, values):
        import requests
        url = f"{self.API}/{self.sheet_id}/values/{self._quote(tab)}:append"
        r = self.session.post(url, timeout=60,
                              params={"valueInputOption": "USER_ENTERED",
                                      "insertDataOption": "INSERT_ROWS"},
                              json={"values": values})
        if r.status_code != 200:
            raise RuntimeError(f"append {tab}: HTTP {r.status_code} {r.text[:300]}")
        return r.json()


# --------------------------------------------------------------------------- content

class Library:
    """The approved email library (Components tab), shipped as data/components.json."""

    def __init__(self, path: Path = DATA / "components.json"):
        comps = json.loads(path.read_text())
        self.by_lang = {}
        for c in comps:
            self.by_lang.setdefault(c["lang"], {}).setdefault(c["type"], []).append(c)

    def pick(self, lang, kind, seed, index=None):
        items = self.by_lang.get(lang, {}).get(kind) or self.by_lang["EN"][kind]
        items = sorted(items, key=lambda c: c["code"])
        if index is None:
            h = hashlib.sha256(seed.encode()).digest()
            index = h[0] % len(items)
        return items[index % len(items)]

    def build_first(self, lang, company, seed, mailbox_addr):
        s = self.pick(lang, "First - Subject", seed + "|s")
        o = self.pick(lang, "First - Opening", seed + "|o")
        b = self.pick(lang, "First - Product bullets", seed + "|b")
        r = self.pick(lang, "First - Request line", seed + "|r")
        c = self.pick(lang, "First - Close", seed + "|c")
        g = self.pick(lang, "First - Signature", seed + "|g")
        hs = self.pick(lang, "HTML Signature", seed + "|hs", index=0)
        body = "\n\n".join([o["text"], b["text"], r["text"], c["text"]])
        code = "/".join(x["code"] for x in (s, o, b, r, c))
        return {
            "subject": fill(s["text"], company),
            "body": fill(body, company),
            "plain_sig": retarget_sig(fill(g["text"], company), mailbox_addr),
            "html_sig": retarget_sig(fill(hs["text"], company), mailbox_addr),
            "code": code,
        }

    def build_reminder(self, lang, company, seed, mailbox_addr, which=1):
        s = self.pick(lang, "Reminder - Subject", seed + f"|rs{which}")
        o = self.pick(lang, "Reminder - Opening", seed + f"|ro{which}")
        f = self.pick(lang, "Reminder - Follow-up line", seed + f"|rf{which}")
        c = self.pick(lang, "Reminder - Close", seed + f"|rc{which}")
        g = self.pick(lang, "Reminder - Signature", seed + f"|rg{which}")
        hs = self.pick(lang, "HTML Signature", seed + "|hs", index=0)
        body = "\n\n".join([o["text"], f["text"], c["text"]])
        code = "/".join(x["code"] for x in (s, o, f, c))
        return {
            "subject": fill(s["text"], company),
            "body": fill(body, company),
            "plain_sig": retarget_sig(fill(g["text"], company), mailbox_addr),
            "html_sig": retarget_sig(fill(hs["text"], company), mailbox_addr),
            "code": code,
        }


def fill(text: str, company: str) -> str:
    return (text or "").replace("{Company}", company)


# the exact signature each mailbox carries in Hostinger webmail
MAILBOX_IDENTITY = {
    "sales": {"Name": "Mostafa Mohamed", "Role": "Sales Manager", "Phone": "+20 115 878 5632"},
    "export": {"Name": "Mohamed Ali", "Role": "Export Manager", "Phone": "+20 103 334 2926"},
    "info": {"Name": "Mohamed Ali", "Role": "Export Manager", "Phone": "+20 103 334 2926"},
}


def retarget_sig(sig: str, mailbox_addr: str) -> str:
    """Fill the signature with the sending mailbox's own name, title, phone and address."""
    sig = re.sub(r"export@virginoneherbs\.com", mailbox_addr, sig)
    ident = MAILBOX_IDENTITY.get(mailbox_addr.split("@")[0], MAILBOX_IDENTITY["info"])
    for k, v in ident.items():
        sig = sig.replace("{%s}" % k, v)
    return sig.replace("{Email}", mailbox_addr)


def body_to_html(body: str) -> str:
    parts = []
    for para in (body or "").split("\n\n"):
        lines = "<br>\n".join(escape_html(x) for x in para.split("\n"))
        parts.append(f'<p style="margin:0 0 12px 0;">{lines}</p>')
    return ('<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;'
            'line-height:1.55;color:#1f1f1f;">' + "\n".join(parts) + "</div>")


def escape_html(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------- selection

class Selector:
    def __init__(self, src, lib, country_meta, dry=False, log=print):
        self.src = src
        self.lib = lib
        self.meta = country_meta
        self.dry = dry
        self.log = log
        self.contacted = src.contacted()
        self.dnr, self.dnc = src.ops()
        self.blocked = src.blocked()

    def country_meta(self, country):
        c = (country or "").strip()
        if c in self.meta:
            return self.meta[c]
        for k, v in self.meta.items():
            if fold(k) == fold(c):
                return v
        return None

    def reason(self, row):
        """Return None when the row is eligible, else a short reason string."""
        g = lambda i: (str(row[i]).strip() if i < len(row) and row[i] is not None else "")
        review = g(11)
        low = review.lower()
        if not low.startswith("verified"):
            return "not VERIFIED"
        for tag in ("do-not-email", "do not email", "dnc", "dnr", "bounce", "opted out"):
            if tag in low:
                return "tagged " + tag
        f = g(5).strip().lower()
        if f not in ("", "no", "not checked", "not checked.", "-"):
            return "already handled (F=%s)" % (g(5)[:24] or "")
        addr, site = g(2), g(3)
        if not valid_email(addr):
            return "no usable email"
        if not site:
            return "no site"
        ed, sd = email_domain(addr), norm_domain(site)
        if ed in FREE_MAIL:
            return "free mailbox"
        if not same_domain(ed, sd):
            return "email not on company domain"
        if ed in self.contacted or sd in self.contacted:
            return "domain in Contacted"
        if ed in self.dnr or sd in self.dnr:
            return "dnr"
        if ed in self.dnc or sd in self.dnc:
            return "dnc"
        if ed in self.blocked or sd in self.blocked:
            return "blocked domain"
        meta = self.country_meta(g(1))
        if not meta or not meta.get("tz"):
            return "no timezone for country"
        return None

    def local_hour(self, country, at: dt.datetime):
        meta = self.country_meta(country)
        if not meta or not meta.get("tz"):
            return None
        try:
            tz = ZoneInfo(meta["tz"])
        except Exception:
            return None
        return at.astimezone(tz).hour

    def in_window(self, country, at: dt.datetime):
        h = self.local_hour(country, at)
        return h is not None and BIZ_START <= h < BIZ_END

    def language(self, country):
        meta = self.country_meta(country)
        return (meta or {}).get("lang", "EN")


# --------------------------------------------------------------------------- sending

def smtp_send(mailbox, password, to_addr, subject, body, plain_sig, html_sig, company,
              from_name="Mostafa Mohamed", dry=False, in_reply_to=None, references=None):
    from_addr = f"{mailbox}@{MAIL_DOMAIN}"
    msg = EmailMessage()
    msg["From"] = email.utils.formataddr((from_name, from_addr))
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg["Date"] = email.utils.formatdate(localtime=False)
    msg["Message-ID"] = email.utils.make_msgid(domain=MAIL_DOMAIN)
    msg["Reply-To"] = from_addr
    msg["List-Unsubscribe"] = f"<mailto:{from_addr}?subject=unsubscribe>"
    if in_reply_to:
        # keep the follow-up inside the original conversation
        msg["In-Reply-To"] = f"<{in_reply_to}>"
        msg["References"] = (f"<{references}> " if references and references != in_reply_to else "") + f"<{in_reply_to}>"
    msg.set_content(body + "\n\n" + plain_sig)
    html = body_to_html(body) + "\n" + html_sig
    msg.add_alternative(html, subtype="html")
    raw = msg.as_bytes()
    if dry:
        return msg["Message-ID"], raw, "dry-run"
    context = ssl.create_default_context()
    if SMTP_PORT == 465:
        s = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=45)
    else:
        s = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=45)
    dec = lambda b: (b.decode("utf-8", "replace") if isinstance(b, bytes) else str(b)).strip()
    try:
        if SMTP_PORT != 465:
            s.starttls(context=context)
        s.login(from_addr, password)
        # talk SMTP by hand so the server's own answers end up in the log
        c_mail, r_mail = s.mail(from_addr)
        if c_mail != 250:
            raise smtplib.SMTPDataError(c_mail, r_mail)
        c_rcpt, r_rcpt = s.rcpt(to_addr)
        if c_rcpt not in (250, 251):
            raise smtplib.SMTPRecipientsRefused({to_addr: (c_rcpt, r_rcpt)})
        c_data, r_data = s.data(raw)
        if c_data != 250:
            raise smtplib.SMTPDataError(c_data, r_data)
        resp = (f"MAIL {c_mail} {dec(r_mail)} | RCPT {c_rcpt} {dec(r_rcpt)} "
                f"| DATA {c_data} {dec(r_data)}")
    finally:
        try:
            s.quit()
        except Exception:
            pass
    return msg["Message-ID"], raw, resp


def password_for(mailbox):
    key = f"PASS_{mailbox.upper()}"
    return os.getenv(key) or os.getenv(f"MB_{mailbox.upper()}_PASS") or ""


SENT_NAMES = {"sent", "sent items", "sent messages", "sent-mail", "sent mail",
              "sent objects", "sentbox"}


def sent_folder_from_list(lines):
    """Pick the Sent folder out of an IMAP LIST response: the \\Sent flag first, then a name match."""
    parsed = []
    for line in lines or []:
        if not line:
            continue
        s = line.decode("utf-8", "replace") if isinstance(line, bytes) else str(line)
        m = re.match(r'\((?P<flags>[^)]*)\)\s+(?P<delim>"[^"]*"|NIL)\s+(?P<name>.+)$', s)
        if not m:
            continue
        name = m.group("name").strip()
        if len(name) >= 2 and name[0] == '"' and name[-1] == '"':
            name = name[1:-1].replace('\\"', '"')
        parsed.append((name, m.group("flags").lower()))
    for name, flags in parsed:
        if "\\sent" in flags:
            return name
    for name, _ in parsed:
        tail = re.split(r"[./]", name)[-1].strip().lower()
        if tail in SENT_NAMES:
            return name
    for name, _ in parsed:
        if "sent" in name.lower():
            return name
    return "INBOX.Sent"


def imap_append_sent(mailbox, password, raw, message_id):
    """Store a copy of an outgoing message in the mailbox's own Sent folder, then look it up again."""
    if not password:
        return {"ok": False, "error": "no password"}
    M = None
    try:
        M = imaplib.IMAP4_SSL(IMAP_HOST, timeout=30)
        M.login(f"{mailbox}@{MAIL_DOMAIN}", password)
        typ, data = M.list()
        folder = sent_folder_from_list(data if typ == "OK" else [])
        typ, resp = M.append(folder, "\\Seen", imaplib.Time2Internaldate(time.time()), raw)
        if typ != "OK":
            err = resp[0] if resp and isinstance(resp[0], bytes) else str(resp)
            return {"ok": False, "folder": folder,
                    "error": (err.decode("utf-8", "replace") if isinstance(err, bytes) else err)[:200]}
        verified = None
        typ, _ = M.select(folder, readonly=True)
        if typ == "OK" and message_id:
            typ, found = M.search(None, "HEADER", "Message-ID", message_id)
            verified = bool(typ == "OK" and found and found[0].strip())
        return {"ok": True, "folder": folder, "verified": verified}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}
    finally:
        if M is not None:
            try:
                M.logout()
            except Exception:
                pass


def imap_has_reply(mailbox, password, domain, since_days=45):
    """True when the mailbox holds an inbound message from that domain. Fails closed."""
    if not password:
        return None
    try:
        M = imaplib.IMAP4_SSL(IMAP_HOST, timeout=30)
        M.login(f"{mailbox}@{MAIL_DOMAIN}", password)
        M.select("INBOX", readonly=True)
        since = (now_utc() - dt.timedelta(days=since_days)).strftime("%d-%b-%Y")
        typ, data = M.search(None, f'(SINCE {since} FROM "{domain}")')
        M.logout()
        if typ != "OK":
            return None
        return bool(data and data[0].strip())
    except Exception as e:
        print(f"  ! IMAP check failed for {domain}: {e}")
        return None


def imap_find_message_id(mailbox, password, to_addr, since_days=180):
    """Message-ID of the newest message we sent to this address, read from that mailbox's Sent folder.

    Used to put a follow-up back inside the original thread when the Send History row
    predates the mid: recording.
    """
    if not password or not to_addr:
        return None
    M = None
    try:
        M = imaplib.IMAP4_SSL(IMAP_HOST, timeout=30)
        M.login(f"{mailbox}@{MAIL_DOMAIN}", password)
        typ, data = M.list()
        folder = sent_folder_from_list(data if typ == "OK" else [])
        typ, _ = M.select(folder, readonly=True)
        if typ != "OK":
            return None
        since = (now_utc() - dt.timedelta(days=since_days)).strftime("%d-%b-%Y")
        typ, found = M.search(None, f'(TO "{to_addr}" SINCE {since})')
        if typ != "OK" or not found or not found[0].strip():
            return None
        for num in reversed(found[0].split()[-6:]):
            typ, msg = M.fetch(num, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
            if typ != "OK":
                continue
            for part in msg or []:
                if isinstance(part, tuple) and part[1]:
                    mm = re.search(rb"Message-ID:\s*<([^>]+)>", part[1], re.I)
                    if mm:
                        return mm.group(1).decode("utf-8", "replace").strip()
        return None
    except Exception as e:
        print(f"  ! Message-ID lookup failed for {to_addr}: {e}")
        return None
    finally:
        if M is not None:
            try:
                M.logout()
            except Exception:
                pass


# --------------------------------------------------------------------------- main cycle


def _sheet_date(v):
    """Sheet dates come back either as 2026-12-31 text or as a serial number."""
    s = str(v).strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        return s[:10]
    try:
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s)))).isoformat()
    except Exception:
        return ""


def sends_today_by_mailbox(src, now):
    """How many messages each mailbox already sent today (Cairo date), from Send History."""
    today = now.astimezone(ZoneInfo(USER_TZ)).date().isoformat()
    counts = {}
    try:
        col = src.column(TAB_HISTORY, "A", 6000)
        last = max((i + 1 for i, r in enumerate(col) if r and str(r[0]).strip()), default=1)
        start = max(2, last - 299)
        rows = src._get(f"{TAB_HISTORY}!A{start}:J{last}")
        for r in rows:
            cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
            if _sheet_date(cell(0)) != today:
                continue
            mb = cell(6).split("@")[0].lower()
            if mb:
                counts[mb] = counts.get(mb, 0) + 1
    except Exception as e:
        print(f"  ! could not count today's sends: {e}")
    return counts


def replies_from_rows(rows):
    """(domains that replied, addresses that replied) from the Replies tab."""
    doms, addrs = set(), set()
    for r in rows[1:]:
        if not r:
            continue
        email = (str(r[2]).strip().lower() if len(r) > 2 and r[2] else "")
        if email:
            addrs.add(email)
            doms.add(norm_domain(email.split("@")[-1]))
    return doms, addrs


def bounces_from_rows(rows):
    """(domains that bounced, addresses that bounced) from the Bounces tab."""
    doms, addrs = set(), set()
    for r in rows[1:]:
        if not r:
            continue
        email = (str(r[3]).strip().lower() if len(r) > 3 and r[3] else "")
        dom = (str(r[4]).strip().lower() if len(r) > 4 and r[4] else "")
        if email:
            addrs.add(email)
        if dom:
            doms.add(norm_domain(dom))
        elif email and "@" in email:
            doms.add(norm_domain(email.split("@")[-1]))
    return doms, addrs


def history_candidates(src, sel, now):
    """Companies already emailed, never replied, not bounced, still due a follow-up.

    Built by reading Send History + Replies + Bounces; nothing is written back.
    A follow-up is due FU_DAYS after the previous message and at most FU_MAX of them.
    """
    rows = src.history()
    today = now.astimezone(ZoneInfo(USER_TZ)).date()
    per_dom = {}
    sent_today = 0
    for ri, r in enumerate(rows[1:], start=2):
        cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
        email = cell(3).lower()
        if not email or "@" not in email:
            continue
        dom = norm_domain(cell(4)) or norm_domain(email.split("@")[-1])
        typ = cell(7)
        if "follow" in typ.lower() and cell(0) == today.isoformat():
            sent_today += 1
        e = per_dom.setdefault(dom, {"first": None, "fus": [], "emails": set()})
        e["emails"].add(email)
        rec = {"date": cell(0), "time": cell(1), "company": cell(2), "email": email,
               "country": cell(5), "code": cell(9), "row": ri,
               "mailbox": cell(6).split("@")[0].lower()}
        if "follow" in typ.lower():
            e["fus"].append(rec)
        elif e["first"] is None or (rec["date"] and rec["date"] < e["first"]["date"]):
            e["first"] = rec
    if sent_today >= FU_PER_DAY:
        return [], sent_today
    reply_doms, reply_addrs = src.replies()
    bounce_doms, bounce_addrs = src.bounces()
    dnr, dnc = src.ops()
    blocked = src.blocked()
    out = []
    for dom, e in per_dom.items():
        if not e["first"] or not dom:
            continue
        if dom in reply_doms or (e["emails"] & reply_addrs):
            continue
        if dom in bounce_doms or (e["emails"] & bounce_addrs):
            continue
        if dom in dnr or dom in dnc or dom in blocked:
            continue
        if len(e["fus"]) >= FU_MAX:
            continue
        last = e["first"]["date"] if not e["fus"] else max(f["date"] for f in e["fus"])
        try:
            due_on = dt.date.fromisoformat(last[:10]) + dt.timedelta(days=FU_DAYS)
        except ValueError:
            continue
        if due_on > today:
            continue
        if HONOR_LOCAL_HOURS and not sel.in_window(e["first"]["country"], now):
            continue
        if HG is not None and HG.HOLIDAY_GATE and HG.is_holiday(e["first"]["country"], now):
            continue
        out.append({"kind": "followup", "row": None, "which": len(e["fus"]) + 1,
                    "company": e["first"]["company"], "email": e["first"]["email"],
                    "domain": dom, "country": e["first"]["country"],
                    "code": e["first"]["code"], "source": "history",
                    "orig_row": (e["fus"][-1] if e["fus"] else e["first"])["row"],
                    "orig_mailbox": (e["fus"][-1] if e["fus"] else e["first"])["mailbox"],
                    "thread": thread_of(e["fus"][-1]["code"]) if e["fus"] else thread_of(e["first"]["code"])})
    return out, sent_today


def thread_of(note):
    """Message-ID we recorded in the Send History note, when there is one."""
    m = re.search(r"mid:<([^>]+)>", note or "")
    return m.group(1) if m else None



REPLY_DAYS = int(os.getenv("REPLY_DAYS", "10"))
REPLY_SCAN = os.getenv("REPLY_SCAN", "1") == "1"
REPLY_EVERY_HOURS = float(os.getenv("REPLY_EVERY_HOURS", "2"))
AUTO_REPLY_HINTS = ("out of office", "auto-reply", "automatic reply", "autoreply",
                    "automatic answer", "abwesenheit", "ausência", "ausencia",
                    "réponse automatique", "risposta automatica", "resposta automática",
                    "otomatik yanıt", "automatyczna odpowiedź", "automatisch antwoord")


def _body_text(msg, limit=1200):
    """First readable text part of a message, quoted history stripped."""
    try:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and not part.get("Content-Disposition"):
                    raw = part.get_payload(decode=True) or b""
                    txt = raw.decode(part.get_content_charset() or "utf-8", "replace")
                    break
            else:
                return ""
        else:
            raw = msg.get_payload(decode=True) or b""
            txt = raw.decode(msg.get_content_charset() or "utf-8", "replace")
    except Exception:
        return ""
    cut = re.split(r"\n(?:-{2,}\s*Original Message|On .{0,80} wrote:|From:\s)", txt)[0]
    return re.sub(r"\s+", " ", cut).strip()[:limit]


def imap_recent(mailbox, password, since_days=None, limit=80):
    """Recent INBOX messages as dicts (from_addr, from_name, subject, date, body, auto)."""
    out = []
    if not password:
        return out
    since_days = REPLY_DAYS if since_days is None else since_days
    M = None
    try:
        M = imaplib.IMAP4_SSL(IMAP_HOST, timeout=30)
        M.login(f"{mailbox}@{MAIL_DOMAIN}", password)
        M.select("INBOX", readonly=True)
        since = (now_utc() - dt.timedelta(days=since_days)).strftime("%d-%b-%Y")
        typ, data = M.search(None, f"(SINCE {since})")
        if typ != "OK" or not data:
            return out
        ids = (data[0] or b"").split()[-limit:]
        for uid in ids:
            typ, parts = M.fetch(uid, "(RFC822)")
            if typ != "OK" or not parts or not parts[0]:
                continue
            msg = email.message_from_bytes(parts[0][1])
            name, addr = email.utils.parseaddr(msg.get("From", ""))
            subj = email.utils.decode_header(msg.get("Subject", "")) if msg.get("Subject") else []
            subject = "".join(p.decode(c or "utf-8", "replace") if isinstance(p, bytes) else str(p)
                              for p, c in subj)
            auto = (msg.get("Auto-Submitted", "") not in ("", "no")
                    or any(h in subject.lower() for h in AUTO_REPLY_HINTS))
            out.append({"from_name": name, "from_addr": addr.lower(), "subject": subject.strip(),
                        "date": msg.get("Date", ""), "body": _body_text(msg), "auto": auto})
    except Exception as e:
        print(f"  ! IMAP scan failed for {mailbox}: {e}")
    finally:
        if M is not None:
            try:
                M.logout()
            except Exception:
                pass
    return out


def _msg_day(value):
    """YYYY-MM-DD of a Date header, or "" when it cannot be read."""
    try:
        d = email.utils.parsedate_to_datetime(value or "")
        return d.strftime("%Y-%m-%d")
    except Exception:
        return ""


def scan_replies(src, now):
    """New replies from companies we emailed: log them in Replies and stop their follow-ups."""
    hist = src.history()[1:]
    company_of, emailed = {}, set()
    for r in hist:
        cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
        email = cell(3).lower()
        if "@" not in email:
            continue
        dom = norm_domain(cell(4)) or norm_domain(email.split("@")[-1])
        if not dom:
            continue
        emailed.add(dom)
        company_of.setdefault(dom, cell(2))
    if not emailed:
        return []
    seen = {}
    for r in src.replies_raw()[1:]:
        if not r or len(r) < 3:
            continue
        key = (str(r[2]).strip().lower(), str(r[4]).strip().lower())
        day = _msg_day(str(r[0]).strip()) if r[0] else ""
        if day > seen.get(key, ""):
            seen[key] = day
    found = []
    for mb in ("sales", "export", "info"):
        for m in imap_recent(mb, password_for(mb)):
            addr = m["from_addr"]
            if not addr or "@" not in addr:
                continue
            dom = norm_domain(addr.split("@")[-1])
            if dom == norm_domain(MAIL_DOMAIN) or dom not in emailed:
                continue
            key = (addr, m["subject"].lower())
            day = _msg_day(m.get("date"))
            if key in seen and (not day or day <= seen[key]):
                continue
            seen[key] = day or seen.get(key, "")
            found.append({"mailbox": mb, "domain": dom, "company": company_of.get(dom, dom),
                          "email": addr, "subject": m["subject"], "body": m["body"],
                          "auto": m["auto"], "date": m["date"]})
    return found


def record_replies(src, found, now):
    """Append the new replies to the Replies tab and mark their follow-ups stopped."""
    if not found:
        return
    d = now.astimezone(ZoneInfo(USER_TZ))
    day = d.strftime("%Y-%m-%d")
    rows = []
    for f in found:
        status = "رد تلقائي" if f["auto"] else "رد جديد - محتاج متابعة"
        note = "auto imap" + (" · auto-reply" if f["auto"] else "")
        rows.append([day, f["company"], f["email"], f"{f['mailbox']}@", f["subject"], status,
                     "", note, f["body"], "", d.strftime("%Y-%m-%d %H:%M"), "auto imap"])
    src.append(TAB_REPLIES, rows)
    stopped = [f["domain"] for f in found]
    updates = []
    for row_no, r in src.followups():
        if row_no == 1 or not r:
            continue
        cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
        if norm_domain(cell(2)) in stopped and not cell(6).lower().startswith("replied"):
            updates.append((f"{TAB_FOLLOWUPS}!G{row_no}", [["replied - stopped"]]))
    if updates:
        src.batch_update(updates)


def last_send_at(src):
    """When the newest Send History row went out, in the user's timezone (or None)."""
    last = None
    tz = ZoneInfo(USER_TZ)
    for r in src.history()[1:]:
        if not r or not r[0]:
            continue
        day = _sheet_date(r[0])
        stamp = str(r[1]).strip() if len(r) > 1 and r[1] is not None else ""
        if not day or not re.match(r"^\d{1,2}:\d{2}", stamp):
            continue
        hh, mm = stamp.split(":")[:2]
        try:
            when = dt.datetime.fromisoformat(f"{day}T{int(hh):02d}:{int(mm):02d}:00").replace(tzinfo=tz)
        except Exception:
            continue
        if last is None or when > last:
            last = when
    return last


def duplicate_run(last_send, now, minutes=None):
    """True when another run already sent inside the guard window, so this one must not send."""
    if last_send is None:
        return False
    window = DUPLICATE_RUN_MINUTES if minutes is None else minutes
    gap = (now.astimezone(ZoneInfo(USER_TZ)) - last_send).total_seconds() / 60.0
    return 0 <= gap < window


def run(args):
    country_meta = json.loads((DATA / "country_meta.json").read_text())
    lib = Library()
    now = now_utc()

    if args.snapshot:
        src = Snapshot(Path(args.snapshot))
    else:
        src = Sheets(SHEET_ID)

    sel = Selector(src, lib, country_meta)

    replies_new = []

    runs_per_day = (24 * 60) // RUN_MINUTES
    n_new = max(len(MAILBOXES_NEW), 1)
    # how many runs of the day may send a first email, so that each mailbox stays under the cap
    # one slot = one email from EACH mailbox, MAX_PER_MAILBOX slots spread evenly across the day
    new_slots = min(MAX_PER_MAILBOX, runs_per_day)
    run_index = int(now.timestamp() // (RUN_MINUTES * 60)) % runs_per_day
    # Bresenham spread: this run is a "first email" slot when the slot counter ticks over
    # strict rotation: sales -> export -> info -> sales ... one email per cycle
    rotation = list(MAILBOXES_NEW) + [FOLLOWUP_MAILBOX]
    turn = rotation[run_index % len(rotation)]
    is_new_slot = True
    new_index = run_index
    mailbox = MAILBOXES_NEW[new_index % n_new] if not args.test_mailbox else args.test_mailbox

    taken_bodies, taken_subjects = set(), set()
    usage, last_open, last_await = {}, None, None
    if ER is not None and EMAIL_TEMPLATE:
        _today = now.astimezone(ZoneInfo(USER_TZ)).date().isoformat()
        for _r in src.history()[1:]:
            _note = str(_r[9]) if len(_r) > 9 and _r[9] else ""
            _b = re.search(r"bh:([0-9a-f]{8})", _note)
            _s = re.search(r"sh:([0-9a-f]{8})", _note)
            if _b:
                taken_bodies.add(_b.group(1))
            if _s:
                taken_subjects.add(_s.group(1))
            _o = re.search(r"op:([A-Z]{2}-\d{2})", _note)
            _a = re.search(r"aw:([A-Z]{2}-\d{2})", _note)
            if _o:
                last_open = _o.group(1)
            if _a:
                last_await = _a.group(1)
            if _sheet_date(_r[0] if _r else "") == _today:
                if _o:
                    _k = "op:" + _o.group(1)
                    usage[_k] = usage.get(_k, 0) + 1
                if _a:
                    _k = "aw:" + _a.group(1)
                    usage[_k] = usage.get(_k, 0) + 1

    total = src.total_rows()
    report = {"new_replies": [{"company": x["company"], "email": x["email"], "mailbox": x["mailbox"],
                               "subject": x["subject"], "auto": x["auto"]} for x in replies_new],
              "run_index": run_index, "mailbox": mailbox, "utc": now.isoformat(timespec="seconds"),
              "total_rows": total, "new_slot": is_new_slot, "sent": [], "skipped_windows": 0,
              "daily_plan": {"runs_per_day": runs_per_day, "first_email_slots": new_slots,
                             "per_mailbox_cap": MAX_PER_MAILBOX, "mailboxes_for_new": MAILBOXES_NEW}}

    # a second dispatch inside the guard window must not send again (rotation stays one email per cycle)
    if args.live and not args.test_to:
        try:
            _last = last_send_at(src)
        except Exception as e:
            _last = None
            print(f"  ! could not read the last send time: {e}")
        if duplicate_run(_last, now):
            gap = (now.astimezone(ZoneInfo(USER_TZ)) - _last).total_seconds() / 60.0
            print(json.dumps({**report, "status": "skipped: duplicate run",
                              "last_send": _last.isoformat(timespec="minutes"),
                              "gap_minutes": round(gap, 2),
                              "guard_minutes": DUPLICATE_RUN_MINUTES},
                             ensure_ascii=False, indent=1))
            return 0

    # reply scan runs every REPLY_EVERY_HOURS, not every cycle
    scan_every = max(1, int(round(REPLY_EVERY_HOURS * 60 / RUN_MINUTES)))
    if args.live and REPLY_SCAN and not args.test_to and run_index % scan_every == 0:
        try:
            replies_new = scan_replies(src, now)
            record_replies(src, replies_new, now)
            report["new_replies"] = [{"company": x["company"], "email": x["email"],
                                      "mailbox": x["mailbox"], "subject": x["subject"],
                                      "auto": x["auto"]} for x in replies_new]
        except Exception as e:
            print(f"  ! reply scan failed: {e}")

    sent_today_mb = sends_today_by_mailbox(src, now) if args.live else {}
    report["sent_today"] = sent_today_mb
    slots = ([turn] if (turn != FOLLOWUP_MAILBOX and sent_today_mb.get(turn, 0) < MAX_PER_MAILBOX)
             else [])
    want = args.limit or (1 if slots else 0)
    report["turn"] = turn
    report["slots_left"] = slots
    fu_want = FU_PER_RUN
    candidates = []
    windows = []
    if want:
        for w in range(MAX_WINDOWS):
            if args.window_start:
                start = args.window_start + w * SCAN_ROWS
            else:
                # windows spread evenly over the sheet and rotate every run, so a thin
                # region can never leave the cycle with nothing to send
                stride = max(SCAN_ROWS, (total - SCAN_ROWS) // max(MAX_WINDOWS, 1))
                start = ((run_index * SCAN_ROWS) + w * stride) % max(total - SCAN_ROWS, 1) + 2
            windows.append(start)
            rows = src.prospects_window(start, SCAN_ROWS)
            if not rows:
                report["skipped_windows"] += 1
                continue
            for row_no, r in rows:
                if sel.reason(r) is not None:
                    continue
                if HG is not None and HG.HOLIDAY_GATE and HG.is_holiday(
                        str(r[1]) if len(r) > 1 else "", now):
                    report["skipped_holiday"] = report.get("skipped_holiday", 0) + 1
                    continue
                if HONOR_LOCAL_HOURS and not args.ignore_hours and not sel.in_window(str(r[1]) if len(r) > 1 else "", now):
                    continue
                candidates.append((row_no, r))
                if len(candidates) >= want * 3:
                    break
            if len(candidates) >= want * 3:
                break
    report["scan_windows"] = windows
    report["candidates"] = [(c[0], str(c[1][0])[:40], str(c[1][1])) for c in candidates[:10]]

    # ---- follow-ups due (only rows this script created: Source == auto)
    # a thread where the company already answered is closed: no further follow-up
    reply_doms, _reply_addrs = src.replies()
    due = []
    for row_no, r in src.followups():
        if row_no == 1 or not r:
            continue
        cell = lambda i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")
        if cell(7).lower() != "auto":
            continue
        result = cell(6).lower()
        if result.startswith(("replied", "no reply", "closed")):
            continue
        today = now.astimezone(ZoneInfo(USER_TZ)).date()
        fu1, fu2 = cell(4), cell(5)
        which = None
        if result in ("", "fu0 sent") and fu1:
            try:
                if dt.date.fromisoformat(fu1[:10]) <= today:
                    which = 1
            except ValueError:
                pass
        if which is None and result == "fu1 sent" and fu2:
            try:
                if dt.date.fromisoformat(fu2[:10]) <= today:
                    which = 2
            except ValueError:
                pass
        dom = norm_domain(cell(2))
        if which and dom not in reply_doms:
            due.append({"row": row_no, "company": cell(0), "email": cell(1),
                        "domain": dom, "which": which})
    report["followups_due"] = due[:5]

    sends = []
    for f in due[:fu_want]:
        sends.append({"kind": "followup", **f, "country": None})
    hist_due = []
    if (FU_FROM_HISTORY and turn == FOLLOWUP_MAILBOX and len(sends) < fu_want
            and sent_today_mb.get(FOLLOWUP_MAILBOX, 0) < MAX_PER_MAILBOX):
        hist_due, sent_today = history_candidates(src, sel, now)
        report["followups_today"] = sent_today
        report["history_followups_due"] = len(hist_due)
        for h in hist_due[:fu_want - len(sends)]:
            sends.append(h)
    used_domains = set()
    for row_no, r in candidates:
        firsts = [x for x in sends if x["kind"] == "first"]
        if len(firsts) >= want or len(firsts) >= len(slots):
            break
        dom = norm_domain(str(r[3])) or norm_domain(str(r[2]).split("@")[-1])
        if dom in used_domains:
            continue
        used_domains.add(dom)
        sends.append({"kind": "first", "row": row_no, "company": str(r[0]).strip(),
                      "email": str(r[2]).strip(), "site": str(r[3]).strip(),
                      "country": str(r[1]).strip(), "mailbox": slots[len(firsts)],
                      "details": str(r[4]).strip() if len(r) > 4 and r[4] else ""})

    if not sends:
        print(json.dumps({**report, "status": "nothing to send this run"}, ensure_ascii=False, indent=1))
        return 0

    outputs = []
    for s in sends:
        mb = s.get("mailbox") or (FOLLOWUP_MAILBOX if s["kind"] == "followup" else mailbox)
        addr = f"{mb}@{MAIL_DOMAIN}"
        lang = sel.language(s.get("country") or "")
        seed = s["email"].lower()
        if s["kind"] == "first":
            mail = lib.build_first(lang, s["company"], seed, addr)
            if ER is not None and EMAIL_TEMPLATE:
                uniq = ER.unique(s["company"], s.get("details", ""), seed, lang,
                                 taken_bodies, taken_subjects, base_subject=mail["subject"],
                                 usage=usage, last_open=last_open, last_await=last_await,
                                 cap=COMPONENT_DAY_CAP)
                if uniq is None:
                    outputs.append({**s, "skipped": "no fully distinct body/subject left"})
                    continue
                mail["body"], mail["subject"] = uniq[0], uniq[1]
                mail["code"] = (mail["code"] + " bh:" + uniq[2] + " sh:" + uniq[3]
                                + " op:" + uniq[5] + " aw:" + uniq[6])
                usage["op:" + uniq[5]] = usage.get("op:" + uniq[5], 0) + 1
                usage["aw:" + uniq[6]] = usage.get("aw:" + uniq[6], 0) + 1
                last_open, last_await = uniq[5], uniq[6]
        else:
            mail = lib.build_reminder(lang, s["company"], seed, addr, which=s["which"])
            if s.get("source") == "history":
                original = lib.build_first(lang, s["company"], seed, addr)["subject"]
                mail["subject"] = f"Re: {original}"

        if s["kind"] == "followup" and not s.get("thread") and s.get("orig_mailbox"):
            omb = s["orig_mailbox"]
            recovered = imap_find_message_id(omb, password_for(omb), s["email"])
            if recovered:
                s["thread"] = recovered
                print(f"  thread recovered for {s['email']} from {omb}@{MAIL_DOMAIN}")
                if args.live and s.get("orig_row"):
                    try:
                        record_mid(src, s["orig_row"], recovered)
                    except Exception as e:
                        print(f"  ! could not record recovered Message-ID: {e}")
            else:
                print(f"  ! no Message-ID found for {s['email']}; sending without In-Reply-To")

        if s["kind"] == "followup" and s.get("source") != "history":
            reply = imap_has_reply(mb, password_for(mb), s["domain"])
            if reply is not False:  # None = could not check -> do not send
                if reply and args.live:
                    src.batch_update([(f"{TAB_FOLLOWUPS}!G{s['row']}", [["replied - stopped"]])])
                outputs.append({**s, "skipped": "reply found" if reply else "reply check unavailable"})
                continue

        to_addr = args.test_to or s["email"]
        pw = password_for(mb)
        try:
            if args.live:
                if not pw:
                    raise SystemExit(f"password for {mb}@{MAIL_DOMAIN} is not set")
                mid, raw, smtp_resp = smtp_send(mb, pw, to_addr, mail["subject"], mail["body"],
                                                mail["plain_sig"], mail["html_sig"],
                                                s.get("company", ""), in_reply_to=s.get("thread"))
            else:
                mid, raw, smtp_resp = smtp_send(mb, "", to_addr, mail["subject"], mail["body"],
                                                mail["plain_sig"], mail["html_sig"],
                                                s.get("company", ""), dry=True)
        except Exception as e:
            err = str(e)[:300]
            outputs.append({**s, "error": err})
            if args.live and not args.test_to:
                try:
                    record_failure(src, s, mb, now, err)
                except Exception as e2:
                    print(f"  ! could not record failure: {e2}")
            continue

        out = {**s, "mailbox": mb, "to": to_addr, "message_id": mid,
               "subject": mail["subject"], "code": mail["code"], "lang": lang,
               "bytes": len(mail["body"]) + len(mail["html_sig"])}
        if args.live:
            # SMTP does not keep a copy: store one in the sending mailbox's Sent folder
            out["smtp"] = smtp_resp
            out["sent_copy"] = imap_append_sent(mb, pw, raw, mid)
            if not out["sent_copy"].get("ok"):
                print(f"  ! Sent copy failed for {mid}: {out['sent_copy']}")
        outputs.append(out)

        if args.live and not args.test_to:
            record(src, s, mail, mb, now, note=send_note(smtp_resp, out.get("sent_copy"), mid))

    report["sent"] = outputs
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


def send_note(smtp_resp, sent_copy, mid=""):
    """Short, readable proof for the Send History row: the server's queue id and where the copy went."""
    q = re.search(r"queued as ([A-Za-z0-9._-]+)", smtp_resp or "", re.I)
    if q:
        parts = [f"queued:{q.group(1)}"]
    else:
        tail = (smtp_resp or "").split("|")[-1].strip()
        parts = [f"server:{tail[:50]}" if tail else "accepted"]
    if sent_copy:
        if sent_copy.get("ok"):
            parts.append(f"copy:{sent_copy.get('folder')}" +
                         ("" if sent_copy.get("verified") is not False else " (unverified)"))
        else:
            parts.append("copy:FAILED " + str(sent_copy.get("error", ""))[:60])
    if mid:
        parts.append(f"mid:{mid}")
    return " · ".join(parts)


def record_mid(src, row, mid):
    """Write the original Message-ID into a Send History row so later follow-ups thread to it."""
    cur = src._get(f"{TAB_HISTORY}!J{row}")
    note = (str(cur[0][0]).strip() if cur and cur[0] and cur[0][0] is not None else "")
    if "mid:" in note:
        return False
    new = (note + " · " if note else "") + f"mid:<{mid}>"
    src.batch_update([(f"{TAB_HISTORY}!J{row}", [[new]])])
    return True


def record_failure(src, s, mailbox, now, err):
    """Leave a visible trace of a failed send (e.g. a 4xx rate-limit reply) in Send History."""
    d = now.astimezone(ZoneInfo(USER_TZ))
    code = re.search(r"\b(4\d\d|5\d\d)\b", err or "")
    src.append(TAB_HISTORY, [[d.strftime("%Y-%m-%d"), d.strftime("%H:%M"), s.get("company", ""),
                              s.get("email", ""), norm_domain(s.get("site") or s.get("domain") or ""),
                              s.get("country", ""), f"{mailbox}@{MAIL_DOMAIN}",
                              "Send" if s["kind"] == "first" else f"Follow-up {s['which']}",
                              "FAILED " + (code.group(1) if code else ""), ("error " + (err or ""))[:200]]])


def record(src, s, mail, mailbox, now, note=""):
    """Write the send into the sheet: Prospects F/G, FollowUps, Send History."""
    d = now.astimezone(ZoneInfo(USER_TZ))
    day = d.strftime("%Y-%m-%d")
    stamp_full = d.strftime("Sent %Y-%m-%d %H:%M EET")
    if s["kind"] == "first":
        rng = f"{TAB_PROSPECTS}!F{s['row']}:G{s['row']}"
        src.batch_update([(rng, [["Sent", stamp_full]])])
        fu1 = (d.date() + dt.timedelta(days=FU_DAYS)).isoformat()
        src.append(TAB_FOLLOWUPS, [[s["company"], s["email"], norm_domain(s["site"]), day, fu1, "", "", "auto"]])
    elif s.get("source") == "history":
        pass  # Send History is the record for these; nothing to update in FollowUps
    else:
        r = s["row"]
        if s["which"] == 1:
            fu2 = (d.date() + dt.timedelta(days=FU_DAYS)).isoformat()
            src.batch_update([(f"{TAB_FOLLOWUPS}!E{r}:G{r}", [[day, fu2, "fu1 sent"]])])
        else:
            src.batch_update([(f"{TAB_FOLLOWUPS}!G{r}", [["fu2 sent - closed"]])])
    src.append(TAB_HISTORY, [[day, d.strftime("%H:%M"), s.get("company", ""), s["email"],
                              norm_domain(s.get("site") or s.get("domain") or ""), s.get("country", ""),
                              f"{mailbox}@{MAIL_DOMAIN}", "Send" if s["kind"] == "first" else f"Follow-up {s['which']}",
                              "Sent", f"auto {mail['code']}" + (f" · {note}" if note else "")]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print what would be sent, send nothing")
    ap.add_argument("--live", action="store_true", help="actually send through SMTP")
    ap.add_argument("--snapshot", help="folder with the captured sheet JSON (offline dry run)")
    ap.add_argument("--limit", type=int, help="max emails this run")
    ap.add_argument("--test-to", help="send everything to this address instead of the company")
    ap.add_argument("--test-mailbox", help="force one mailbox (sales/export/info)")
    ap.add_argument("--ignore-hours", action="store_true", help="ignore the 08:00-14:00 local window (testing only)")
    ap.add_argument("--window-start", type=int, help="force the scan to start at this row")
    ap.add_argument("--preview", help="render one email for a company name: NAME|COUNTRY|LANG")
    args = ap.parse_args()

    if args.preview:
        country_meta = json.loads((DATA / "country_meta.json").read_text())
        name, country, lang = (args.preview.split("|") + ["", "", ""])[:3]
        lang = lang or (country_meta.get(country, {}).get("lang", "EN"))
        lib = Library()
        mail = lib.build_first(lang, name, f"preview-{name}", f"sales@{MAIL_DOMAIN}")
        print(json.dumps(mail, ensure_ascii=False, indent=1))
        print("\n--- TEXT ---\n" + mail["body"] + "\n\n" + mail["plain_sig"])
        return 0
    if not args.live:
        args.dry_run = True
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
