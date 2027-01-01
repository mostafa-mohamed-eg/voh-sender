#!/usr/bin/env python3
"""Builds the outreach body from the owner's own template, in the company's language."""

import hashlib

import product_match as PM
import template_i18n as T


def _pick(pool, seed, key):
    idx = int(hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()[:8], 16) % len(pool)
    return pool[idx]


def model(company, details, seed, lang="EN", salt=0):
    """The structured email: greeting, opening, intro, sections, closing lines."""
    lang = lang if lang in T.SUPPORTED else "EN"
    bucket, chosen = PM.pick(details, seed, name=company, salt=salt)
    names = T.NAMES.get(lang)
    order = [name for name, _ in PM.SECTIONS]
    chosen = sorted(chosen, key=lambda pair: order.index(pair[0]))

    def pick(pool, key):
        return pool[int(hashlib.sha256(f"{seed}|{salt}|{key}".encode()).hexdigest()[:8], 16) % len(pool)]

    sections = []
    for section, items in chosen:
        labels = T.LABELS[lang].get(section, [section])
        label = pick(labels, f"label|{section}")
        shown = [names[section][PM.BY_NAME[section].index(i)] if names and i in PM.BY_NAME[section] else i
                 for i in items]
        sections.append((label, shown))
    return {
        "lang": lang, "bucket": bucket, "salt": salt,
        "greeting": T.GREETING[lang].format(company=company),
        "opening": pick(T.OPENINGS[lang], "opening"),
        "intro": pick(T.INTROS[lang], "intro"),
        "heading": T.HEADING[lang], "sections": sections,
        "more": T.MORE[lang], "specs": T.SPECS[lang],
        "expanding": pick(T.EXPANDING[lang], "expanding"),
        "await": pick(T.AWAIT[lang], "await"),
        "regards": T.REGARDS[lang],
        "count": sum(len(i) for _, i in sections),
    }


def build(company, details, seed, lang="EN", taken=None):
    """(body, bucket, sections). Every company gets its own sections, items and wording."""
    lang = lang if lang in T.SUPPORTED else "EN"
    taken = taken if taken is not None else set()
    if salt is not None:
        bucket, chosen = PM.pick(details, seed, name=company, salt=salt)
        return _assemble(company, details, seed, lang, bucket, chosen, salt, T)
    salt = 0
    while True:
        bucket, chosen = PM.pick(details, seed, name=company, salt=salt)
        signature = (lang, tuple((s, tuple(i)) for s, i in chosen))
        if signature not in taken or salt >= 40:
            break
        salt += 1
    taken.add(signature)

    names = T.NAMES.get(lang)
    # one canonical wording everywhere; only the sections, their products and their
    # order inside the email follow the company (the section order itself is fixed)
    order = [name for name, _ in PM.SECTIONS]
    chosen = sorted(chosen, key=lambda pair: order.index(pair[0]))
    lines = [T.GREETING[lang].format(company=company), "",
             T.OPENINGS[lang][0], "",
             T.INTROS[lang][0], "",
             T.HEADING[lang], ""]
    for section, items in chosen:
        labels = T.LABELS[lang].get(section, [section])
        label = labels[int(hashlib.sha256(f"{seed}|{salt}|label|{section}".encode()).hexdigest()[:8], 16) % len(labels)]
        shown = [names[section][PM.BY_NAME[section].index(i)] if names and i in PM.BY_NAME[section] else i
                 for i in items]
        lines += [label, " - ".join(shown), ""]
    lines += [T.MORE[lang], "", T.SPECS[lang], "",
              T.EXPANDING[lang][0], "",
              T.AWAIT[lang][0], "",
              T.REGARDS[lang]]
    return "\n".join(lines), bucket, chosen


if __name__ == "__main__":
    samples = [
        ("PF Alimentos", "Chile", "contacto@pfalimentos.cl", "ES",
         "Distribuidor e importador de alimentos; especias, hierbas y semillas"),
        ("Gewürzhaus Müller", "Germany", "info@gewuerzhaus-mueller.de", "DE",
         "Importeur und Großhändler für Gewürze, Kräuter und Saaten"),
        ("Épices du Maghreb", "France", "contact@epices-maghreb.fr", "FR",
         "Importateur et distributeur d'épices, d'herbes et de graines"),
        ("Anadolu Baharat", "Türkiye", "info@anadolubaharat.com.tr", "TR",
         "Baharat, bitki ve tohum toptancısı ve ithalatçısı"),
        ("Al-Nama Herbals", "UAE", "info@alnamaherbals.com", "EN",
         "Dubai-based importer/exporter/wholesaler of raw herbs, spices and seeds"),
    ]
    for company, country, addr, lang, details in samples:
        body, bucket, chosen = build(company, details, addr.lower(), lang)
        total = sum(len(i) for _, i in chosen)
        print("=" * 78)
        print(f"{lang} | {bucket} | {total} products | {company} ({country})")
        print(body)
