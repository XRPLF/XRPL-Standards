<pre>
  xls: 20.4
  title: NFTokenPage Link Repair
  description: Keeps the last NFTokenPage of an owner, adds two page-link invariants, and adds the LedgerStateFix transaction to repair page links
  implementation: https://github.com/XRPLF/rippled/pull/4945
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.4 NFTokenPage Link Repair

## 1. Abstract

The `fixNFTokenPageLinks` amendment makes three changes:

1. When an `NFToken` is removed and the last `NFTokenPage` of the owner becomes empty, the tokens of the previous page move into the last page, and the previous page is deleted. The last page is not deleted while the owner holds any `NFToken`.
2. Two `NFTokenPage` invariants are added.
3. The `LedgerStateFix` transaction is added. Any account can submit it to repair the page links of an owner.

## 2. Motivation

Before the amendment, removing the last token from the last page of an owner deletes that page and leaves the previous page without a `NextPageMin` link. The previous page then has an ID that is not the last page ID. Later page lookups and the `account_objects` and `account_nft` RPCs under-report the NFTs of the owner. Ledgers can already hold directories with broken links, so a transaction is needed to repair them.

## 3. Specification

### 3.1. Ledger Entry: `NFTokenPage`

No fields are added or removed.

#### 3.1.1. Deletion

This changes parent [§3.1.5 Deletion](../README.md#315-deletion) and [Appendix D.4](../README.md#d4-removing-an-nftoken-object). With the amendment, when the removal of an `NFToken` empties the last page of the owner (the page whose low 96 bits are all 1) and the page has a `PreviousPageMin`:

1. The `NFTokens` of the previous page move to the last page.
2. The `PreviousPageMin` of the last page becomes the `PreviousPageMin` of the previous page, or is removed if the previous page has none. The `NextPageMin` of that new previous page, if any, becomes the last page ID.
3. The previous page is deleted, and the owner count of the owner decreases by one.

Before the amendment, the empty last page is deleted as described in Appendix D.4.

#### 3.1.2. Invariants

This adds two invariants to parent [§3.1.6 Invariants](../README.md#316-invariants):

10. `fixNFTokenPageLinks`: A transaction does not delete a last page (low 96 bits all 1) that has a `PreviousPageMin`.
11. `fixNFTokenPageLinks`: A page that is not the last page and has a `NextPageMin` before the transaction still has a `NextPageMin` after it, unless the page is deleted.

### 3.2. Transaction: `LedgerStateFix`

`LedgerStateFix` repairs a ledger state error. It is enabled by `fixNFTokenPageLinks`. The `LedgerFixType` field selects the repair. This patch specifies `LedgerFixType` 1, which repairs the `NFTokenPage` links of an owner. `LedgerFixType` 2 (`fixCleanup3_2_0`) repairs a book directory `ExchangeRate` and is not part of this specification.

#### 3.2.1. Fields

| Field Name      | Required    | JSON Type | Internal Type | Default Value    | Description                                                                        |
| --------------- | ----------- | --------- | ------------- | ---------------- | ---------------------------------------------------------------------------------- |
| TransactionType | Yes         | string    | UINT16        | `LedgerStateFix` | Identifies this as a `LedgerStateFix` transaction. The integer value is `53`.      |
| LedgerFixType   | Yes         | number    | UINT16        | N/A              | The repair to do. `1` repairs `NFTokenPage` links.                                 |
| Owner           | Conditional | string    | ACCOUNT       | N/A              | The account whose `NFTokenPage` links to repair. Required if `LedgerFixType` is 1. |
| BookDirectory   | Conditional | string    | UINT256       | N/A              | Used only by `LedgerFixType` 2. Not allowed if `LedgerFixType` is 1.               |

#### 3.2.2. Transaction Fee

**Fee Structure:** Custom

The fee is one owner reserve increment, the same as the fee of `AccountDelete`.

#### 3.2.3. Failure Conditions

##### 3.2.3.1. Data Verification

1. `LedgerFixType` is not a known value. (`tefINVALID_LEDGER_FIX_TYPE`)
2. `LedgerFixType` is 1 and `Owner` is absent. (`temINVALID`)
3. `LedgerFixType` is 1 and `BookDirectory` is present. (`temINVALID`)

##### 3.2.3.2. Protocol-Level Failures

1. The `Owner` account does not exist. (`tecOBJECT_NOT_FOUND`)
2. The page links of the `Owner` need no repair. (`tecFAILED_PROCESSING`)

#### 3.2.4. State Changes

If `LedgerFixType` is 1, the transaction walks the pages of the `Owner` from the lowest page ID to the last page ID:

1. If the owner has only one page and it has the last page ID, its `PreviousPageMin` and `NextPageMin` are removed, if present.
2. The `PreviousPageMin` of the first page is removed, if present.
3. For each pair of adjacent pages, the `NextPageMin` of the lower page is set to the ID of the higher page, and the `PreviousPageMin` of the higher page is set to the ID of the lower page.
4. If the highest page does not have the last page ID, its tokens and its `PreviousPageMin` move to a new page with the last page ID. The old page is deleted, and the `NextPageMin` of the previous page is set to the last page ID. The owner count does not change.
5. The `NextPageMin` of the last page is removed, if present.

#### 3.2.5. Example JSON

```json
{
  "TransactionType": "LedgerStateFix",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "LedgerFixType": 1,
  "Owner": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "Fee": "2000000"
}
```

## 4. Rationale

The page changes stop new link errors. `LedgerStateFix` repairs the errors that are already on the ledger. Any account can submit it because the repair only restores the links that the page IDs already define. The fee of one owner reserve increment makes it expensive to submit many repairs that are not needed.

## 5. Security Considerations

`LedgerStateFix` does not move an `NFToken` to a different owner and does not change an owner count. It fails with `tecFAILED_PROCESSING` when no repair is needed, so it cannot be used to change a correct directory.
