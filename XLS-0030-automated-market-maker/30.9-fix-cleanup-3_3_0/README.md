<pre>
  xls: 30.9
  title: AMM Freeze, Precision, and Deletion Checks
  description: Applies common pseudo-account freeze checks to AMM deposits and withdrawals, and adds precision, division, deletion, and domain book checks
  implementation: https://github.com/XRPLF/rippled/pull/7382; https://github.com/XRPLF/rippled/pull/6989; https://github.com/XRPLF/rippled/pull/7032; https://github.com/XRPLF/rippled/pull/7295; https://github.com/XRPLF/rippled/pull/6853
  author: Zhiyuan Wang (@Kassaking7), Vito Tumas <vtumas@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 30.9 AMM Freeze, Precision, and Deletion Checks

## 1. Abstract

The `fixCleanup3_3_0` amendment makes these changes to the parent [XLS-30](../README.md):

- **Pseudo-account freeze rules.** `AMMDeposit` and `AMMWithdraw` use the common _pseudo-account_ freeze rules of [XLS-64.1 §3.1.1](../../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#311-freezelock) ([rippled#7382](https://github.com/XRPLF/rippled/pull/7382)).
- **Precision loss.** `AMMDeposit` and `AMMWithdraw` fail with `tecPRECISION_LOSS` if the new LP token balance breaks the AMM invariant ([rippled#7032](https://github.com/XRPLF/rippled/pull/7032)).
- **Division by zero.** `AMMWithdraw` with `tfLimitLPToken` fails with `tecAMM_FAILED` instead of dividing by zero ([rippled#6989](https://github.com/XRPLF/rippled/pull/6989)).
- **AMM deletion invariant.** The AMM invariant checks when the `AMM` entry can be deleted ([rippled#7295](https://github.com/XRPLF/rippled/pull/7295)).
- **Domain order book quality.** The payment engine does not use AMM liquidity for the quality of a domain order book ([rippled#6853](https://github.com/XRPLF/rippled/pull/6853)).

All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, AMM deposits and withdrawals had their own freeze checks, which differed from the Vault and LoanBroker checks. A pool asset that was frozen only for the AMM account did not stop a deposit of the other asset.

The invariant checker found a precision loss only after the transaction ran. Moving the check into the transaction gives a clear result code.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMDeposit`

#### 3.1.1. Failure Conditions

Replaces parent [§3.6.4.2](../README.md#3642-protocol-level-failures) check 3, and the freeze bullets of check 4:

- For each of the two pool assets, the account is not the asset issuer and is not authorized to hold the asset (weak check: `tecNO_AUTH`, or `tecNO_LINE` if the issuer has `lsfRequireAuth` and the account has no trust line), or the deposit freeze rules of [XLS-64.1 §3.1.1.1](../../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3111-deposit-failure-conditions) reject the deposit (`tecFROZEN`). The rules reject a deposit if the asset is globally frozen, if the depositor is frozen for it (unless the depositor is the issuer), or if the AMM account is frozen for it.
- In check 4, the per-amount freeze bullet ("Without `fixCleanup3_3_0`") does not apply. The authorization check and the funds check of check 4 still run.

Adds, during `doApply` when `fixAMMv1_3` is also enabled: the new `LPTokenBalance` is greater than $\sqrt{\Gamma_{A} * \Gamma_{B}}$ by more than a relative distance of $10^{-11}$. (`tecPRECISION_LOSS`)

### 3.2. Transaction: `AMMWithdraw`

#### 3.2.1. Failure Conditions

Replaces the freeze checks in parent [§3.7.4.2](../README.md#3742-protocol-level-failures) check 3 with the withdrawal freeze rules of [XLS-64.1 §3.1.1.2](../../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3112-withdrawal-failure-conditions), with the account as the submitter and the destination. A withdrawal to the asset issuer is always allowed. Otherwise the rules reject it if the asset is globally frozen, if the AMM account is frozen for it, or if the account's trust line is deep frozen (`tecFROZEN`). Because the account is both the submitter and the destination, a regular freeze of the account's own trust line does not stop the withdrawal. When the amendment is not enabled, a regular freeze of the account's trust line stops it.

Adds, during `doApply`:

- With `tfLimitLPToken`, $\Gamma_{LPTokens} * TFee - \Gamma_{B} * EPrice$ is zero. (`tecAMM_FAILED`) When the amendment is not enabled, the division by zero makes the transaction fail with `tefEXCEPTION`, or with `tecAMM_FAILED` if `fixCleanup3_4_0` is enabled.
- When `fixAMMv1_3` is also enabled: the new `LPTokenBalance` is greater than $\sqrt{\Gamma_{A} * \Gamma_{B}}$ by more than a relative distance of $10^{-11}$. (`tecPRECISION_LOSS`)

#### 3.2.2. State Changes

Adds to parent [§3.7.5](../README.md#375-state-changes): if the account is the issuer of a pool asset, the pool balances are read without the freeze rules, so the issuer can withdraw from a frozen pool.

### 3.3. Ledger Entry: `AMM`

#### 3.3.1. Invariants

Adds to parent [§3.3.6](../README.md#336-invariants):

1. Only `AMMWithdraw`, `AMMClawback`, and `AMMDelete` can delete the `AMM` entry.
2. `AMMDelete` deletes the `AMM` entry if and only if it returns `tesSUCCESS`, and only if the `LPTokenBalance` was 0.
3. An `AMMWithdraw` or `AMMClawback` that deletes the `AMM` entry passes the withdrawal rule.
4. A deleted `AMM` entry has an `Account` field, and the AMM `AccountRoot` that it names does not exist after the transaction.

These rules fail the transaction even when `fixAMMv1_3` is not enabled.

### 3.4. Transaction: `Payment`

#### 3.4.1. State Changes

Adds to parent [§3.8.5](../README.md#385-state-changes): when the payment engine ranks the strands of a payment, a `BookStep` on a domain order book does not include the AMM in its quality. When the amendment is not enabled, the AMM quality is included, but the AMM is not used when the step runs.

## 4. Rationale

One set of freeze rules for all _pseudo-accounts_ makes the rules easier to check. The precision check uses the same tolerance as the invariant, so a transaction that passes the check also passes the invariant.

## 5. Security Considerations

The freeze rules stop a deposit into an AMM whose account is frozen for a pool asset, which would trap the depositor's funds. The deletion rules make sure that an AMM is deleted only when no LP tokens are left.
