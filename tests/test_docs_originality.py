"""Guard project markdown against third-party personal blogs, forums, and author attributions."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROHIBITED_DOC_PATTERNS: dict[str, re.Pattern[str]] = {
    "third-party personal or consulting blog domain": re.compile(
        r"https?://(?:www\.)?(?:"
        r"jonathannen\.com|"
        r"robimoller\.com|"
        r"atamel\.dev|"
        r"egm\.dev|"
        r"fion\.ac|"
        r"complexdiscovery\.com|"
        r"dev\.to|"
        r"medium\.com|"
        r"substack\.com|"
        r"martinfowler\.com|"
        r"nngroup\.com|"
        r"metr\.org"
        r")\b",
        re.IGNORECASE,
    ),
    "online discussion forum domain": re.compile(
        r"https?://(?:www\.)?(?:news\.ycombinator\.com|reddit\.com)\b",
        re.IGNORECASE,
    ),
    "academic paper portal domain": re.compile(
        r"https?://(?:www\.)?(?:"
        r"arxiv\.org|"
        r"aclanthology\.org|"
        r"proceedings\.iclr\.cc|"
        r"proceedings\.colm\.cc|"
        r"proceedings\.mlr\.press|"
        r"proceedings\.neurips\.cc"
        r")\b",
        re.IGNORECASE,
    ),
    "third-party author or forum attribution phrase": re.compile(
        r"\b(?:"
        r"et al\.|"
        r"and colleagues|"
        r"Li and others|"
        r"Hacker News"
        r")\b",
        re.IGNORECASE,
    ),
}


def scan_doc_text(label: str, text: str) -> list[str]:
    findings: list[str] = []
    for reason, pattern in PROHIBITED_DOC_PATTERNS.items():
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"{label}:{line}: {reason} ({match.group(0)})")
    return findings


def project_markdown_paths() -> list[Path]:
    paths: list[Path] = [ROOT / "README.md", ROOT / "CONTRIBUTING.md"]
    for folder in ("docs", "evals", "incubator"):
        directory = ROOT / folder
        if directory.is_dir():
            paths.extend(sorted(directory.rglob("*.md")))
    return [path for path in paths if path.is_file()]


class DocsOriginalityTests(unittest.TestCase):
    def test_project_markdown_excludes_third_party_blogs_and_forums(self) -> None:
        errors: list[str] = []
        for path in project_markdown_paths():
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            for finding in scan_doc_text(rel, text):
                if "domain" in finding:
                    errors.append(finding)
        self.assertEqual([], errors)

    def test_project_markdown_excludes_third_party_author_attributions(self) -> None:
        errors: list[str] = []
        for path in project_markdown_paths():
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            for finding in scan_doc_text(rel, text):
                if "attribution phrase" in finding:
                    errors.append(finding)
        self.assertEqual([], errors)

    def test_detector_catches_prohibited_attributions_and_urls(self) -> None:
        samples = (
            "Read https://news.ycombinator.com/item?id=12345 for discussion.\n",
            "Adapted from https://dev.to/example/post.\n",
            "See https://arxiv.org/abs/2409.18216 for benchmark numbers.\n",
            "As Smith et al. and Doe and colleagues reported.\n",
            "Comments on Hacker News suggested a different rule.\n",
        )
        for sample in samples:
            self.assertTrue(scan_doc_text("synthetic.md", sample), sample)

    def test_editorial_style_documents_original_authorship_rule(self) -> None:
        style = (ROOT / "docs" / "editorial-style.md").read_text(encoding="utf-8")
        self.assertIn("## Write original project guidance", style)
        self.assertIn("original project ideas", style)


if __name__ == "__main__":
    unittest.main()
