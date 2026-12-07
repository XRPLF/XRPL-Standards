<pre>
  xls: 73.4
  title: AMMClawback Freeze, Precision, and Deletion Checks
  description: Applies the common pseudo-account freeze checks to AMMDeposit, and adds a precision loss check and a deletion invariant to AMMClawback
  implementation: https://github.com/XRPLF/rippled/pull/7382, https://github.com/XRPLF/rippled/pull/7032, https://github.com/XRPLF/rippled/pull/7295, https://github.com/XRPLF/rippled/pull/7445
  author: Vito Tumas <vtumas@ripple.com>, Shawn Xie <shawnxie@ripple.com>, Zhiyuan Wang (@Kassaking7)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 73.4 AMMClawback Freeze, Precision, and Deletion Checks

## 1. Abstract

The `fixCleanup3_3_0` amendment makes these changes to the parent [XLS-73](../README.md):

- The `AMMDeposit` checks of both pool assets use the common _pseudo-account_ deposit freeze rules of [XLS-64.1 §3.1.1.1](../../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3111-deposit-failure-conditions) ([rippled#7382](https://github.com/XRPLF/rippled/pull/7382)).
- With `fixAMMv1_3`, `AMMClawback` fails with `tecPRECISION_LOSS` if the new LP token balance breaks the AMM invariant ([rippled#7032](https://github.com/XRPLF/rippled/pull/7032)).
- Only `AMMWithdraw`, `AMMClawback`, and `AMMDelete` can delete the `AMM` entry ([rippled#7295](https://github.com/XRPLF/rippled/pull/7295)).
- A deleted `AMM` entry must have an `Account` field, and its AMM account must be deleted in the same transaction ([rippled#7445](https://github.com/XRPLF/rippled/pull/7445)).

[XLS-30.10 §3.1](../../XLS-0030-automated-market-maker/30.10-fix-cleanup-3_3_0/README.md#31-transaction-ammdeposit) and [§3.2](../../XLS-0030-automated-market-maker/30.10-fix-cleanup-3_3_0/README.md#32-transaction-ammwithdraw) describe the `AMMDeposit` and `AMMWithdraw` changes of this amendment. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, AMM deposits had their own freeze checks, which differed from the Vault and LoanBroker checks. A pool asset that was frozen only for the AMM account did not stop a deposit of the other asset.

The invariant checker found a precision loss only after the transaction ran. A check in the transaction gives a clear result code.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMDeposit`

#### 3.1.1. Failure Conditions

Replaces parent [§3.1.3.1](../README.md#3131-protocol-level-failures) checks 1 and 2. For each of the two pool assets:

1. The account is not authorized to hold the asset, as in parent check 1. (`tecNO_AUTH` or `tecNO_LINE`)
2. The deposit freeze rules of [XLS-64.1 §3.1.1.1](../../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3111-deposit-failure-conditions) reject the deposit. The rules reject a deposit if the asset is globally frozen, if the depositor is frozen for it (unless the depositor is the issuer), or if the AMM account is frozen for it. (`tecFROZEN`)

### 3.2. Transaction: `AMMClawback`

#### 3.2.1. Failure Conditions

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures), during `doApply` when `fixAMMv1_3` is also enabled: after the withdrawal, the new `LPTokenBalance` is greater than $\sqrt{\Gamma_{A} * \Gamma_{B}}$ by more than a relative distance of $10^{-11}$, where $\Gamma_{A}$ and $\Gamma_{B}$ are the new pool balances. (`tecPRECISION_LOSS`) The check does not apply when the new `LPTokenBalance` is zero.

#### 3.2.2. State Changes

Adds to parent [§3.3.5](../README.md#335-state-changes):

- The `ValidAMM` invariant accepts an `AMMClawback` that deletes the `AMM` entry, and does not check the pool balances. A transaction type other than `AMMWithdraw`, `AMMClawback`, or `AMMDelete` that deletes the `AMM` entry fails with `tecINVARIANT_FAILED`. These rules apply even when `fixAMMv1_3` is not enabled.
- The `ObjectHasPseudoAccount` invariant fails the transaction with `tecINVARIANT_FAILED` if a deleted `AMM` entry has no `Account` field, or if its AMM account still exists after the transaction.

## 4. Rationale

One set of freeze rules for all _pseudo-accounts_ makes the rules easier to check. The precision check uses the same tolerance as the invariant, so a transaction that passes the check also passes the invariant.

## 5. Security Considerations

The freeze rules stop a deposit into an AMM whose account is frozen for a pool asset, which would trap the depositor's funds. The deletion rules make sure that only a withdrawal of the last LP tokens, or `AMMDelete`, can delete an AMM, and that the AMM account is deleted with it.
