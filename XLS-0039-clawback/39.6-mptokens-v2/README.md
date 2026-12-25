<pre>
  xls: 39.6
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-07
</pre>

# 39.6 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment lets an MPT trade on the DEX and in an AMM. [XLS-82](../../XLS-0082-mpt-dex/README.md) is the full specification. For `Clawback`, the amendment changes the invariants of `Clawback` ([XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants), rule 6) and makes the MPT balance invariant fail the transaction.

## 2. Motivation

Without the amendment, some invariants of `Clawback` do not fail the transaction, and no invariant tests the balance change of an MPT `Clawback`. The amendment makes these checks fail the transaction, and adds the MPT checks.

## 3. Specification

### 3.1. Transaction: `Clawback`

#### 3.1.1. Invariants

This changes parent [§3.3.6](../README.md#336-invariants). When `Clawback` succeeds:

1. A change to both a `RippleState` entry and an `MPToken` entry fails the transaction.
2. When exactly one `RippleState` entry or exactly one `MPToken` entry changes and its type does not match the type of `Amount`, the transaction fails. When no entry of either type changes, rules 3 and 4 do not apply.
3. For a trust-line token, when exactly one `RippleState` entry changes, the transaction also fails if `Amount` is zero or negative, if the changed entry is not the trustline between the holder and `Account`, or if the holder's balance increases or is not equal to the rounded result of subtracting the lesser of `Amount` and the balance before the transaction from that balance.
4. For an MPT, when exactly one `MPToken` entry changes, the transaction fails if one of these is true:
   - `Holder` is not present.
   - The changed `MPToken` is not the `MPToken` of `Holder` for the MPT of `Amount`.
   - `Amount` is zero or negative.
   - The `MPTAmount` of that `MPToken` does not decrease by the lesser of `Amount` and the `MPTAmount` before the transaction.

The amendment also makes a violation of the balance invariant fail the transaction ([XLS-33 §3.1.8](../../XLS-0033-multi-purpose-tokens/README.md#318-invariants), rule 2), with or without `fixCleanup3_4_0`.

## 4. Rationale

The transactor checks already give the result in rules 1 to 4. An invariant checker that fails the transaction stops a code error from changing a balance that the transaction does not name.

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
