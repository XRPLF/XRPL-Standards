<pre>
  xls: 73.5
  title: AMMClawback Boundary, Zero Amount, Reserve, and Freeze Invariant
  description: Claws back all LP tokens when Amount equals the holder's share, fails a clawback that rounds to zero, skips the holder reserve check, and lets the clawback move funds on a frozen AMM trust line
  implementation: https://github.com/XRPLF/rippled/pull/7373, https://github.com/XRPLF/rippled/pull/7704, https://github.com/XRPLF/rippled/pull/7796, https://github.com/XRPLF/rippled/pull/6959
  author: Peter Chen <ychen@ripple.com>, Bryan (@bryanjiang1), Chenna Keshava B S <ckeshavabs@ripple.com>, Zhiyuan Wang (@Kassaking7)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 73.5 AMMClawback Boundary, Zero Amount, Reserve, and Freeze Invariant

## 1. Abstract

The `fixCleanup3_4_0` amendment makes these changes to the parent [XLS-73](../README.md):

- With `Amount`, if the calculated LP tokens equal the holder's LP tokens, the clawback takes all of the holder's LP tokens ([rippled#7373](https://github.com/XRPLF/rippled/pull/7373)).
- With `Amount` and `fixAMMClawbackRounding`, if a rounded pool asset amount is zero, the transaction fails with `tecAMM_FAILED` ([rippled#7704](https://github.com/XRPLF/rippled/pull/7704)).
- The holder's reserve does not stop the clawback when the withdrawal must create a trust line for the holder ([rippled#7796](https://github.com/XRPLF/rippled/pull/7796)).
- The frozen transfer invariant lets `AMMClawback` move funds on a frozen or deep-frozen AMM trust line ([rippled#6959](https://github.com/XRPLF/rippled/pull/6959)). [XLS-77.3 §3.1.1](../../XLS-0077-deep-freeze/77.3-fix-cleanup-3_4_0/README.md#311-invariants) describes this change.

[XLS-30.11 §3](../../XLS-0030-automated-market-maker/30.11-fix-cleanup-3_4_0/README.md#3-specification) describes the other changes of this amendment. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, an `Amount` whose LP tokens equaled the holder's LP tokens took the partial withdrawal path. That path could fail for the last liquidity provider, so the holder could not be fully clawed back.

A very small `Amount` could round one pool asset to zero, and the clawback then took only one side of the pool.

The reserve check of [XLS-73.1](../73.1-fix-amm-v1_2/README.md) let a holder block a clawback: the holder deleted its trust line for a pool asset and kept a low XRP balance.

The frozen transfer invariant did not apply the `OverrideFreeze` privilege to an AMM trust line that was frozen without a global freeze. Thus a clawback failed when the issuer of the paired asset froze the AMM account's trust line for it.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMClawback`

#### 3.1.1. State Changes

Changes parent [§3.3.5](../README.md#335-state-changes): with `Amount`, if $T * f$ is greater than or equal to $t$, the withdrawal is the same as without `Amount`. When the amendment is not enabled, this applies only if $T * f$ is greater than $t$.

Changes [XLS-73.1](../73.1-fix-amm-v1_2/README.md): the reserve check does not apply to `AMMClawback`. The withdrawal creates the holder's trust line without a reserve check. `AMMWithdraw` keeps the reserve check.

#### 3.1.2. Failure Conditions

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures), during `doApply` when `fixAMMClawbackRounding` is also enabled: with `Amount`, the rounded amount of `Asset` or of `Asset2` from [XLS-73.3](../73.3-fix-amm-clawback-rounding/README.md) is zero. (`tecAMM_FAILED`)

#### 3.1.3. Invariants

Changes the `TransfersNotFrozen` rule in parent [§3.3.5](../README.md#335-state-changes): the `OverrideFreeze` privilege of `AMMClawback` applies to every frozen or deep-frozen trust line, including an AMM trust line whose issuer does not have `lsfGlobalFreeze`. When the amendment is not enabled, such a line fails the transaction with `tecINVARIANT_FAILED` (with `DeepFreeze`).

## 4. Rationale

An `Amount` whose LP tokens equal the holder's LP tokens asks for all of the holder's share, so the clawback uses the same path as a clawback of all of it. The zero-amount check is the same check that an equal `AMMWithdraw` by LP tokens makes. A clawback has a higher priority than the holder's reserve, because the holder can use the reserve check to keep tokens that the issuer has the right to claw back. `AMMClawback` is designed to override a freeze, so an AMM trust line is not an exception.

## 5. Security Considerations

Without the reserve check, a clawback can make the holder own one more trust line than its reserve allows. The holder can delete the trust line after it moves the balance. The zero-amount check stops a one-sided withdrawal that takes value from the pool.
