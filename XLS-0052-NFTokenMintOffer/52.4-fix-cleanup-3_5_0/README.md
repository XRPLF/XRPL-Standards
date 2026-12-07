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

This extends the authorization check of [XLS-52.2](../52.2-fix-enforce-nftoken-trustline-v2/README.md), which runs after check 8 of parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures). With the amendment, after the trust-line checks, if the issuer of the `Amount` is an AMM account and the `Amount` is the LP token of that AMM, the check also fails as follows. It checks the `Asset` of the AMM first and then `Asset2`, and the first failure is the result. For each pool asset that is not XRP:

1. `fixCleanup3_5_0`: The pool asset is an IOU and its issuer does not exist. (`tecNO_ISSUER`)
2. `fixCleanup3_5_0`: `Account` is not authorized to hold the pool asset, with the weak authorization check of `AMMDeposit` (see [XLS-30 §3.6.4.2](../../XLS-0030-automated-market-maker/README.md#3642-protocol-level-failures) check 4): the issuer of the pool asset has `lsfRequireAuth`, and `Account` has no trust line for it (`tecNO_LINE`) or its trust line is not authorized (`tecNO_AUTH`).

This check applies only with `fixEnforceNFTokenTrustlineV2`, because only that amendment calls the authorization check.

## 4. Rationale

The LP token check uses the same authorization rule as `AMMDeposit`, so that an NFT sale cannot give an account LP tokens that it cannot get from the AMM.

## 5. Security Considerations

The amendment closes a path by which an account that is not authorized for a pool asset can hold a claim on that asset.
