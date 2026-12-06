<pre>
  xls: 47.5
  title: Price Data Array Element Check
  description: Rejects a PriceDataSeries entry that is not a PriceData object
  implementation: https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/129
  created: 2026-12-06
  updated: 2026-12-06
</pre>

# 47.5 Price Data Array Element Check

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, a transaction fails with `temMALFORMED` if an entry of an array field is not the inner object that the array declares. For [XLS-47](../README.md), each entry of `PriceDataSeries` in an `OracleSet` transaction must be a `PriceData` object.

## 2. Motivation

The binary format lets an array hold any inner object. The `OracleSet` transactor reads only the `BaseAsset`, `QuoteAsset`, `AssetPrice`, and `Scale` fields of each entry, and does not check the name of the entry. Without this amendment, the transaction engine accepts an entry with a different name that has those fields. The local checks of a server already reject such a transaction, so the result can depend on the path by which the transaction reaches the ledger.

The check applies to every array field of every transaction. This patch describes only its effect on the transactions in XLS-47.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `OracleSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Changes check 3 of [XLS-47 §3.3.3.1](../README.md#3331-data-verification):

- With `fixCleanup3_5_0`: an entry of `PriceDataSeries` is not a `PriceData` object. (`temMALFORMED`)
- Without `fixCleanup3_5_0`: the transaction engine does not check the name of an entry. The local checks of a server reject the transaction before it is relayed.

The check runs with the common transaction checks, after the flag check and before the checks of the `OracleSet` transaction.

On create without `fixPriceOracleOrder` ([XLS-47.2](../47.2-fix-price-oracle-order/README.md)), `OracleSet` copies the transaction array to the object, so an entry with a different name can be stored in the object. With `fixPriceOracleOrder`, or on update, `OracleSet` builds new `PriceData` entries, so the object stores only `PriceData` entries.

`OracleDelete` has no array fields, so this check does not change it.

## 4. Rationale

The check uses the element field that each array field declares in the protocol definitions. `PriceDataSeries` declares `PriceData`. [XLS-70.8 §3](../../XLS-0070-credentials/70.8-fix-cleanup-3_5_0/README.md#3-specification) states the same check for the credential arrays of `DepositPreauth`.

## 5. Security Considerations

The change only rejects transactions that the local checks of a server already reject. It does not change any ledger state.
