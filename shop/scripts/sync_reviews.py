#!/usr/bin/env python3
"""Sync only real Gumroad ratings if public product JSON exposes them. Never invents reviews; preserves existing verified reviews on failure/empty."""
import json, urllib.request, pathlib, datetime
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUTS=[ROOT/'reviews.json',ROOT/'shop/reviews.json']
existing=json.loads(OUTS[0].read_text()) if OUTS[0].exists() else {"reviews":[]}
try:
    products=json.loads((ROOT/'shop/products.json').read_text())
except Exception:
    products=[]
found=[]
for p in products:
    slug=p.get('slug'); 
    if not slug: continue
    try:
        with urllib.request.urlopen(f'https://whateverdigistudioco.gumroad.com/l/{slug}.json',timeout=15) as r:
            d=json.load(r)
    except Exception:
        continue
    prod=d.get('product',d)
    rating=prod.get('rating') or prod.get('average_rating')
    count=prod.get('ratings_count') or prod.get('reviews_count') or prod.get('rating_count')
    # Only aggregate if Gumroad exposes it; individual text only if explicitly present.
    for rev in prod.get('reviews',[]) or []:
        if rev.get('rating'):
            found.append({"slug":slug,"product":p.get('name'),"rating":int(rev['rating']),"text":rev.get('text',''),"author":rev.get('author','Verified buyer'),"date":rev.get('date','')})
if found:
    data={"source":"Gumroad verified purchases only","updated":datetime.date.today().isoformat(),"count":len(found),"average":round(sum(x['rating'] for x in found)/len(found),1),"reviews":found}
    for o in OUTS: o.write_text(json.dumps(data,indent=1))
    print('synced',len(found))
else:
    print('no public Gumroad review data exposed; preserved',len(existing.get('reviews',[])),'verified reviews')
