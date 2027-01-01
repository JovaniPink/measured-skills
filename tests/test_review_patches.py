"""Review patches must be real patches against the files they ship with.

The v1 kit hashes prove its bytes did not move. They do not prove that
CHANGE.diff describes the head files, which is what these tests check. The v1
fixtures stay frozen with the recorded pilot; new runs use the v2 copies.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import review_comparison as rc  # noqa: E402
from review_patches import patch_errors  # noqa: E402


def git_apply(workspace: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ['git', '-C', str(workspace), 'apply', *args, 'CHANGE.diff'],
        capture_output=True,
        text=True,
    )


def snapshot(workspace: Path) -> dict[str, bytes]:
    return {
        path.relative_to(workspace).as_posix(): path.read_bytes()
        for path in workspace.rglob('*')
        if path.is_file() and '.git' not in path.parts
    }


class ReviewPatchTests(unittest.TestCase):
    def test_every_corrected_patch_reverses_and_reapplies(self) -> None:
        for entry in rc.load_manifest()['cases']:
            with self.subTest(case=entry['id']), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / 'view'
                rc.materialize_case(entry['id'], out, patches='v2')
                # A private repository keeps git from skipping paths relative to an outer one.
                subprocess.run(['git', 'init', '--quiet', str(out)], check=True, capture_output=True)
                head = snapshot(out)
                reverse = git_apply(out, '--reverse')
                self.assertEqual(0, reverse.returncode, reverse.stderr)
                self.assertNotEqual(head, snapshot(out))
                forward = git_apply(out)
                self.assertEqual(0, forward.returncode, forward.stderr)
                self.assertEqual(head, snapshot(out))

    def test_frozen_v1_patches_keep_their_recorded_defect(self) -> None:
        broken = {
            entry['id'][:5]
            for entry in rc.load_manifest()['cases']
            if patch_errors(*(rc.load_case(entry['id'])[key] for key in ('diff', 'head_files')))
        }
        # git apply accepts rc-05 although its consumer hunk header is one line short.
        self.assertEqual({'rc-01', 'rc-02', 'rc-04', 'rc-05', 'rc-06', 'rc-07', 'rc-08'}, broken)

    def test_strict_check_rejects_what_git_tolerates(self) -> None:
        head = {'a.py': 'one\ntwo\nthree\n'}
        good = '--- a/a.py\n+++ b/a.py\n@@ -1,3 +1,3 @@\n-uno\n+one\n two\n three\n'
        self.assertEqual([], patch_errors(good, head))
        for bad in (
            good.replace('-1,3 +1,3', '-1,2 +1,2'),
            good.replace('-1,3 +1,3', '-1,8 +1,8'),
            good.replace('-1,3 +1,3', '-2,3 +1,3'),
            good.replace('-1,3 +1,3', '-2,3 +2,3'),
            good.replace(' two', ' 2'),
        ):
            with self.subTest(patch=bad):
                self.assertTrue(patch_errors(bad, head))

    def test_kit_check_rejects_a_correction_that_changes_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / 'kit'
            shutil.copytree(rc.KIT, kit)
            patch = kit / rc.CORRECTED / 'rc-06-caller-outside-diff.diff'
            patch.write_text(patch.read_text().replace('-    return subtotal_cents', '-    return tax_cents'))
            errors = rc.check_kit(kit)
            self.assertTrue(any('hunk headers only' in e for e in errors), errors)
            self.assertTrue(any('patch_sha256 drift' in e for e in errors), errors)


if __name__ == '__main__':
    unittest.main()
