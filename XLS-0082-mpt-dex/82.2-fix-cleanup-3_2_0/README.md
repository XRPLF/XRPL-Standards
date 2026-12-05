<pre>
  xls: 82.2
  title: CheckCash Non-Canonical MPT SendMax
  description: Fails CheckCash when the SendMax of the Check is not a valid MPT amount
  implementation: https://github.com/XRPLF/rippled/pull/7117
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 82.2 CheckCash Non-Canonical MPT SendMax

## 1. Abstract

The `fixCleanup3_2_0` amendment makes this change to the parent [XLS-82](../README.md): `CheckCash` fails if the `SendMax` of the `Check` is an MPT amount that is not valid.

All other parent behavior is unchanged.

## 2. Motivation

The checks of a transaction look at the `CheckCash` transaction, and not at the `Check` that is in the ledger. A `Check` created before the amendment can have an MPT `SendMax` that is not a valid MPT amount. Cashing it could deliver an amount that is not valid.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `CheckCash`

#### 3.1.1. Failure Conditions

Adds to parent [§2.8.3](../README.md#283-failure-conditions), before the asset of `Amount` or `DeliverMin` is compared with the asset of `SendMax`:

- `SendMax` of the `Check` is an MPT amount that is negative, has a non-zero exponent, or is larger than `0x7FFFFFFFFFFFFFFF`. (`tefBAD_LEDGER`)

When the amendment is not enabled, `SendMax` is not checked.

## 4. Rationale

A valid MPT amount is a non-negative integer that is not larger than the maximum MPT amount. The result is `tefBAD_LEDGER` because such a `Check` shows that the ledger has an entry that is not valid.

## 5. Security Considerations

The check stops a `Check` with a `SendMax` that is not valid from moving an MPT amount that is not valid.
