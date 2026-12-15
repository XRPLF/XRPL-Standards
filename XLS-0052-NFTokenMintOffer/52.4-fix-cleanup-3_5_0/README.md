<pre>
  xls: 52.4
  title: NFTokenMint Offer LP Token Authorization
  description: Adds AMM pool asset authorization to the trust-line authorization check of NFTokenMint with an offer
  implementation: https://github.com/XRPLF/rippled/commit/9660c6069ac303f9cc7797c9cbdfc55d2e83fc59
  author: Chenna Keshava B S <ckeshavabs@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 52.4 NFTokenMint Offer LP Token Authorization

## 1. Abstract

With the `fixCleanup3_5_0` amendment, the authorization check of [XLS-52.2](../52.2-fix-enforce-nftoken-trustline-v2/README.md) also checks that `Account` is authorized for both pool assets when the `Amount` is the LP token of an AMM. The same change applies to `NFTokenCreateOffer`, see [XLS-20.12 §3.1.1.1](../../XLS-0020-non-fungible-tokens/20.12-fix-cleanup-3_5_0/README.md#3111-protocol-level-failures).

## 2. Motivation

An account that is not authorized for a pool asset must not hold the LP token of that pool, because the LP token is a claim on the pool assets. Before the amendment, `NFTokenMint` can create a sell offer that pays LP tokens to such an account.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This extends the authorization check of [XLS-52.2](../52.2-fix-enforce-nftoken-trustline-v2/README.md), which runs after check 8 of parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures). It applies only with `fixEnforceNFTokenTrustlineV2`, because only that amendment calls the authorization check. It does not run if `Account` is the issuer of the `Amount`, because the XLS-52.2 check returns success first.

With `fixCleanup3_5_0`, after the trust-line checks of XLS-52.2, the checks below apply if the issuer of the `Amount` is an AMM account and the `Amount` is the LP token of that AMM. They run for the `Asset` of the AMM first and then for `Asset2`. The first failure is the result. For each pool asset, the checks use the weak authorization check of `AMMDeposit` (see [XLS-30 §3.6.4.2](../../XLS-0030-automated-market-maker/README.md#3642-protocol-level-failures) check 4).

If the AMM ledger entry of the issuer does not exist, the result is `tecINTERNAL`. This cannot happen in a consistent ledger.

**XRP pool asset:** no check applies.

**IOU pool asset:**

1. The issuer of the pool asset does not exist. (`tecNO_ISSUER`)
2. `Account` is not the issuer of the pool asset, the issuer has `lsfRequireAuth`, and `Account` has no trust line for the pool asset. (`tecNO_LINE`)
3. `Account` is not the issuer of the pool asset, the issuer has `lsfRequireAuth`, and the trust line of `Account` is not authorized by the issuer. (`tecNO_AUTH`) With `fixCleanup3_4_0`, this check does not apply if `Account` is a pseudo-account. A pseudo-account cannot submit `NFTokenMint`, so this exemption cannot apply to `Account`.

**MPT pool asset:** `AMMCreate` accepts an MPT pool asset only with `MPTokensV2`. `MPTokensV2` is `Supported::No` in rippled 3.5.0, so no AMM has an MPT pool asset, and these checks cannot run in 3.5.0. They apply when `MPTokensV2` is supported and enabled. They run in this order:

1. The `MPTokenIssuance` of the pool asset does not exist. (`tecOBJECT_NOT_FOUND`)
2. `Account` is the issuer of the `MPTokenIssuance`: the check passes.
3. `fixCleanup3_3_0`, and `SingleAssetVault` or `MPTokensV2` is enabled, and `Account` is a pseudo-account: the check passes. Without `fixCleanup3_3_0`, this exemption runs after check 5 and before check 6, so checks 1, 4 and 5 can still fail a pseudo-account. A pseudo-account cannot submit `NFTokenMint`, so it cannot apply to `Account`.
4. `SingleAssetVault`: the issuer of the `MPTokenIssuance` is a vault pseudo-account. The check repeats for the asset of the vault, with the same `AuthType` and a maximum depth of 5. If the vault asset is an MPT, checks 1 to 6 apply to it. If the vault asset is an IOU, only the `tecNO_LINE` and `tecNO_AUTH` checks of the IOU list apply, not `tecNO_ISSUER`. Internal errors: `tecINTERNAL` at the maximum depth, `tefINTERNAL` if the issuer account or the vault is missing.
5. The `MPTokenIssuance` has a `DomainID`, and the domain check fails. The domain check is: the `PermissionedDomain` does not exist (`tecOBJECT_NOT_FOUND`); `Account` has no accepted and unexpired credential that the domain accepts, and at least one credential of `Account` that the domain accepts has expired (`tecEXPIRED`); `Account` has no accepted and unexpired credential that the domain accepts, and none has expired (`tecNO_AUTH`). If the domain check passes, the check passes. If it fails and `Account` has an `MPToken` for the issuance, the failure is ignored and the check continues. If it fails and `Account` has no `MPToken`, the failure is the result.
6. The `MPTokenIssuance` has `lsfMPTRequireAuth`, and `Account` has no `MPToken` or its `MPToken` does not have `lsfMPTAuthorized`. (`tecNO_AUTH`)

For an MPT, the weak check does not fail only because `Account` has no `MPToken`.

## 4. Rationale

The LP token check uses the same authorization rule as `AMMDeposit`, so that an NFT sale cannot give an account LP tokens that it cannot get from the AMM.

## 5. Security Considerations

The amendment closes a path by which an account that is not authorized for a pool asset can hold a claim on that asset.
