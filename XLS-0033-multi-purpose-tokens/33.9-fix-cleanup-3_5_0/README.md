<pre>
  xls: 33.9
  title: MPT Transfer Fee Arithmetic and Invariants
  description: Computes MPT transfer fees in exact integer arithmetic and adds invariants for issuance flags and MPToken deletion
  implementation: https://github.com/XRPLF/rippled/pull/8302, https://github.com/XRPLF/rippled/pull/8152, https://github.com/XRPLF/rippled/pull/8209
  author: Chenna Keshava B S <ckeshavabs@ripple.com>, Timur Yalymov (@tyalymov), Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 33.9 MPT Transfer Fee Arithmetic and Invariants

## 1. Abstract

The `fixCleanup3_5_0` amendment makes three changes to MPTs:

- **Transfer fee arithmetic.** A direct MPT `Payment` between two holders computes the transfer fee in exact integer arithmetic. The amount the sender pays is rounded up. The amount a partial payment delivers is rounded down, and the payment fails if that amount is zero.
- **Issuance flags invariant.** A new invariant: no transaction clears a flag of an existing `MPTokenIssuance` other than `lsfMPTLocked`.
- **`MPToken` deletion invariant.** A new invariant: no transaction deletes an `MPToken` that has a non-zero `MPTAmount`.

This patch changes the parent [XLS-33](../README.md) §3.1.2.6 `TransferFee`, §3.1.8 and §3.2.7 Invariants, and §3.6.3.2 and §3.6.4 of `Payment` only. All other parent behavior is unchanged.

## 2. Motivation

Under `MPTokensV1`, the payment computes the cost with `STAmount` multiplication and division. These operations round to the nearest value, so a sender could pay more than `SendMax`, and they can overflow for an amount near `0x7FFF'FFFF'FFFF'FFFF`. MPT amounts are integers, so the fee can be computed exactly.

The flags of an issuance are set once. Code that reads `lsfMPTCanTransfer` or another capability flag assumes that it does not go away. The invariant makes sure that no transaction breaks this assumption.

An `MPToken` with a non-zero balance holds part of `OutstandingAmount`. If it is deleted, that amount is lost, and the balance invariant can no longer find the holder.

## 3. Specification

### 3.1. Transaction: `Payment`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Transfer Fee

This changes parent [§3.1.2.6](../README.md#3126-transferfee) and [§3.6.4](../README.md#364-state-changes) item 4, for a direct MPT payment in which neither the sender nor the destination is the issuer. Let `rate` be `1,000,000,000 + 10,000 × TransferFee`, and `maxSend` be `SendMax`, or `Amount` if `SendMax` is absent.

- `MPTokensV1`:
  1. The cost is `Amount × rate / 1,000,000,000`, rounded to the nearest whole value.
  2. If `tfPartialPayment` is set and the cost is greater than `maxSend`, the delivered amount is `maxSend × 1,000,000,000 / rate`, rounded to the nearest whole value.
- `fixCleanup3_5_0`:
  1. The cost is `Amount × rate / 1,000,000,000`, rounded up. If the cost cannot be represented, it is greater than any `maxSend`.
  2. If `tfPartialPayment` is set and the cost is greater than `maxSend`, the delivered amount is `maxSend × 1,000,000,000 / rate`, rounded down.

The sender pays the delivered amount plus the transfer fee on it, rounded up. The same rounding applies to every other MPT transfer that charges the transfer fee, for example a third-party `VaultWithdraw` ([XLS-65.6 §3.3.1](../../XLS-0065-single-asset-vault/65.6-fix-cleanup-3_5_0/README.md#331-transfer-fee)).

#### 3.1.3. Failure Conditions

This adds a condition to parent [§3.6.3.2](../README.md#3632-protocol-level-failures):

12. `fixCleanup3_5_0`: `tfPartialPayment` is set and the delivered amount is 0. (`tecPATH_PARTIAL`)

### 3.2. Ledger Entry: `MPTokenIssuance`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Invariants

This adds an invariant to parent [§3.1.8](../README.md#318-invariants):

9. `fixCleanup3_5_0`: if an `MPTokenIssuance` exists before and after the transaction, every flag set before the transaction, other than `lsfMPTLocked`, is also set after it.

### 3.3. Ledger Entry: `MPToken`

#### 3.3.1. Fields

No fields are added or removed.

#### 3.3.2. Invariants

This adds an invariant to parent [§3.2.7](../README.md#327-invariants):

7. `fixCleanup3_5_0`: no transaction deletes an `MPToken` that has a non-zero `MPTAmount`.

Under `ConfidentialTransfer`, a related invariant prevents the deletion of an `MPToken` that holds confidential balances while the issuance has a non-zero `ConfidentialOutstandingAmount` ([XLS-96 §3.5.6](../../XLS-0096-confidential-mpt/README.md#356-invariants)). Before `fixCleanup3_5_0`, that invariant also rejects the deletion of an `MPToken` that had a non-zero `MPTAmount` before the transaction, whenever the issuance has a non-zero `ConfidentialOutstandingAmount`. With `fixCleanup3_5_0`, it checks only the confidential balances, and the new invariant above checks `MPTAmount`.

## 4. Rationale

Rounding the cost up and the delivered amount down makes sure that the sender never pays more than `SendMax` and the issuer always receives the full fee. Ordinary IOU payments round in the same direction.

Under `ConfidentialTransfer`, a transaction that empties an `MPToken` and then deletes it, such as an `AMMWithdraw` of a whole pool, failed when another holder of the same MPT held a confidential balance. The two holders are not related. Moving the balance check to its own invariant removes this false failure.

## 5. Security Considerations

The exact arithmetic removes an overflow on large MPT amounts and a case in which a sender paid more than `SendMax`. The invariants are checks on the result of a transaction. They do not change a valid transaction, and they stop a defect that clears a capability flag or deletes a funded `MPToken`.
