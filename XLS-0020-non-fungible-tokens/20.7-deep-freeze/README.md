<pre>
  xls: 20.7
  title: Deep Freeze
  description: Enhancement to prevent token misuse by frozen account holders and improve regulatory compliance
  implementation: https://github.com/XRPLF/rippled/pull/5187
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/220
  created: 2024-07-08
  updated: 2026-12-06
</pre>

# 20.7 Deep Freeze

## 1. Abstract

The `DeepFreeze` amendment, specified in [XLS-77](../../XLS-0077-deep-freeze/README.md), adds a deep freeze to trust lines. A deep-frozen trust line cannot send or receive the IOU. With the amendment, `NFTokenAcceptOffer` fails with `tecFROZEN` when a sell offer is in an IOU and the trust line of the seller for that IOU is deep frozen.

XLS-77 holds the full specification of deep freeze. This patch lists the parent [XLS-20](../README.md) sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

An NFT sale for an IOU credits the seller. A deep-frozen trust line must not receive the IOU.

## 3. Specification

### 3.1. Transaction: `NFTokenAcceptOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This adds a check to parent [§3.8.3.2 Protocol-Level Failures](../README.md#3832-protocol-level-failures), in both modes, after the checks of the sell offer:

1. `DeepFreeze`: `NFTokenSellOffer` is present, its `Amount` is not XRP, and the IOU issuer does not exist. (`tecNO_ISSUER`)
2. `DeepFreeze`: `NFTokenSellOffer` is present, its `Amount` is not XRP, the seller (the sell offer owner) is not the IOU issuer, and the trust line of the seller for the IOU has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`. (`tecFROZEN`)

With `fixEnforceNFTokenTrustlineV2`, more deep-freeze checks apply, see [XLS-20.8](../20.8-fix-enforce-nftoken-trustline-v2/README.md).

## 4. Rationale

The seller of a sell offer receives the IOU. The check applies the deep-freeze rule of [XLS-77 §3.1.7](../../XLS-0077-deep-freeze/README.md#317-freezelock) to that payment.

## 5. Security Considerations

See [XLS-77 §5](../../XLS-0077-deep-freeze/README.md#5-security-considerations).
