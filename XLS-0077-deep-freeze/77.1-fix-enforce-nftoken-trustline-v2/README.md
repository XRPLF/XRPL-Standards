<pre>
  xls: 77.1
  title: NFToken Deep Freeze Checks
  description: NFTokenAcceptOffer checks the deep freeze of each account that receives an IOU
  implementation: https://github.com/XRPLF/rippled/pull/5297
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/220
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 77.1 NFToken Deep Freeze Checks

## 1. Abstract

Under the `fixEnforceNFTokenTrustlineV2` amendment, `NFTokenAcceptOffer` checks that the trust line of each account that receives an IOU is not deep frozen. Without the amendment, it checks only the seller of a sell offer. This patch changes the parent [XLS-77](../README.md) `NFTokenAcceptOffer` rules. All other parent behavior is unchanged.

The same amendment also adds trust-line authorization checks to the NFT offer transactions. [XLS-20.8 §3](../../XLS-0020-non-fungible-tokens/20.8-fix-enforce-nftoken-trustline-v2/README.md#3-specification) specifies all of its NFT rules.

## 2. Motivation

Without the amendment, a broker fee, the payment to a seller that accepts a buy offer, and a transfer fee to the `NFToken` issuer can credit a deep-frozen trust line. That breaks the deep-freeze rule of the parent.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `NFTokenAcceptOffer`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

The deep-freeze check of an account `A` for an IOU passes if `A` is the IOU issuer, or if `A` has no trust line for the IOU. Otherwise, it fails if the IOU issuer does not exist (`tecNO_ISSUER`), or if the trust line of `A` for the IOU has `lsfLowDeepFreeze` or `lsfHighDeepFreeze` (`tecFROZEN`).

Adds to parent [§3.5.3.1 Protocol-Level Failures](../README.md#3531-protocol-level-failures):

1. In brokered mode, `NFTokenBrokerFee` is present and is not XRP, and the deep-freeze check of the broker (`Account`) for the fee fails. This check runs before the parent checks.
2. In direct mode with `NFTokenBuyOffer`, the buy offer `Amount` is not XRP, and the deep-freeze check of `Account` (the seller) for the `Amount` fails. This check runs after parent check 1.
3. After the parent checks, the `NFToken` has a non-zero transfer fee, the offer `Amount` is not XRP, and the deep-freeze check of the `NFToken` issuer for the `Amount` fails. The offer is the buy offer if present, otherwise the sell offer.

Each check runs after the authorization check of the same account in [XLS-20.8 §3.1](../../XLS-0020-non-fungible-tokens/20.8-fix-enforce-nftoken-trustline-v2/README.md#31-authorization-check).

## 4. Rationale

Each account that receives an IOU in an NFT sale gets the same deep-freeze check as the seller of a sell offer.

## 5. Security Considerations

The amendment closes the ways that an NFT sale could credit a deep-frozen trust line. See [XLS-77](../README.md) for the deep-freeze model.
