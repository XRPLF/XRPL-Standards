<pre>
  xls: 30.12
  title: AMM Changes Under MPTokensV2
  description: Lets an AMM pool asset be an MPT and changes the AMMDeposit, AMMWithdraw, and invariant checks to match
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-15
</pre>

# 30.12 AMM Changes Under MPTokensV2

## 1. Abstract

The `MPTokensV2` amendment, specified in [XLS-82](../../XLS-0082-mpt-dex/README.md), makes these changes to the parent [XLS-30](../README.md):

- A pool asset can be an MPT. The AMM transactions accept an MPT in `Asset`, `Asset2`, `Amount`, and `Amount2`, and do not fail with `temDISABLED`.
- An MPT sorts before XRP and before a trust line token, which changes the asset order, the `AMMID`, and the LP token currency.
- `AMMDeposit` does not check that `EPrice` is in the `Amount` asset.
- `AMMWithdraw` fails if the withdrawal leaves some, but not all, of the pool balances and the `LPTokenBalance` at zero.
- The AMM invariants count a change to the AMM account's `MPToken` as a change to the pool.

XLS-82 holds the full specification. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

Without the amendment, an MPT cannot be a pool asset, so an MPT issuer cannot get AMM liquidity for its token. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 3. Specification

### 3.1. Pool Assets

Changes parent [§3](../README.md#3-specification): a pool asset is XRP, a trust line token, or an MPT. An AMM transaction with an MPT in an asset or amount field does not fail with `temDISABLED`. The MPT rules for each AMM transaction are in [XLS-82 §2.1](../../XLS-0082-mpt-dex/README.md#21-overview). The AMM account holds each MPT pool asset in an `MPToken`, which does not change the `OwnerCount` of the AMM account.

### 3.2. Transaction: `AMMCreate`

#### 3.2.1. Failure Conditions

Adds to parent [§3.4.3](../README.md#343-failure-conditions) the MPT checks of [XLS-82 §2.2.3](../../XLS-0082-mpt-dex/README.md#223-failure-conditions).

#### 3.2.2. State Changes

Adds to parent [§3.4.4](../README.md#344-state-changes): `AMMCreate` creates an `MPToken` for the AMM account for each MPT pool asset, as described in [XLS-82 §2.2.4](../../XLS-0082-mpt-dex/README.md#224-state-changes).

### 3.3. Asset Order and Identifiers

Changes parent [§3.3.1](../README.md#331-object-identifier) and [§3.4.4.1](../README.md#3441-trustlines):

1. In the canonical order of the two pool assets, an MPT is before XRP and before any trust line token. Two MPTs are ordered by `MPTID`. XRP is not always first. For an XRP and MPT pool, `Asset` is the MPT and `Asset2` is XRP.
2. In the `AMMID` hash, the 192-bit `MPTID` takes the place of the `issuer` and `currency` of an MPT asset.
3. In the LP token currency hash, the `MPTID` takes the place of the 160-bit currency code of an MPT asset.

### 3.4. Transaction: `AMMDeposit`

#### 3.4.1. Failure Conditions

Changes parent [§3.6.4.1](../README.md#3641-data-verification) check 7: the asset of `EPrice` is not checked against the asset of `Amount`. The asset-validity checks of `EPrice` (`temBAD_MPT`, `temBAD_CURRENCY`, `temBAD_ISSUER`) still apply, and run first. `EPrice` that is zero or negative still fails with `temBAD_AMOUNT`.

Adds to parent [§3.6.4](../README.md#364-failure-conditions) the MPT checks of [XLS-82 §2.3.3](../../XLS-0082-mpt-dex/README.md#233-failure-conditions).

### 3.5. Transaction: `AMMWithdraw`

#### 3.5.1. Failure Conditions

Adds to parent [§3.7.4.2](../README.md#3742-protocol-level-failures), during `doApply`, after check 10: after the withdrawal, a pool balance or the `LPTokenBalance` is zero and another one is not zero. For a withdrawal of one asset, only the balance of that asset and the `LPTokenBalance` are compared. (`tecAMM_BALANCE`)

Adds the MPT checks of [XLS-82 §2.4.3](../../XLS-0082-mpt-dex/README.md#243-failure-conditions).

#### 3.5.2. State Changes

Adds to parent [§3.7.5](../README.md#375-state-changes): a withdrawal of an MPT creates an `MPToken` for the account if it has none, as described in [XLS-82 §2.4.4](../../XLS-0082-mpt-dex/README.md#244-state-changes).

### 3.6. Transactions: `AMMDelete`, `AMMVote`, and `AMMBid`

#### 3.6.1. Failure Conditions

These transactions accept an MPT in `Asset` and `Asset2`. See [XLS-82 §2.1](../../XLS-0082-mpt-dex/README.md#21-overview) and [XLS-82 §2.5.3](../../XLS-0082-mpt-dex/README.md#253-failure-conditions).

### 3.7. Ledger Entry: `AMM`

#### 3.7.1. Deletion

Adds to parent [§3.3.5](../README.md#335-deletion): when the AMM is deleted, its `MPToken` entries are deleted after all of its trust lines.

#### 3.7.2. Invariants

Adds to parent [§3.3.6](../README.md#336-invariants): a change to an `MPToken` with `lsfMPTAMM` counts as a change to the AMM pool. The other MPT invariants are in [XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants).

### 3.8. RPC: `amm_info`

Changes parent [§3.11](../README.md#311-rpc-amm_info): `asset`, `asset2`, and the amounts in the response can be an MPT, identified by `mpt_issuance_id`. See [XLS-82 §2.13](../../XLS-0082-mpt-dex/README.md#213-rpc-amm_info).

## 4. Rationale

An MPT pool asset follows the same AMM rules as a trust line token. Only the checks for the MPT holding and its flags are new. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
