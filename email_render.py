#!/usr/bin/env python3
"""Renders the outreach email as light, email-safe HTML plus a plain-text alternative."""

import html

import email_template as E

P = 'style="margin:0 0 14px 0;"'
H1 = 'style="margin:0 0 16px 0;font-size:16px;font-weight:bold;color:#1f1f1f;"'
H2 = 'style="margin:22px 0 8px 0;font-size:15px;font-weight:bold;color:#1f1f1f;"'
UL = 'style="margin:0 0 16px 0;padding-left:22px;"'
LI = 'style="margin:0 0 4px 0;"'


def render_text(m, width=72):
    """Plain-text email: heading, one product per line, wrapped paragraphs, clean sign-off."""
    import textwrap

    def wrap(text):
        return "\n".join(textwrap.wrap(text, width=width))

    out = [m["greeting"], "", wrap(m["opening"]), "", wrap(m["intro"]), "",
           m["heading"].upper(), ""]
    for label, items in m["sections"]:
        out.append(label)
        out += ["  - " + i for i in items]
        out.append("")
    out += [wrap(m["more"]), "", wrap(m["specs"]), "", wrap(m["expanding"]), "",
            wrap(m["await"]), "", m["regards"]]
    return "\n".join(out)


def render_html(m, signature_html=""):
    e = html.escape
    parts = [
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;'
        'color:#1f1f1f;max-width:640px;">',
        f'<p {P}>{e(m["greeting"])}</p>',
        f'<p {P}>{e(m["opening"])}</p>',
        f'<p {P}>{e(m["intro"])}</p>',
        f'<p {H1}>{e(m["heading"])}</p>',
    ]
    for label, items in m["sections"]:
        parts.append(f'<p {H2}>{e(label)}</p>')
        parts.append(f'<ul {UL}>')
        parts += [f'<li {LI}>{e(i)}</li>' for i in items]
        parts.append("</ul>")
    parts += [
        f'<p {P}>{e(m["more"])}</p>',
        f'<p {P}>{e(m["specs"])}</p>',
        f'<p {P}>{e(m["expanding"])}</p>',
        f'<p {P}>{e(m["await"])}</p>',
        f'<p style="margin:0 0 18px 0;">{e(m["regards"])}</p>',
    ]
    if signature_html:
        parts.append(signature_html)
    parts.append("</div>")
    return "\n".join(parts)


if __name__ == "__main__":
    import json
    import sender as S

    lib = S.Library()
    samples = [
        ("Gewürzhaus Müller GmbH", "Importeur und Großhändler für Gewürze, Kräuter und Saaten",
         "info@gewuerzhaus-mueller.de", "DE", "sales@virginoneherbs.com"),
        ("Al-Nama Herbals General Trading LLC",
         "Dubai-based importer/exporter/wholesaler of raw herbs, spices and seeds",
         "info@alnamaherbals.com", "EN", "export@virginoneherbs.com"),
    ]
    for company, details, addr, lang, mailbox in samples:
        m = E.model(company, details, addr.lower(), lang)
        mail = lib.build_first(lang, company, addr.lower(), mailbox)
        sig_html = mail["html_sig"]
        text = render_text(m) + "\n\n" + mail["plain_sig"]
        open(f"/tmp/sample_{lang.lower()}.txt", "w").write(text)
        print(lang, m["bucket"], m["count"], "products |", mail["subject"])


def _hash(text):
    import hashlib
    return hashlib.sha1(text.encode()).hexdigest()[:8]


def subject_for(company, seed, lang, salt, base_subject=None):
    """A subject that has not been used before: the component subjects plus per-company lines."""
    import hashlib
    pool = [s.format(company=company) for s in E.T.SUBJECTS.get(lang, E.T.SUBJECTS["EN"])]
    if base_subject:
        pool.append(base_subject)
    idx = int(hashlib.sha256(f"{seed}|{salt}|subject".encode()).hexdigest()[:8], 16) % len(pool)
    return pool[idx]


def unique(company, details, seed, lang, taken_bodies, taken_subjects, base_subject=None, tries=80):
    """A fully distinct (body, subject). Returns None when it cannot make one - the caller must not send."""
    for salt in range(tries):
        m = E.model(company, details, seed, lang, salt=salt)
        text = render_text(m)
        subj = subject_for(company, seed, lang, salt, base_subject)
        bh, sh = _hash(text), _hash(subj)
        if bh in taken_bodies or sh in taken_subjects:
            continue
        taken_bodies.add(bh)
        taken_subjects.add(sh)
        return text, subj, bh, sh, m
    return None
