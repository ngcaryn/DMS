from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from msrp_crawler.pipeline import MSRPDataPipeline


if __name__ == "__main__":
    config_path = Path("config/sources.sample.json")
    output_path = Path("artifacts/msrp_records.json")
    output_path.parent.mkdir(exist_ok=True)

    pipeline = MSRPDataPipeline(config_path=config_path)
    records, issues = pipeline.run(output_path=output_path)
    print(f"Extracted {len(records)} records")
    print(f"Validation issues: {len(issues)}")
