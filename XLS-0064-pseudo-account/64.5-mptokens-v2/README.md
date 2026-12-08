<pre>
  xls: 64.5
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-07
</pre>

# 64.5 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment adds Multi-Purpose Token (MPT) support to the DEX. [XLS-82](../../XLS-0082-mpt-dex/README.md) is the full specification. This patch lists only the parent [XLS-64](../README.md) sections that `MPTokensV2` changes. At rippled 3.5.0, `MPTokensV2` is not supported (`Supported::No`).

## 2. Motivation

With `MPTokensV2`, an AMM pseudo-account can hold an MPT pool asset. The AMM pseudo-account cannot submit an `MPTokenAuthorize`, so it must count as authorized for every MPT it holds, also on a network where `SingleAssetVault` is not enabled.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. MPT Authorization

This changes parent §3.2.3.

When `MPTokensV2` is enabled, a pseudo-account is authorized for every MPT it holds, also when `SingleAssetVault` is not enabled. The order of this check is the same as in parent §3.2.3, with the `fixCleanup3_3_0` change of [XLS-64.1 §3.1.2](../64.1-fix-cleanup-3_3_0/README.md#312-mpt-authorization).

When `MPTokensV2` is enabled, the MPT transfer invariant of parent §3.2.3 fails the transaction on a violation, also when `fixCleanup3_4_0` is not enabled. [XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants) item 2 specifies that invariant.

## 4. Rationale

XLS-82 holds the full specification, so this patch does not copy its text. The parent lists the rules here so that it stays a complete definition of a pseudo-account.

## 5. Security Considerations

This patch adds no behavior beyond XLS-82. See [XLS-82](../../XLS-0082-mpt-dex/README.md) for the security considerations of MPT support in the DEX.
