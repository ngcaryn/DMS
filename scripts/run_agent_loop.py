from __future__ import annotations

from pathlib import Path
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from msrp_crawler.agent_loop import (
    SourceDiscoveryAgent,
    auto_repair_sources_config,
    persist_agent_results,
)
from msrp_crawler.pipeline import MSRPDataPipeline


if __name__ == "__main__":
    brand_mapping_path = Path("config/oem_brand_sites.json")
    source_config_path = Path("config/sources.sample.json")
    runtime_config_path = Path("artifacts/generated_sources.json")
    cache_path = Path("artifacts/source_cache.json")
    agent_output = Path("artifacts/agent_results.json")
    pipeline_output = Path("artifacts/msrp_records.json")

    runtime_config_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_config_path, runtime_config_path)

    brand_mapping = json.loads(brand_mapping_path.read_text())

    agent = SourceDiscoveryAgent()
    results = agent.run(brand_mapping, cache_path=cache_path)
    persist_agent_results(agent_output, results)

    resolved = {r.brand: r.resolved_url for r in results if r.status == "success" and r.resolved_url}
    repaired = auto_repair_sources_config(runtime_config_path, resolved)

    pipeline = MSRPDataPipeline(config_path=runtime_config_path)
    records, issues = pipeline.run(output_path=pipeline_output)

    if len(records) == 0:
        # output monitoring trigger: run one more fallback cycle using refreshed cache/config
        results = agent.run(brand_mapping, cache_path=cache_path)
        persist_agent_results(agent_output, results)

    failed = [r for r in results if r.status != "success"]

    print(f"Agent successes: {len(resolved)}")
    print(f"Agent failures: {len(failed)}")
    print(f"Config repaired entries: {repaired}")
    print(f"Pipeline records: {len(records)}")
    print(f"Validation issues: {len(issues)}")
