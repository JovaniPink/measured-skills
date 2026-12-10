"""Regression checks for offline architecture case preparation."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import architecture_continuity as ac  # noqa: E402


class ArchitectureContinuityTests(unittest.TestCase):
    def test_complete_pack_and_blind_inputs(self) -> None:
        cases, snapshots, expected = ac.load()
        ac.check(cases, snapshots, expected)
        self.assertEqual(16, len(expected))
        for key in expected:
            with self.subTest(key=key):
                plain = ac.packet(cases, snapshots, key, structured=False, context=False)
                basic = ac.packet(cases, snapshots, key, structured=True, context=False)
                enriched = ac.packet(cases, snapshots, key, structured=True, context=True)
                self.assertEqual({"request", "files"}, set(basic))
                self.assertNotEqual(plain["request"], basic["request"])
                self.assertEqual(plain["files"], basic["files"])
                self.assertEqual(set(enriched.pop("map")), {"map.md"})
                self.assertEqual(basic, enriched)

    def test_context_only_controls_have_identical_blind_inputs(self) -> None:
        cases, snapshots, _ = ac.load()
        for variant in ("AC-01/irrelevant", "AC-03/current"):
            base = variant.split("/")[0]
            for context in (True, False):
                first = ac.packet(cases, snapshots, base, structured=True, context=context)
                second = ac.packet(cases, snapshots, variant, structured=True, context=context)
                self.assertEqual(first == second, not context)

    def test_bad_citation_and_missing_oracle_are_rejected(self) -> None:
        cases, snapshots, expected = ac.load()
        expected["AC-09"]["evidence"].append("contract.md:1")
        with self.assertRaisesRegex(ValueError, "AC-09"):
            ac.check(cases, snapshots, expected)
        cases, snapshots, expected = ac.load()
        expected["AC-01"]["evidence"] = ["catalog.py:900"]
        with self.assertRaisesRegex(ValueError, "AC-01"):
            ac.check(cases, snapshots, expected)
        del expected["AC-03/current"]
        with self.assertRaisesRegex(ValueError, "coverage"):
            ac.check(cases, snapshots, expected)

    def test_isolated_variants_and_source_identity(self) -> None:
        cases, snapshots, expected = ac.load()
        snapshots["AC-04"]["variants"]["expired"]["files"]["rules.md"] = "Unrelated edit.\n"
        with self.assertRaisesRegex(ValueError, "AC-04"):
            ac.check(cases, snapshots, expected)
        cases, snapshots, expected = ac.load()
        snapshots["AC-01"]["files"]["catalog.py"] += "# changed source\n"
        with self.assertRaisesRegex(ValueError, "AC-01"):
            ac.check(cases, snapshots, expected)

    def test_permission_change_or_unknown_case_is_rejected(self) -> None:
        cases, snapshots, expected = ac.load()
        cases["execution_authorized"] = True
        with self.assertRaisesRegex(ValueError, "execution"):
            ac.check(cases, snapshots, expected)
        with self.assertRaises(ValueError):
            ac.packet(cases, snapshots, "AC-09/unknown", structured=False, context=True)
