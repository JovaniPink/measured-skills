"""Bind the December 31 source review and final online check to reviewed pins."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from cataloglib import VERSION  # noqa: E402

LEDGER = "docs/audits/source-review-2026-12-31.json"
# The December 31 review closeout commit. Later metadata or re-review updates move the
# live file, while this historical checkpoint stays bound to the reviewed closeout bytes.
CLOSEOUT_REVISION = "f80372c837c8d0d1890333f73ed285b714eae531"
REDIRECTS = {
    "https://ai.google.dev/gemini-api/docs/agents.md.txt": "https://aistudio.google.com/docs/agents.md",
    "https://ai.google.dev/gemini-api/docs/latest-model.md.txt": "https://aistudio.google.com/docs/latest-model.md",
    "https://docs.cloud.google.com/gemini-enterprise-agent-platform/overview": "https://docs.cloud.google.com/gemini/platform/overview",
    "https://www.drupal.org/docs/develop": "https://classic.drupal.org/docs/develop",
}


def _git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


class SourceReviewDecember31Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.ledger: dict[str, Any] = json.loads((ROOT / LEDGER).read_text(encoding="utf-8"))
        revision = self.ledger["reviewed_revision"]
        subprocess.check_call(["git", "merge-base", "--is-ancestor", revision, "HEAD"], cwd=ROOT)
        subprocess.check_call(["git", "merge-base", "--is-ancestor", CLOSEOUT_REVISION, "HEAD"], cwd=ROOT)
        before_raw = _git("show", revision + ":catalog/upstream-pins.json")
        self.assertEqual(hashlib.sha256(before_raw).hexdigest(), self.ledger["pins_before_sha256"])
        self.before: dict[str, Any] = json.loads(before_raw)
        self.closeout_bytes = _git("show", CLOSEOUT_REVISION + ":catalog/upstream-pins.json")
        self.current: dict[str, Any] = json.loads(self.closeout_bytes)
        reviews = json.loads(_git("show", CLOSEOUT_REVISION + ":catalog/upstream-reviews.json"))["reviews"]
        self.affected_by_url: dict[str, list[str]] = {r["url"]: r["affected_skills"] for r in reviews}

    def assert_transition(self, ledger: dict[str, Any], current: dict[str, Any]) -> None:
        expected = {r["source_url"]: r for r in self.before["sources"]}
        initial_bytes = (ROOT / ledger["initial_report"]).read_bytes()
        self.assertEqual(ledger["initial_report_sha256"], hashlib.sha256(initial_bytes).hexdigest())
        changed = {r["source_url"] for r in json.loads(initial_bytes)["records"] if r["result"] == "changed"}
        records = ledger["records"]
        self.assertEqual(47, len(changed))
        self.assertEqual(47, len(records))
        self.assertEqual(47, len({r["source_url"] for r in records}))
        self.assertEqual(changed, {r["source_url"] for r in records})

        for record in records:
            url = record["source_url"]
            before, after = record["before_pin"], record["after_pin"]
            self.assertEqual(expected[url], before)
            self.assertEqual(url, after["source_url"])
            self.assertEqual(before["marker_kind"], after["marker_kind"])
            self.assertEqual(self.affected_by_url[url], record["affected_skills"])
            self.assertTrue(record["finding"])
            observations = record["observations"]
            self.assertEqual(2, len(observations))
            self.assertEqual(2, len({obs["observed_at"] for obs in observations}))
            for observation in observations:
                self.assertEqual(REDIRECTS.get(url, url), observation["final_url"])
                self.assertEqual(after["marker_kind"], observation["marker_kind"])
                self.assertEqual(after["marker_value"], observation["marker_value"])
                self.assertRegex(observation["raw_sha256"], r"^[0-9a-f]{64}$")
            expected[url] = after

        kept = {k: v for k, v in self.before.items() if k not in ("sources", "reviewed_on")}
        self.assertEqual(kept, {k: v for k, v in current.items() if k not in ("sources", "reviewed_on")})
        self.assertEqual(ledger["reviewed_on"], current["reviewed_on"])
        self.assertEqual(len(expected), len(current["sources"]))
        self.assertEqual(expected, {r["source_url"]: r for r in current["sources"]})

        final_bytes = (ROOT / ledger["final_report"]).read_bytes()
        self.assertEqual(ledger["final_report_sha256"], hashlib.sha256(final_bytes).hexdigest())
        final = json.loads(final_bytes)
        self.assertEqual("pass", final["result"])
        self.assertEqual(69, len(final["records"]))
        self.assertEqual(set(expected), {r["source_url"] for r in final["records"]})
        for result in final["records"]:
            pin = expected[result["source_url"]]
            marker = pin["marker_kind"] + ":" + pin["marker_value"]
            self.assertEqual(
                (marker, marker, "pass"),
                (result["expected_marker"], result["observed_marker"], result["result"]),
            )

    def test_review_binds_closeout_pins_and_preserves_checker(self) -> None:
        self.assert_transition(self.ledger, self.current)
        self.assertEqual(self.ledger["pins_after_sha256"], hashlib.sha256(self.closeout_bytes).hexdigest())
        old_checker = _git("show", self.ledger["reviewed_revision"] + ":scripts/check_upstream_freshness.py")
        new_checker = _git("show", CLOSEOUT_REVISION + ":scripts/check_upstream_freshness.py")
        self.assertEqual(old_checker, new_checker)

    def test_live_pins_preserve_reviewed_december31_sources(self) -> None:
        live = json.loads((ROOT / "catalog" / "upstream-pins.json").read_text(encoding="utf-8"))
        self.assertEqual(VERSION, live["catalog_version"])
        self.assertEqual(self.current["reviewed_on"], live["reviewed_on"])
        self.assertEqual(self.current["max_review_age_days"], live["max_review_age_days"])
        self.assertEqual(self.current["sources"], live["sources"])

    def test_unreviewed_or_weakened_review_is_rejected(self) -> None:
        for mutation in ("extra_pin", "age", "url", "method", "missing", "duplicate", "observation", "redirect"):
            with self.subTest(mutation=mutation):
                ledger, current = deepcopy(self.ledger), deepcopy(self.current)
                if mutation == "extra_pin":
                    urls = {r["source_url"] for r in ledger["records"]}
                    next(r for r in current["sources"] if r["source_url"] not in urls)["marker_value"] = "tampered"
                elif mutation == "age":
                    current["max_review_age_days"] += 1
                elif mutation == "url":
                    ledger["records"][0]["after_pin"]["source_url"] += ".md"
                elif mutation == "method":
                    ledger["records"][0]["after_pin"]["marker_kind"] = "tampered"
                elif mutation == "missing":
                    ledger["records"].pop()
                elif mutation == "duplicate":
                    ledger["records"][1] = deepcopy(ledger["records"][0])
                elif mutation == "observation":
                    ledger["records"][0]["observations"][1]["marker_value"] = "disagreement"
                else:
                    ledger["records"][0]["observations"][0]["final_url"] = "https://example.com/"
                with self.assertRaises(AssertionError):
                    self.assert_transition(ledger, current)


if __name__ == "__main__":
    unittest.main()
