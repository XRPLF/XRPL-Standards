<pre>
  xls: 20.8
  title: NFToken Trust Line Authorization
  description: NFT offer transactions check trust-line authorization and deep freeze for each account that pays or receives an IOU
  implementation: https://github.com/XRPLF/rippled/pull/5297
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.8 NFToken Trust Line Authorization

## 1. Abstract

With the `fixEnforceNFTokenTrustlineV2` amendment, `NFTokenCreateOffer`, `NFTokenMint` with an offer, and `NFTokenAcceptOffer` check that each account that pays or receives an IOU is authorized to hold it. `NFTokenAcceptOffer` also checks that the trust line of each account that receives an IOU is not deep frozen.

## 2. Motivation

Before the amendment, the NFT offer transactions do not check trust-line authorization. An account can receive an IOU of an issuer that has `lsfRequireAuth` without authorization. An account can also receive an IOU on a deep-frozen trust line, which breaks the deep-freeze invariant.

## 3. Specification

### 3.1. Authorization Check

The authorization check of an account `A` for an IOU runs these steps in order:

1. The IOU issuer account does not exist. (`tecNO_ISSUER`)
2. If `A` is the IOU issuer, the check passes.
3. The IOU issuer has `lsfRequireAuth`, and `A` has no trust line for the IOU. (`tecNO_LINE`)
4. The IOU issuer has `lsfRequireAuth`, and the trust line of `A` is not authorized by the issuer. (`tecNO_AUTH`)

With `fixCleanup3_5_0`, the check also covers LP tokens, see [XLS-20.13](../20.13-fix-cleanup-3_5_0/README.md).

The deep-freeze check of an account `A` for an IOU passes if the `DeepFreeze` amendment is not enabled. Otherwise, it runs these steps in order:

1. The IOU issuer account does not exist. (`tecNO_ISSUER`)
2. If `A` is the IOU issuer, or `A` has no trust line for the IOU, the check passes.
3. The trust line of `A` for the IOU has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`. (`tecFROZEN`)

### 3.2. Transaction: `NFTokenCreateOffer`

No fields are added or removed.

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

This adds check 15 to parent [§3.6.4.2 Protocol-Level Failures](../README.md#3642-protocol-level-failures). It runs after check 12 and before check 13:

15. `fixEnforceNFTokenTrustlineV2`: The `Amount` is not XRP, and the authorization check of `Account` for the `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE` or `tecNO_AUTH`)

The same check applies to `NFTokenMint` when it creates an offer (see [XLS-20.5](../20.5-nftoken-mint-offer/README.md)).

### 3.3. Transaction: `NFTokenAcceptOffer`

No fields are added or removed.

#### 3.3.1. Failure Conditions

##### 3.3.1.1. Protocol-Level Failures

These checks are added to parent [§3.8.3.2 Protocol-Level Failures](../README.md#3832-protocol-level-failures). Each applies only when the IOU is not XRP.

In brokered mode, after parent [§3.8.3.2.2 Brokered Mode](../README.md#38322-brokered-mode) check 9:

1. `fixEnforceNFTokenTrustlineV2`: `NFTokenBrokerFee` is present, and the authorization check or the deep-freeze check of the broker (`Account`) for the fee fails. (`tecNO_ISSUER`, `tecNO_LINE`, `tecNO_AUTH` or `tecFROZEN`)

For a buy offer, after the funds check of the buyer:

2. `fixEnforceNFTokenTrustlineV2`: The authorization check of the buy offer owner for the buy offer `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE` or `tecNO_AUTH`)
3. `fixEnforceNFTokenTrustlineV2`: In direct mode, the authorization check or the deep-freeze check of `Account` (the seller) for the buy offer `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE`, `tecNO_AUTH` or `tecFROZEN`)

For a sell offer, after the funds check of the buyer:

4. `fixEnforceNFTokenTrustlineV2`: The authorization check of the sell offer owner for the sell offer `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE` or `tecNO_AUTH`)
5. `fixEnforceNFTokenTrustlineV2`: In direct mode, the authorization check of `Account` (the buyer) for the sell offer `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE` or `tecNO_AUTH`)

After the `fixEnforceNFTokenTrustline` check (see [XLS-20.3](../20.3-fix-enforce-nftoken-trustline/README.md)), when the **`NFToken`** has a non-zero transfer fee:

6. `fixEnforceNFTokenTrustlineV2`: The authorization check or the deep-freeze check of the **`NFToken`** issuer for the offer `Amount` fails. (`tecNO_ISSUER`, `tecNO_LINE`, `tecNO_AUTH` or `tecFROZEN`)

The deep-freeze check of the sell offer owner is part of the `DeepFreeze` amendment, see [XLS-20.7](../20.7-deep-freeze/README.md).

## 4. Rationale

Each account that receives an IOU in an NFT sale gets the same authorization and freeze checks as a `Payment` recipient. The buy offer owner is checked even though it pays, because a trust line that is not authorized can still have a balance.

## 5. Security Considerations

The amendment stops the NFT offer transactions from moving an IOU to an account that the issuer has not authorized, and from crediting a deep-frozen trust line.
