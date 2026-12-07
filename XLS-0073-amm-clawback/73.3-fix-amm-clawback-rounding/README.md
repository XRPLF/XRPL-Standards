<pre>
  xls: 73.3
  title: AMMClawback Last Holder and Amount Rounding
  description: Sets the last liquidity provider's LPTokenBalance before an AMMClawback, and rounds a clawback with Amount in favor of the AMM
  implementation: https://github.com/XRPLF/rippled/pull/5513
  author: Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2026-12-05
  updated: 2026-12-06
</pre>

# 73.3 AMMClawback Last Holder and Amount Rounding

## 1. Abstract

The `fixAMMClawbackRounding` amendment makes these changes to the parent [XLS-73](../README.md):

- If the holder is the last liquidity provider of the AMM, the `LPTokenBalance` is set to the holder's LP token balance before the withdrawal. `AMMWithdraw` does the same since the retired `fixAMMv1_1` amendment ([XLS-30 §3.7.5](../../XLS-0030-automated-market-maker/README.md#375-state-changes)).
- With `Amount`, the LP tokens and the asset amounts are rounded in favor of the AMM.

All other parent behavior is unchanged.

## 2. Motivation

Because of rounding, the `LPTokenBalance` of an AMM with one liquidity provider can differ slightly from that provider's LP token balance. Then a clawback of all the provider's LP tokens does not take all of the pool, and the AMM is not deleted.

Before the amendment, a clawback with `Amount` used the default rounding, so it could take slightly more of a pool asset than the LP tokens it redeemed.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMClawback`

#### 3.1.1. State Changes

Adds to parent [§3.3.5](../README.md#335-state-changes), before the withdrawal amounts are calculated: if the holder is the only liquidity provider of the AMM, and its LP token balance is within a relative distance of $10^{-3}$ of the `LPTokenBalance`, the `LPTokenBalance` is set to the holder's LP token balance.

Replaces the calculation with `Amount` in parent [§3.3.5](../README.md#335-state-changes), when $T * f$ is not greater than $t$:

1. The LP tokens $T * f$ are rounded up, then adjusted so that taking them from $T$ gives an exact result. Call the result $t'$.
2. When `fixAMMv1_3` is enabled, the fraction is calculated again as $f = t' / T$.
3. The amounts $A * f$ of `Asset` and $B * f$ of `Asset2` are rounded down. The withdrawal is these amounts and $t'$ LP tokens.

When `fixAMMv1_3` is not enabled, step 1 calculates $T * f$ with the default rounding and does not adjust it, and step 3 uses the default rounding. Then the withdrawal adjusts the LP tokens and scales the amounts, as in parent [§3.3.5](../README.md#335-state-changes).

#### 3.1.2. Failure Conditions

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures), during `doApply`:

- Before the `LPTokenBalance` is set, the holder holds no LP tokens. (`tecAMM_BALANCE`)
- The holder is the only liquidity provider, and its LP token balance is not within a relative distance of $10^{-3}$ of the `LPTokenBalance`. (`tecAMM_INVALID_TOKENS`)
- With `Amount`, the LP tokens $t'$ are zero. (`tecAMM_INVALID_TOKENS`)

## 4. Rationale

`AMMClawback` is a withdrawal, so it uses the same last-provider rule as `AMMWithdraw`. The rounding of the LP tokens up and of the amounts down is the `AMMWithdraw` rounding of [XLS-30.6 §3.2.1](../../XLS-0030-automated-market-maker/30.6-fix-amm-v1_3/README.md#321-state-changes).

## 5. Security Considerations

The last-provider rule changes the `LPTokenBalance` only when one liquidity provider is left and the difference is small. The rounding stops a clawback from taking value from the other liquidity providers.
