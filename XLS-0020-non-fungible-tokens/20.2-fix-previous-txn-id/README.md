<pre>
  xls: 20.2
  title: NFToken Offer Directory Threading
  description: Adds PreviousTxnID and PreviousTxnLgrSeq to the buy and sell offer directories of an NFToken
  implementation: https://github.com/XRPLF/rippled/pull/4751
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-15
</pre>

# 20.2 NFToken Offer Directory Threading

## 1. Abstract

With the `fixPreviousTxnID` amendment, each transaction that modifies a `DirectoryNode` sets its `PreviousTxnID` and `PreviousTxnLgrSeq` fields. This includes the buy and sell offer directories of an `NFToken`. Before the amendment, a `DirectoryNode` does not get these fields.

## 2. Motivation

Clients use `PreviousTxnID` and `PreviousTxnLgrSeq` to find the transaction that last changed a ledger entry. Without them, a client cannot follow the history of the offer directories of an `NFToken`.

## 3. Specification

### 3.1. Ledger Entry: `NFTokenOffer`

This changes the offer directories described in parent [§3.2.1 Object Identifier](../README.md#321-object-identifier).

#### 3.1.1. Fields

With the amendment, the buy and sell offer directories of an `NFToken` have these fields after each transaction that creates or modifies them:

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                  |
| ----------------- | -------- | -------- | ------------- | ------------- | ---------------------------------------------------------------------------- |
| PreviousTxnID     | No       | No       | HASH256       | N/A           | The hash of the transaction that most recently modified this directory page. |
| PreviousTxnLgrSeq | No       | No       | UINT32        | N/A           | The sequence of the ledger that holds that transaction.                      |

Both fields are optional in the `DirectoryNode` format, because a directory page that no transaction has modified since the amendment does not have them.

The same fields are set on the owner directory pages of the offer owner. `NFTokenCreateOffer`, and `NFTokenMint` with an offer (see [XLS-52](../../XLS-0052-NFTokenMintOffer/README.md)), add the offer to that directory and to the sell or buy offer directory of the `NFToken`. When an addition creates a directory page, the root page and the former last page also change, so they get these fields too. `NFTokenMint` without an offer does not change a `DirectoryNode`. An `NFTokenPage` has these fields without the amendment.

## 4. Rationale

The amendment applies to all `DirectoryNode` entries. This patch states its effect on the NFT offer directories.

## 5. Security Considerations

The amendment adds only metadata fields. It does not change which transactions succeed.
