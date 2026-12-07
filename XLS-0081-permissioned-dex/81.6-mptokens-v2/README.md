<pre>
  xls: 81.6
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-07
</pre>

# 81.6 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment, specified in [XLS-82](../../XLS-0082-mpt-dex/README.md), makes these changes to the parent [XLS-81](../README.md):

- A domain offer or a hybrid offer can have an MPT in `TakerPays` or `TakerGets`. Without the amendment, an `OfferCreate` with an MPT fails with `temDISABLED`.
- A domain order book can have an MPT side. Its book directory has a different key and different asset fields.
- A `Payment` with a `DomainID` can deliver or send an MPT through the domain order books.

XLS-82 holds the full specification. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged. At rippled 3.5.0, `MPTokensV2` is not supported (`Supported::No`).

## 2. Motivation

Without the amendment, an MPT cannot be traded on the DEX, so it cannot be traded in a permissioned DEX either. See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 3. Specification

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Fields

Changes parent [§3.1.2](../README.md#312-fields): `TakerPays` and `TakerGets` of a domain offer or a hybrid offer can be an MPT amount. The MPT rules for offers are in [XLS-82 §2.9](../../XLS-0082-mpt-dex/README.md#29-transaction-offercreate).

### 3.2. Ledger Entry: `DirectoryNode`

#### 3.2.1. Object Identifier

Changes parent [§3.2.1](../README.md#321-object-identifier): if one side of the order book is an MPT, the first 192 bits of the ID of the first page come from the values in [XLS-82 §2.9.4.1](../../XLS-0082-mpt-dex/README.md#2941-order-book-directory). For a domain order book, the `DomainID` follows them, as it does for a book with no MPT side.

#### 3.2.2. Fields

Changes parent [§3.2.2](../README.md#322-fields): for an MPT side, the directory has `TakerPaysMPT` or `TakerGetsMPT` in place of the currency and issuer fields of that side ([XLS-82 §2.9.4.1](../../XLS-0082-mpt-dex/README.md#2941-order-book-directory)). The `DomainID` rules of parent [§3.2.2.1](../README.md#3221-domainid) do not change.

### 3.3. Transaction: `OfferCreate`

#### 3.3.1. Failure Conditions

Adds to parent [§3.3.4](../README.md#334-failure-conditions) the MPT checks of [XLS-82 §2.9.3](../../XLS-0082-mpt-dex/README.md#293-failure-conditions). They apply to an offer with a `DomainID` in the same way as to an open offer.

### 3.4. Transaction: `Payment`

#### 3.4.1. `DomainID`

Adds to parent [§3.4.1.1](../README.md#3411-domainid): the payment engine processes every `Payment` that delivers an MPT ([XLS-82 §2.10](../../XLS-0082-mpt-dex/README.md#210-transaction-payment)). If the `Payment` has a `DomainID`, each order book step of the payment, also a step with an MPT side, uses the order book of that domain.

## 4. Rationale

An MPT order book follows the same domain rules as an order book of XRP and trust line tokens. The `DomainID` is added to the book key in the same position for all asset types.

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
