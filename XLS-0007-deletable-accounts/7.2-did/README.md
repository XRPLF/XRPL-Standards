<pre>
  xls: 7.2
  title: Decentralized Identity on XRP Ledger
  description: Implementation of native support for W3C Decentralized Identifiers (DIDs) on XRP Ledger
  implementation: https://github.com/XRPLF/rippled/pull/4636
  author: Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/100
  created: 2023-03-30
  updated: 2026-12-06
</pre>

# 7.2 Decentralized Identity on XRP Ledger

## 1. Abstract

The `DID` amendment adds the `DID` ledger entry ([XLS-40](../../XLS-0040-decentralized-identity/README.md)). XLS-40 holds the full specification. This patch lists the part of [XLS-7](../README.md) that it changes: `AccountDelete` deletes the `DID` of the account.

## 2. Motivation

A `DID` is not an obligation to another account. An account must be able to delete itself while it has a `DID`.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds `DID` to the types that `AccountDelete` deletes ([XLS-7 §3.1.5](../README.md#315-deletion)).

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: the `DID` of the account is deleted, and its owner reserve is released.

#### 3.2.2. Invariants

The `AccountRootsDeletedClean` invariant ([XLS-7 §3.1.6](../README.md#316-invariants)) checks that the `DID` of a deleted account is not in the ledger.

## 4. Rationale

See [XLS-40 §3.2.5](../../XLS-0040-decentralized-identity/README.md#325-deletion).

## 5. Security Considerations

See [XLS-40 §6](../../XLS-0040-decentralized-identity/README.md#6-privacy-and-security-considerations).
