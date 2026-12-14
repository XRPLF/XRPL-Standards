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
    def test_deleted_target_is_not_provided_by_unrelated_branch(self):
        """Branch a deletes t.md but still links it; branch b never touches t.md."""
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
                open("t.md", "w").write("# T\n")
                open("s.md", "w").write("# S\n")
                open("o.md", "w").write("# O\n")
                run("add", ".")
                run("commit", "-m", "base")
                run("checkout", "-b", "a")
                run("rm", "t.md")
                open("s.md", "w").write("[t](t.md)\n")
                run("commit", "-am", "a")
                run("checkout", "-b", "b", "master")
                open("o.md", "w").write("# O2\n")
                run("commit", "-am", "b")
                check_links.tree.cache_clear()
                check_links.show.cache_clear()
                check_links.file_anchors.cache_clear()
                branches = [Branch("a", "master"), Branch("b", "master")]
                self.assertEqual(check("master", branches, False), 1)
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
