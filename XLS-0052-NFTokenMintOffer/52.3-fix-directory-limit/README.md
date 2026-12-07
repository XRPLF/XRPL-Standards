<pre>
  xls: 52.3
  title: NFTokenMint Offer Directory Page Limit
  description: Removes the page limit of the owner directory and of the sell offer directory for NFTokenMint with an offer
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Bronek Kozicki (@Bronek)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/147
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 52.3 NFTokenMint Offer Directory Page Limit

## 1. Abstract

Before the `fixDirectoryLimit` amendment, a directory has at most 262,144 pages, and adding an entry to a full directory fails with `tecDIR_FULL`. With the amendment, the only limit is the 64-bit page index. For `NFTokenMint` with an offer, this applies to the owner directory of `Account` and to the sell offer directory of the new NFT. The same change applies to `NFTokenCreateOffer`, see [XLS-20.9 §3.1.1.1](../../XLS-0020-non-fungible-tokens/20.9-fix-directory-limit/README.md#3111-protocol-level-failures).

## 2. Motivation

An account that owns many entries can reach the page limit of its owner directory. Then it cannot mint an NFT with an offer, even if it has the reserve.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This changes check 10 of parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures):

10. The owner directory of `Account`, or the sell offer directory of the new NFT, cannot take another page. Before `fixDirectoryLimit`, a directory that has 262,144 pages cannot take another page. With `fixDirectoryLimit`, a directory cannot take another page only when the page index would overflow. (`tecDIR_FULL`)

## 4. Rationale

The amendment changes a limit that applies to all directories. This patch states its effect on `NFTokenMint` with an offer.

## 5. Security Considerations

Without a page limit, the number of entries in an owner directory is limited by the reserve of the owner.
