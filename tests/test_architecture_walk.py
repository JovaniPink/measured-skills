"""Check published views against the same model and pinned source."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import architecture_walk as walk  # noqa: E402


class ArchitectureWalkTests(unittest.TestCase):
    def test_markdown_is_current_and_linked(self) -> None:
        model = walk.load()
        page = walk.markdown(model)
        self.assertEqual(walk.PAGE.read_bytes(), page.encode("ascii"))
        self.assertEqual(page.count("```mermaid"), 3)
        for view in model["views"]:
            for edge in view["edges"]:
                self.assertIn(edge["detail"], page)
                for ref in edge["refs"]:
                    self.assertIn(f'/{model["revision"]}/{ref}', page)

    def test_rejects_a_broken_route_or_foreign_component(self) -> None:
        model = walk.load()
        for index, key, value in [(1, "to", "archives"), (1, "from", "unknown"),
                                  (2, "to", "discovery"), (0, "id", "author")]:
            bad = copy.deepcopy(model)
            bad["views"][index]["edges"][1][key] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                walk.check(bad)

    def test_rejects_an_unpinned_or_misleading_excerpt(self) -> None:
        model = walk.load()
        snippet = model["views"][1]["edges"][2]
        snippet["excerpt"] = "destination = target / item.name\n        if item.is_dir():\n            shutil.copytree(item, destination)"
        with self.assertRaisesRegex(ValueError, "copy-index"):
            walk.check(model)
        for key, value in [("refs", ["scripts/discovery.py#L9000-L9001"]),
                           ("refs", ["../other#L1-L2"]), ("refs", []),
                           ("excerpt", "deploy_to_production()")]:
            model = walk.load()
            model["views"][1]["edges"][0][key] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                walk.check(model)

    def test_drift_follows_all_citations(self) -> None:
        model = walk.load()
        affected = walk.affected(model, {"scripts/package_claude_ai.py"})
        self.assertIn("read-route", walk.affected(model, {"catalog/workflows.json"}))
        self.assertIn("generate", walk.affected(model, {walk.INDEX}))
        self.assertEqual(affected, ["read-copy", "compress"])
        self.assertEqual(walk.affected(model, {"unrelated.txt"}), [])
        self.assertIn("copy-index", walk.affected(model, {"scripts/build_distributions.py"}))

    def test_rejects_a_stale_archive_receipt(self) -> None:
        for key in ("zipSha256", "indexSha256", "indexBytes"):
            model = walk.load()
            model["proof"][key] = 0
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "archive proof"):
                walk.check(model)
