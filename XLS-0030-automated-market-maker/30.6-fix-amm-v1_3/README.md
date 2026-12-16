<pre>
  xls: 30.6
  title: AMM Rounding and Invariant Enforcement
  description: Rounds AMM deposits and withdrawals in favor of the pool, requires unique AMMBid AuthAccounts, and enforces the AMM invariants
  implementation: https://github.com/XRPLF/rippled/pull/5203
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 30.6 AMM Rounding and Invariant Enforcement

## 1. Abstract

The `fixAMMv1_3` amendment makes these changes to the parent [XLS-30](../README.md):

- **Initial LP tokens.** `AMMCreate` rounds the initial LP token amount down.
- **Rounding.** Deposit and withdrawal calculations round in favor of the AMM.
- **Zero LP tokens.** A calculation that gives zero LP tokens fails with `tecAMM_INVALID_TOKENS`.
- **`AuthAccounts` check.** `AMMBid` rejects an `AuthAccounts` list that has the bidder or a duplicate account.
- **Invariants.** The AMM invariants fail the transaction when they are broken.

All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, deposit and withdrawal amounts used the default rounding. A deposit could get slightly more LP tokens than its share, and a withdrawal could get slightly more of an asset. Over many transactions this could reduce the value of the other liquidity providers' LP tokens, and could make $\sqrt{\Gamma_{A} * \Gamma_{B}}$ less than the `LPTokenBalance`.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMCreate`

#### 3.1.1. State Changes

The initial LP token amount $\sqrt{\Gamma_{A} * \Gamma_{B}}$ in parent [§3.4.4.1](../README.md#3441-trustlines) is rounded down.

### 3.2. Transactions: `AMMDeposit` and `AMMWithdraw`

#### 3.2.1. State Changes

Replaces the rounding of equations 1 to 8 in parent [§3.6.5](../README.md#365-state-changes) and [§3.7.5](../README.md#375-state-changes):

| Value              | `AMMDeposit` | `AMMWithdraw` |
| ------------------ | ------------ | ------------- |
| LP tokens          | Down         | Up            |
| Pool asset amounts | Up           | Down          |

Each formula computes a fraction of a pool balance, and the rounding is done when the fraction is multiplied by the balance. Then:

1. The LP token amount is adjusted so that adding it to, or taking it from, the `LPTokenBalance` gives an exact result.
2. The asset amount is computed again from the adjusted LP tokens, with the rounding above. For a single-asset deposit or withdrawal, if the new asset amount is more than the requested amount, the LP tokens and the amount are computed again from the requested amount minus the difference. The final asset amount is the smaller of the computed amount and the requested amount.
3. A withdrawal of all of the account's LP tokens (`tfWithdrawAll`, `tfOneAssetWithdrawAll`) is not adjusted.

When the amendment is not enabled, the calculations use the default rounding. The LP tokens are adjusted as in step 1. If the adjusted LP tokens are less than requested, an equal deposit or withdrawal scales both amounts by the ratio of the adjusted to the requested LP tokens, and a single-asset deposit or withdrawal computes the amount again with equation 4 or 8.

#### 3.2.2. Failure Conditions

Changes parent [§3.6.4.2](../README.md#3642-protocol-level-failures) check 7 and [§3.7.4.2](../README.md#3742-protocol-level-failures) check 9: if the rounded LP token amount is zero, the transaction fails with `tecAMM_INVALID_TOKENS`. When the amendment is not enabled, these transactions fail with `tecAMM_FAILED` instead: `AMMDeposit` with `tfSingleAsset`, `tfTwoAsset`, or `tfLimitLPToken` with a nonzero `Amount`, and `AMMWithdraw` with `tfSingleAsset` or `tfLimitLPToken`. All other paths fail with `tecAMM_INVALID_TOKENS` with or without the amendment.

With `tfTwoAsset` on `AMMWithdraw`, if the amount computed from `Amount2` is more than `Amount`, the transaction fails with `tecAMM_FAILED`.

### 3.3. Transaction: `AMMBid`

#### 3.3.1. Failure Conditions

Adds to parent [§3.10.3.1](../README.md#31031-data-verification): `AuthAccounts` has the submitting account, or has an account more than one time. (`temMALFORMED`)

### 3.4. Ledger Entry: `AMM`

#### 3.4.1. Invariants

The rules in parent [§3.3.6](../README.md#336-invariants) fail the transaction with `tecINVARIANT_FAILED` when they are broken. When the amendment is not enabled, a broken rule does not fail the transaction.

## 4. Rationale

Rounding in favor of the pool means that every liquidity provider pays its own rounding error. The extra recalculation in step 2 makes sure that the amounts and the LP tokens agree after rounding.

## 5. Security Considerations

With these rules, deposits and withdrawals cannot move value from the other liquidity providers through rounding. The enforced invariants stop any remaining error from changing the ledger.
