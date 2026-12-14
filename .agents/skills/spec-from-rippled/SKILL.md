---
name: spec-from-rippled
description: Update an XLS specification to match rippled. Use when asked to sync a spec with a rippled PR, commit, branch, or release, update an XLS from the implementation, audit a whole spec against a rippled version, reconcile a spec against rippled code, check whether a spec still matches what was built, or write a nested amendment patch (fix* or feature amendment, x.y / x.y.z files) for an existing XLS.
---

# Update a spec from rippled

Reconcile an `XLS-NNNN-slug/README.md` (and its nested patches) in this repo against rippled, and propose the minimal spec edits that make the two agree.

The implementation is the evidence. Every proposed edit cites a rippled `path:line` at a named ref. Never describe behavior that is not in the code you read.

## 1. Choose the mode and the ref

There are two modes:

- **Diff mode.** Reconcile the spec against one change: a PR, a commit, or `base...head` between two refs.
- **Audit mode.** Reconcile the whole spec against the code at one ref, for example a release tag. Use it when no single diff covers the change, or when the spec has never been checked against the code.

**Always ask the user for the ref.** Do not default to `develop`, `master`, the latest tag, or whatever is checked out. In diff mode, ask for both the base and the head (a PR or commit gives both). In audit mode, ask for one ref. Resolve it to a full commit SHA and use that SHA for every citation:

```bash
git -C <rippled> fetch <remote> --tags
git -C <rippled> rev-parse --verify '<ref>^{commit}'
```

If the ref does not resolve, stop and ask. A caller such as `spec-release-sync` may pass the ref in. Then do not ask again.

### Get the code

Diff mode, from a PR or commit (no checkout needed):

```bash
gh pr diff XRPLF/rippled <number>
gh pr view XRPLF/rippled <number> --json title,body,files,baseRefOid,headRefOid
gh api repos/XRPLF/rippled/commits/<sha> --jq '.files[].filename'
```

Diff mode, from a local checkout:

```bash
git -C <rippled> diff <base>...<head> --stat
git -C <rippled> diff <base>...<head>
```

Audit mode: read files at the ref without changing the user's checkout.

```bash
git -C <rippled> show <sha>:<path>
git -C <rippled> grep -n '<Name>' <sha> -- include src
```

For a large diff, work from `--stat` first and read individual files as needed.

## 2. Identify the target spec

In order of preference: the XLS number given by the user or caller; the XLS number in the PR title or body; the amendment name in `include/xrpl/protocol/detail/features.macro`, matched against this repo; or ask. Do not guess between two candidate specs.

Read the parent `README.md` and every nested patch under it (`XLS-NNNN-slug/*/*.md`). The parent's Amendments subsection lists them.

### Amendments at the ref

List each amendment the spec or its patches describe, and read its entry in `features.macro` at the ref:

| Amendment | In `features.macro` at ref | `Supported` | Spec location |
| --------- | -------------------------- | ----------- | ------------- |

- Specify behavior only for amendments present at the ref.
- An amendment in the spec but absent at the ref is a finding (`spec says X, code does not`). Do not delete its text. The author decides. This holds for every status. A Final spec with no code at the ref at all is handled in `spec-release-sync` §4.0, not here.
- An amendment at the ref with `Supported::no` is still specified, but the report says it is not supported at the ref.
- If the code at the ref is gated by an amendment that came after the target XLS (a `fix*` amendment, or a later feature amendment such as `LendingProtocolV1_1`), the edit is a nested patch under that XLS, not a rewrite of the parent. Read [XLS-1 §4.4.4 Subsequent amendments](../../../XLS-0001-xls-process/README.md#444-subsequent-amendments) and follow it. It is the source of truth for patch layout, numbering, parent updates, and the fix-versus-feature split.
- In audit mode, also check the reverse: text in the parent that describes behavior gated by a later amendment belongs in a patch. Report it as a `move-to-patch` finding. Do not move it unless the user asks.
- When a Final spec's code has a gate for a `Supported::no` amendment that another XLS owns, the Final text does not describe the gated behavior. Add a feature patch with `status: Draft` that states only the change to this spec, links to the exact section of the owning XLS, and mirrors that XLS's preamble. Name it in the parent's Amendments list. Add a patch only where the gate changes behavior that this spec describes.
- Number the new patches of one run in the order of the rippled release in which each amendment first became `Supported::yes` (read `features.macro` at each release tag). Patches for `Supported::no` amendments go last.
- Once the PR that adds a patch is open, the patch keeps its number ([XLS-1 §4.4.4.3](../../../XLS-0001-xls-process/README.md#4443-layout-and-numbering)). If a later pass removes a patch, leave the gap. Do not renumber the later patches.

## 3. Map code to spec sections

Read `references/rippled-map.md`.

rippled's tree moves. Treat every path in that table as a hint and confirm it at the ref before relying on it:

```bash
git -C <rippled> ls-tree -r --name-only <sha> | grep -i '<Name>'
git -C <rippled> grep -n '<TxName>' <sha> -- include src | head -30
```

- **Diff mode:** map each changed file to the spec sections it affects.
- **Audit mode:** go the other way. For each spec section that `rippled-map.md` maps to code (fields, flags, failure conditions, state changes, invariants, RPCs), find that code at the ref. Then find code for the spec's ledger entries and transactions that no section covers.

## 4. Read the spec, then propose edits

For each mapped section:

1. Read the current spec text for that section.
2. Decide whether the spec is correct, wrong, incomplete, or describes behavior the code does not have. Say so for each. "Correct" is a useful result.
3. Propose the smallest edit that fixes it, quoting the rippled `path:line` at the ref that justifies it.

Where the spec and the code differ, the spec's `status:` decides the edit:

- **Final** (and Deprecated): the spec states what the code does. Change the text to the code behavior and report it as `edited`. Do not add text about the old wording or ask the author which is intended. If the code looks like a bug, still state the code, and list it under "Possible rippled bugs" in the report.
- **Draft**: the spec states the intended design. Leave the text as-is unless the fix is certain (a plain typo or a wrong constant), and report the difference as `spec-only` or `code-only`.

Do not restructure sections the code does not touch. Formatting belongs to `xls-template-conformity`. Do not infer a failure condition, a default value, or an invariant that you did not read in the code.

- Fill each `TODO` section from the code and the existing text.
- Behavior that no XLS owns (for example the generic payment engine or fee voting) goes in no spec, not even the nearest one. Report it as `unmapped` with the reason "no parent XLS".
- An amendment that changes only shared base protocol code (directory pages, the common preflight in `Transactor.cpp`, signing key checks) gets no patch in any spec, even when it changes a failure code that a spec lists. State such a failure without the amendment, for example "the owner directory cannot take another entry (`tecDIR_FULL`)".
- A rule that one XLS owns (for example a check on `CredentialIDs`, which XLS-70 owns) is stated only in that XLS. Other specs link to it.
- A mention of another XLS links to the exact section, not to the top of the spec.
- If an edit renumbers sections or moves a patch folder, find every link to the old number or path in the other specs (`git grep`, including open PR branches that add links) and fix them, or list them for the author.

Each nested patch is a delta. Edit the patch for behavior its amendment gates, and edit the parent only for behavior of the original amendment. Keep the parent's amendment-split text in step with the patch (XLS-1 §4.4.4.7).

## 5. Update the preamble

- Bump `updated:` to today's date in every file you edit.
- `implementation:` names the PR that implemented this XLS's amendment. Add or fix it only if it is missing or wrong. Never set it to a release tag or to the ref you audited against.
  - Cite a merged PR. If the PR was closed without merge, or the code came through a release PR or has no public PR, cite the commit: `https://github.com/XRPLF/rippled/commit/<full sha>`. Check each link: `gh pr view <n> --repo XRPLF/rippled --json state` is `MERGED`, or `git -C <rippled> merge-base --is-ancestor <sha> <ref>` succeeds.
  - A PR that only renames, enables, or releases the amendment is not the implementation. It may appear only next to the commit that wrote the behavior.
- The `author:` of a fix patch lists the people who wrote the fix, not the parent's authors. For each gated behavior, find the commit that wrote the fixed behavior. The gate helps to find it (`git -C <rippled> log <sha> -S'<gate condition>' -- <file>`, then `-G`, then the old gate name if the amendment was renamed), but the commit that added or moved the gate is not always the fix commit. Read the diff and confirm that it writes the fix. Skip rename, enable, and release commits. The authors are the fix commit's author and its human `Co-authored-by` trailers. A trailer counts only if that person has a non-merge commit in the PR (`gh pr view <n> --repo XRPLF/rippled --json commits`) that is not from another PR brought in by merging the base branch. List the authors in the order of their first fix commit. Skip bots and AI tools.
- In a fix patch that makes two or more changes, the Abstract lists each change as its own bullet (`- **Short label.** One or two sentences.`), in the order of the Specification sections.
- Do not change `status:`. Reaching `Final` is a separate decision.
- A fix patch (`x.y-fix-*`) has `proposal-from:` only if the fix has its own Proposal discussion. Never copy the parent's link into it. A feature patch keeps the preamble of the feature XLS it mirrors.

## 6. Verify

Run the `xls-template-conformity` skill on the edited files, or at minimum:

```bash
python scripts/validate_xls_template.py XLS-NNNN-slug/README.md XLS-NNNN-slug/*/*.md
```

## 7. Report

Report in this shape, so that `spec-release-sync` can collect reports across specs:

```markdown
### XLS-NNNN: <title>

Mode: audit | diff. Ref: <ref as given> (<full sha>).

| Amendment | In features.macro | Supported | Spec location |
| --------- | ----------------- | --------- | ------------- |

| Kind | Spec location | rippled evidence | Change |
| ---- | ------------- | ---------------- | ------ |
```

`Kind` is one of these:

- `edited`: the spec was wrong or incomplete, and you changed it.
- `correct`: the spec matches the code. List each section you checked. Do not list every correct line.
- `spec-only`: the spec says X, and the code at the ref does not. Not edited (Draft specs, or an amendment absent at the ref in any spec; otherwise, in a Final spec this is an `edited` row). The author decides.
- `code-only`: the code does X, and no section covers it. Not edited unless the section exists and is incomplete.
- `move-to-patch`: parent text that a later amendment gates.
- `unmapped`: a changed rippled file (diff mode) or a code path (audit mode) you could not tie to a section, with a one-line reason. Some are spec-invisible (refactors, build files, logging). Others mean the spec is missing a section. That call belongs to the author.
- `question`: a design or intent question for the author that the code cannot settle (scope, naming, which spec owns a behavior). State it. Do not answer it. A spec/code difference in a Final spec is not a question.
