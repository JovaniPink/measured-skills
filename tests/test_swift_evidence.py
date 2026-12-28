"""Evidence must not confuse a broken compiler environment with an expected error."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import swift_evidence  # noqa: E402
from swift_evidence import CASES, classify, compare_versions, execute, load_cases, scan_interface  # noqa: E402


class SwiftEvidenceTests(unittest.TestCase):
    def test_manifest_explicitly_selects_codegen_for_conformance_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "probe.swift").write_text("import SwiftUI\n")
            row = {"id": "compile-probe", "source": "probe.swift", "expect": "success",
                   "diagnostics": [], "target": "17.6", "language": "5", "minimum_sdk": "27.0",
                   "authority": "https://developer.apple.com/documentation/swiftui/", "phase": "object"}
            manifest = root / "cases.json"
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row]}))
            self.assertEqual("object", load_cases(manifest)[0]["phase"])
            row["phase"] = "execute"
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row]}))
            with self.assertRaisesRegex(ValueError, "phase"):
                load_cases(manifest)

    def test_expected_error_requires_the_named_diagnostic(self) -> None:
        self.assertEqual("passed", classify("error", ["only available in iOS 18"], 1,
                                          "error: 'Tab' is only available in iOS 18.0 or newer"))
        self.assertEqual("failed", classify("error", ["only available in iOS 18"], 1,
                                          "error: unrelated syntax failure"))
        self.assertEqual("failed", classify("error", ["only available"], 0, ""))

    def test_infrastructure_failure_never_counts_as_expected_error(self) -> None:
        for diagnostic in ["sandbox-exec: sandbox_apply: Operation not permitted",
                           "external macro implementation type could not be found",
                           "unable to find utility swiftc", "SDK does not contain libarclite"]:
            self.assertEqual("blocked", classify("error", [], 1, diagnostic))

    def test_success_and_warning_are_distinct(self) -> None:
        self.assertEqual("passed", classify("success", [], 0, ""))
        self.assertEqual("failed", classify("success", [], 0, "warning: regression"))
        self.assertEqual("failed", classify("warning", ["closure"], 0, ""))
        self.assertEqual("passed", classify("warning", ["closure"], 0, "warning: closure may invalidate"))
        self.assertEqual("failed", classify("warning", ["closure"], 1, "error: closure"))

    def test_availability_is_scoped_to_the_next_declaration(self) -> None:
        source = '''@available(iOS, introduced: 13.0, deprecated: 100000.0)
@available(macOS 10.15, *)
public func oldColor(_ color: Color) -> some View

public func currentColor() -> some View
@available(iOS 27.0, *)
public struct NewControl {
  public init()
}
'''
        rows = scan_interface(source)
        self.assertEqual(2, len(rows))
        self.assertEqual("oldColor", rows[0]["symbol"])
        self.assertTrue(rows[0]["soft_deprecated"])
        self.assertEqual("NewControl", rows[1]["symbol"])
        self.assertFalse(rows[1]["soft_deprecated"])

    def test_multiline_availability_and_platform_filter(self) -> None:
        source = '''@available(iOS,
 introduced: 17.0, deprecated: 100000.0)
public var oldValue: Int { get }
@available(macOS 27.0, *)
public func desktopOnly()
@available(anyAppleOS 27.0, *)
public func sharedValue()
'''
        self.assertEqual(["oldValue", "sharedValue"], [r["symbol"] for r in scan_interface(source)])

    def test_manifest_rejects_traversal_duplicate_ids_and_bad_expectations(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "probe.swift").write_text("import SwiftUI\n")
            row = {"id": "example", "source": "probe.swift", "expect": "success", "diagnostics": [],
                   "target": "17.6", "language": "5", "minimum_sdk": "27.0",
                   "authority": "https://developer.apple.com/documentation/swiftui"}
            manifest = root / "cases.json"
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row]}))
            self.assertEqual(1, len(load_cases(manifest)))
            for changes in [{"source": "../outside.swift"}, {"expect": "maybe"}, {"language": "99"}]:
                manifest.write_text(json.dumps({"format_version": 1, "cases": [row | changes]}))
                with self.assertRaises(ValueError):
                    load_cases(manifest)
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row, row]}))
            with self.assertRaises(ValueError):
                load_cases(manifest)

    def test_version_comparison_normalizes_component_length(self) -> None:
        self.assertEqual(0, compare_versions("27.0", "27.0.0"))
        self.assertEqual(0, compare_versions("27.3.0", "27.3"))
        self.assertLess(compare_versions("27.3", "27.10"), 0)
        self.assertGreater(compare_versions("27.3.1", "27.3"), 0)
        with self.assertRaisesRegex(ValueError, "OS version"):
            compare_versions("27.0-beta", "27.0")

    def test_manifest_validates_maximum_sdk_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "probe.swift").write_text("import SwiftUI\n")
            row = {"id": "bounded-probe", "source": "probe.swift", "expect": "error",
                   "diagnostics": ["unavailable"], "target": "27.0", "language": "6",
                   "minimum_sdk": "27.0", "maximum_sdk": "27.1",
                   "authority": "https://developer.apple.com/documentation/swiftui/"}
            manifest = root / "cases.json"
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row]}))
            self.assertEqual("27.1", load_cases(manifest)[0]["maximum_sdk"])
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row | {"maximum_sdk": "26.9"}]}))
            with self.assertRaisesRegex(ValueError, "maximum_sdk"):
                load_cases(manifest)
            manifest.write_text(json.dumps({"format_version": 1, "cases": [row | {"maximum_sdk": "bad"}]}))
            with self.assertRaisesRegex(ValueError, "OS version"):
                load_cases(manifest)

    def test_committed_swift_evidence_manifest_loads_cleanly(self) -> None:
        rows = load_cases(CASES)
        by_id = {row["id"]: row for row in rows}
        on_disk = {path.name for path in CASES.parent.glob("*.swift")}
        self.assertEqual(on_disk, {row["source"] for row in rows})
        self.assertEqual("27.1", by_id["toolbar-hidden-rejected"].get("maximum_sdk"))
        self.assertEqual("success", by_id["toolbar-hidden-ios"]["expect"])
        self.assertEqual("27.2", by_id["toolbar-hidden-ios"]["minimum_sdk"])
        self.assertEqual("error", by_id["old-target-toolbar-hidden-rejected"]["expect"])
        self.assertEqual("success", by_id["duo-arrangement"]["expect"])
        self.assertEqual("error", by_id["old-target-duo-arrangement-rejected"]["expect"])

    def test_execute_respects_sdk_bounds_and_version_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "probe.swift").write_text("import SwiftUI\n")
            cases = [
                {"id": "equal-padded", "source": "probe.swift", "expect": "success", "diagnostics": [],
                 "target": "27.0", "language": "6", "minimum_sdk": "27.3.0",
                 "authority": "https://developer.apple.com/documentation/swiftui/"},
                {"id": "older-sdk-bound", "source": "probe.swift", "expect": "error", "diagnostics": ["unavailable"],
                 "target": "27.0", "language": "6", "minimum_sdk": "27.0", "maximum_sdk": "27.1",
                 "authority": "https://developer.apple.com/documentation/swiftui/"},
                {"id": "future-sdk-bound", "source": "probe.swift", "expect": "success", "diagnostics": [],
                 "target": "28.0", "language": "6", "minimum_sdk": "28.0",
                 "authority": "https://developer.apple.com/documentation/swiftui/"},
            ]
            manifest = root / "cases.json"
            manifest.write_text(json.dumps({"format_version": 1, "cases": cases}))

            def fake_tool_output(command: list[str], env: dict[str, str]) -> str:
                if command[:3] == ["git", "-C", str(swift_evidence.ROOT)] and command[3] == "rev-parse":
                    return "a" * 40
                if command[:3] == ["git", "-C", str(swift_evidence.ROOT)] and command[3] == "status":
                    return ""
                if command == ["xcodebuild", "-version"]:
                    return "Xcode 27.3"
                if command == ["xcrun", "swiftc", "--version"]:
                    return "Apple Swift version 6.4.4"
                if "--show-sdk-path" in command:
                    return "/Synthetic/iPhoneSimulator27.3.sdk"
                if "--show-sdk-version" in command:
                    return "27.3"
                raise AssertionError(f"unexpected command: {command}")

            invoked: list[list[str]] = []

            def fake_run(command: list[str], env: dict[str, str], timeout: int = 90) -> subprocess.CompletedProcess[str]:
                invoked.append(command)
                return subprocess.CompletedProcess(command, 0, "", "")

            out_dir = root / "receipt"
            args = argparse.Namespace(mode="compile", developer_dir=str(root), output=str(out_dir), case=None, module=None)
            with patch.object(swift_evidence, "tool_output", side_effect=fake_tool_output), \
                    patch.object(swift_evidence, "run", side_effect=fake_run), \
                    redirect_stdout(io.StringIO()):
                code = execute(args, cases_path=manifest)
            self.assertEqual(2, code)
            self.assertEqual(1, len(invoked))
            receipt = json.loads((out_dir / "receipt.json").read_text())
            statuses = {row["id"]: row for row in receipt["results"]}
            self.assertEqual("passed", statuses["equal-padded"]["status"])
            self.assertEqual("blocked", statuses["older-sdk-bound"]["status"])
            self.assertIn("maximum_sdk", statuses["older-sdk-bound"]["limitation"])
            self.assertEqual("blocked", statuses["future-sdk-bound"]["status"])
            self.assertIn("older", statuses["future-sdk-bound"]["limitation"])
            with self.assertRaisesRegex(ValueError, "new directory"):
                execute(args, cases_path=manifest)


if __name__ == "__main__":
    unittest.main()
