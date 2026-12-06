<pre>
  xls: 20.3
  title: Enforce NFToken Issuer Trust Line
  description: NFTokenAcceptOffer requires the NFT issuer to have a trust line for the IOU of a sale with a transfer fee
  implementation: https://github.com/XRPLF/rippled/pull/4946
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.3 Enforce NFToken Issuer Trust Line

## 1. Abstract

With the `fixEnforceNFTokenTrustline` amendment, `NFTokenAcceptOffer` fails with `tecNO_LINE` when the NFT has a non-zero transfer fee, the offer is in an IOU, the NFT does not have `lsfTrustLine`, the NFT issuer is not the IOU issuer, and the NFT issuer has no trust line for that IOU.

## 2. Motivation

`NFTokenCreateOffer` checks that the NFT issuer has a trust line for the IOU. The issuer can delete that trust line after the offer is created. Before the amendment, the acceptance then creates a trust line for the issuer that the issuer did not request.

## 3. Specification

### 3.1. Transaction: `NFTokenAcceptOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This adds check 7 to parent [§3.8.3.2.1 Direct Mode](../README.md#38321-direct-mode), and check 16 to parent [§3.8.3.2.2 Brokered Mode](../README.md#38322-brokered-mode). In brokered mode, the offer is the buy offer.

1. `fixEnforceNFTokenTrustline`: The **`NFToken`** has a non-zero transfer fee, the offer `Amount` is not XRP, the **`NFToken`** does not have `lsfTrustLine`, the issuer of the **`NFToken`** is not the issuer of the `Amount`, and the issuer of the **`NFToken`** has no trust line for the `Amount`. (`tecNO_LINE`)

Before the amendment, these checks do not apply.

## 4. Rationale

The check repeats the `NFTokenCreateOffer` check at the time of acceptance, because the state of the trust line can change between the two transactions.

## 5. Security Considerations

The amendment prevents a sale from creating a trust line for the NFT issuer without its consent.
