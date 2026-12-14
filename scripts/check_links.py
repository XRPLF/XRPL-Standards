"""Check relative links and anchors across master and open branches.

A branch can link to a file or anchor that exists only on another branch,
and a branch that renames or renumbers a section breaks links in files it
does not touch. This script reads each ref with git (no checkout) and
checks every relative link in the Markdown files that a branch changes,
against the tree that results when all the branches merge.

    python scripts/check_links.py 'upstream/mvadari/xls-*-sync-3.5.0'
    python scripts/check_links.py --base upstream/master --all

For each link it prints one of:

- `needs <ref>`: the target exists only on that other branch, so this
  branch merges after it ("merge after").
- `broken by <ref>`: the target exists now, but that branch removes it.
- `missing`: no ref has the target.

Exit status is 1 if a link is missing or broken.
"""

import argparse
import fnmatch
import html
import posixpath
import re
import subprocess
import sys
from functools import cache
from urllib.parse import unquote

import markdown

from patch_map import parse_headings

HREF_RE = re.compile(r'<(?:a|img)\b[^>]*?\b(?:href|src)="([^"]*)"')
ID_RE = re.compile(r'<[a-z][^>]*?\s(?:name|id)="([^"]+)"')
EXTERNAL_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def github_slug(name: str) -> str:
    """The id GitHub gives a heading whose rendered text is `name`."""
    text = html.unescape(name).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(content: str) -> set[str]:
    """Every anchor a link to this Markdown file can use.

    GitHub heading ids, and every id in the page as Python-Markdown renders
    it (the site's heading ids, footnotes, and explicit <a> anchors).
    """
    ids, seen = set(), {}
    for heading in parse_headings(content):
        slug = github_slug(heading.name)
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        ids.add(slug if n == 0 else f"{slug}-{n}")
    ids.update(ID_RE.findall(markdown.markdown(content, extensions=["extra", "toc"])))
    return ids


def links(content: str) -> list[str]:
    """Relative link targets, as rendered (code spans and blocks skipped)."""
    rendered = markdown.markdown(content, extensions=["extra"])
    return [
        html.unescape(href)
        for href in HREF_RE.findall(rendered)
        if href and not EXTERNAL_RE.match(href)
    ]


def resolve(source: str, href: str) -> tuple[str, str]:
    """Return (repo path, anchor) for a link in the file at `source`."""
    path, _, anchor = href.partition("#")
    path = unquote(path)
    if not path:
        return source, anchor
    if path.startswith("/"):
        target = path.lstrip("/")
    else:
        target = posixpath.join(posixpath.dirname(source), path)
    return posixpath.normpath(target), anchor


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout


@cache
def tree(ref: str) -> frozenset[str]:
    return frozenset(git("ls-tree", "-r", "--name-only", ref).split("\n")) - {""}


@cache
def show(ref: str, path: str) -> str:
    return git("show", f"{ref}:{path}")


@cache
def file_anchors(ref: str, path: str) -> frozenset[str]:
    return frozenset(anchors(show(ref, path)))


class Branch:
    def __init__(self, ref: str, base: str):
        self.ref = ref
        mb = git("merge-base", base, ref).strip()
        self.changed, self.deleted = set(), set()
        for line in git("diff", "--name-status", "--no-renames", mb, ref).splitlines():
            status, path = line.split("\t", 1)
            (self.deleted if status == "D" else self.changed).add(path)


def expand(patterns: list[str]) -> list[str]:
    names = git("for-each-ref", "--format=%(refname:short)").split()
    refs = []
    for pattern in patterns:
        found = [n for n in names if fnmatch.fnmatchcase(n, pattern)] or [pattern]
        refs += [r for r in found if r not in refs]
    return refs


def target_ok(ref: str, path: str, anchor: str) -> bool:
    if path.endswith("/") or path not in tree(ref):
        path = posixpath.join(path, "README.md")
        if path not in tree(ref):
            return False
    if not anchor or not path.endswith(".md"):
        return True
    return anchor in file_anchors(ref, path)


def check(base: str, branches: list[Branch], check_all: bool) -> int:
    errors = 0
    sources = [(b, sorted(b.changed)) for b in branches]
    if check_all:
        sources.insert(0, (None, sorted(tree(base))))
    for branch, files in sources:
        ref = branch.ref if branch else base
        for source in files:
            if not source.endswith(".md"):
                continue
            for href in links(show(ref, source)):
                path, anchor = resolve(source, href)
                here = target_ok(ref, path, anchor) or (
                    branch is not None
                    and path not in branch.deleted
                    and path not in branch.changed
                    and target_ok(base, path, anchor)
                )
                if here:
                    breakers = [
                        o.ref
                        for o in branches
                        if o is not branch
                        and (path in o.deleted or path in o.changed)
                        and not target_ok(o.ref, path, anchor)
                    ]
                    for other in breakers:
                        print(f"{ref} {source}: {href}: broken by {other}")
                        errors += 1
                    continue
                providers = [
                    o.ref
                    for o in branches
                    if o is not branch
                    and path in o.changed
                    and target_ok(o.ref, path, anchor)
                    and not target_ok(base, path, anchor)
                ]
                if providers:
                    print(f"{ref} {source}: {href}: needs {', '.join(providers)}")
                else:
                    print(f"{ref} {source}: {href}: missing")
                    errors += 1
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("refs", nargs="*", help="branches or fnmatch patterns of ref names")
    parser.add_argument("--base", default="upstream/master", help="default: upstream/master")
    parser.add_argument("--all", action="store_true", help="also check every file on the base")
    args = parser.parse_args()
    branches = [Branch(ref, args.base) for ref in expand(args.refs)]
    errors = check(args.base, branches, args.all)
    print(f"{len(branches)} branches, {errors} missing or broken links")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
