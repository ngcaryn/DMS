from __future__ import annotations

import re
from decimal import Decimal

PRICE_TOKEN_RE = re.compile(r"[^\d.,]")


def clean_price(raw_text: str) -> Decimal:
    stripped = PRICE_TOKEN_RE.sub("", raw_text or "").strip()
    if not stripped:
        raise ValueError("Price text is empty after normalization")

    if "." in stripped and "," in stripped:
        stripped = stripped.replace(",", "")
    elif "," in stripped and "." not in stripped:
        right = stripped.split(",")[-1]
        if len(right) == 3:
            stripped = stripped.replace(",", "")
        else:
            stripped = stripped.replace(",", ".")
    else:
        stripped = stripped.replace(",", "")

    return Decimal(stripped)


def normalize_trim_name(raw_trim: str) -> str:
    normalized = (raw_trim or "").lower().strip()
    replacements = {
        r"\btc-p\b": "turbo premium",
        r"\bturbo prem\b": "turbo premium",
        r"\blux\b": "luxury",
        r"\badv\b": "advanced",
    }
    for pattern, target in replacements.items():
        normalized = re.sub(pattern, target, normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.title()
