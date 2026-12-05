<pre>
  xls: 7.7
  title: Account Deletion Cleanup Fixes
  description: Enforces the AccountRootsDeletedClean invariant, and closes an expired payment channel only after its expiration time
  author: Scott Schurr <scott@ripple.com>, Nik Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/8
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 7.7 Account Deletion Cleanup Fixes

## 1. Abstract

The `fixCleanup3_2_0` amendment makes two changes to [XLS-7](../README.md):

- The `AccountRootsDeletedClean` invariant fails the transaction if it finds an error.
- A `PaymentChannelClaim` or `PaymentChannelFund` closes an expired channel only if the close time of the previous ledger is later than the `Expiration` or `CancelAfter` time.

## 2. Motivation

Without the amendment, `AccountRootsDeletedClean` only writes a log message when a deleted account leaves objects or a balance in the ledger. The invariant must stop the transaction.

Without the amendment, a channel closes at the same second as its expiration time. Other time checks in the ledger treat the time as exclusive. The amendment makes the channel checks agree with them.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

No fields are added or removed.

#### 3.1.1. Invariants

Replaces the last sentence of XLS-7 §3.1.6 rule 3: the invariant fails the transaction if `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol` is enabled. Without any of these amendments, a failed check only writes a log message, and the transaction is not changed.

### 3.2. Transaction: `PaymentChannelClaim`

#### 3.2.1. State Changes

Replaces the time test in XLS-7 §3.4.4 rule 4: the channel closes if the close time of the previous ledger is later than its `Expiration` or `CancelAfter` time. Without the amendment, the channel closes if the close time is equal to or later than that time.

### 3.3. Transaction: `PaymentChannelFund`

#### 3.3.1. Failure Conditions

The time test in XLS-7 §3.5.3.1 is the same as in §3.2.1 of this patch.

## 4. Rationale

These changes are part of a cleanup amendment. They make invalid states fail, and they align time boundaries with the other time checks in the ledger.

## 5. Security Considerations

The invariant change can only make a transaction fail that would leave an invalid ledger state. The channel change keeps a channel open for one more second at its expiration time.
