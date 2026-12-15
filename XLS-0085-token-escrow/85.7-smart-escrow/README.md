<pre>
  xls: 85.7
  title: Smart Escrows
  description: Custom release conditions for escrows written in WebAssembly (WASM)
  implementation: https://github.com/XRPLF/rippled/pull/8215
  author: Mayukha Vadari (@mvadari), David Fuelling (@sappenin)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/270
  created: 2025-02-25
  updated: 2026-12-15
</pre>

# 85.7 Smart Escrows

## 1. Abstract

The `SmartEscrow` amendment, specified in [XLS-100](../../XLS-0100-smart-escrows/README.md), adds the `Bytecode` and `Data` fields to an `Escrow`. An IOU or MPT escrow can also have a `Bytecode`. The owner count of an `Escrow` with a `Bytecode` is more than 1 ([XLS-100 §3.2.4](../../XLS-0100-smart-escrows/README.md#324-reserves)). This patch lists the parts of the parent [XLS-85](../README.md) that use the owner count of the `Escrow`. XLS-100 holds all other rules.

## 2. Motivation

The parent counts each `Escrow` as one owner entry. It uses that count when `EscrowFinish` or `EscrowCancel` creates a trust line or `MPToken` for the account that gets the value. With a `Bytecode`, the count is larger, and the parent rules must use it.

## 3. Specification

### 3.1. Ledger Entry: `Escrow`

#### 3.1.1. Reserves

This changes parent [§2.1.4](../README.md#214-reserves):

- `TokenEscrow`: the `Escrow` counts as one owner entry of the source account.
- `SmartEscrow`: the `Escrow` counts as the owner count that [XLS-100 §3.2.4](../../XLS-0100-smart-escrows/README.md#324-reserves) gives: 1 with no `Bytecode`, or one for each started 500 bytes of `Bytecode`.

### 3.2. Transaction: `EscrowCreate`

#### 3.2.1. State Changes

This changes parent [§2.5.4](../README.md#254-state-changes) item 5. The source's `OwnerCount` increases by the owner count of the `Escrow`, not by 1 ([XLS-100 §3.4.4](../../XLS-0100-smart-escrows/README.md#344-state-changes)). With a reserve sponsor ([XLS-85.4](../85.4-sponsor/README.md)), the source's `SponsoredOwnerCount` and the sponsor's `SponsoringOwnerCount` also increase by that count.

### 3.3. Transactions: `EscrowFinish` and `EscrowCancel`

#### 3.3.1. Failure Conditions

This changes parent [§2.6.3.2](../README.md#2632-protocol-level-failures) checks 4 and 5, and [§2.7.3.2](../README.md#2732-protocol-level-failures) checks 3 and 4. When the reserve check for the new trust line or `MPToken` counts the `Escrow`, it counts the owner count of the `Escrow`, not 1. Under `fixCleanup3_4_0` ([XLS-85.5](../85.5-fix-cleanup-3_4_0/README.md) §3.1.2), the owner count of the `Escrow` is released before the check.

#### 3.3.2. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 5 and [§2.7.4](../README.md#274-state-changes) item 4. The source's `OwnerCount` decreases by the owner count of the `Escrow`, not by 1 ([XLS-100 §3.5.4](../../XLS-0100-smart-escrows/README.md#354-state-changes)). For a sponsored `Escrow`, the source's `SponsoredOwnerCount` and the sponsor's `SponsoringOwnerCount` also decrease by that count.

## 4. Rationale

See [XLS-100 §3.2.4](../../XLS-0100-smart-escrows/README.md#324-reserves). A `Bytecode` uses ledger space in proportion to its size, so its reserve is also in proportion to its size.

## 5. Security Considerations

See [XLS-100 §5](../../XLS-0100-smart-escrows/README.md#5-security-considerations). The same owner count is added at creation and removed at settlement, so the account's `OwnerCount` stays correct.
