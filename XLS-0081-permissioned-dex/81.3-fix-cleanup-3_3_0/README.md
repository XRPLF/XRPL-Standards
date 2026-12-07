<pre>
  xls: 81.3
  title: Permissioned DEX Domain Book Checks
  description: Checks offer owner membership only in domain order books, and excludes AMM liquidity from domain book quality
  implementation: https://github.com/XRPLF/rippled/pull/6843; https://github.com/XRPLF/rippled/pull/6853
  author: Zhiyuan Wang (@Kassaking7), Bart Thomee (@bthomee)
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 81.3 Permissioned DEX Domain Book Checks

## 1. Abstract

The `fixCleanup3_3_0` amendment makes two changes to how the payment engine uses order books:

- **Domain membership check.** The payment engine checks the domain membership of an offer owner only when it processes a domain order book. A hybrid offer in the open order book is not removed because its owner is no longer a domain member.
- **No AMM in domain quality.** The payment engine does not use AMM liquidity to estimate the quality of a domain order book.

## 2. Motivation

A hybrid offer is also in the open order book, and the open order book has no membership rules. Without this amendment, a transaction that crosses the open order book removes a hybrid offer if the credential of its owner expired, although the offer is valid there.

A domain order book does not use AMM liquidity. Without this amendment, the quality estimate of a domain order book can include the AMM, so the payment engine can rank a strand higher than the quality it delivers.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Deletion

Replaces the scope of the check in [XLS-81](../README.md) §3.1.6:

- Without `fixCleanup3_3_0`: the payment engine checks each offer that has a `DomainID` when it processes the offer, in any order book. In the open order book, it removes a hybrid offer whose owner is no longer a domain member.
- With `fixCleanup3_3_0`: the payment engine checks domain membership only when it processes a domain order book. In the open order book, a hybrid offer is not removed because of domain membership.

### 3.2. Transaction: `Payment`

#### 3.2.1. State Changes

Adds to [XLS-81](../README.md) §3.4.1.1: with `fixCleanup3_3_0`, when the payment engine ranks strands, the quality of a domain order book step does not include AMM liquidity. Without it, the estimate can include AMM liquidity of the same asset pair, but the step does not use it.

This rule also applies to `OfferCreate` with a `DomainID`, which uses the payment engine to cross offers.

## 4. Rationale

The domain rules apply to the domain order book. The open order book of a hybrid offer has the rules of the open DEX.

The quality estimate must use the same liquidity as the step.

## 5. Security Considerations

A hybrid offer whose owner is no longer a domain member can still be crossed in the open order book. It is not used in the domain order book. In a domain transaction, a domain member cannot receive liquidity from the offer of a non-member in a domain order book.
