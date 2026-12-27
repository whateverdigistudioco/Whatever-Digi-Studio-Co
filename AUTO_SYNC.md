# Automatic all-links sync (Salah order 2026-12-23)

Whenever a product is added/changed, all-links updates automatically:

1. `scripts/sync_all_links.py` regenerates the marked catalogue block
   (free hero + how-to, category counts, featured prices/covers) in
   `index.html` and `links/index.html` from `shop/products.json`
   (`--fetch` first merges Gumroad's public profile JSON).
   Design/toggles/header/refund/LinkedIn/GitHub-owner are preserved;
   empty or invalid data aborts with no changes; runs are idempotent.
2. `.github/workflows/sync-all-links.yml` runs it daily 03:17 UTC,
   on manual dispatch, and on any push touching `shop/products.json`,
   committing only when something changed. GitHub Pages then redeploys.
3. Publishing jobs (GitHub import / competitor / Blend): after each
   Gumroad launch, update `shop/products.json`, run
   `python3 scripts/sync_all_links.py`, and upload `index.html`,
   `links/index.html` and `shop/products.json` with the launch —
   do not hand-edit the catalogue block.

## Auto-refresh / no stale all-links (2026-12-27)
All-links pages embed `WDS_ALL_LINKS_VERSION` and fetch `version.json`
(no-store) on open; if it differs, the page reloads once with `?v=<version>`
so old root//links/ links always show the latest. `scripts/sync_all_links.py`
bumps the embedded version + `version.json` whenever the catalogue changes;
push index.html, links/index.html and version.json together.
