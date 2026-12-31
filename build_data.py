import json, re, collections, unicodedata

# ---------- 1. components ----------
comp = json.load(open('/tmp/bundle/comp.json'))['values']
rows = comp[1:]
out = []
for r in rows:
    if len(r) < 5: continue
    lang, code, lg, typ, text = (r + ['']*5)[:5]
    if not code or not text: continue
    out.append({"language": lang, "code": code, "lang": lg, "type": typ, "text": text})
json.dump(out, open('data/components.json','w'), ensure_ascii=False, indent=0)
print("components:", len(out), collections.Counter(c['type'] for c in out))

# ---------- 2. country meta ----------
iso = json.load(open('/tmp/iso.json'))
name2iso = {d['name']: d['alpha-2'] for d in iso}
iso2name = {v:k for k,v in name2iso.items()}
# extra names used in the sheet / common aliases
alias = {
 "USA":"US","Netherlands":"NL","Netherlands, Kingdom of the":"NL","United States":"US","Tanzania":"TZ","Micronesia":"FM","North Korea":"KP",
 "Congo (Brazzaville)":"CG","Vatican City":"VA","Northern Cyprus":"CY","Réunion (France)":"RE","Tahiti":"PF","United States of America":"US","UK":"GB","United Kingdom":"GB","UAE":"AE",
 "South Korea":"KR","Korea":"KR","Russia":"RU","Vietnam":"VN","Czechia":"CZ","Czech Republic":"CZ",
 "Ivory Coast":"CI","Cote d'Ivoire":"CI","Türkiye":"TR","Turkey":"TR","Bolivia":"BO","Venezuela":"VE",
 "Iran":"IR","Syria":"SY","Taiwan":"TW","Hong Kong":"HK","Macedonia":"MK","North Macedonia":"MK",
 "Bosnia and Herzegovina":"BA","Congo":"CG","DR Congo":"CD","Democratic Republic of the Congo":"CD",
 "Swaziland":"SZ","Eswatini":"SZ","Cape Verde":"CV","Myanmar":"MM","Burma":"MM","Laos":"LA",
 "Moldova":"MD","Palestine":"PS","West Bank":"PS","Brunei":"BN","East Timor":"TL","Timor-Leste":"TL",
 "Sao Tome and Principe":"ST","Curaçao":"CW","Curacao":"CW","Réunion":"RE","Reunion":"RE",
 "Kosovo":"XK","Puerto Rico":"PR","Greenland":"GL","Faroe Islands":"FO","Macau":"MO","Macao":"MO",
}
def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii','ignore').decode()
    return re.sub(r'[^a-z]','', s.lower())
name2iso_n = {norm(k):v for k,v in name2iso.items()}
def to_iso(name):
    n = (name or '').strip()
    if not n: return None
    if n in name2iso: return name2iso[n]
    if n in alias: return alias[n]
    return name2iso_n.get(norm(n))

# country -> primary IANA zone from tzdb
ctz = collections.defaultdict(list)
for line in open('/usr/share/zoneinfo/zone1970.tab'):
    if line.startswith('#'): continue
    p = line.rstrip('\n').split('\t')
    if len(p) < 3: continue
    for cc in p[0].split(','):
        ctz[cc].append(p[2])

LANG = {}
def setl(lang, codes): 
    for c in codes.split(): LANG[c] = lang
setl('DE', 'DE AT CH LI')
setl('FR', 'FR MC SN CI CM BF ML NE TG BJ GA CD CG MG LU MA DZ TN HT')
setl('ES', 'ES MX AR CO CL PE VE EC GT CR PA DO UY PY BO HN SV NI CU PR GQ')
setl('IT', 'IT SM VA')
setl('PT', 'PT BR AO MZ CV GW ST TL')
setl('NL', 'NL BE SR AW CW SX BQ')
setl('PL', 'PL')
setl('TR', 'TR')

coverage = json.load(open('/tmp/bundle/coverage.json'))['values'][1:]
meta = {}
unmatched = []
for r in coverage:
    if not r or not r[0]: continue
    if len(r) < 3 or not isinstance(r[1], (int, float)) or not isinstance(r[2], (int, float)): continue
    name = re.sub(r'[\u200b-\u200f\u00a0]', ' ', str(r[0])).strip()
    if name.upper() == 'TOTAL': continue
    code = to_iso(name)
    if not code:
        unmatched.append(name); continue
    zones = ctz.get(code, [])
    meta[name] = {"iso2": code, "tz": zones[0] if zones else None, "lang": LANG.get(code, 'EN')}
# names that appear in Prospects but not in Coverage
extra = {"Other / unassigned": {"iso2": None, "tz": None, "lang": "EN"}}
meta.update(extra)

TZ_OVERRIDE = {
 "US":"America/New_York","CA":"America/Toronto","AU":"Australia/Sydney","BR":"America/Sao_Paulo",
 "RU":"Europe/Moscow","ID":"Asia/Jakarta","MX":"America/Mexico_City","AR":"America/Argentina/Buenos_Aires",
 "CL":"America/Santiago","CN":"Asia/Shanghai","IN":"Asia/Kolkata","ES":"Europe/Madrid","PT":"Europe/Lisbon",
 "FR":"Europe/Paris","NZ":"Pacific/Auckland","MY":"Asia/Kuala_Lumpur","PH":"Asia/Manila","VN":"Asia/Ho_Chi_Minh",
 "TH":"Asia/Bangkok","DE":"Europe/Berlin","NL":"Europe/Amsterdam","IT":"Europe/Rome","PL":"Europe/Warsaw",
 "TR":"Europe/Istanbul","SA":"Asia/Riyadh","AE":"Asia/Dubai","EG":"Africa/Cairo","ZA":"Africa/Johannesburg",
 "NG":"Africa/Lagos","KE":"Africa/Nairobi","PK":"Asia/Karachi","BD":"Asia/Dhaka","LK":"Asia/Colombo",
 "JP":"Asia/Tokyo","KR":"Asia/Seoul","GB":"Europe/London","IE":"Europe/Dublin","BE":"Europe/Brussels",
 "CH":"Europe/Zurich","AT":"Europe/Vienna","SE":"Europe/Stockholm","NO":"Europe/Oslo","DK":"Europe/Copenhagen",
 "FI":"Europe/Helsinki","GR":"Europe/Athens","CZ":"Europe/Prague","RO":"Europe/Bucharest","UA":"Europe/Kyiv",
 "IL":"Asia/Jerusalem","IR":"Asia/Tehran","IQ":"Asia/Baghdad","JO":"Asia/Amman","LB":"Asia/Beirut",
 "KW":"Asia/Kuwait","QA":"Asia/Qatar","OM":"Asia/Muscat","BH":"Asia/Bahrain","MA":"Africa/Casablanca",
 "DZ":"Africa/Algiers","TN":"Africa/Tunis","LY":"Africa/Tripoli","SD":"Africa/Khartoum","ET":"Africa/Addis_Ababa",
 "GH":"Africa/Accra","SN":"Africa/Dakar","CI":"Africa/Abidjan","CM":"Africa/Douala","UG":"Africa/Kampala",
 "TZ":"Africa/Dar_es_Salaam","CO":"America/Bogota","PE":"America/Lima","VE":"America/Caracas",
 "EC":"America/Guayaquil","UY":"America/Montevideo","PY":"America/Asuncion","BO":"America/La_Paz",
 "GT":"America/Guatemala","CR":"America/Costa_Rica","PA":"America/Panama","DO":"America/Santo_Domingo",
 "CU":"America/Havana","NP":"Asia/Kathmandu","MM":"Asia/Yangon","KH":"Asia/Phnom_Penh","LA":"Asia/Vientiane",
 "SG":"Asia/Singapore","HK":"Asia/Hong_Kong","TW":"Asia/Taipei","MN":"Asia/Ulaanbaatar","UZ":"Asia/Tashkent",
 "KZ":"Asia/Almaty","AZ":"Asia/Baku","GE":"Asia/Tbilisi","AM":"Asia/Yerevan","BY":"Europe/Minsk",
 "RS":"Europe/Belgrade","HR":"Europe/Zagreb","SI":"Europe/Ljubljana","SK":"Europe/Bratislava",
 "HU":"Europe/Budapest","BG":"Europe/Sofia","AL":"Europe/Tirane","MK":"Europe/Skopje","BA":"Europe/Sarajevo",
 "MD":"Europe/Chisinau","LT":"Europe/Vilnius","LV":"Europe/Riga","EE":"Europe/Tallinn","CY":"Asia/Nicosia",
 "MT":"Europe/Malta","IS":"Atlantic/Reykjavik","LU":"Europe/Luxembourg","AF":"Asia/Kabul","SY":"Asia/Damascus",
 "YE":"Asia/Aden","PS":"Asia/Gaza","Kosovo":"Europe/Belgrade","XK":"Europe/Belgrade",
}

for k, v in meta.items():
    if v["iso2"] in TZ_OVERRIDE: v["tz"] = TZ_OVERRIDE[v["iso2"]]
if "Other / unassigned" in meta: meta["Other / unassigned"]["tz"] = None
json.dump(meta, open('data/country_meta.json','w'), ensure_ascii=False, indent=0, sort_keys=True)
print("countries:", len(meta), "unmatched:", unmatched)
print("no tz:", [k for k,v in meta.items() if not v['tz']])
print("langs:", collections.Counter(v['lang'] for v in meta.values()))
