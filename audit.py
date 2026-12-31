#!/usr/bin/env python3
"""Audit: how many rows pass each eligibility gate, over a snapshot window."""
import json, sys, collections, datetime as dt
sys.path.insert(0, '.')
import sender as S

snap = S.Snapshot(S.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/bundle'))
meta = json.loads((S.DATA / 'country_meta.json').read_text())
sel = S.Selector(snap, S.Library(), meta)
rows = snap.prospects_window(1, 200000)
reasons = collections.Counter()
ok = []
for n, r in rows:
    if n == 1: continue
    why = sel.reason(r)
    if why: reasons[why.split('(')[0].strip()] += 1
    else: ok.append((n, r))
tot = len(rows) - 1
print("rows scanned:", tot)
for k, v in reasons.most_common(14):
    print(f"  {v:6d}  {100*v/tot:5.1f}%  {k}")
print(f"  {len(ok):6d}  {100*len(ok)/tot:5.1f}%  ELIGIBLE")
c = collections.Counter((str(r[1]).strip() if len(r) > 1 else '') for n, r in ok)
print("eligible by country:", c.most_common(15))
print("eligible languages:", collections.Counter(sel.language(k) for k in c.elements()).most_common())
