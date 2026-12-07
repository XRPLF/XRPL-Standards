<pre>
  xls: 52.2
  title: NFTokenMint Offer Trust Line Authorization
  description: NFTokenMint with an offer checks that the minter is authorized to hold the IOU of the offer Amount
  implementation: https://github.com/XRPLF/rippled/pull/5297
  author: Vlad (@vvysokikh1)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/147
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 52.2 NFTokenMint Offer Trust Line Authorization

## 1. Abstract

With the `fixEnforceNFTokenTrustlineV2` amendment, `NFTokenMint` with an offer checks that `Account` is authorized to hold the IOU of the `Amount`. The check is the one that `NFTokenCreateOffer` uses, see [XLS-20.8 §3.1](../../XLS-0020-non-fungible-tokens/20.8-fix-enforce-nftoken-trustline-v2/README.md#31-authorization-check).

## 2. Motivation

The seller of an NFT receives the `Amount` when the offer is accepted. Before the amendment, `NFTokenMint` can create a sell offer for an IOU that `Account` is not authorized to hold.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This adds a check to parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures). It runs after check 8 and before check 9:

1. `fixEnforceNFTokenTrustlineV2`: The `Amount` is an IOU, and the authorization check of `Account` for the `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE` or `tecNO_AUTH`)

The authorization check of `Account` runs these steps in order:

1. The issuer of the `Amount` does not exist. (`tecNO_ISSUER`)
2. If `Account` is the issuer of the `Amount`, the check passes.
3. The issuer of the `Amount` has `lsfRequireAuth`, and `Account` has no trust line for the `Amount`. (`tecNO_LINE`)
4. The issuer of the `Amount` has `lsfRequireAuth`, and the trust line of `Account` is not authorized by the issuer. (`tecNO_AUTH`)

With `fixCleanup3_5_0`, the check also covers LP tokens, see [XLS-52.5](../52.5-fix-cleanup-3_5_0/README.md).

## 4. Rationale

`NFTokenMint` with an offer uses the same check as `NFTokenCreateOffer`, so that both transactions create the same offers.

## 5. Security Considerations

The amendment stops `NFTokenMint` from creating a sell offer that pays an IOU to an account that the issuer of the IOU has not authorized.
