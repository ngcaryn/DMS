from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import importlib
import json
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

from .discovery import search_official_site_candidates


@dataclass(slots=True)
class StrategyAttempt:
    tool: str
    status: str
    detail: str


@dataclass(slots=True)
class AgentResult:
    brand: str
    status: str
    selected_tool: str
    resolved_url: str | None
    message: str
    timestamp_utc: str
    attempts: list[StrategyAttempt]


class SourceDiscoveryAgent:
    """Autonomous multi-strategy loop for OEM source discovery."""

    def __init__(self, timeout_seconds: float = 20.0) -> None:
        self.timeout_seconds = timeout_seconds

    def run(self, brands_to_seed_url: dict[str, str], cache_path: str | Path) -> list[AgentResult]:
        cache = self._load_cache(cache_path)
        results: list[AgentResult] = []

        for brand, seed_url in brands_to_seed_url.items():
            result = self._run_for_brand(brand=brand, seed_url=seed_url, cache=cache)
            results.append(result)
            if result.status == "success" and result.resolved_url:
                cache[brand] = result.resolved_url

        self._save_cache(cache_path, cache)
        return results

    def _run_for_brand(self, brand: str, seed_url: str, cache: dict[str, str]) -> AgentResult:
        attempts: list[StrategyAttempt] = []
        strategies: list[tuple[str, Callable[[], tuple[str | None, str]]]] = [
            ("cached_db", lambda: self._try_cached(brand, cache)),
            ("direct", lambda: self._try_direct(seed_url)),
            ("search_api", lambda: self._try_search_api(brand)),
            ("playwright", lambda: self._try_playwright(seed_url)),
            ("proxy_retry", lambda: self._try_proxy_retry(brand)),
        ]

        for tool_name, strategy in strategies:
            resolved, detail = strategy()
            if resolved:
                attempts.append(StrategyAttempt(tool=tool_name, status="success", detail=detail))
                return AgentResult(
                    brand=brand,
                    status="success",
                    selected_tool=tool_name,
                    resolved_url=resolved,
                    message=detail,
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    attempts=attempts,
                )
            attempts.append(StrategyAttempt(tool=tool_name, status="failed", detail=detail))

        return AgentResult(
            brand=brand,
            status="failed",
            selected_tool="none",
            resolved_url=None,
            message="all strategies failed",
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            attempts=attempts,
        )

    def _try_cached(self, brand: str, cache: dict[str, str]) -> tuple[str | None, str]:
        if brand in cache:
            return cache[brand], "cache hit"
        return None, "cache miss"

    def _try_direct(self, url: str) -> tuple[str | None, str]:
        try:
            req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(req, timeout=self.timeout_seconds) as response:
                if response.status < 400:
                    return url, f"http {response.status}"
                return None, f"http {response.status}"
        except Exception as exc:
            return None, str(exc)

    def _try_search_api(self, brand: str) -> tuple[str | None, str]:
        try:
            links, provider = search_official_site_candidates(brand)
            if links:
                return links[0], f"provider={provider}"
            return None, f"provider={provider}; no links"
        except Exception as exc:
            return None, str(exc)

    def _try_playwright(self, url: str) -> tuple[str | None, str]:
        try:
            playwright_module = importlib.import_module("playwright.sync_api")
            sync_playwright = playwright_module.sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=int(self.timeout_seconds * 1000))
                final_url = page.url
                browser.close()
                return final_url, "browser success"
        except Exception as exc:
            return None, str(exc)

    def _try_proxy_retry(self, brand: str) -> tuple[str | None, str]:
        try:
            links, provider = search_official_site_candidates(f"{brand} global official", limit=3)
            if links:
                return links[0], f"provider={provider}; proxy retry"
            return None, f"provider={provider}; no links"
        except Exception as exc:
            return None, str(exc)

    def _load_cache(self, path: str | Path) -> dict[str, str]:
        p = Path(path)
        if not p.exists():
            return {}
        return json.loads(p.read_text())

    def _save_cache(self, path: str | Path, cache: dict[str, str]) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cache, indent=2))


def auto_repair_sources_config(config_path: str | Path, resolved_sources: dict[str, str]) -> int:
    """Replace `.example` domains with discovered real domains when possible."""
    path = Path(config_path)
    payload = json.loads(path.read_text())
    repaired = 0

    for brand, cfg in payload.get("brands", {}).items():
        url_template: str = cfg.get("url_template", "")
        if ".example" not in url_template:
            continue
        discovered = resolved_sources.get(brand)
        if not discovered:
            continue

        parsed = discovered.rstrip("/")
        cfg["url_template"] = f"{parsed}/{{country}}/models"
        repaired += 1

    path.write_text(json.dumps(payload, indent=2))
    return repaired


def persist_agent_results(output_path: str | Path, rows: list[AgentResult]) -> None:
    payload = [asdict(row) for row in rows]
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2))
