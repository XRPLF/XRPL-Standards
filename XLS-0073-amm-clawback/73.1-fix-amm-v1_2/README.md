<pre>
  xls: 73.1
  title: AMMClawback Holder Reserve Check
  description: Checks the holder's reserve when the AMMClawback withdrawal must create a trust line for the holder
  implementation: https://github.com/XRPLF/rippled/pull/5176
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 73.1 AMMClawback Holder Reserve Check

## 1. Abstract

The `fixAMMv1_2` amendment makes this change to the parent [XLS-73](../README.md): the `AMMClawback` withdrawal checks the reserve for a trust line that the withdrawal must create. The check compares the holder's reserve with the larger of the holder's XRP balance and the issuer's XRP balance before the transaction fee. This is the same check that [XLS-30.2 §3.1.1](../../XLS-0030-automated-market-maker/30.2-fix-amm-v1_2/README.md#311-failure-conditions) adds to `AMMWithdraw`. With `fixCleanup3_4_0`, the check does not apply to `AMMClawback` ([XLS-73.5](../73.5-fix-cleanup-3_4_0/README.md)).

All other parent behavior is unchanged.

## 2. Motivation

Without the reserve check, a withdrawal could create a trust line for an account that does not have the reserve for it.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMClawback`

#### 3.1.1. Failure Conditions

Adds to parent [§3.3.4.2](../README.md#3342-protocol-level-failures), during `doApply`, before each asset is sent to the holder:

- The asset is a token, the holder has no trust line for it, and the holder does not have the reserve for one more object. The larger of the holder's XRP balance and the issuer's XRP balance before the transaction fee is compared with the holder's reserve. A holder that owns fewer than two objects needs no reserve. (`tecINSUFFICIENT_RESERVE`)

When the amendment is not enabled, the withdrawal creates the trust line without a reserve check.

## 4. Rationale

`AMMClawback` uses the `AMMWithdraw` withdrawal, so the amendment applies the same reserve rule to both. The withdrawal code compares the reserve with the balance before the fee of the account that sends the transaction, which for `AMMClawback` is the issuer, not the holder.

## 5. Security Considerations

The check stops a withdrawal from making the holder own more objects than its reserve allows. A holder can use it to block a clawback, by deleting its trust line for the paired asset and keeping a low XRP balance, if the issuer's XRP balance before the fee is also less than the holder's reserve. `fixCleanup3_4_0` removes the check for `AMMClawback` for this reason.
