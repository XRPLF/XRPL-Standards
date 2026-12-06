<pre>
  xls: 85.5
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-06
</pre>

# 85.5 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the owner reserve of an `Escrow`, and of the trust line or `MPToken` that `EscrowFinish` or `EscrowCancel` creates. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) is the full specification. This patch lists the parts of [XLS-85](../README.md) that the amendment changes.

## 2. Motivation

An escrow costs its source one owner reserve, and a token escrow can create a trust line or `MPToken` for the account that receives the value. XLS-68 lets a sponsor pay these reserves. The escrow rules must say which account pays each reserve, and when the reserve of the deleted `Escrow` is released.

## 3. Specification

### 3.1. Ledger Entry: `Escrow`

#### 3.1.1. Fields

The `Escrow` can have the `Sponsor` common field of [XLS-68 §3.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#32-ledger-entries-common-fields). Changes parent [§2.1.2](../README.md#212-fields).

#### 3.1.2. Reserves

If `EscrowCreate` has a reserve sponsor, the sponsor pays the owner reserve of the `Escrow`. Changes parent [§2.1.4](../README.md#214-reserves).

### 3.2. Transaction: `EscrowCreate`

#### 3.2.1. Failure Conditions

The reserve check of parent [§2.5.3.2](../README.md#2532-protocol-level-failures) checks the sponsor's reserve when the transaction has a reserve sponsor. For an XRP escrow, the source must also keep its own reserve after the lock, without the new `Escrow`, because the sponsor pays for that entry. The sponsor never pays the escrowed amount.

### 3.3. Transactions: `EscrowFinish` and `EscrowCancel`

#### 3.3.1. Failure Conditions

When the transaction creates a trust line or `MPToken` (parent [§2.6.3.2](../README.md#2632-protocol-level-failures) checks 4 and 5, [§2.7.3.2](../README.md#2732-protocol-level-failures) checks 3 and 4), the reserve check uses the transaction's reserve sponsor if it has one. A sponsor pays only for entries that the account submitting the transaction owns. This is always true here, because only the receiving account can make the transaction create its holding.

#### 3.3.2. State Changes

The new trust line or `MPToken` records the sponsor, as [XLS-68 §3.6.4.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes) specifies. Changes parent [§2.6.4](../README.md#264-state-changes) item 1 and [§2.7.4](../README.md#274-state-changes) item 1.

For `EscrowFinish`, `Sponsor` also releases the `Escrow` reserve before the delivery. [XLS-85.6](../85.6-fix-cleanup-3_4_0/README.md) §3.1 specifies this rule, which `fixCleanup3_4_0` also enables.

## 4. Rationale

XLS-85 does not change how reserves are paid. [XLS-68 §3.2.3.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types) specifies sponsored reserves for each ledger entry type it allows. This patch records only the escrow parts, so that the XLS-85 parent stays complete.

## 5. Security Considerations

A sponsor pays only reserves, not the escrowed value, so a sponsored source cannot lock more than its own balance. See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations) for the security considerations of sponsored reserves.
