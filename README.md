# MSRP Crawler Blueprint (30 Brands x 50 Countries)

This repository implements a production-oriented MSRP crawler skeleton aligned with your architecture:

`Scheduler -> Agent Loop (Discovery/Selection/Fallback) -> Crawler -> Parser -> Data Cleaner -> Storage -> Validation`

## What is included

- **Coverage matrix:** 30 passenger car brands and 50 high-priority operating countries.
- **Autonomous agent loop:** per-brand strategy chain: `cached_db -> direct -> search_api -> playwright -> proxy_retry`.
- **Tool fallback routing:**
  - Fast lookup: managed search API
  - Blocked direct site: proxy-backed search fallback
  - JS-heavy page: Playwright
  - Known brand: cache DB
- **Config auto-repair:** replaces `.example` templates with discovered domains.
- **Output monitoring:** if `records == 0`, agent triggers a fallback rediscovery cycle.
- **Extraction modes:** API and browser-rendered DOM extraction with Playwright.

## Quick start

1) Install dependencies and browser engine:

```bash
pip install -e .
python -m playwright install chromium
```

2) Configure at least one managed discovery provider:

```bash
export SERPAPI_API_KEY="..."
# or
export ZENROWS_API_KEY="..."
# or
export SCRAPERAPI_API_KEY="..."
```

3) Run fully autonomous agent loop:

```bash
python scripts/run_agent_loop.py
```

4) Optional standalone steps:

```bash
python scripts/crawl_oem_websites.py
python scripts/run_pipeline.py
```

5) Run tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Generated artifacts

- `artifacts/agent_results.json`: per-brand selected strategy + status
- `artifacts/agent_results.json` includes per-strategy attempt logs (`cache/direct/search_api/playwright/proxy_retry`) for each brand.
- `artifacts/source_cache.json`: known brand cache
- `artifacts/oem_discovery.json`: raw discovery crawl snapshot
- `artifacts/msrp_records.json`: extracted MSRP records

## Notes

- The bundled sources config starts with placeholders. The agent auto-repair step updates those when real domains are discovered.
- For production, prefer official API endpoints whenever available; DOM scraping should be fallback.
