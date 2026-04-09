from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass(slots=True)
class MSRPRecord:
    brand: str
    model: str
    variant: str
    engine_spec: str
    market_country: str
    msrp_value: Decimal
    msrp_currency: str
    source_url: str
    timestamp_utc: datetime
    raw_payload: dict[str, Any]


@dataclass(slots=True)
class CrawlTarget:
    brand: str
    country: str
    source_type: str
    url: str
    extraction_mode: str  # api | static_html | dynamic_js


@dataclass(slots=True)
class ValidationIssue:
    code: str
    severity: str
    message: str
    record: MSRPRecord
