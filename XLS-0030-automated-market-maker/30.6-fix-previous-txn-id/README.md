<pre>
  xls: 30.6
  title: AMM PreviousTxnID
  description: Adds the PreviousTxnID and PreviousTxnLgrSeq fields to the AMM ledger entry
  implementation: https://github.com/XRPLF/rippled/pull/4751
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 30.6 AMM PreviousTxnID

## 1. Abstract

Under the `fixPreviousTxnID` amendment, the `AMM` ledger entry gets the `PreviousTxnID` and `PreviousTxnLgrSeq` fields. A transaction that changes the entry sets them. This patch changes the parent [XLS-30](../README.md) `AMM` ledger entry. All other parent behavior is unchanged.

## 2. Motivation

Most ledger entries record the last transaction that changed them. The `AMM` entry did not, so a client could not find the transaction history of an AMM from the entry.

## 3. Specification

### 3.1. Ledger Entry: `AMM`

#### 3.1.1. Fields

Adds two fields to the field table in parent [§3.3.2](../README.md#332-fields):

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                         |
| ----------------- | -------- | -------- | ------------- | ------------- | ----------------------------------------------------------------------------------- |
| PreviousTxnID     | No       | No       | HASH256       | N/A           | The hash of the transaction that last changed this entry.                           |
| PreviousTxnLgrSeq | No       | No       | UINT32        | N/A           | The sequence of the ledger that holds the transaction that last changed this entry. |

The fields are set the next time a transaction changes the entry. An `AMM` entry that no transaction has changed since the amendment does not have them.

When the amendment is not enabled, the fields are not set.

## 4. Rationale

The fields are optional so that existing entries stay valid.

## 5. Security Considerations

The fields are metadata. They do not change the AMM's balances or rules.
