from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json

from .brand_country import TOP_30_PASSENGER_CAR_BRANDS, TOP_50_OPERATING_COUNTRIES
from .models import CrawlTarget


@dataclass(slots=True)
class SourceTemplate:
    source_type: str
    extraction_mode: str
    url_template: str


def load_source_templates(config_path: str | Path) -> dict[str, SourceTemplate]:
    config = json.loads(Path(config_path).read_text())
    templates: dict[str, SourceTemplate] = {}
    for brand, details in config["brands"].items():
        templates[brand] = SourceTemplate(
            source_type=details["source_type"],
            extraction_mode=details["extraction_mode"],
            url_template=details["url_template"],
        )
    return templates


def build_target_matrix(config_path: str | Path) -> list[CrawlTarget]:
    templates = load_source_templates(config_path)
    targets: list[CrawlTarget] = []

    for brand in TOP_30_PASSENGER_CAR_BRANDS:
        if brand not in templates:
            continue
        template = templates[brand]
        for country in TOP_50_OPERATING_COUNTRIES:
            url = template.url_template.format(country=country.lower().replace(" ", "-"))
            targets.append(
                CrawlTarget(
                    brand=brand,
                    country=country,
                    source_type=template.source_type,
                    url=url,
                    extraction_mode=template.extraction_mode,
                )
            )

    return targets
