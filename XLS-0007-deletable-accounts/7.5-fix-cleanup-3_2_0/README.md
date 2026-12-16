<pre>
  xls: 7.5
  title: Account Deletion Cleanup Fixes
  description: Enforces the AccountRootsDeletedClean invariant, closes an expired channel only after its expiration, and limits the channel expiration sum
  implementation: https://github.com/XRPLF/rippled/pull/4663; https://github.com/XRPLF/rippled/commit/e29dc474b3d3eb10bb9ff3407cc378c71800124b; https://github.com/XRPLF/rippled/pull/7116; https://github.com/XRPLF/rippled/pull/7347
  author: Ed Hennis <ed@ripple.com>, Sergey Kuznetsov <skuznetsov@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 7.5 Account Deletion Cleanup Fixes

## 1. Abstract

The `fixCleanup3_2_0` amendment makes four changes to [XLS-7](../README.md):

- **Deleted-account invariant.** The `AccountRootsDeletedClean` invariant fails the transaction if it finds an error.
- **Channel expiration.** A `PaymentChannelClaim` or `PaymentChannelFund` closes an expired channel only if the close time of the previous ledger is later than the `Expiration` or `CancelAfter` time.
- **`SettleDelay` sum.** The sum of the close time of the previous ledger and `SettleDelay` stops at the largest 32-bit value. This applies when the source closes a channel with `tfClose` in `PaymentChannelClaim`, and to the minimum `Expiration` of `PaymentChannelFund`.
- **Channel result codes.** `PaymentChannelClaim` and `PaymentChannelFund` fail a zero `Channel` with `temMALFORMED`. A claim from the destination with no `Signature`, or with a `PublicKey` that is not the channel key, and a `PaymentChannelFund` `Expiration` that is too early, fail with `tecNO_PERMISSION`. An invalid signature still fails with `temBAD_SIGNATURE`.

## 2. Motivation

Without the amendment, a violation of `AccountRootsDeletedClean` does not fail the transaction. The invariant must fail it.

Without the amendment, a channel closes at the same second as its expiration time. Other time checks in the ledger treat the time as exclusive. The amendment makes the channel checks agree with them.

Without the amendment, a large `SettleDelay` can make the sum go past the largest 32-bit value and wrap to a small number. The channel then gets an `Expiration` in the past.

Without the amendment, a zero `Channel` is not rejected in preflight, and the signature, public key, and `Expiration` failures return `tem` result codes from `doApply`.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

No fields are added or removed.

#### 3.1.1. Invariants

Replaces the last sentence of [XLS-7 §3.1.6](../README.md#316-invariants) rule 3: the invariant fails the transaction if `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol` is enabled. Without any of these amendments, a failed check does not fail the transaction.

### 3.2. Transaction: `PaymentChannelClaim`

#### 3.2.1. Failure Conditions

Adds to [XLS-7 §3.4.3](../README.md#343-failure-conditions):

1. Data verification: `Channel` is zero. (`temMALFORMED`) Without the amendment, this check does not exist.
2. During `doApply`, after the expiration check of [§3.2.2](#322-state-changes) and the check that the sender is the source or the destination, with a `Balance` field:
   1. The sender is the destination and the transaction has no `Signature`. (`tecNO_PERMISSION`) Without the amendment: `temBAD_SIGNATURE`.
   2. The transaction has a `Signature`, and its `PublicKey` is not the `PublicKey` of the channel. (`tecNO_PERMISSION`) Without the amendment: `temBAD_SIGNER`.

#### 3.2.2. State Changes

Replaces the time test in [XLS-7 §3.4.4](../README.md#344-state-changes) rule 4: the channel closes if the close time of the previous ledger is later than its `Expiration` or `CancelAfter` time. Without the amendment, the channel closes if the close time is equal to or later than that time.

Changes [XLS-7 §3.4.4](../README.md#344-state-changes) rule 1: the new `Expiration` is the close time of the previous ledger plus `SettleDelay`, and the sum stops at `4294967295`. Without the amendment, the sum is computed modulo 2^32.

### 3.3. Transaction: `PaymentChannelFund`

#### 3.3.1. Failure Conditions

`Channel` is zero. (`temMALFORMED`) Without the amendment, this check does not exist.

The time test in [XLS-7 §3.5.3.1](../README.md#3531-protocol-level-failures) is the same as in [§3.2.2](#322-state-changes) of this patch.

A `PaymentChannelFund` with an `Expiration` field fails if `Expiration` is less than the minimum expiration. The minimum is the close time of the previous ledger plus `SettleDelay`, or the current `Expiration` of the channel if that is less. With the amendment, the sum stops at `4294967295`, and the result is `tecNO_PERMISSION`. Without the amendment, the sum is computed modulo 2^32, and the result is `temBAD_EXPIRATION`.

## 4. Rationale

These changes are part of a cleanup amendment. They make invalid states fail, align time boundaries with the other time checks in the ledger, and remove an overflow.

## 5. Security Considerations

The invariant change can only make a transaction fail that would leave an invalid ledger state. The channel time change keeps a channel open for one more second at its expiration time. The limit on the sum prevents a `tfClose` from making the channel expire at once.
