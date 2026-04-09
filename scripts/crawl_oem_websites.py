from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from msrp_crawler.discovery import crawl_oem_sites, persist_discovery


if __name__ == "__main__":
    mapping = Path("config/oem_brand_sites.json")
    output = Path("artifacts/oem_discovery.json")

    rows = crawl_oem_sites(mapping)
    persist_discovery(output, rows)

    ok_count = sum(1 for row in rows if row.homepage_status == "ok")
    fallback_count = sum(1 for row in rows if row.search_status.startswith("ok:"))

    print(f"Crawled brands: {len(rows)}")
    print(f"Homepage OK: {ok_count}")
    print(f"Search fallback populated: {fallback_count}")
    print(f"Saved: {output}")
