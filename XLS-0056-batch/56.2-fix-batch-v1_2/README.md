<pre>
  xls: 56.2
  title: Batch Inner Transaction Wrapper Check
  description: Rejects a Batch whose RawTransactions array holds an inner transaction in an object other than RawTransaction
  implementation: https://github.com/XRPLF/rippled/commit/19c94c73f4cd93bda5ebb58f88307eaeb37eb2cc
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/162
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 56.2 Batch Inner Transaction Wrapper Check

## 1. Abstract

The `fixBatchV1_2` amendment makes `Batch` reject an inner transaction that is not in a `RawTransaction` object.

This patch changes the parent [XLS-56](../README.md) `Batch` transaction only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

Each entry of the `RawTransactions` array must be a `RawTransaction` object. The local checks at submit and relay time reject an entry of another object type. Without this amendment or `fixCleanup3_5_0`, the transaction engine does not check the type of the entry, so a `Batch` that reaches the ledger without the local checks can apply inner transactions in any object type.

When `fixCleanup3_5_0` is also enabled, its array element check (parent item 5) rejects the entry first with the same result, so this check is not reached.

## 3. Specification

### 3.1. Transaction: `Batch`

#### 3.1.1. Failure Conditions

Add to parent [§2.2.4.1](../README.md#2241-data-verification), as the first check for each inner transaction (item 10.1):

- `BatchV1_1`: The check does not apply.
- `fixBatchV1_2`: The inner transaction is not in a `RawTransaction` object (`temMALFORMED`).

## 4. Rationale

The check makes the transaction engine enforce the same array element rule as the local checks, so the result does not depend on the path by which the `Batch` reached the ledger.

## 5. Security Considerations

The check only rejects `Batch` transactions. It adds no way to apply an inner transaction that was not already possible.
