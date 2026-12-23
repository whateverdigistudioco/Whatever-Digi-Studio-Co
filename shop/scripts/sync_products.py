#!/usr/bin/env python3
"""Auto-sync shop/products.json from Gumroad public profile JSON.
Never wipes the catalogue: if Gumroad returns no products, keep existing."""
import json, pathlib, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "shop" / "products.json"
URL = "https://gumroad.com/whateverdigistudioco.json"
def main():
    existing = json.loads(OUT.read_text()) if OUT.exists() else []
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "WhateverDigiStudioCo-ShopSync/1.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=30).read())
    except Exception as e:
        print("sync skipped:", e); return
    live = data.get("products") or []
    if not live:
        print("Gumroad profile returned 0 products; keeping", len(existing)); return
    by = {p["slug"]: p for p in existing}
    for raw in live:
        slug = raw.get("permalink") or (raw.get("url") or "").rstrip("/").split("/")[-1]
        if not slug: continue
        cover = raw.get("thumbnail_url") or ((raw.get("covers") or [{}])[0].get("url") or "")
        old = by.get(slug, {})
        by[slug] = {**old, "slug": slug, "name": raw.get("name") or old.get("name",""),
            "priceCents": raw.get("price_cents", old.get("priceCents",0)),
            "buyUrl": raw.get("url") or old.get("buyUrl",""),
            "cover": old.get("cover","") or cover,  # price-free local cover wins over Gumroad
            "niche": old.get("niche","Digital Products"), "domain": old.get("domain","General"),
            "featured": old.get("featured", False), "summary": raw.get("summary") or old.get("summary",""),
            "tags": old.get("tags",[]), "sortOrder": old.get("sortOrder", 999)}
    OUT.write_text(json.dumps(list(by.values()), indent=1, ensure_ascii=False))
    print("synced", len(by), "products")
if __name__ == "__main__": main()
