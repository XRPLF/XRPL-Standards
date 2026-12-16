"""Tests for check_links. Run: python -m unittest discover -s scripts"""

import os
import subprocess
import tempfile
import unittest

import check_links
from check_links import Branch, anchors, check, github_slug, links, resolve


class GithubSlugTest(unittest.TestCase):
    def test_keeps_underscores_and_drops_punctuation(self):
        self.assertEqual(github_slug("3.10. RPC: ledger_entry"), "310-rpc-ledger_entry")

    def test_does_not_collapse_hyphens(self):
        self.assertEqual(github_slug("A: B - C"), "a-b---c")


class AnchorsTest(unittest.TestCase):
    def test_heading_ids(self):
        ids = anchors(
            "# Title\n\n## Appendix C: Proposed `account_sponsoring` RPC Method\n\n"
            "## FAQ\n\n## FAQ\n\n<a name=\"custom\"></a>\n\nText.[^1]\n\n[^1]: Note.\n"
        )
        self.assertIn("appendix-c-proposed-account_sponsoring-rpc-method", ids)
        self.assertIn("faq-1", ids)  # GitHub
        self.assertIn("faq_1", ids)  # Python-Markdown (site)
        self.assertIn("custom", ids)
        self.assertIn("fn:1", ids)


class LinksTest(unittest.TestCase):
    def test_relative_links_only(self):
        text = (
            "[a](../XLS-0070-credentials/README.md#3711-credentialids) "
            "[w](<https://en.wikipedia.org/wiki/Dry_run_(testing)>) "
            "`[code](nope.md)` [s](#local)\n\n```\n[block](nope.md)\n```\n"
        )
        self.assertEqual(
            links(text), ["../XLS-0070-credentials/README.md#3711-credentialids", "#local"]
        )

    def test_resolve(self):
        self.assertEqual(
            resolve("XLS-0065-vault/65.1-fix/README.md", "../README.md#31-fields"),
            ("XLS-0065-vault/README.md", "31-fields"),
        )
        self.assertEqual(resolve("XLS-0001/README.md", "#x"), ("XLS-0001/README.md", "x"))


class CheckTest(unittest.TestCase):
    def errors(self, base_files, branch_files):
        """Create a repo with `base_files`, one branch per dict in `branch_files`, return check()."""
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:

                def run(*args):
                    subprocess.run(["git", *args], check=True, capture_output=True)

                run("init", "-b", "master")
                run("config", "user.email", "t@example.com")
                run("config", "user.name", "t")
                run("config", "commit.gpgsign", "false")
                for name, text in base_files.items():
                    open(name, "w").write(text)
                run("add", ".")
                run("commit", "-m", "base")
                for ref, files in branch_files.items():
                    run("checkout", "-b", ref, "master")
                    for name, text in files.items():
                        if text is None:
                            run("rm", name)
                        else:
                            open(name, "w").write(text)
                    run("add", ".")
                    run("commit", "-m", ref)
                for fn in (check_links.tree, check_links.show, check_links.file_anchors):
                    fn.cache_clear()
                branches = [Branch(ref, "master") for ref in branch_files]
                return check("master", branches, False)
            finally:
                os.chdir(old)

    def test_deleted_target_is_not_provided_by_unrelated_branch(self):
        base = {"t.md": "# T\n", "s.md": "# S\n", "o.md": "# O\n"}
        a = {"t.md": None, "s.md": "[t](t.md)\n"}
        b = {"o.md": "# O2\n"}
        self.assertEqual(self.errors(base, {"a": a, "b": b}), 1)

    def test_inherited_anchor_is_not_provided_by_unrelated_edit(self):
        base = {"t.md": "# Old\n", "s.md": "# S\n"}
        a = {"t.md": "# New\n", "s.md": "[t](t.md#old)\n"}
        b = {"t.md": "# Old\n\n# Extra\n"}
        self.assertEqual(self.errors(base, {"a": a, "b": b}), 1)

    def test_branch_that_adds_the_anchor_is_a_provider(self):
        base = {"t.md": "# T\n", "s.md": "# S\n"}
        a = {"s.md": "[t](t.md#extra)\n"}
        b = {"t.md": "# T\n\n# Extra\n"}
        self.assertEqual(self.errors(base, {"a": a, "b": b}), 0)


if __name__ == "__main__":
    unittest.main()
