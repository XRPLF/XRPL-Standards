<pre>
  xls: 40.1
  title: Reject Empty DID Creation
  description: Makes DIDSet fail if it would create a DID object that has no URI, DIDDocument, or Data
  implementation: https://github.com/XRPLF/rippled/pull/4950
  author: Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/100
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 40.1 Reject Empty DID Creation

## 1. Abstract

Under the `fixEmptyDID` amendment, `DIDSet` fails with `tecEMPTY_DID` if it would create a `DID` object that has no `URI`, `DIDDocument`, or `Data` field. Without this amendment, a `DIDSet` transaction that has at least one of these fields, all with empty values (and not all three present), passes preflight and creates a `DID` object with none of the three fields.

## 2. Motivation

A `DID` object with no `URI`, `DIDDocument`, or `Data` holds no information, but it costs an owner reserve. The update path of `DIDSet` already rejects a result with none of these fields. The create path did not.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `DIDSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Adds to [XLS-40 §3.3.3.2](../README.md#3332-protocol-level-failures):

- The `DID` object of `Account` does not exist, and none of `URI`, `DIDDocument`, and `Data` in the transaction has a non-empty value. (`tecEMPTY_DID`)

#### 3.1.2. State Changes

Without `fixEmptyDID`, the case above creates a `DID` object with only `LedgerEntryType`, `Flags`, `Account`, `OwnerNode`, `PreviousTxnID`, and `PreviousTxnLgrSeq`, and increments the `OwnerCount` of `Account` by one ([XLS-40 §3.3.4](../README.md#334-state-changes)). With `fixEmptyDID`, the transaction creates no object.

## 4. Rationale

The check uses the same result code, `tecEMPTY_DID`, as the update path, so that both paths give the same result for the same final state. It is a `tec` code because preflight cannot know whether a `DID` object exists.

## 5. Security Considerations

The change removes a way to create objects that hold no data. It adds no new state.
