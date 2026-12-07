<pre>
  xls: 73.2
  title: AMMClawback Rounding and Invariants
  description: Rounds the AMMClawback withdrawal of all the holder's LP tokens in favor of the AMM, and enforces the AMM invariants
  implementation: https://github.com/XRPLF/rippled/pull/5203
  author: Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2026-12-05
  updated: 2026-12-06
</pre>

# 73.2 AMMClawback Rounding and Invariants

## 1. Abstract

The `fixAMMv1_3` amendment makes these changes to the parent [XLS-73](../README.md):

- A withdrawal of all the holder's LP tokens, when the holder does not hold all the LP tokens of the AMM, rounds the asset amounts down.
- With `Amount`, the LP tokens are not adjusted after the calculation.
- The AMM invariants fail the transaction when they are broken.

These are the `AMMClawback` parts of the changes that [XLS-30.6 §3.2](../../XLS-0030-automated-market-maker/30.6-fix-amm-v1_3/README.md#32-transactions-ammdeposit-and-ammwithdraw) makes to `AMMWithdraw`. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, the withdrawal amounts used the default rounding. A clawback could take slightly more of a pool asset than the holder's share, which reduces the value of the other liquidity providers' LP tokens.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMClawback`

#### 3.1.1. State Changes

Changes parent [§3.3.5](../README.md#335-state-changes):

- Without `Amount`, when $t$ is less than $T$: the asset amounts $A * t / T$ and $B * t / T$ are rounded down.
- With `Amount`, without `fixAMMClawbackRounding`: the LP tokens $T * f$ and the amounts are used as calculated. They are not adjusted or scaled. With `fixAMMClawbackRounding`, the rules of [XLS-73.3](../73.3-fix-amm-clawback-rounding/README.md) apply.

When the amendment is not enabled, the calculations use the default rounding.

#### 3.1.2. Failure Conditions

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures), during `doApply`: for a withdrawal of all the holder's LP tokens, when $t$ is less than $T$, the LP tokens to redeem are zero. (`tecAMM_INVALID_TOKENS`) The LP tokens of this withdrawal are not rounded or adjusted, and parent check 4 fails first for a holder with no LP tokens. Thus this check does not fail an `AMMClawback`.

Also, when `fixCleanup3_3_0` is enabled, the precision loss check of [XLS-73.4](../73.4-fix-cleanup-3_3_0/README.md) applies.

#### 3.1.3. Invariants

The `AMMWithdraw` rule of [XLS-30 §3.3.6](../../XLS-0030-automated-market-maker/README.md#336-invariants) fails an `AMMClawback` with `tecINVARIANT_FAILED` when it is broken. When the amendment is not enabled, a broken rule is only logged.

## 4. Rationale

Rounding in favor of the pool means that the holder whose tokens are clawed back pays its own rounding error, and the other liquidity providers do not.

## 5. Security Considerations

With these rules, a clawback cannot move value from the other liquidity providers through rounding. The enforced invariants stop any remaining error from changing the ledger.
