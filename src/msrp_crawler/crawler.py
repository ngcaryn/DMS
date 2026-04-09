from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import importlib
import json
from urllib.request import Request, urlopen

from .models import CrawlTarget, MSRPRecord
from .normalization import clean_price, normalize_trim_name


class MSRPExtractor:
    """Extraction facade for API + browser-rendered HTML endpoints."""

    def __init__(self, timeout_seconds: float = 20.0) -> None:
        self.timeout_seconds = timeout_seconds

    def crawl(self, target: CrawlTarget) -> list[MSRPRecord]:
        if target.extraction_mode == "api":
            return self._crawl_api(target)
        if target.extraction_mode == "static_html":
            return self._crawl_playwright_dom(target)
        raise NotImplementedError(
            f"Extraction mode '{target.extraction_mode}' is not implemented. "
            "Use API endpoints where possible for reliability and legality."
        )

    def _http_get_text(self, url: str) -> str:
        req = Request(url, headers={"User-Agent": "msrp-crawler/0.1"})
        with urlopen(req, timeout=self.timeout_seconds) as response:
            return response.read().decode("utf-8", errors="ignore")

    def _crawl_api(self, target: CrawlTarget) -> list[MSRPRecord]:
        payload_text = self._http_get_text(target.url)
        payload = json.loads(payload_text)
        records: list[MSRPRecord] = []

        for item in payload.get("vehicles", []):
            records.append(
                MSRPRecord(
                    brand=target.brand,
                    model=item.get("model", "Unknown"),
                    variant=normalize_trim_name(item.get("trim", "Base")),
                    engine_spec=item.get("engine", "Unknown"),
                    market_country=target.country,
                    msrp_value=Decimal(str(item["msrp"]["value"])),
                    msrp_currency=item["msrp"]["currency"],
                    source_url=target.url,
                    timestamp_utc=datetime.now(timezone.utc),
                    raw_payload=item,
                )
            )

        return records

    def _crawl_playwright_dom(self, target: CrawlTarget) -> list[MSRPRecord]:
        playwright_module = importlib.import_module("playwright.sync_api")
        sync_playwright = playwright_module.sync_playwright

        records: list[MSRPRecord] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(target.url, wait_until="networkidle", timeout=int(self.timeout_seconds * 1000))

            cards = page.locator(".vehicle-card")
            card_count = cards.count()
            for idx in range(card_count):
                card = cards.nth(idx)
                model = card.locator(".model").first.inner_text().strip()
                trim = card.locator(".trim").first.inner_text().strip()
                engine = card.locator(".engine").first.inner_text().strip()
                price = card.locator(".price").first.inner_text().strip()
                currency = card.get_attribute("data-currency") or "USD"

                records.append(
                    MSRPRecord(
                        brand=target.brand,
                        model=model,
                        variant=normalize_trim_name(trim),
                        engine_spec=engine,
                        market_country=target.country,
                        msrp_value=clean_price(price),
                        msrp_currency=currency,
                        source_url=target.url,
                        timestamp_utc=datetime.now(timezone.utc),
                        raw_payload={"vehicle_card_index": idx},
                    )
                )

            browser.close()

        return records
