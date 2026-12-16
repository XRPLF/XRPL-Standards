<pre>
  xls: 47.2
  title: Price Oracle Document ID Field
  description: Makes OracleSet store OracleDocumentID on the PriceOracle object
  implementation: https://github.com/XRPLF/rippled/pull/5646
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 47.2 Price Oracle Document ID Field

## 1. Abstract

Under the `fixIncludeKeyletFields` amendment, the `PriceOracle` object stores the `OracleDocumentID` that is part of its object ID. `OracleSet` sets the field when it creates an object, and when it updates an object that does not have the field.

## 2. Motivation

The object ID of a `PriceOracle` is a hash of `Owner` and `OracleDocumentID` ([XLS-47 §3.2.1](../README.md#321-object-identifier)). Without this amendment, the object stores `Owner` but not `OracleDocumentID`. A client that reads the object cannot find its `OracleDocumentID`, so it cannot make the `OracleSet`, `OracleDelete`, or `get_aggregate_price` request for that object without other data.

## 3. Specification

### 3.1. Ledger Entry: `PriceOracle`

#### 3.1.1. Fields

Adds one conditional field:

| Field Name       | Constant | Required    | Internal Type | Default Value | Description                                                                                                                                                                    |
| ---------------- | -------- | ----------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| OracleDocumentID | Yes      | Conditional | UINT32        | N/A           | The Oracle Document ID of this object. It is equal to the value in the object ID. Required if `OracleSet` created or updated the object with `fixIncludeKeyletFields` enabled. |

The field is conditional because an object that no `OracleSet` changed after the amendment does not have it. When it is present, it does not change.

### 3.2. Transaction: `OracleSet`

#### 3.2.1. State Changes

Adds to [XLS-47 §3.3.4](../README.md#334-state-changes) (step 6):

- Without `fixIncludeKeyletFields`: `OracleDocumentID` is not set on the object.
- With `fixIncludeKeyletFields`: on create, `OracleDocumentID` is copied from the transaction to the object. On update, if the object does not have `OracleDocumentID`, it is copied from the transaction.

The amendment does not change the failure conditions.

## 4. Rationale

The same amendment adds the fields of the object ID to other ledger entries that did not have them. For an existing object, the update sets the field, so the amendment does not need to change objects that no transaction touches.

## 5. Security Considerations

The field makes `OracleDocumentID` readable from the object. Transactions and requests that name the object already show the value, so the field reveals no new data. An object that no `OracleSet` changed after the amendment does not have the field. Because the object ID includes `OracleDocumentID`, the transaction can only set the correct value.
