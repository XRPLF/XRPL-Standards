<pre>
  xls: 33.8
  title: MPT Transfer Fee Arithmetic and Invariants
  description: Computes MPT transfer fees in exact integer arithmetic and adds invariants for issuance flags and MPToken deletion
  implementation: https://github.com/XRPLF/rippled/pull/8302, https://github.com/XRPLF/rippled/pull/8152, https://github.com/XRPLF/rippled/pull/8209
  author: Chenna Keshava B S <ckeshavabs@ripple.com>, Timur Yalymov (@tyalymov), Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-18
</pre>

# 33.8 MPT Transfer Fee Arithmetic and Invariants

## 1. Abstract

The `fixCleanup3_5_0` amendment makes three changes to MPTs:

- **Transfer fee arithmetic.** A direct MPT `Payment` between two holders computes the transfer fee in exact integer arithmetic. The amount the sender pays is rounded up. The amount a partial payment delivers is rounded down, and the payment fails if that amount is zero.
- **Issuance flags invariant.** A new invariant: no transaction clears a flag of an existing `MPTokenIssuance` other than `lsfMPTLocked`.
- **`MPToken` deletion invariant.** A new invariant: no transaction deletes an `MPToken` that has a non-zero `MPTAmount`.

This patch changes the parent [XLS-33](../README.md) §3.1.2.6 `TransferFee`, §3.1.8 and §3.2.7 Invariants, and §3.6.3.2 and §3.6.4 of `Payment` only. All other parent behavior is unchanged.

## 2. Motivation

Under `MPTokensV1`, the payment rounds the cost to the nearest value, so a sender could pay more than `SendMax`, and the computation can overflow for an amount near `0x7FFF'FFFF'FFFF'FFFF`. MPT amounts are integers, so the fee can be computed exactly.

The flags of an issuance are set once. Code that reads `lsfMPTCanTransfer` or another capability flag assumes that it does not go away. The invariant makes sure that no transaction breaks this assumption.

An `MPToken` with a non-zero balance holds part of `OutstandingAmount`. If it is deleted, that amount is lost, and the balance invariant can no longer find the holder.

## 3. Specification

### 3.1. Transaction: `Payment`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Transfer Fee

This changes parent [§3.1.2.6](../README.md#3126-transferfee) and [§3.6.4](../README.md#364-state-changes) item 4, for a direct MPT payment (`MPTokensV2` not enabled) in which neither the sender nor the destination is the issuer. Let `rate` be `1,000,000,000 + 10,000 × TransferFee`, and `maxSend` be `SendMax`, or `Amount` if `SendMax` is absent.

- `MPTokensV1`:
  1. The cost is `Amount × rate / 1,000,000,000`, rounded to the nearest whole value. An exact half rounds to the even value. For example, `Amount` 3 with `TransferFee` 50000 costs 4.
  2. If `tfPartialPayment` is set and the cost is greater than `maxSend`, the delivered amount is `maxSend × 1,000,000,000 / rate`, rounded to the nearest whole value.
- `fixCleanup3_5_0`:
  1. The cost is `Amount × rate / 1,000,000,000`, rounded up. If the cost cannot be represented, it is greater than any `maxSend`.
  2. If `tfPartialPayment` is set and the cost is greater than `maxSend`, the delivered amount is `maxSend × 1,000,000,000 / rate`, rounded down.

With `fixCleanup3_5_0`, the sender pays the delivered amount plus the transfer fee on it, rounded up. Before it, the amount the sender pays is rounded to the nearest whole value.

Under `MPTokensV1`, the delivered amount and the amount the sender pays are each rounded to the nearest whole value on their own, so the sender can pay more than `maxSend`, also for small amounts. For example, with `Amount` 5, `SendMax` 5, `TransferFee` 10000 and `tfPartialPayment`, the cost is 5.5, rounded to 6, which is greater than `maxSend`. The delivered amount is 5 / 1.1 = 4.545, rounded to 5. The sender pays 5 × 1.1 = 5.5, rounded to 6, which is 1 more than `SendMax`. For very large amounts, if neither `SingleAssetVault` nor `LendingProtocol` is enabled, the intermediate result has 16 digits, and the cost can be larger than the formula gives. For example, a partial payment of about 1.2 × 10^17 units with a `TransferFee` of 3 costs 10 units more than `maxSend`. Under `MPTokensV2`, the payment engine handles the payment, and these formulas do not apply (see [XLS-33.9](../33.9-mptokens-v2/README.md)).

#### 3.1.3. Failure Conditions

This adds a condition to parent [§3.6.3.2](../README.md#3632-protocol-level-failures):

14. `fixCleanup3_5_0`: `tfPartialPayment` is set and the delivered amount is 0. (`tecPATH_PARTIAL`)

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

9. `fixCleanup3_5_0`: no transaction deletes an `MPToken` that has a non-zero `MPTAmount`. The `MPTAmount` is checked when the entry is deleted, not at the start of the transaction.

Under `ConfidentialTransfer`, a related invariant prevents the deletion of an `MPToken` that holds confidential balances while the issuance has a non-zero `ConfidentialOutstandingAmount` ([XLS-96 §3.5.6](../../XLS-0096-confidential-mpt/README.md#356-invariants)). With `fixCleanup3_5_0`, it checks only the confidential balances, and the new invariant above checks `MPTAmount`.

This changes parent [§3.2.7](../README.md#327-invariants) invariant 4. With `fixCleanup3_5_0`, the `lsfMPTCanTransfer` check does not apply to `LoanBrokerDelete` ([XLS-66.6 §3.4.3](../../XLS-0066-lending-protocol/66.6-fix-cleanup-3_5_0/README.md#343-invariants)). It also does not apply to the MPT asset of the `Vault` in a `LoanManage` with `tfLoanDefault`, if `fixCleanup3_4_0` is also enabled ([XLS-66.6 §3.5.1](../../XLS-0066-lending-protocol/66.6-fix-cleanup-3_5_0/README.md#351-invariants)).

## 4. Rationale

Rounding the cost up and the delivered amount down makes sure that the sender never pays more than `SendMax` and the issuer always receives the full fee. Ordinary IOU payments round in the same direction.

Under `ConfidentialTransfer`, a transaction that empties an `MPToken` and then deletes it, such as an `AMMWithdraw` of a whole pool, failed when another holder of the same MPT held a confidential balance. The two holders are not related. Moving the balance check to its own invariant removes this false failure.

## 5. Security Considerations

The exact arithmetic removes an overflow on large MPT amounts and a case in which a sender paid more than `SendMax`. The invariants are checks on the result of a transaction. They do not change a valid transaction, and they stop a defect that clears a capability flag or deletes a funded `MPToken`.
