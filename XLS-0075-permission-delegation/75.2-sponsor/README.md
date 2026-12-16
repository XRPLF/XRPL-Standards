<pre>
  xls: 75.2
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-15
</pre>

# 75.2 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor carry the owner reserve of a `Delegate` object, and lets a sponsor pay the fee of a delegated transaction. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. This patch lists the parts of [XLS-75](../README.md) that it changes.

## 2. Motivation

[XLS-68 §3.14.1](./../../XLS-0068-sponsored-fees-and-reserves/README.md#3141-permissioned-delegation) changes the reserve rules of the `Delegate` object and the fee rules of delegated transactions. A reader of XLS-75 must know where those rules are.

## 3. Specification

### 3.1. Ledger Entry: `Delegate`

#### 3.1.1. Fields

The common `Sponsor` field can be present ([XLS-68 §3.2.1](./../../XLS-0068-sponsored-fees-and-reserves/README.md#321-fields)). It names the account that carries the object's reserve (XLS-75 §3.1.2).

#### 3.1.2. Reserves

The `Account` carries the reserve of the object (XLS-75 §3.1.4). With a sponsor, the sponsor carries that reserve in place of the `Account`. `SponsorshipTransfer` can change the sponsor of an existing `Delegate` object ([XLS-68 §3.8](./../../XLS-0068-sponsored-fees-and-reserves/README.md#38-transaction-sponsorshiptransfer)).

#### 3.1.3. Deletion

`DelegateSet` with an empty `Permissions` list, and `AccountDelete` (XLS-75 §3.1.5), release the reserve from the account or sponsor that carries it.

### 3.2. Transaction: `DelegateSet`

#### 3.2.1. State Changes

If the transaction is reserve-sponsored, the new `Delegate` object gets the `Sponsor` field (XLS-75 §3.2.4). The reserve check uses that sponsor ([XLS-68 §3.6.3.3.2](./../../XLS-0068-sponsored-fees-and-reserves/README.md#36332-protocol-level-failures)). `DelegateSet` is one of the transaction types that can be reserve-sponsored ([XLS-68 §3.6.3.4](./../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)), but only when it has no `Delegate` field.

#### 3.2.2. Failure Conditions

`SponsorshipSet` is delegable ([XLS-68 §3.7.1](./../../XLS-0068-sponsored-fees-and-reserves/README.md#371-fields)). `SponsorshipTransfer` is not delegable (XLS-75 §3.2.3.3; [XLS-68 §3.8.5](./../../XLS-0068-sponsored-fees-and-reserves/README.md#385-failure-conditions)).

### 3.3. Transaction: Common Fields

#### 3.3.1. Transaction Fee

The `Delegate` pays the fee of a delegated transaction (XLS-75 §3.3.2). If the transaction is fee-sponsored, the sponsor pays it. The `Sponsorship` object that applies is the one between the sponsor and the `Delegate`, not the one between the sponsor and the `Account`. If that object exists, the sponsor pays the fee from it, even when the transaction has a `SponsorSignature` ([XLS-68 §3.14.1](./../../XLS-0068-sponsored-fees-and-reserves/README.md#3141-permissioned-delegation)).

#### 3.3.2. Failure Conditions

A transaction that has both a `Delegate` field and reserve sponsorship fails with `temINVALID` ([XLS-68 §3.6.3.3.1](./../../XLS-0068-sponsored-fees-and-reserves/README.md#36331-data-verification), item 2). A transaction of a type that cannot be reserve-sponsored fails with `temINVALID_FLAG` if it has reserve sponsorship ([XLS-68 §3.6.3.4](./../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)).

## 4. Rationale

The rules are in [XLS-68](./../../XLS-0068-sponsored-fees-and-reserves/README.md) so that sponsorship has one definition for all the object types that it supports.

## 5. Security Considerations

See [XLS-68 §8](./../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations).
