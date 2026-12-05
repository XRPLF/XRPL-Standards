<pre>
  xls: 30.5
  title: Reduced AMM Offers
  description: Uses strict rounding when a multi-path AMM offer is reduced by its input
  implementation: https://github.com/XRPLF/rippled/pull/5032
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 30.5 Reduced AMM Offers

## 1. Abstract

Under the `fixReducedOffersV2` amendment, when the payment engine reduces a multi-path AMM offer to fit a limit on its input, it rounds the output strictly, so that the reduced offer's quality is not better than the original offer. This patch changes the parent [XLS-30](../README.md) `Payment` rules. All other parent behavior is unchanged.

## 2. Motivation

A multi-path AMM offer acts as an order book offer with a fixed quality. The old reduction could round the output so that the reduced offer had a better quality than the original. The same amendment fixes this for order book offers.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `Payment`

#### 3.1.1. State Changes

Adds to the multiple-path rule in parent [§3.8.5](../README.md#385-state-changes): when an AMM offer is reduced so that its input fits a limit, the output is computed at the offer quality and rounded so that the quality does not improve. When the amendment is not enabled, the output is computed without that strict rounding.

A single-path AMM offer is reduced with the swap formulas, so this amendment does not change it.

## 4. Rationale

The rule is the same for multi-path AMM offers and for order book offers, because the payment engine handles them in the same way.

## 5. Security Considerations

A reduced offer that has a better quality than the original can make the payment engine pick it in error and can block the order book. Strict rounding prevents this.
