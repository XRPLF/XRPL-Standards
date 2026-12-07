<pre>
  xls: 82.1
  title: AMM Withdrawal MPToken Reserve
  description: Checks the reserve when AMMWithdraw must create an MPToken for a withdrawn MPT
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 82.1 AMM Withdrawal MPToken Reserve

## 1. Abstract

The `fixAMMv1_2` amendment makes this change to the parent [XLS-82](../README.md): `AMMWithdraw` checks that the account has the reserve for an `MPToken` that the withdrawal must create. This is the same check that [XLS-30.2 §3.1.1](../../XLS-0030-automated-market-maker/30.2-fix-amm-v1_2/README.md#311-failure-conditions) adds for a trust line. The withdrawal also creates the `MPToken` only under this amendment.

All other parent behavior is unchanged.

## 2. Motivation

Without the reserve check, a withdrawal could create an `MPToken` for an account that does not have the reserve for it.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMWithdraw`

#### 3.1.1. Failure Conditions

Adds to parent [§2.4.3](../README.md#243-failure-conditions), during `doApply`, before each asset is sent:

- The asset is an MPT, the account has no `MPToken` for it, and the account does not have the reserve for one more object. The check also runs when the account is the issuer of the MPT, which has no `MPToken`. The account's XRP balance before the transaction fee, or its current balance if that is larger, is compared with the reserve. An account that owns fewer than two objects needs no reserve. (`tecINSUFFICIENT_RESERVE`)

When the amendment is not enabled, the withdrawal does not create the `MPToken`. A withdrawal of an MPT to an account that is not its issuer and has no `MPToken` for it then fails with `tecNO_AUTH`.

With `fixCleanup3_4_0`, the reserve check does not apply to `AMMClawback` ([XLS-73.5 §3.1.1](../../XLS-0073-amm-clawback/73.5-fix-cleanup-3_4_0/README.md#311-state-changes)).

## 4. Rationale

The reserve rule is the same as for a trust line in [XLS-30.2 §3.1.1](../../XLS-0030-automated-market-maker/30.2-fix-amm-v1_2/README.md#311-failure-conditions) and for `MPTokenAuthorize`: the first two owned objects need no reserve.

## 5. Security Considerations

The reserve check stops an account from using AMM withdrawals to own more objects than its reserve allows.
