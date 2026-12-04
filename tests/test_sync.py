import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from achievement_registry import sync as registry
from achievement_registry import render_readme


class RegistryTests(unittest.TestCase):
    def test_provider_inventory_and_pending_sources(self):
        config = json.loads(registry.CONFIG.read_text())
        self.assertEqual(sum(s["status"] == "configured" for s in config["sources"]), 5)
        self.assertEqual(sum(s["status"] == "pending" for s in config["sources"]), 4)
        self.assertEqual(len([s for s in config["sources"] if s["status"] == "pending" and s["url"] is None]), 4)

    def test_github_adapter_only_emits_public_metrics(self):
        payloads = iter([{"public_repos": 2, "followers": 3}, [{"stargazers_count": 4}, {"stargazers_count": 5}]])
        with patch.object(registry, "fetch_json", side_effect=lambda _: next(payloads)):
            items, metrics, status = registry.github_adapter({"url": "https://github.com/example"})
        self.assertEqual(items, [])
        self.assertEqual(status, "ok")
        self.assertEqual([m["value"] for m in metrics], [2, 3, 9])

    def test_pending_adapter_never_invents_achievements(self):
        self.assertEqual(registry.pending_adapter({"id": "source"}), ([], [], "pending_public_interface"))

    def test_readme_renderer_links_verified_items_and_replaces_markers(self):
        section = render_readme.render(
            {"achievements": [{"name": "Cloud badge", "source_id": "google-cloud", "verification_url": "https://example.com/verify"}]},
            {"metrics": [{"name": "followers", "value": 7, "unit": "people", "source_id": "github", "source_url": "https://github.com/example"}]},
        )
        updated = render_readme.update_readme("Intro\n<!-- ACHIEVEMENTS:START -->\nold\n<!-- ACHIEVEMENTS:END -->\nFooter", section)
        self.assertIn("![google-cloud: Cloud badge](https://img.shields.io/badge/", updated)
        self.assertIn("](https://example.com/verify)", updated)
        self.assertIn("![github: Followers: 7 people](https://img.shields.io/badge/", updated)
        self.assertIn("](https://github.com/example)", updated)
        self.assertNotIn("old", updated)

    def test_sync_writes_normalized_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "sources.json"
            output, metrics_path, history_path = (root / name for name in ("achievements.json", "metrics.json", "history.json"))
            config.write_text(json.dumps({"sources": [{"id": "gh", "url": "https://github.com/example", "status": "configured", "adapter": "github_rest"}, {"id": "later", "url": None, "status": "pending"}]}))
            with patch.object(registry, "CONFIG", config), patch.object(registry, "OUTPUT", output), patch.object(registry, "METRICS", metrics_path), patch.object(registry, "HISTORY", history_path), patch.dict(registry.ADAPTERS, {"github_rest": lambda _: ([], [{"name": "followers", "value": 3, "unit": "people"}], "ok")}):
                registry.sync()
            doc = json.loads(output.read_text())
            self.assertEqual(doc["achievements"], [])
            self.assertEqual(doc["sources"][1]["status"], "pending")
            self.assertEqual(json.loads(metrics_path.read_text())["metrics"][0]["value"], 3)
            self.assertEqual(len(json.loads(history_path.read_text())["snapshots"]), 1)


if __name__ == "__main__":
    unittest.main()
