# QCDF – Quick Commerce Deal Finder (MVP starter)

A location-aware deal dashboard starter for Blinkit and Zepto. The current MVP includes a FastAPI backend, SQLite price-snapshot database, PIN-code filters, platform/category filters, minimum-discount filtering, product search, and sorting.

## Current status

- Dashboard and API are implemented.
- Default PIN code: `226011`.
- Platforms: Blinkit and Zepto.
- Default discount threshold: 50%.
- Product coverage: all categories.
- Ranking: highest MRP discount first.
- **No live Blinkit or Zepto connector is included.** Use authorised feeds, partner APIs, or another permitted data source before collecting live listings. The application deliberately does not pretend demo records are live inventory.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs

## Add a price snapshot

```bash
curl -X POST http://127.0.0.1:8000/api/products \\
  -H 'Content-Type: application/json' \\
  -d '{"pin_code":"226011","platform":"Blinkit","external_id":"example-001","name":"Example toothpaste","brand":"Example","category":"Personal Care","mrp":168,"selling_price":48,"in_stock":true,"product_url":"https://example.com/product"}'
```

Then click **Scan database** in the dashboard. This is a manually supplied snapshot, not a platform-sourced listing.

## Important production work still required

1. Obtain permitted data access for Blinkit and Zepto.
2. Implement connector adapters and authentication without bypassing platform controls.
3. Resolve PIN codes to actual serviceable delivery areas/store identifiers.
4. Add product identity matching (brand, GTIN/barcode, pack size, variant).
5. Track price history and flag MRP anomalies; MRP discount alone is not proof of a genuine bargain.
6. Add scheduled collection, retries, rate limits, audit logs, and alert delivery.
7. Deploy behind HTTPS with secrets management, access controls, and monitoring.

## Discount formula

`discount_pct = (MRP - selling_price) / MRP * 100`

The current MVP ranks by the observed MRP discount. It does not yet calculate a market-price or historical-price discount.


## Android installation (PWA)

QCDF is now PWA-ready. Serve it over HTTPS (or localhost for development), open the URL in Chrome on Android, then choose **Install app** / **Add to Home screen**. If the browser exposes the install prompt, the dashboard also shows an **Install QCDF on this phone** button. The service worker caches the app shell for offline opening; API price queries remain network-only so stale prices are not presented as current.

PWA files: `static/manifest.webmanifest`, `static/sw.js`, and `static/icons/`. The app must be hosted on HTTPS for normal Android installation; a ZIP opened directly on the phone is not installable.
