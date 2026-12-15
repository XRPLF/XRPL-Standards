<pre>
  xls: 20.12
  title: NFToken LP Token Authorization and Page Walk
  description: Adds AMM pool asset authorization to the NFT trust-line check, and corrects the LedgerStateFix page walk
  implementation: https://github.com/XRPLF/rippled/commit/9660c6069ac303f9cc7797c9cbdfc55d2e83fc59; https://github.com/XRPLF/rippled/commit/b0d74afe2460e89b3c10e8dcd0637b5e8c368dc9
  author: Zhiyuan Wang (@Kassaking7), Chenna Keshava B S <ckeshavabs@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 20.12 NFToken LP Token Authorization and Page Walk

## 1. Abstract

The `fixCleanup3_5_0` amendment makes two changes:

- **LP token authorization.** The authorization check of [XLS-20.8](../20.8-fix-enforce-nftoken-trustline-v2/README.md) also checks that the account is authorized for both pool assets when the IOU is the LP token of an AMM.
- **Page walk.** The `LedgerStateFix` page-link repair of [XLS-20.4](../20.4-fix-nftoken-page-links/README.md) finds the next page from the current page ID, not from the ID after it.

## 2. Motivation

An account that is not authorized for a pool asset must not hold the LP token of that pool, because the LP token is a claim on the pool assets. Before the amendment, an NFT sale can pay LP tokens to such an account.

The `LedgerStateFix` repair searches for the next page with a key strictly greater than the start key. Before the amendment, it starts the search at the current page ID plus one, so it does not examine a page whose ID is exactly one more than the current page ID.

## 3. Specification

### 3.1. Transaction: `NFTokenAcceptOffer`

No fields are added or removed. The same change applies to `NFTokenCreateOffer`, and to `NFTokenMint` with an offer.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This extends the authorization check of [XLS-20.8](../20.8-fix-enforce-nftoken-trustline-v2/README.md) §3.1, which `NFTokenCreateOffer`, `NFTokenMint` and `NFTokenAcceptOffer` use. The check applies only with `fixEnforceNFTokenTrustlineV2`, because only that amendment calls the authorization check.

With `fixCleanup3_5_0`, the extra check runs after the trust-line steps of XLS-20.8 §3.1. It runs only if the IOU issuer account exists, the account that is checked is not the IOU issuer (step 2 of XLS-20.8 §3.1 passes the check first), the IOU issuer is an AMM account, and the IOU is the LP token of that AMM. The check tests the pool assets of the AMM in order: first `Asset`, then `Asset2`. A pool asset that is XRP passes. A pool asset passes if the account is its issuer.

The conditions below apply to each pool asset, with the weak authorization check of `AMMDeposit` (see [XLS-30](../../XLS-0030-automated-market-maker/README.md)). The first failure is the result. A missing trust line fails the check only if the IOU issuer has `lsfRequireAuth`. A missing `MPToken` fails the check only under conditions 5 to 8.

1. `fixCleanup3_5_0`: The pool asset is an IOU and its issuer does not exist. (`tecNO_ISSUER`)
2. `fixCleanup3_5_0`: The pool asset is an IOU, its issuer has `lsfRequireAuth`, and the account has no trust line for the pool asset. (`tecNO_LINE`)
3. `fixCleanup3_5_0`: The pool asset is an IOU, its issuer has `lsfRequireAuth`, the trust line of the account for the pool asset is not authorized by the issuer, and the account is not exempt (see below). (`tecNO_AUTH`)
4. `fixCleanup3_5_0`: The pool asset is an MPT and its `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
5. `fixCleanup3_5_0`: The pool asset is an MPT, its `MPTokenIssuance` has a `DomainID`, the account has no `MPToken` for it, and the `PermissionedDomain` of the `DomainID` does not exist. (`tecOBJECT_NOT_FOUND`)
6. `fixCleanup3_5_0`: The pool asset is an MPT, its `MPTokenIssuance` has a `DomainID`, the account has no `MPToken` for it, the `PermissionedDomain` exists, the account has no accepted and unexpired credential that the domain accepts, and at least one credential of the account that the domain accepts has expired (accepted or not). (`tecEXPIRED`)
7. `fixCleanup3_5_0`: The pool asset is an MPT, its `MPTokenIssuance` has a `DomainID`, the account has no `MPToken` for it, the `PermissionedDomain` exists, the account has no accepted and unexpired credential that the domain accepts, and no credential of the account that the domain accepts has expired. (`tecNO_AUTH`)
8. `fixCleanup3_5_0`: The pool asset is an MPT, its `MPTokenIssuance` has `lsfMPTRequireAuth`, the account has no `MPToken` for it or its `MPToken` does not have `lsfMPTAuthorized`, and the domain check of conditions 5 to 7 did not accept the account. (`tecNO_AUTH`)

Exemptions and gates:

- An account with an accepted and unexpired credential that the `DomainID` of the MPT accepts passes the MPT check, even if it has no `MPToken`.
- If the account has an `MPToken`, a failed domain check (conditions 5 to 7) is ignored, and condition 8 decides.
- With `fixCleanup3_4_0`, a pseudo-account is exempt from condition 3. A pseudo-account cannot sign a transaction, so it cannot create or accept an offer, and it cannot be an NFT issuer. The exemption cannot apply to an account that these transactions check.
- With `fixCleanup3_3_0` and at least one of `SingleAssetVault` and `MPTokensV2`, a pseudo-account passes the MPT check before conditions 5 to 8 and before the vault rule below. Without `fixCleanup3_3_0`, such a pseudo-account is exempt only from condition 8, and conditions 4 to 7 and the vault rule can still fail it.
- With `SingleAssetVault`, if the issuer of the MPT is the pseudo-account of a vault, the check also runs for the asset of that vault. For an MPT vault asset, conditions 4 to 8 apply. For an IOU vault asset, only conditions 2 and 3 apply; condition 1 (`tecNO_ISSUER`) does not, because the vault check does not test that the IOU issuer exists. An XRP vault asset passes. A failure there gives the code of that condition. The nesting has a maximum depth of 5; a deeper vault gives `tecINTERNAL`.

If the `AMM` object of the LP token does not exist, the result is `tecINTERNAL`. If the issuer account or the vault of an MPT does not exist, the result is `tefINTERNAL`. These cases cannot occur in a consistent ledger.

Amendment status in rippled 3.5.0 (`features.macro`): `fixEnforceNFTokenTrustlineV2`, `fixCleanup3_5_0`, `fixCleanup3_4_0`, `fixCleanup3_3_0` and `SingleAssetVault` are `Supported::Yes`. `MPTokensV2` is `Supported::No`. `AMMCreate` rejects an MPT pool asset unless `MPTokensV2` is enabled, so no AMM has an MPT pool asset in 3.5.0. Conditions 4 to 8, the MPT exemptions and the vault rule cannot run in 3.5.0. They apply when `MPTokensV2` is supported and enabled. Conditions 1 to 3 can run.

### 3.2. Transaction: `LedgerStateFix`

No fields are added or removed.

#### 3.2.1. State Changes

This changes step 3 of the `LedgerStateFix` state changes in [XLS-20.4](../20.4-fix-nftoken-page-links/README.md). With the amendment, the next page after a page `P` is the first `NFTokenPage` with an ID strictly greater than the ID of `P`. Before the amendment, it is the first `NFTokenPage` with an ID strictly greater than the ID of `P` plus one.

## 4. Rationale

The LP token check uses the same authorization rule as `AMMDeposit`, so that an NFT sale cannot give an account LP tokens that it cannot get from the AMM.

## 5. Security Considerations

The amendment closes a path by which an account that is not authorized for a pool asset can hold a claim on that asset.
