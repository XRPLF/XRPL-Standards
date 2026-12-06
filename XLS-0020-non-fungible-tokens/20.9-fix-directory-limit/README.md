<pre>
  xls: 20.9
  title: NFToken Offer Directory Page Limit
  description: Removes the page limit of the owner directory and of the buy and sell offer directories of an NFToken
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.9 NFToken Offer Directory Page Limit

## 1. Abstract

Before the `fixDirectoryLimit` amendment, a directory has at most 262,144 pages, and adding an entry to a full directory fails with `tecDIR_FULL`. With the amendment, the only limit is the 64-bit page index. This applies to the owner directory, and to the buy and sell offer directories of an `NFToken`.

## 2. Motivation

The buy and sell offer directories of an `NFToken` have no owner. Any account can add a buy offer. A limit on the number of pages lets a popular NFT reach a state where no account can add an offer.

## 3. Specification

### 3.1. Transaction: `NFTokenCreateOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This changes check 14 of parent [§3.6.4.2 Protocol-Level Failures](../README.md#3642-protocol-level-failures):

14. The owner directory of `Account`, or the buy or sell offer directory of the **`NFToken`**, cannot take another page. Before `fixDirectoryLimit`, a directory that has 262,144 pages cannot take another page. With `fixDirectoryLimit`, a directory cannot take another page only when the page index would overflow. (`tecDIR_FULL`)

The same change applies to `NFTokenMint` when it creates an offer.

## 4. Rationale

The amendment changes a limit that applies to all directories. This patch states its effect on the NFT offer directories.

## 5. Security Considerations

Without a page limit, the number of offers for one `NFToken` is limited by the reserve of each offer owner. `NFTokenBurn` deletes at most 500 offers, so offers can stay after the `NFToken` is burned (see parent [§5.1 Dangling Offers](../README.md#51-dangling-offers)).
