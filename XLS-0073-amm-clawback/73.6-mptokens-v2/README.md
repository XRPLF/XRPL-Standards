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
  updated: 2026-12-07
</pre>

# 73.6 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment, specified in [XLS-82](../../XLS-0082-mpt-dex/README.md), makes these changes to the parent [XLS-73](../README.md):

- A pool asset can be an MPT. `AMMClawback` accepts an MPT in `Asset`, `Asset2`, and `Amount`, and does not fail with `temDISABLED`.
- An issuer can claw back an MPT from an AMM pool if the `MPTokenIssuance` has `lsfMPTCanClawback`.
- The `AMMDeposit` checks of both pool assets apply to an MPT pool asset.

XLS-82 holds the full specification. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged. At rippled 3.5.0, `MPTokensV2` is not supported (`Supported::No`).

## 2. Motivation

Without the amendment, an MPT cannot be a pool asset, so there is no MPT in an AMM pool to claw back. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 3. Specification

### 3.1. Transaction: `AMMDeposit`

#### 3.1.1. Failure Conditions

Changes parent [§3.1.3.1](../README.md#3131-protocol-level-failures): when a pool asset is an MPT, checks 1 and 2 use the MPT rules. The account must be authorized to hold the MPT, and a lock of the MPT stops the deposit. See [XLS-82 §2.3.3](../../XLS-0082-mpt-dex/README.md#233-failure-conditions).

### 3.2. Transaction: `AMMClawback`

#### 3.2.1. Fields

Changes parent [§3.3.1](../README.md#331-fields): `Asset`, `Asset2`, and `Amount` can be an MPT, identified by `mpt_issuance_id`. See [XLS-82 §2.6](../../XLS-0082-mpt-dex/README.md#26-transaction-ammclawback).

#### 3.2.2. Failure Conditions

Removes parent [§3.3.4.1](../README.md#3341-data-verification) check 2.

Replaces parent [§3.3.4.2](../README.md#3342-protocol-level-failures) check 3. The check runs for `Asset`, and also for `Asset2` if `tfClawTwoAssets` is set:

- For a trust line token, the issuer does not have `lsfAllowTrustLineClawback`, or has `lsfNoFreeze`. (`tecNO_PERMISSION`)
- For an MPT, the `MPTokenIssuance` does not have `lsfMPTCanClawback`. (`tecNO_PERMISSION`)

The other MPT checks are in [XLS-82 §2.6.3](../../XLS-0082-mpt-dex/README.md#263-failure-conditions).

#### 3.2.3. State Changes

Adds to parent [§3.3.5](../README.md#335-state-changes): if the holder has no `MPToken` for an MPT that the withdrawal sends to it, the withdrawal creates one, as described in [XLS-82 §2.6.4](../../XLS-0082-mpt-dex/README.md#264-state-changes).

## 4. Rationale

An MPT pool asset follows the same clawback rules as a trust line token. The clawback permission comes from the `MPTokenIssuance`, not from the issuer's `AccountRoot`. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
