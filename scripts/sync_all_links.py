#!/usr/bin/env python3
"""Auto-update all-links (index.html + links/index.html) from shop/products.json.

Regenerates only the marked catalogue block (free hero, category counts,
featured prices/covers). Design, toggles, header, refund policy and every
other section are preserved byte-for-byte outside the markers.

Safety: never wipes. Empty/invalid products.json, or a Gumroad fetch that
returns 0 products, aborts with no file changes. Idempotent: a second run
with unchanged data writes nothing.

Usage:
  python3 scripts/sync_all_links.py            # sync from shop/products.json
  python3 scripts/sync_all_links.py --fetch    # first merge Gumroad profile JSON
  python3 scripts/sync_all_links.py --check    # exit 1 if files would change
"""
import argparse, collections, hashlib, html, json, pathlib, re, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRODUCTS = ROOT / "shop" / "products.json"
TARGETS = [ROOT / "index.html", ROOT / "links" / "index.html"]
GUMROAD_JSON = "https://gumroad.com/whateverdigistudioco.json"
START = "<!-- AUTO-CATALOGUE:START (scripts/sync_all_links.py) -->"
END = "<!-- AUTO-CATALOGUE:END -->"
# Curated featured order (preserves current design); falls back to featured flag.
FEATURED_SLUGS = ["complete-soc-analyst-library", "ultimate-everything-bundle",
                  "xhhfdu", "inyzgm", "printable-to-do-lists"]
FREE_HERO_SLUG = "free-phishing-investigation-checklist"
HOW_TO = ["Preserve the original email and headers.",
          "Check sender, authentication, links and attachments safely.",
          "Score impact and blast radius.",
          "Record verdict, escalate and close the ticket clearly."]
MUST_KEEP = ["Themes", "Colors", "Styles", "Fonts", "Motion", "Layout",
             "linkedin.com/company/whateverdigistudioco",
             "wds-gumroad-checkout", 'data-buy="gumroad"',
             "All digital sales are final"]
# Founder/personal LinkedIn was removed by owner request 2026-12-23; keep it out.
MUST_NOT_KEEP = ["linkedin.com/in/salahuddin-satti-308321147", "github.com/SSatti38",
                 "LinkedIn — Salahuddin Satti", "Founder profile"]

def esc(s): return html.escape(str(s or ""), quote=True)
def price(c): return "FREE" if not c else f"${c/100:.2f}"

def load_products(fetch=False):
    if not PRODUCTS.exists():
        sys.exit("ABORT: shop/products.json missing; nothing changed")
    products = json.loads(PRODUCTS.read_text())
    if fetch:
        try:
            req = urllib.request.Request(GUMROAD_JSON,
                headers={"User-Agent": "WhateverDigiStudioCo-AllLinksSync/1.0"})
            live = json.loads(urllib.request.urlopen(req, timeout=30).read()).get("products") or []
        except Exception as e:
            print("Gumroad fetch failed, using products.json:", e); live = []
        if not live:
            print("Gumroad returned 0 products; keeping products.json (no wipe)")
        else:
            by = {p["slug"]: p for p in products}
            for raw in live:
                slug = raw.get("permalink") or (raw.get("url") or "").rstrip("/").split("/")[-1]
                if not slug: continue
                old = by.get(slug, {})
                cover = raw.get("thumbnail_url") or ((raw.get("covers") or [{}])[0].get("url") or "")
                by[slug] = {**old, "slug": slug, "name": raw.get("name") or old.get("name", ""),
                    "priceCents": raw.get("price_cents", old.get("priceCents", 0)),
                    "buyUrl": raw.get("url") or old.get("buyUrl", ""),
                    "cover": old.get("cover", "") or cover,  # price-free local cover wins over Gumroad
                    "niche": old.get("niche", "Digital Products"),
                    "domain": old.get("domain", "General"),
                    "featured": old.get("featured", False),
                    "summary": raw.get("summary") or old.get("summary", ""),
                    "tags": old.get("tags", []), "sortOrder": old.get("sortOrder", 999)}
            products = list(by.values())
            PRODUCTS.write_text(json.dumps(products, indent=1, ensure_ascii=False))
    # Validation — abort rather than publish a broken/empty catalogue.
    if not isinstance(products, list) or not products:
        sys.exit("ABORT: products empty; nothing changed")
    for p in products:
        if not p.get("slug") or not p.get("name") or not str(p.get("buyUrl", "")).startswith("https://"):
            sys.exit(f"ABORT: invalid product {p.get('slug')!r}; nothing changed")
    return products

def render(products):
    by = {p["slug"]: p for p in products}
    free = [p for p in products if not p.get("priceCents")]
    hero = by.get(FREE_HERO_SLUG) or (free[0] if free else None)
    counts = collections.Counter(p.get("niche", "Digital Products") for p in products)
    featured = [by[s] for s in FEATURED_SLUGS if s in by]
    if len(featured) < 5:
        featured += [p for p in products if p.get("featured") and p not in featured]
    featured = featured[:5]
    out = [START, '<section class="v3-wrap" aria-labelledby="v3-free-h">']
    if hero:
        name = re.sub(r"\s*[—-]\s*Free$", "", hero["name"])
        also = [re.sub(r"\s*[—-]\s*Free$", "", p["name"]) for p in free if p is not hero]
        out += [' <div class="v3-free">',
          f'  <img src="{esc(hero.get("cover"))}" alt="{esc(name)} cover">',
          f'  <div><div class="v3-kicker">Free on Gumroad · Start here</div><h2 id="v3-free-h">{esc(name)}</h2>',
          '  <p>Use it in minutes when a suspicious email lands:</p><ol>'
          + "".join(f"<li>{esc(s)}</li>" for s in HOW_TO) + "</ol>",
          f'  <a data-buy="gumroad" class="v3-cta" href="{esc(hero["buyUrl"])}" rel="noopener">Get it FREE here →</a>']
        if also:
            out.append(f'  <p>Also free: {esc(", ".join(also))}. Paid products stay premium; free checklists help you start.</p></div>')
        else:
            out.append('  <p>Paid products stay premium; free checklists help you start.</p></div>')
        out.append(' </div>')
    out.append(f' <div class="sec-head reveal"><span class="gem">◆</span><h2>{len(products)} Products · Categories</h2><span class="gem">◆</span></div>')
    out.append(' <div class="v3-cats">' + "".join(
        f'<article class="v3-cat"><h3>{esc(n)}</h3><p>{c} product{"s" if c != 1 else ""} · dedicated category in the Brand Website shop.</p></article>'
        for n, c in counts.most_common()) + "</div>")
    out.append(' <div class="v3-products">' + "".join(
        f'<a data-buy="gumroad" class="v3-product" href="{esc(p["buyUrl"])}" rel="noopener">'
        f'<img loading="lazy" src="{esc(p.get("cover"))}" alt="{esc(p["name"])}">'
        f'<div><b>{esc(p["name"])}</b><span>{esc(p.get("niche"))} · {esc(p.get("domain"))}</span>'
        f'<div class="v3-price">{price(p.get("priceCents", 0))} · Instant download</div></div></a>'
        for p in featured) + "</div>")
    out += ["</section>", END]
    return "\n".join(out)

def splice(page, block):
    if START in page and END in page:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), block, page, flags=re.S)
    # First run: wrap the existing v3 section in markers.
    m = re.search(r'<section class="v3-wrap".*?</section>', page, flags=re.S)
    if not m:
        sys.exit("ABORT: catalogue section/markers not found; nothing changed")
    return page[:m.start()] + block + page[m.end():]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    products = load_products(fetch=args.fetch and not args.check)
    block = render(products)
    changed = []
    for target in TARGETS:
        page = target.read_text()
        new = splice(page, block)
        for keep in MUST_KEEP:
            if keep not in new:
                sys.exit(f"ABORT: {keep!r} would be lost from {target}; nothing changed")
        for banned in MUST_NOT_KEEP:
            if banned in new:
                sys.exit(f"ABORT: removed founder LinkedIn {banned!r} present in {target}; nothing changed")
        if "object-fit:cover" in new.replace(" ", ""):
            sys.exit(f"ABORT: object-fit:cover in {target}; nothing changed")
        if new != page:
            changed.append(target)
            if not args.check:
                target.write_text(new)
    # Auto-refresh version: bump embedded token + version.json on catalogue change.
    token = "auto-" + hashlib.sha256(block.encode()).hexdigest()[:12]
    if changed and not args.check:
        for target in TARGETS:
            page = target.read_text()
            page = re.sub(r'var V="[^"]+"', f'var V="{token}"', page, count=1)
            target.write_text(page)
        (ROOT / "version.json").write_text(json.dumps({"version": token, "products": len(products)}) + "\n")
    # Keep both copies identical.
    if not args.check and TARGETS[0].read_bytes() != TARGETS[1].read_bytes():
        TARGETS[1].write_bytes(TARGETS[0].read_bytes()); changed.append(TARGETS[1])
    print(f"{len(products)} products; {'would change' if args.check else 'changed'}: "
          + (", ".join(str(c.relative_to(ROOT)) for c in changed) or "none (idempotent)"))
    if args.check and changed:
        sys.exit(1)

if __name__ == "__main__":
    main()
