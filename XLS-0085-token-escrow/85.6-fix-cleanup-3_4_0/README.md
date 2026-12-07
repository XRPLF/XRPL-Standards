<pre>
  xls: 85.6
  title: Escrow Reserve Release and MPT Fee Rounding
  description: Releases the escrow reserve before the settlement creates a holding, and rounds the delivered MPT amount down
  implementation: https://github.com/XRPLF/rippled/pull/8142, https://github.com/XRPLF/rippled/pull/7537, https://github.com/XRPLF/rippled/pull/7889
  author: Denis Angell (@dangell7), Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 85.6 Escrow Reserve Release and MPT Fee Rounding

## 1. Abstract

The `fixCleanup3_4_0` amendment makes three corrections to token escrows:

- `EscrowFinish` and `EscrowCancel` release the owner reserve of the `Escrow` before they create a trust line or `MPToken` for the account that receives the value.
- When an MPT escrow finishes with a transfer fee, the delivered amount is computed in integer arithmetic and rounded down.
- The MPT balance invariant fails the transaction when it finds a violation, and it also checks failed transactions.

This patch changes the parent [XLS-85](../README.md) §2.2.6, §2.6.3, §2.6.4, §2.7.3 and §2.7.4 only. All other parent behavior is unchanged.

## 2. Motivation

The `Escrow` and the new holding can have the same reserve payer: the source, for an escrow to itself or for a cancel, or one sponsor that pays both. Before the amendment, the reserve check for the new holding counted the `Escrow` that the same transaction deletes. An account that could pay for one entry but not two could not finish or cancel its escrow, although the result has one entry.

Before the amendment, the MPT fee was computed with decimal arithmetic. For large amounts, the result could lose precision, and the computation could overflow and fail the transaction.

## 3. Specification

### 3.1. Transactions: `EscrowFinish` and `EscrowCancel`

#### 3.1.1. Fields

No fields are added to or removed from parent [§2.6.1](../README.md#261-fields) or [§2.7.1](../README.md#271-fields).

#### 3.1.2. Failure Conditions

This changes parent [§2.6.3.2](../README.md#2632-protocol-level-failures) checks 4 and 5, and [§2.7.3.2](../README.md#2732-protocol-level-failures) checks 3 and 4:

- `TokenEscrow`: the reserve check for the new trust line or `MPToken` counts the `Escrow`.
- `fixCleanup3_4_0`: the reserve check does not count the `Escrow`. The `Escrow` reserve is released first.

For `EscrowFinish`, the `Sponsor` amendment also enables this rule ([XLS-85.5](../85.5-sponsor/README.md)). For `EscrowCancel`, only `fixCleanup3_4_0` enables it.

#### 3.1.3. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 5 and [§2.7.4](../README.md#274-state-changes) item 4:

- `TokenEscrow`: the source's `OwnerCount` decreases by 1 after the value is delivered or returned.
- `fixCleanup3_4_0`: the source's `OwnerCount` decreases by 1 before the value is delivered or returned.

The final state is the same. Only the reserve check of §3.1.2 changes.

### 3.2. Transaction: `EscrowFinish`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 4.2 for an MPT escrow:

- `TokenEscrow`: the fee is `Amount − Amount / (rate / 1,000,000,000)`, computed in decimal arithmetic with the division rounded up. The delivered amount is `Amount − fee`.
- `fixCleanup3_4_0`: the delivered amount is `floor(Amount × 1,000,000,000 / rate)`, computed in integer arithmetic with a 128-bit intermediate value. The fee is `Amount − delivered amount`.

The IOU rule does not change. For the overflow of the `TokenEscrow` rule, see [XLS-85.7](../85.7-fix-cleanup-3_5_0/README.md).

### 3.3. Ledger Entry: `MPToken`

#### 3.3.1. Fields

No fields are added or removed.

#### 3.3.2. Invariants

This changes parent [§2.2.6](../README.md#226-invariants) invariant 2, the `OutstandingAmount` balance of `MPTAmount` and `LockedAmount`:

- `TokenEscrow`: the `ValidMPTBalanceChanges` invariant checks only a successful transaction, and a violation is only logged.
- `fixCleanup3_4_0`: a violation fails the transaction with `tecINVARIANT_FAILED`. The invariant also checks a transaction that fails with a `tec` code: such a transaction must not change the `MPTAmount` or `LockedAmount` of any `MPToken`. [XLS-33.8 §3.1.3](../../XLS-0033-multi-purpose-tokens/33.8-fix-cleanup-3_4_0/README.md#313-invariants) specifies this change for all MPT transactions.

## 4. Rationale

The source or the sponsor needs the reserve for one entry before and after the transaction. The reserve check must not ask for two.

MPT amounts are integers. Integer arithmetic gives an exact result and cannot overflow.

An escrow moves MPT value between `MPTAmount`, `LockedAmount` and `OutstandingAmount`. An invariant that only logs a violation cannot stop a defect in that accounting. Rounding the delivered amount down gives any fraction of a unit to the fee, so the destination never receives more than the escrowed value net of the fee.

## 5. Security Considerations

The reserve change does not let an account own an entry it cannot pay for, because the `Escrow` is deleted in the same transaction. The rounding change can deliver at most one unit less than the decimal rule for the same amount. Under `fixTokenEscrowV1` ([XLS-85.2](../85.2-fix-token-escrow-v1/README.md)), that unit is part of the fee that is removed from `OutstandingAmount`, so the MPT balance invariant holds.
