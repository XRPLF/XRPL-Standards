<pre>
  xls: 73.6
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-15
</pre>

# 73.6 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment, specified in [XLS-82](../../XLS-0082-mpt-dex/README.md), makes these changes to the parent [XLS-73](../README.md):

- A pool asset can be an MPT. `AMMClawback` accepts an MPT in `Asset`, `Asset2`, and `Amount`, and does not fail with `temDISABLED`.
- An issuer can claw back an MPT from an AMM pool if the `MPTokenIssuance` has `lsfMPTCanClawback`.
- The `AMMDeposit` checks of both pool assets apply to an MPT pool asset.

XLS-82 holds the full specification. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

Without the amendment, an MPT cannot be a pool asset, so there is no MPT in an AMM pool to claw back. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 3. Specification

### 3.1. Transaction: `AMMDeposit`

#### 3.1.1. Failure Conditions

Changes parent [§3.1.3.1](../README.md#3131-protocol-level-failures): when a pool asset is an MPT, checks 1 and 2 use the MPT rules. The account must be authorized to hold the MPT, and a lock of the MPT stops the deposit. See [XLS-82 §2.3.3](../../XLS-0082-mpt-dex/README.md#233-failure-conditions).

For an MPT pool asset, the results are:

- The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
- The depositor is not the issuer, and the `MPTokenIssuance` has `lsfMPTRequireAuth`, and the depositor has no authorized `MPToken`. (`tecNO_AUTH`)
- The MPT is locked for the depositor, or globally. With `fixCleanup3_3_0`, it is also locked for the AMM account. (`tecLOCKED`)

After checks 1 and 2 of both assets, the last two preclaim checks run for each MPT pool asset: the `MPTokenIssuance` does not have `lsfMPTCanTrade` (`tecNO_PERMISSION`), and it does not have `lsfMPTCanTransfer` and the depositor is not the issuer (`tecNO_AUTH`).

### 3.2. Transaction: `AMMClawback`

#### 3.2.1. Fields

Changes parent [§3.3.1](../README.md#331-fields): `Asset`, `Asset2`, and `Amount` can be an MPT, identified by `mpt_issuance_id`. See [XLS-82 §2.6](../../XLS-0082-mpt-dex/README.md#26-transaction-ammclawback).

#### 3.2.2. Failure Conditions

Removes parent [§3.3.4.1](../README.md#3341-data-verification) check 2.

Replaces parent [§3.3.4.2](../README.md#3342-protocol-level-failures) check 3. The check runs for `Asset`, and also for `Asset2` if `tfClawTwoAssets` is set:

- For a trust line token, the issuer does not have `lsfAllowTrustLineClawback`, or has `lsfNoFreeze`. (`tecNO_PERMISSION`)
- For an MPT, the `MPTokenIssuance` does not exist, does not have `lsfMPTCanClawback`, or has an issuer other than `Account`. (`tecNO_PERMISSION`)

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures) check 7, during `doApply`: the withdrawal leaves the pool in a state where only some of the balances are zero. The balances are the two pool assets and the `LPTokenBalance`; either all are zero or none is, and a one-sided withdrawal ignores the second asset. (`tecAMM_BALANCE`)

The other MPT checks are in [XLS-82 §2.6.3](../../XLS-0082-mpt-dex/README.md#263-failure-conditions).

#### 3.2.3. State Changes

Adds to parent [§3.3.5](../README.md#335-state-changes): if the holder has no `MPToken` for an MPT that the withdrawal sends to it, the withdrawal creates one, as described in [XLS-82 §2.6.4](../../XLS-0082-mpt-dex/README.md#264-state-changes). If `Holder` is the issuer of a paired MPT, the withdrawal creates no `MPToken`, and the `OutstandingAmount` of the issuance decreases by the amount. The new `MPToken` is authorized only if the MPT is issued by `Account`. A paired MPT of another issuer gets an unauthorized `MPToken`, and the holder still receives it. Without `fixAMMv1_2`, the withdrawal does not create the `MPToken`, and a withdrawal of the MPT to a holder that has no `MPToken` and is not the issuer fails. (`tecNO_AUTH`) The reserve check of [XLS-73.1](../73.1-fix-amm-v1_2/README.md) also applies to a new `MPToken`, and [XLS-73.5](../73.5-fix-cleanup-3_4_0/README.md) removes it.

## 4. Rationale

An MPT pool asset follows the same clawback rules as a trust line token. The clawback permission comes from the `MPTokenIssuance`, not from the issuer's `AccountRoot`. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
