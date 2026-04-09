import json
import tempfile
import unittest
from pathlib import Path

from msrp_crawler.agent_loop import SourceDiscoveryAgent, auto_repair_sources_config


class FakeAgent(SourceDiscoveryAgent):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def _try_direct(self, url: str):
        self.calls.append("direct")
        return None, "blocked"

    def _try_search_api(self, brand: str):
        self.calls.append("search_api")
        return None, "provider unavailable"

    def _try_playwright(self, url: str):
        self.calls.append("playwright")
        return "https://resolved.example", "browser success"

    def _try_proxy_retry(self, brand: str):
        self.calls.append("proxy_retry")
        return None, "proxy fail"


class AgentLoopTests(unittest.TestCase):
    def test_strategy_fallback_order(self) -> None:
        agent = FakeAgent()
        with tempfile.TemporaryDirectory() as tmp:
            cache_path = Path(tmp) / "cache.json"
            rows = agent.run({"Toyota": "https://toyota.example"}, cache_path=cache_path)
        self.assertEqual(rows[0].status, "success")
        self.assertEqual(rows[0].selected_tool, "playwright")
        self.assertEqual(agent.calls, ["direct", "search_api", "playwright"])
        self.assertEqual(rows[0].attempts[0].detail, "cache miss")

    def test_auto_repair_sources_config(self) -> None:
        payload = {
            "brands": {
                "Toyota": {
                    "source_type": "oem",
                    "extraction_mode": "api",
                    "url_template": "https://api.toyota.example/{country}/models",
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "sources.json"
            config.write_text(json.dumps(payload))
            repaired = auto_repair_sources_config(config, {"Toyota": "https://global.toyota"})
            self.assertEqual(repaired, 1)
            updated = json.loads(config.read_text())
            self.assertEqual(updated["brands"]["Toyota"]["url_template"], "https://global.toyota/{country}/models")


if __name__ == "__main__":
    unittest.main()
