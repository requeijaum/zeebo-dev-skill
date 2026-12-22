"""Smoke tests for scripts/okf_lint.py behaviours that do not need a temp bundle."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import okf_lint  # noqa: E402


class OkfLintTests(unittest.TestCase):
    def test_actor_syntax(self) -> None:
        for good in ["human:requeijaum", "team:zeebo", "hermes-agent/deepseek-flash"]:
            self.assertRegex(good, okf_lint.ACTOR_RE)
        for bad in ["team:Zeebo Inc.", "agent", ":x", "x:"]:
            self.assertNotRegex(bad, okf_lint.ACTOR_RE)

    def test_timestamp_syntax(self) -> None:
        self.assertTrue(okf_lint.is_timestamp("2026-12-22T00:41:07Z"))
        self.assertTrue(okf_lint.is_timestamp("2026-12-22"))
        self.assertFalse(okf_lint.is_timestamp("2026-12-22 00:41"))
        self.assertFalse(okf_lint.is_timestamp("22/12/2026"))

    def test_frontmatter_split(self) -> None:
        fm, body = okf_lint.split_frontmatter("---\ntype: Reference\n---\n\n# Hi\n")
        self.assertEqual(fm, {"type": "Reference"})
        self.assertIn("# Hi", body)
        self.assertEqual(okf_lint.split_frontmatter("# no frontmatter\n"), (None, "# no frontmatter\n"))

    def test_links_are_relative_and_skip_code(self) -> None:
        text = "```md\n[x](missing.md)\n```\n[ok](index.md) [ext](https://example.com) `[no](none.md)`"
        self.assertEqual(list(okf_lint.iter_links(text)), ["index.md"])

    def test_current_bundle_passes_profile_lint(self) -> None:
        # main() prints; run it in a clean global state.
        okf_lint.errors.clear()
        okf_lint.warnings.clear()
        okf_lint.link_count = 0
        self.assertEqual(okf_lint.main(), 0, okf_lint.errors)


if __name__ == "__main__":
    unittest.main()
