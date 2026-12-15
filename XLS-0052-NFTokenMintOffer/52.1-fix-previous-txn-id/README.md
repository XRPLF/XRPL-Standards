<pre>
  xls: 52.1
  title: NFTokenMint Offer Directory Threading
  description: Adds PreviousTxnID and PreviousTxnLgrSeq to the directories that NFTokenMint with an offer creates or modifies
  implementation: https://github.com/XRPLF/rippled/pull/4751
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 52.1 NFTokenMint Offer Directory Threading

## 1. Abstract

With the `fixPreviousTxnID` amendment, each transaction that creates or modifies a `DirectoryNode` sets its `PreviousTxnID` and `PreviousTxnLgrSeq` fields. For `NFTokenMint` with an offer, this includes every page of the sell offer directory of the new NFT and of the owner directory of `Account` that the transaction creates or modifies: the page that holds the offer, the root page, and the former last page when a page is added. Before the amendment, a `DirectoryNode` does not get these fields. The same change applies to the offer directories of `NFTokenCreateOffer`, see [XLS-20.2 §3.1.1](../../XLS-0020-non-fungible-tokens/20.2-fix-previous-txn-id/README.md#311-fields).

## 2. Motivation

Clients use `PreviousTxnID` and `PreviousTxnLgrSeq` to find the transaction that last changed a ledger entry. Without them, a client cannot find the `NFTokenMint` that created the sell offer directory of an NFT.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. State Changes

This changes step 4 of parent [§3.1.4 State Changes](../README.md#314-state-changes). With the amendment, each page of the sell offer directory of the new NFT and of the owner directory of `Account` that the transaction creates or modifies gets these fields, including the root page and the former last page when a page is added:

| Field Name        | Constant | Required    | Internal Type | Default Value | Description                                                                                                                                                                                                                     |
| ----------------- | -------- | ----------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PreviousTxnID     | No       | Conditional | HASH256       | N/A           | The hash of the transaction that most recently modified this directory page. Present if a transaction created or modified the page with `fixPreviousTxnID` enabled. Absent on older pages that no such transaction has touched. |
| PreviousTxnLgrSeq | No       | Conditional | UINT32        | N/A           | The sequence of the ledger that holds that transaction. Present under the same condition as `PreviousTxnID`.                                                                                                                    |

## 4. Rationale

The amendment applies to all `DirectoryNode` entries. This patch states its effect on `NFTokenMint` with an offer.

## 5. Security Considerations

The amendment adds only metadata fields. It does not change which transactions succeed.
