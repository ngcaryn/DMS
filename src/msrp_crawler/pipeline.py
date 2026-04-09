from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
import json

from .crawler import MSRPExtractor
from .models import MSRPRecord, ValidationIssue
from .sources import build_target_matrix


class MSRPDataPipeline:
    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        self.extractor = MSRPExtractor()

    def run(self, output_path: str | Path) -> tuple[list[MSRPRecord], list[ValidationIssue]]:
        all_records: list[MSRPRecord] = []
        targets = build_target_matrix(self.config_path)

        for target in targets:
            try:
                records = self.extractor.crawl(target)
            except Exception:
                continue
            all_records.extend(records)

        issues = validate_records(all_records)
        persist_records(output_path, all_records)
        return all_records, issues


def validate_records(records: list[MSRPRecord]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    grouped: dict[tuple[str, str, str], list[MSRPRecord]] = defaultdict(list)
    for record in records:
        grouped[(record.brand, record.model, record.variant)].append(record)

    for _, entries in grouped.items():
        entries.sort(key=lambda item: item.timestamp_utc)
        if len(entries) < 2:
            continue

        latest = entries[-1]
        previous = entries[-2]
        if previous.msrp_value == 0:
            continue

        drop_pct = (previous.msrp_value - latest.msrp_value) / previous.msrp_value
        if drop_pct > Decimal("0.30"):
            issues.append(
                ValidationIssue(
                    code="PRICE_DROP_GT_30PCT",
                    severity="high",
                    message=(
                        f"Price dropped by {drop_pct * 100:.2f}% for "
                        f"{latest.brand} {latest.model} {latest.variant}"
                    ),
                    record=latest,
                )
            )

    return issues


def persist_records(output_path: str | Path, records: list[MSRPRecord]) -> None:
    serialized = [
        {
            **asdict(record),
            "msrp_value": str(record.msrp_value),
            "timestamp_utc": record.timestamp_utc.isoformat(),
        }
        for record in records
    ]
    Path(output_path).write_text(json.dumps(serialized, indent=2))
