<pre>
  xls: 33.2
  title: MPT Owner Directory Limit
  description: Removes the page limit of the owner directory that holds MPTokenIssuance and MPToken entries
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Bronek Kozicki <brok@incorrekt.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/82
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 33.2 MPT Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no limit on the number of pages. Before the amendment, an owner directory could have at most 262,144 pages of 32 entries each. An `MPTokenIssuanceCreate` or `MPTokenAuthorize` that added an entry to a full directory failed with `tecDIR_FULL`.

This patch changes the parent [XLS-33](../README.md) §3.3.4.2 and §3.7.4.2 Protocol-Level Failures and Appendix A.5 only. All other parent behavior is unchanged. The amendment changes every ledger entry type that an owner directory holds, not only the MPT entries.

## 2. Motivation

An account that holds many MPTs, or issues many MPTs, could reach the page limit of its owner directory. After that, it could not create another `MPTokenIssuance` or `MPToken`, although it could pay the reserve.

## 3. Specification

### 3.1. Transaction: `MPTokenIssuanceCreate`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Failure Conditions

This changes parent [§3.3.4.2](../README.md#3342-protocol-level-failures) item 2:

- `MPTokensV1`: the transaction fails with `tecDIR_FULL` if the owner directory of the account has 262,144 pages and the last page is full.
- `fixDirectoryLimit`: the page count is not limited. The transaction fails with `tecDIR_FULL` only if the page index cannot be represented in 64 bits.

### 3.2. Transaction: `MPTokenAuthorize`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Failure Conditions

This changes parent [§3.7.4.2](../README.md#3742-protocol-level-failures) item 10 in the same way as §3.1.2.

## 4. Rationale

The reserve already limits the number of entries an account can own. A second limit on the directory size is not necessary.

## 5. Security Considerations

The reserve for each `MPTokenIssuance` and `MPToken` still applies, so an account cannot add entries without limit at no cost. The directory pages are linked, and a lookup by key does not read the directory, so a large directory does not make MPT payments slower.
