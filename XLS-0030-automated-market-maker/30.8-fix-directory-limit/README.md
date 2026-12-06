<pre>
  xls: 30.8
  title: AMM Owner Directory Limit
  description: Removes the owner-directory page limit for the AMM account
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 30.8 AMM Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. The AMM account's owner directory holds the trust line of each LP token holder. Without this amendment, a transaction that must add an entry to a directory with 262,144 pages and no space on its last page fails with `tecDIR_FULL`. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer. This patch states the effect on the parent [XLS-30](../README.md). All other parent behavior is unchanged.

## 2. Motivation

An AMM can have many liquidity providers. The page limit put a fixed cap on the number of LP token trust lines that one AMM account can have.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory.

### 3.1. Ledger Entry: `AMM`

#### 3.1.1. Ownership

The AMM account's owner directory in parent [§3.3.3](../README.md#333-ownership) has no page limit. A transaction that adds an LP token trust line to it (for example `AMMDeposit`, `TrustSet`, or a `Payment` or offer that delivers LP tokens) fails with `tecDIR_FULL` only if the next page index overflows.

When the amendment is not enabled, it fails with `tecDIR_FULL` if the directory has 262,144 pages and no space for the entry.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

A larger AMM directory takes more `AMMDelete` transactions to clear, at 512 trust lines each. Each LP token trust line still costs its holder an owner reserve.
