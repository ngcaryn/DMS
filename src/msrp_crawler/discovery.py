from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse
from urllib.request import Request, urlopen

PRICE_HINTS = ("price", "pricing", "build", "models", "cars", "configure", "inventory")
SEARCH_HINTS = ("official", "global", "homepage")


@dataclass(slots=True)
class DiscoveredSource:
    brand: str
    base_url: str
    crawled_at_utc: str
    homepage_status: str
    robots_status: str
    search_status: str
    candidate_links: list[str]


def _fetch_text(url: str, timeout_seconds: float = 20.0) -> str:
    req = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urlopen(req, timeout=timeout_seconds) as response:
        return response.read().decode("utf-8", errors="ignore")


def _fetch_json(url: str, timeout_seconds: float = 20.0) -> dict:
    text = _fetch_text(url, timeout_seconds=timeout_seconds)
    return json.loads(text)


def _extract_candidate_links(base_url: str, html: str, limit: int = 25) -> list[str]:
    links: list[str] = []
    for href in re.findall(r'href=["\']([^"\']+)["\']', html, flags=re.IGNORECASE):
        lowered = href.lower()
        if not any(hint in lowered for hint in PRICE_HINTS):
            continue
        absolute = urljoin(base_url, href)
        if absolute.startswith("javascript:"):
            continue
        links.append(absolute)
    deduped = list(dict.fromkeys(links))
    return deduped[:limit]


def _clean_search_result_url(raw_url: str) -> str:
    parsed = urlparse(raw_url)
    query = parse_qs(parsed.query)

    if parsed.netloc.endswith("duckduckgo.com") and "uddg" in query:
        return unquote(query["uddg"][0])

    if parsed.path == "/url" and "q" in query:
        return unquote(query["q"][0])

    return raw_url


def _extract_links_from_search_html(html: str, limit: int = 10) -> list[str]:
    links: list[str] = []
    for href in re.findall(r'href=["\']([^"\']+)["\']', html, flags=re.IGNORECASE):
        clean = _clean_search_result_url(href)
        if clean.startswith("http"):
            links.append(clean)
    return list(dict.fromkeys(links))[:limit]


def _serpapi_search(query: str, limit: int) -> list[str]:
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        raise RuntimeError("SERPAPI_API_KEY is not set")

    url = (
        "https://serpapi.com/search.json"
        f"?engine=google&q={quote_plus(query)}&num={limit}&api_key={quote_plus(api_key)}"
    )
    payload = _fetch_json(url)
    links = [item.get("link", "") for item in payload.get("organic_results", [])]
    return [link for link in links if link]


def _zenrows_search(query: str, limit: int) -> list[str]:
    api_key = os.getenv("ZENROWS_API_KEY")
    if not api_key:
        raise RuntimeError("ZENROWS_API_KEY is not set")

    google_url = f"https://www.google.com/search?q={quote_plus(query)}&num={limit}"
    url = (
        "https://api.zenrows.com/v1/"
        f"?apikey={quote_plus(api_key)}&url={quote_plus(google_url)}&js_render=true"
    )
    html = _fetch_text(url)
    return _extract_links_from_search_html(html, limit=limit)


def _scraperapi_search(query: str, limit: int) -> list[str]:
    api_key = os.getenv("SCRAPERAPI_API_KEY")
    if not api_key:
        raise RuntimeError("SCRAPERAPI_API_KEY is not set")

    google_url = f"https://www.google.com/search?q={quote_plus(query)}&num={limit}"
    url = (
        "https://api.scraperapi.com/"
        f"?api_key={quote_plus(api_key)}&url={quote_plus(google_url)}"
    )
    html = _fetch_text(url)
    return _extract_links_from_search_html(html, limit=limit)


def search_official_site_candidates(brand: str, limit: int = 5) -> tuple[list[str], str]:
    query = f"{brand} official website"

    providers = [
        ("serpapi", _serpapi_search),
        ("zenrows", _zenrows_search),
        ("scraperapi", _scraperapi_search),
    ]

    errors: list[str] = []
    for name, provider in providers:
        try:
            raw_links = provider(query, limit)
            filtered: list[str] = []
            for link in raw_links:
                lowered = link.lower()
                if any(hint in lowered for hint in SEARCH_HINTS):
                    filtered.append(link)
            if not filtered:
                filtered = raw_links
            cleaned = list(dict.fromkeys(_clean_search_result_url(link) for link in filtered))
            return cleaned[:limit], name
        except Exception as exc:
            errors.append(f"{name}: {exc}")

    raise RuntimeError("; ".join(errors))


def crawl_oem_sites(mapping_path: str | Path) -> list[DiscoveredSource]:
    mapping = json.loads(Path(mapping_path).read_text())
    snapshots: list[DiscoveredSource] = []

    for brand, base_url in mapping.items():
        homepage_status = "ok"
        robots_status = "ok"
        search_status = "not_needed"
        candidate_links: list[str] = []

        try:
            html = _fetch_text(base_url)
            candidate_links = _extract_candidate_links(base_url, html)
        except Exception as exc:
            homepage_status = f"error: {exc}"
            try:
                candidate_links, provider = search_official_site_candidates(brand)
                search_status = f"ok:{provider}" if candidate_links else f"empty:{provider}"
            except Exception as search_exc:
                search_status = f"error: {search_exc}"

        try:
            _fetch_text(urljoin(base_url, "/robots.txt"))
        except Exception as exc:
            robots_status = f"error: {exc}"

        snapshots.append(
            DiscoveredSource(
                brand=brand,
                base_url=base_url,
                crawled_at_utc=datetime.now(timezone.utc).isoformat(),
                homepage_status=homepage_status,
                robots_status=robots_status,
                search_status=search_status,
                candidate_links=candidate_links,
            )
        )

    return snapshots


def persist_discovery(output_path: str | Path, rows: list[DiscoveredSource]) -> None:
    payload = [asdict(row) for row in rows]
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(json.dumps(payload, indent=2))
