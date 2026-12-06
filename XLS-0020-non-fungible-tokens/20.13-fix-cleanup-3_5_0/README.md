<pre>
  xls: 20.13
  title: NFToken LP Token Authorization and Page Walk
  description: Adds AMM pool asset authorization to the NFT trust-line check, and corrects the LedgerStateFix page walk
  implementation: https://github.com/XRPLF/rippled/commit/9660c6069ac303f9cc7797c9cbdfc55d2e83fc59; https://github.com/XRPLF/rippled/commit/b0d74afe2460e89b3c10e8dcd0637b5e8c368dc9
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.13 NFToken LP Token Authorization and Page Walk

## 1. Abstract

The `fixCleanup3_5_0` amendment makes two changes:

1. The authorization check of [XLS-20.8](../20.8-fix-enforce-nftoken-trustline-v2/README.md) also checks that the account is authorized for both pool assets when the IOU is the LP token of an AMM.
2. The `LedgerStateFix` page-link repair of [XLS-20.4](../20.4-fix-nftoken-page-links/README.md) finds the next page from the current page ID, not from the ID after it.

## 2. Motivation

An account that is not authorized for a pool asset must not hold the LP token of that pool, because the LP token is a claim on the pool assets. Before the amendment, an NFT sale can pay LP tokens to such an account.

The `LedgerStateFix` repair searches for the next page with a key strictly greater than the start key. Before the amendment, it starts the search at the current page ID plus one, so it does not examine a page whose ID is exactly one more than the current page ID.

## 3. Specification

### 3.1. Transaction: `NFTokenAcceptOffer`

No fields are added or removed. The same change applies to `NFTokenCreateOffer`, and to `NFTokenMint` with an offer.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This extends the authorization check of [XLS-20.8](../20.8-fix-enforce-nftoken-trustline-v2/README.md) §3.1, which `NFTokenCreateOffer`, `NFTokenMint` and `NFTokenAcceptOffer` use. With the amendment, after the trust-line checks, if the IOU issuer is an AMM account and the IOU is the LP token of that AMM, the check also fails as follows, for each pool asset that is not XRP:

1. `fixCleanup3_5_0`: The pool asset is an IOU and its issuer does not exist. (`tecNO_ISSUER`)
2. `fixCleanup3_5_0`: The account is not authorized to hold the pool asset, as for `AMMDeposit`. (`tecNO_LINE`, `tecNO_AUTH` or `tecOBJECT_NOT_FOUND`)

This check applies only with `fixEnforceNFTokenTrustlineV2`, because only that amendment calls the authorization check.

### 3.2. Transaction: `LedgerStateFix`

No fields are added or removed.

#### 3.2.1. State Changes

This changes step 3 of the `LedgerStateFix` state changes in [XLS-20.4](../20.4-fix-nftoken-page-links/README.md). With the amendment, the next page after a page `P` is the first `NFTokenPage` with an ID strictly greater than the ID of `P`. Before the amendment, it is the first `NFTokenPage` with an ID strictly greater than the ID of `P` plus one.

## 4. Rationale

The LP token check uses the same authorization rule as `AMMDeposit`, so that an NFT sale cannot give an account LP tokens that it cannot get from the AMM.

## 5. Security Considerations

The amendment closes a path by which an account that is not authorized for a pool asset can hold a claim on that asset.
