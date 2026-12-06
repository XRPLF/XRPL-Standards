<pre>
  xls: 47.2
  title: Price Oracle Creation Order
  description: Makes OracleSet store the PriceDataSeries of a new PriceOracle sorted by token pair
  implementation: https://github.com/XRPLF/rippled/pull/5485
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/129
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 47.2 Price Oracle Creation Order

## 1. Abstract

Under the `fixPriceOracleOrder` amendment, `OracleSet` sorts the `PriceDataSeries` of a new `PriceOracle` by token pair. Without this amendment, `OracleSet` copies the array to a new object in the order of the transaction. An update always sorts the array, so the order changes on the first update.

## 2. Motivation

An update builds the `PriceDataSeries` from a map keyed by token pair, so the update result is sorted. A new object kept the transaction order. Thus the first update of an object changed the order of its token pairs, even when the update did not add or delete a pair. A client that reads the array by index got different results before and after that update.

## 3. Specification

### 3.1. Ledger Entry: `PriceOracle`

#### 3.1.1. Fields

No fields are added or removed.

The `PriceDataSeries` field of an object that `OracleSet` created without `fixPriceOracleOrder`, and that no `OracleSet` has updated since, can be in transaction order and not sorted ([XLS-47 §3.2.2.1](../README.md#3221-pricedataseries)).

### 3.2. Transaction: `OracleSet`

#### 3.2.1. State Changes

Replaces [XLS-47 §3.3.4](../README.md#334-state-changes) step 4:

- Without `fixPriceOracleOrder`: on create, the `PriceDataSeries` of the transaction is copied to the object in the transaction order.
- With `fixPriceOracleOrder`: on create, each `PriceData` of the transaction is copied to the object with `BaseAsset`, `QuoteAsset`, `AssetPrice`, and `Scale` (if present). The array is sorted in ascending order of the 160-bit `BaseAsset` value, then of the 160-bit `QuoteAsset` value. This is the same order that an update uses (§3.3.4 step 5.5).

The amendment does not change the failure conditions.

## 4. Rationale

The fix uses the order that the update already uses. Existing objects get this order on their next update, so the fix does not need to change existing objects.

## 5. Security Considerations

The fix changes only the order of the array. It does not change the data in the array, the reserve, or the checks. A client must not depend on the order of `PriceDataSeries` of an object that was created before the amendment and not updated since.
