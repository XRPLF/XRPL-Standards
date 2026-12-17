<pre>
  xls: 65.8
  title: MPTokensV2 Vault Changes
  description: Rules that the MPTokensV2 amendment applies to Vault shares
  implementation: https://github.com/XRPLF/rippled/pull/5285; https://github.com/XRPLF/rippled/pull/7077; https://github.com/XRPLF/rippled/pull/7666
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2026-12-15
  updated: 2026-12-15
</pre>

# 65.8 MPTokensV2 Vault Changes

## 1. Abstract

The `MPTokensV2` amendment lets an MPT trade on the DEX and in an AMM, lets a `Payment` move an MPT across currencies, and lets a `Check` hold an MPT. A `Check` is cashed in the asset of its `SendMax`. [XLS-82](../../XLS-0082-mpt-dex/README.md) is the full specification. Vault shares are MPTs, so this patch lists the rules that the amendment applies to vault shares.

## 2. Motivation

A vault share represents a claim on the Vault asset. When shares can trade, the trade must not let a holder move value that the issuer of the Vault asset blocked. The asset issuer controls the trade flag and the freeze of the asset, not of the share.

## 3. Specification

### 3.1. Ledger Entry: `Vault`

#### 3.1.1. Vault Shares

This adds to parent [§3.1.10](../README.md#3110-vault-shares) and to the share transferability rule of [XLS-65.2 §3.2.2](../65.2-fix-cleanup-3_2_0/README.md#322-share-transferability-and-tradability).

Each check that an MPT can be traded ([XLS-82 §2.2.3](../../XLS-0082-mpt-dex/README.md#223-failure-conditions) item 8, [§2.9.3](../../XLS-0082-mpt-dex/README.md#293-failure-conditions) item 6, [§2.10.3](../../XLS-0082-mpt-dex/README.md#2103-failure-conditions) item 7) also checks the Vault asset when the MPT is a vault share:

- `SingleAssetVault`: a share with `lsfMPTCanTrade` can be traded. The Vault asset is not checked.
- `fixCleanup3_2_0`: when the share `MPTokenIssuance` has `ReferenceHolding`, the asset of that holding must also be tradable. An `MPT` asset needs `lsfMPTCanTrade`. An `IOU` asset adds no condition. The check fails with the same result code as for the share.

An AMM cannot hold vault shares. An `AMMCreate` with a vault share in `Amount` or `Amount2` fails with `tecWRONG_ASSET` ([XLS-82 §2.2.3](../../XLS-0082-mpt-dex/README.md#223-failure-conditions) item 10).

### 3.2. Transaction: `Payment`

#### 3.2.1. Failure Conditions

This adds to parent [§3.8.3](../README.md#383-failure-conditions), as stated in [XLS-82 §2.10.3](../../XLS-0082-mpt-dex/README.md#2103-failure-conditions) item 14. When a vault share is at the first or the last step of a payment path with more than one step, the path is not used if the Vault asset is frozen or locked for the Vault _pseudo-account_ or for the account of that step. That account is the source for the first step and the destination for the last step. If no other path can deliver, the payment fails with `tecPATH_DRY`.

## 4. Rationale

The share trade check reads the Vault asset through `ReferenceHolding` ([XLS-65.2 §3.2.1](../65.2-fix-cleanup-3_2_0/README.md#321-fields)), so it does not read the Vault. Shares created before `fixCleanup3_2_0` have no `ReferenceHolding` and do not inherit the trade check.

## 5. Security Considerations

Without these checks, a holder could sell shares of a Vault whose asset the issuer froze or removed from trading. See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations) for the security considerations of MPT trading.
