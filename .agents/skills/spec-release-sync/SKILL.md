---
name: spec-release-sync
description: Bring many XLS specifications in line with a rippled release, one PR per XLS. Use when asked to update all specs (or a list of specs) for a rippled release, run the per-release spec sync, mass-update or migrate XLSes to the current template and to rippled, or do a dry run of that process on a few specs.
---

# Sync specs with a rippled release

Run `xls-template-conformity` and `spec-from-rippled` over a set of specs for one rippled release, and open one PR per XLS for its feature owners to review.

This skill only orchestrates. It does not check format or read rippled itself. Each spec still goes through the other two skills, in full.

## 1. Inputs

Ask the user for each of these. Do not guess any of them:

1. **Release ref.** The rippled tag or commit to sync to, for example `3.5.0`. Resolve it to a full SHA (`git -C <rippled> rev-parse --verify '<ref>^{commit}'`). If it does not resolve, stop.
2. **Previous release ref**, or "none". With a previous ref, the run is diff-driven. With "none", every spec in scope gets a full audit. Use "none" for the first run.
3. **Scope.** "All", or a list of XLS numbers, for example `64, 65, 66` for a dry run.
4. **Mode.** `full` (format and content, the default), or `format-only` (§4.1 only, for a one-time migration that lands before content review starts).
5. **rippled checkout.** A local path, so that `git show <sha>:<path>` works. Do not check out the ref in it. Read through `git show` and `git grep <sha>`.

Then record the run settings at the top of the run log (§6), and pass the resolved SHAs to `spec-from-rippled` so that it does not ask again.

## 2. Select specs

Start from the scope. Drop and report each spec that:

- has `status` `Stagnant`, `Withdrawn`, or `Deprecated`, or
- has category `Ecosystem` or `Meta`. The content pass does not apply to them. In `format-only` mode, keep them.

Then, with a previous release ref:

```bash
git -C <rippled> diff --stat <prev-sha> <sha> -- include src
git -C <rippled> diff <prev-sha> <sha> -- include/xrpl/protocol/detail/features.macro
```

Keep a spec if an amendment it describes changed in `features.macro`, or if the diff touches a file that `spec-from-rippled`'s `references/rippled-map.md` maps to one of its sections. Report every spec you drop with the reason "no change between refs". Report every changed rippled file that maps to no spec in scope. A file that maps to no spec in the scope can be a missing spec, which is a finding for the user.

Without a previous ref, keep every spec that is still in scope.

Before you edit any spec, list the amendments at the ref that change shared base protocol code (directory pages, the common preflight in `Transactor.cpp`, signing key checks) or a rule that one XLS owns (`spec-from-rippled` §4). Show the list to the user and agree which XLS, if any, specifies each one. A patch that is written and then removed leaves a gap in the numbers and makes the PRs change twice.

## 3. Order

Process specs in dependency order: an XLS after every XLS it names in `requires:`, and a parent before its own patches. A content change to a parent can change what a dependent spec must say, for example XLS-66 depends on the XLS-65 Vault phases.

Before you start, list open PRs that touch each spec:

```bash
gh pr list --repo XRPLF/XRPL-Standards --state open --json number,title,files \
  --jq '.[] | select(any(.files[]; .path | startswith("XLS-NNNN-"))) | "\(.number) \(.title)"'
```

If a spec has an open PR, ask the user whether to skip it, wait, or go ahead. A sync PR that conflicts with an author's open PR costs the author more than it saves.

## 4. Per spec

Work on one branch per XLS, from an up-to-date `master`. Name it with the user's branch prefix, if they have one, and `xls-NNNN-sync-<release>`.

### 4.0. No code at the ref

A `Final` spec whose feature has no code in rippled at the ref (for example a feature of another network that shares the protocol) gets one change only: `status: Final` to `status: Draft`, with the reason in the PR body. Check this before 4.1, in `full` mode only. In `format-only` mode, do not change the status. For such a spec, skip 4.1 and 4.2, do not edit the text, and commit the status change alone:

```
docs(XLS-NNNN): set status to Draft
```

### 4.1. Format commit

Run `xls-template-conformity` in migrate mode on the parent and its nested patches. Commit the result alone:

```
docs(XLS-NNNN): reformat to current template
```

The migration report must have no content changes (see that skill's `references/migration.md`). If it has some, stop for that spec and ask the user. If the spec already conforms, there is no commit. Report "format: no change".

### 4.2. Content commit

Skip in `format-only` mode.

Run `spec-from-rippled`:

- With a previous ref: diff mode, `<prev-sha>...<sha>`.
- Without one: audit mode at `<sha>`.

Commit the edits alone:

```
docs(XLS-NNNN): sync with rippled <release>
```

If the report has no `edited` rows, there is no commit. Report "content: no change".

Keeping the two commits separate lets an owner review the content commit only, and lets an Editor merge a format-only PR without the owners.

### 4.3. Verify

```bash
python scripts/validate_xls_template.py --strict XLS-NNNN-slug/README.md XLS-NNNN-slug/*/*.md
pre-commit run --files <changed files>
```

Then check links across specs. A sync branch can add links to sections or patches that exist only on another sync branch, and a renumbered section or patch breaks links in other specs. Check every relative link and anchor against `master` and every sync branch together:

```bash
python scripts/check_links.py --base upstream/master '<prefix>xls-*-sync-<release>' <other open branches>
```

Fix each `missing` and `broken by` line. Each `needs <branch>` line gives a PR that this PR merges after ("merge after"). Add the open branches that the links need, for example an author's PR that adds the target section, to the command. The graph can have cycles. Then the PRs must merge as a batch, or the links stay broken until the last one merges. Say which in the run log.

If the run needs a change to the validator or to XLS-1 (for example a new exception), put it in its own PR and say in each sync PR that it merges first.

### 4.4. Independent review

For a `Final` or `Deprecated` spec, after the content commit, a second agent checks the spec against the code at the ref. It did not write the edits. It reads only the spec at the branch head and rippled, not the report, the PR body, or earlier reviews. It reports only differences, one row per claim, each with a rippled `path:line` and a severity: `wrong`, `incomplete`, or `minor`. It spends its time on the claims most likely to be wrong: amendment gates, check order, rounding, edge cases (zero, maximum, absent field), and text that summarizes several functions.

Then fix the rows with `spec-from-rippled`. A row is a claim, not a fact: read the code first, and do not edit if the code does not confirm the row. The same applies to reviewer-bot findings on the PR. Commit the fixes alone:

```
docs(XLS-NNNN): fix review findings against rippled <release>
```

### 4.5. Open the PR

Ask the user before you push or open any PR. Show the list of PRs that the run will open, with titles, branches, and reviewers, and wait for approval. One approval may cover the whole list.

Use `.github/pull_request_template.md`. Fill in each section:

- **High Level Overview of Change:** one or two sentences.
- **Context of Change:** the release ref and SHA, the mode, and the previous ref if any. Paste the `spec-from-rippled` report. List the `spec-only`, `code-only`, `move-to-patch`, and `question` rows first, because they need the owner's decision. Then list the "Possible rippled bugs" items, one line each with `path:line`. Keep one current report: when a later commit changes the PR, edit the report in place. Do not add a section for each pass.
- **Type of Change:** `XLS Update`.
- State the review deadline from §5.

Request review from the owners (§5). Open the PR as a draft if the content report has a `question` row.

## 5. Owners and the review window

The owners of an XLS are the people in its `author:` preamble field. Find their GitHub handles from the commit history of the spec (`git log --format='%an %ae' -- XLS-NNNN-slug/ | sort | uniq -c`) or ask the user. If the user gives an override list (for example, for authors who have left), use it instead. Record the handle you used for each owner in the run log. Never guess a handle.

The review window is 2 weeks from the day the PR is opened. Write the deadline date in the PR body. After the deadline, the user decides what to do with a PR that has no owner review. This skill does not merge or approve any PR. After it opens a PR, it changes the PR only to refresh the report (§4.5) or to apply owner answers (§6).

## 6. Run log

Keep one Markdown table for the run, in a file the user names (default `release-sync-<release>.md` in the repository root, not committed):

| XLS | Format | Content | Status change | Open questions | PR  | Merge after | Owners | Opened | Deadline | State |
| --- | ------ | ------- | ------------- | -------------- | --- | ----------- | ------ | ------ | -------- | ----- |

- `Format` and `Content` are `changed`, `no change`, `skipped (<reason>)`, or `blocked (<reason>)`.
- `Open questions` is the number of `spec-only`, `code-only`, `move-to-patch`, and `question` rows.
- `Merge after` lists the PRs from §4.3 whose branches this PR's links need.
- `State` is `open`, `approved`, `changes requested`, `merged`, or `past deadline`.

Collect the `question` rows of all PRs in one file for the user (default `open-questions-<release>.md`, not committed), grouped by XLS, with stable row ids (`<PR>-N`) and an empty Answer column. Do not ask what a rule already settles, such as a spec/code difference in a Final spec. When the user answers, apply each answer to its PR, remove the row from the PR body, and remove answered rows from the file. Some answers are rules for every spec. Apply those to all PRs, not only the one that asked.

To update an existing run, read the log, then refresh each PR's state:

```bash
gh pr view <number> --repo XRPLF/XRPL-Standards --json state,reviewDecision,reviews
```

At the end of a run, give the user the table and the list of dropped specs and unmapped rippled files from §2.

## 7. Dry run

For a dry run, use a small scope with one dependency chain (for example `64, 65, 66`), and stop before §4.5. Give the user the run log, the commits of each spec, and the reports. List each step of this skill that was wrong, unclear, or needed a manual fix, so that the skill can be fixed before the full run.
