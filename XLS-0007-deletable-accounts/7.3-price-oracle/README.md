<pre>
  xls: 7.3
  title: Price Oracles on XRP Ledger
  description: On-chain PriceOracle object to bridge blockchain and external world data for decentralized applications
  implementation: https://github.com/XRPLF/rippled/pull/4789
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/129
  created: 2023-08-18
  updated: 2026-12-06
</pre>

# 7.3 Price Oracles on XRP Ledger

## 1. Abstract

The `PriceOracle` amendment adds the `Oracle` ledger entry ([XLS-47](../../XLS-0047-PriceOracles/README.md)). XLS-47 holds the full specification. This patch lists the part of [XLS-7](../README.md) that it changes: `AccountDelete` deletes the `Oracle` entries of the account.

## 2. Motivation

An `Oracle` is not an obligation to another account. An account must be able to delete itself while it has an `Oracle`.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds `Oracle` to the types that `AccountDelete` deletes ([XLS-7 §3.1.5](../README.md#315-deletion)).

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: each `Oracle` of the account is deleted. The `OwnerCount` of the account goes down by the reserve count of the `Oracle` (one or two, see [XLS-47 §3.2.4](../../XLS-0047-PriceOracles/README.md#324-reserves)).

## 4. Rationale

See [XLS-47 §3.2.5](../../XLS-0047-PriceOracles/README.md#325-deletion).

## 5. Security Considerations

See [XLS-47 §5](../../XLS-0047-PriceOracles/README.md#5-security-considerations) for the general considerations.

When an account is deleted, its `Oracle` entries no longer exist. A consumer that reads them gets no price from them. For example, `get_aggregate_price` returns `objectNotFound` if none of the listed oracles gives a price. A consumer must handle a provider that stops publishing, whether it stops by `OracleDelete` or by account deletion. A consumer that uses several providers must handle the loss of any one of them.

After deletion, the account address can receive XRP again, and the owner can create a new `Oracle` with the same `OracleDocumentID`. A consumer that identifies a provider only by `Account` and `OracleDocumentID` cannot tell the new entry from the deleted one.
