#!/usr/bin/env python3
"""Per-company product selection and body builder for the Virgin One Herbs sender.

Rule (Darsh, Jan 1 2027): every email follows the structure of the email he uses
himself, carries the sections that fit the company's own activity, and lists at
least 10 products. The range is his full list: herbs & spices, seeds, herbal
teas (tea bag cut) and dehydrated vegetables.

Nothing here is live until PRODUCT_MATCH=1 and the owner has approved the range.
"""

import hashlib
import os
import re

ENABLED = os.getenv("PRODUCT_MATCH", "0") == "1"

SECTIONS = [
    ("Herbs & Spices", ["Chamomile", "Peppermint", "Marjoram", "Parsley", "Hibiscus",
                        "Basil", "Rosemary", "Sage", "Thyme", "Spearmint", "Lemongrass",
                        "Calendula", "Coriander", "Dill", "Celery", "Olive Leaves",
                        "Turmeric", "Gum Olibanum"]),
    ("Seeds", ["Fennel", "Anise", "Caraway", "Coriander", "Cumin", "Fenugreek",
               "Nigella", "Flax", "Basil", "Celery", "Dill"]),
    ("Herbal Teas (Tea Bag Cut)", ["Chamomile", "Peppermint", "Hibiscus", "Lemongrass",
                                   "Moringa"]),
    ("Dehydrated Vegetables", ["Onion", "Garlic", "Leek"]),
]
BY_NAME = {name: items for name, items in SECTIONS}

LABELS = {
    "Herbs & Spices": ["Herbs & Spices", "Herbs and Spices", "Our Herbs & Spices",
                       "Egyptian Herbs & Spices"],
    "Seeds": ["Seeds", "Our Seeds", "Seeds (bulk)", "Egyptian Seeds"],
    "Herbal Teas (Tea Bag Cut)": ["Herbal Teas (Tea Bag Cut)", "Herbal Teas - Tea Bag Cut",
                                  "Herbal Teas (tea-bag cut)", "Tea Bag Cut Herbal Teas"],
    "Dehydrated Vegetables": ["Dehydrated Vegetables", "Dehydrated Vegetables (bulk)",
                              "Our Dehydrated Vegetables"],
}

# how much of each section a given activity gets (total is always >= 10)
PLAN = {
    "food": [("Herbs & Spices", 6), ("Seeds", 4), ("Herbal Teas (Tea Bag Cut)", 2),
             ("Dehydrated Vegetables", 2)],
    "food_service": [("Herbs & Spices", 5), ("Dehydrated Vegetables", 3),
                     ("Herbal Teas (Tea Bag Cut)", 2), ("Seeds", 2)],
    "tea": [("Herbal Teas (Tea Bag Cut)", 5), ("Herbs & Spices", 6)],
    "pharma": [("Herbs & Spices", 8), ("Seeds", 3), ("Herbal Teas (Tea Bag Cut)", 2)],
    "cosmetics": [("Herbs & Spices", 8), ("Seeds", 2)],
    "seeds": [("Seeds", 8), ("Herbs & Spices", 3)],
    "unclear": [("Herbs & Spices", 5), ("Seeds", 3), ("Herbal Teas (Tea Bag Cut)", 1),
                ("Dehydrated Vegetables", 1)],
}

RULES = [
    ("cosmetics", r"cosmetic|cosm[eé]tic|kosmetik|cosmetici|cosmetica|kosmetyk|kozmetik"
                  r"|personal care|skin ?care|beauty|soap|perfum|toiletr|spa\b|aromatherap"
                  r"|higiene personal|cuidado personal|k[oö]rperpflege|soins|piel[eę]gnacja"),
    ("pharma", r"pharma|farmac|pharmazie|laborator|supplement|nutraceutic|medicin|medicinal"
               r"|herbal remed|wellness|apothecar|homeopath|suplement|erg[aä]nzung|compl[eé]ment"
               r"|integratore|takviye|naturheil|heilmittel|lecznicz|şifalı|productos naturales"),
    ("tea", r"herbal tea|tea bags?|tea pack|tea house|teahouse|infusion|tisane|herbal blend"
            r"|t[eé] negro|t[eé] verde|tea blender|tea company|tea merchant"),
    ("food_service", r"catering|restaurant|hotel|kitchen|food service|institutional|chef"
                     r"|cocina|k[uü]che|cozinha|kuchnia|mutfak"),
    # a seed *trader* only: a food distributor that happens to list seeds stays food
    ("seeds", r"(seed|semilla|saatgut|semence|sement|sementes|nasiona|tohum)\w*\s*"
              r"(trad|suppl|compan|house|merchant|handel|mayor|grossist|toptan|hurt|dealer)"
              r"|agricultur|agrar\w*|farm(ing)?\b|nursery|vivero|p[eé]pini[e`]re|vivaio|viveiro"
              r"|szk[oó]łka|fidan"),
    ("food", r"import|distribut|wholesal|grossist|groothandel|hurtownia|toptan|trading|foodstuff"
             r"|grocer|exporter|food|aliment|lebensmittel|alimentos|alimenti|żywno|g[ıi]da"
             r"|especias|gew[uü]rze|[eé]pices|spezie|temperos|przypraw|baharat|hierbas|kr[aä]uter"
             r"|herbes|erbe|ervas|zio[łl]a|otlar"),
]

OPENINGS = [
    "I hope you are doing well.",
    "I hope this message finds you well.",
    "I hope you are having a good week.",
]
INTROS = [
    "Virgin One Herbs is an Egyptian exporter and supplier specializing in Egyptian herbs, "
    "spices, seeds, herbal teas, and dehydrated vegetables, serving importers, manufacturers, "
    "wholesalers, and distributors worldwide.",
    "Virgin One Herbs is an Egyptian exporter and supplier of herbs, spices, seeds, herbal teas "
    "and dehydrated vegetables, working with importers, manufacturers, wholesalers and "
    "distributors worldwide.",
    "We are an Egyptian exporter and supplier of herbs, spices, seeds, herbal teas and dehydrated "
    "vegetables, serving importers, manufacturers, wholesalers and distributors worldwide.",
]
CLOSINGS = [
    "We look forward to hearing from you.",
    "We would be glad to hear from you.",
    "Looking forward to your reply.",
]


def classify(details, name="", site_text=""):
    text = f"{details or ''} {name or ''} {site_text or ''}".lower()
    if not text.strip():
        return "unclear"
    for bucket, pattern in RULES:
        if re.search(pattern, text):
            return bucket
    return "unclear"


def _rank(seed, key, items):
    return sorted(items, key=lambda it: hashlib.sha256(f"{seed}|{key}|{it}".encode()).hexdigest())


def pick(details, seed, name="", minimum=10, salt=0):
    """(bucket, [(section, [items])]) for this company."""
    bucket = classify(details, name)
    tag = f"{seed}#{salt}"
    chosen, seen, total = [], set(), 0
    for section, count in PLAN[bucket]:
        items = [i for i in _rank(tag, f"{bucket}|{section}", BY_NAME[section]) if i not in seen][:count]
        seen.update(items)
        if items:
            chosen.append((section, items))
            total += len(items)
    if total < minimum:                       # top up across the whole range
        everything = [(s, i) for s, items in SECTIONS for i in items]
        for combo in _rank(tag, f"{bucket}|fill", [f"{s}||{i}" for s, i in everything]):
            if total >= minimum:
                break
            s, i = combo.split("||", 1)
            if i in seen:
                continue
            for idx, (cs, ci) in enumerate(chosen):
                if cs == s:
                    ci.append(i)
                    break
            else:
                chosen.append((s, [i]))
            seen.add(i)
            total += 1
    return bucket, chosen


def build_body(company, details, seed, name="", lang="EN", taken=None):
    """The email body, close to the owner's own template. Never repeats a mix already used."""
    taken = taken if taken is not None else set()
    salt = 0
    while True:
        bucket, chosen = pick(details, seed, name, salt=salt)
        signature = tuple((s, tuple(i)) for s, i in chosen)
        if signature not in taken or salt >= 40:
            break
        salt += 1
    taken.add(signature)
    picker = lambda pool, key: pool[int(hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()[:8], 16) % len(pool)]
    lines = [f"Dear {company} team,", "", picker(OPENINGS, "opening"), "", picker(INTROS, "intro"),
             "", "Products We Supply", ""]
    for section, items in chosen:
        labels = LABELS.get(section, [section])
        lines.append(labels[int(hashlib.sha256(f"{seed}|label|{section}".encode()).hexdigest()[:6], 16) % len(labels)])
        lines.append(" - ".join(items))
        lines.append("")
    lines += ["...and many more products available upon request.",
              "",
              "Product specifications, samples, and competitive quotations are available upon "
              "request. Should any of our products match your current sourcing needs, we would be "
              "delighted to discuss potential business opportunities with your company.",
              "",
              picker(CLOSINGS, "closing"),
              "",
              "Best regards,"]
    return "\n".join(lines), bucket, chosen


if __name__ == "__main__":
    samples = [
        ("Al-Nama Herbals General Trading LLC", "Dubai-based importer/exporter/wholesaler of raw herbs, spices and seeds", "info@alnamaherbals.com"),
        ("Laboratorio Cenco", "Laboratorio farmacéutico: suplementos alimenticios y productos naturales", "servicioalcliente@cencolab.com"),
        ("The Tea House", "Herbal tea blender and tea bag packer", "hello@teahouse.example"),
        ("Seed Trading Co", "Seed trading house and agricultural supplier", "sales@seedtrading.example"),
        ("Green Beauty Lab", "Cosmetics manufacturer of soaps and personal care", "info@greenbeauty.example"),
    ]
    for company, details, seed in samples:
        body, bucket, chosen = build_body(company, details, seed)
        total = sum(len(i) for _, i in chosen)
        print("=" * 78)
        print(f"{bucket} | {total} products | sections: {[s for s, _ in chosen]}")
        print(body)
