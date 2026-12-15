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

This extends the authorization check of [XLS-52.2](../52.2-fix-enforce-nftoken-trustline-v2/README.md), which runs after check 8 of parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures). With the amendment, after the trust-line checks, if the issuer of the `Amount` is an AMM account and the `Amount` is the LP token of that AMM, the checks below also apply. They run for the `Asset` of the AMM first and then for `Asset2`, and the first failure is the result. They apply to each pool asset that is an IOU. They use the weak authorization check of `AMMDeposit` (see [XLS-30 §3.6.4.2](../../XLS-0030-automated-market-maker/README.md#3642-protocol-level-failures) check 4):

1. `fixCleanup3_5_0`: The issuer of the pool asset does not exist. (`tecNO_ISSUER`)
2. `fixCleanup3_5_0`: `Account` is not the issuer of the pool asset, the issuer has `lsfRequireAuth`, and `Account` has no trust line for the pool asset. (`tecNO_LINE`)
3. `fixCleanup3_5_0`: `Account` is not the issuer of the pool asset, the issuer has `lsfRequireAuth`, and the trust line of `Account` is not authorized by the issuer. (`tecNO_AUTH`)

The LP token checks do not run if `Account` is the issuer of the `Amount`, because the authorization check of [XLS-52.2](../52.2-fix-enforce-nftoken-trustline-v2/README.md) returns success first. If the AMM ledger entry of the issuer does not exist, the result is `tecINTERNAL`. This cannot happen in a consistent ledger.

A pool asset can be an MPT only with the `MPTokensV2` amendment, which rippled 3.5.0 does not support. This patch does not cover MPT pool assets.

This check applies only with `fixEnforceNFTokenTrustlineV2`, because only that amendment calls the authorization check.

## 4. Rationale

The LP token check uses the same authorization rule as `AMMDeposit`, so that an NFT sale cannot give an account LP tokens that it cannot get from the AMM.

## 5. Security Considerations

The amendment closes a path by which an account that is not authorized for a pool asset can hold a claim on that asset.
