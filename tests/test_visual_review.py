"""Check visual study inputs without simulating reader or assistant outcomes."""
from __future__ import annotations

from html import escape
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import visual_review as vr  # noqa: E402


class VisualReviewTests(unittest.TestCase):
    def test_equal_evidence_without_grader_material(self) -> None:
        for key, (task, rows) in vr.load().items():
            with self.subTest(case=key):
                self.assertEqual(set(task), {"request", "files", "map"})
                self.assertNotIn(key, task["request"])
                for arm in "ABCD":
                    page = vr.reader(task, rows, arm)
                    self.assertNotIn(key, page)
                    self.assertNotIn("<script", page)
                    self.assertEqual(arm in "CD", "<details" in page)
                    self.assertEqual(arm == "D", "<a href=" in page)
                    for _, _, actor, verb, target, refs in rows:
                        self.assertIn(escape(f"{actor} {verb} {target}."), page)
                        for ref in refs:
                            self.assertIn(f'id="{ref}"', page)
                    for source in (task["files"] | task["map"]).values():
                        for line in source.splitlines():
                            self.assertIn(escape(line), page)

    def test_controls_change_only_the_relevant_input(self) -> None:
        data = vr.load()
        for base, variant, field in (("AC-03", "current", "map"), ("AC-09", "supplied", "files")):
            first, first_rows = data[base]
            second, second_rows = data[base + "/" + variant]
            self.assertNotEqual(first.pop(field), second.pop(field))
            self.assertEqual(first, second)
            self.assertNotEqual(first_rows, second_rows)

    def test_rejects_changed_direction_certainty_or_source(self) -> None:
        for key, index, value in (
            ("AC-05", 2, "Store"),
            ("AC-12", 1, "observed"),
            ("AC-07", 5, ["trace.txt:80"]),
            ("AC-05", 5, ["after/web.py:2"]),
        ):
            with self.subTest(case=key, field=index):
                spec = vr.read_views()
                spec[key]["rows"][0][index] = value
                with self.assertRaisesRegex(ValueError, key):
                    vr.load(spec)

    def test_each_open_disclosure_includes_its_text_equivalent(self) -> None:
        task, rows = vr.load()["AC-05"]
        for arm in "CD":
            bodies = re.findall(r"<details open>.*?</summary>(.*?)</details>", vr.reader(task, rows, arm))
            self.assertEqual(len(bodies), len(rows))
            for body, (_, _, actor, verb, target, _) in zip(bodies, rows, strict=True):
                self.assertIn(escape(f"{actor} {verb} {target}."), body)

    def test_untrusted_text_is_inert(self) -> None:
        task, rows = vr.load()["AC-05"]
        task["files"]["before/web.py"] = '<script>bad()</script>\n'
        rows[0][2] = "<img>"
        page = vr.reader(task, rows, "D")
        self.assertNotRegex(page, re.compile(r"<(img|script)\b"))
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("&lt;img&gt;", page)


class CandidateTextTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]
    SKILL = ROOT / "incubator/visual-review/visualize-code-change"

    def test_reference_repeats_the_shared_guide(self) -> None:
        guide = (self.ROOT / "docs/visual-explanations.md").read_text()
        text = (self.SKILL / "references/checkable-views.md").read_text()
        blocks = [b for b in re.split(r"\n\s*\n(?!   )", text) if not b.startswith("#")]
        self.assertGreaterEqual(len(blocks), 5)
        for block in blocks:
            with self.subTest(block=block[:40]):
                self.assertIn(block.strip("\n"), guide)

    def test_skill_links_stay_inside_its_folder(self) -> None:
        for path in sorted(self.SKILL.rglob("*.md")):
            for target in re.findall(r"\]\(([^)#]+)", path.read_text()):
                with self.subTest(path=path.name, target=target):
                    if target.startswith("https://"):
                        continue
                    resolved = (path.parent / target).resolve()
                    self.assertTrue(resolved.is_relative_to(self.SKILL), target)
                    self.assertTrue(resolved.is_file(), target)
