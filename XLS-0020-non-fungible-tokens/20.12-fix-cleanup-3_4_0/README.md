<pre>
  xls: 20.12
  title: NFToken Offer Currency and Issuer Freeze
  description: Rejects the currency code XRP for an IOU in NFT offers and broker fees, and exempts the IOU issuer from its own freeze check
  implementation: https://github.com/XRPLF/rippled/pull/7749
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.12 NFToken Offer Currency and Issuer Freeze

## 1. Abstract

The `fixCleanup3_4_0` amendment makes three changes:

1. `NFTokenCreateOffer`, and `NFTokenMint` with an offer, fail with `temBAD_CURRENCY` if the `Amount` is an IOU with the currency code `XRP`.
2. `NFTokenAcceptOffer` fails with `temBAD_CURRENCY` if `NFTokenBrokerFee` is an IOU with the currency code `XRP`.
3. In `NFTokenCreateOffer`, and `NFTokenMint` with an offer, the freeze check of `Account` does not apply when `Account` is the issuer of the `Amount`.

## 2. Motivation

An IOU with the currency code `XRP` is not valid, and other transactions reject it. Before the amendment, the NFT offer transactions accept it.

An IOU issuer has no trust line for its own IOU. Before the amendment, a global freeze of the issuer makes the issuer fail its own freeze check, so it cannot create an offer in its own IOU, for example to receive its transfer fee.

## 3. Specification

### 3.1. Transaction: `NFTokenCreateOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

This adds a check to parent [§3.6.4.1 Data Verification](../README.md#3641-data-verification), between check 2 and check 3:

1. `fixCleanup3_4_0`: The `Amount` is an IOU with the currency code `XRP`. (`temBAD_CURRENCY`)

##### 3.1.1.2. Protocol-Level Failures

This changes check 7 of parent [§3.6.4.2 Protocol-Level Failures](../README.md#3642-protocol-level-failures):

7. The `Amount` asset is frozen for `Account`. `fixCleanup3_4_0`: This check does not apply if `Account` is the issuer of the `Amount`. (`tecFROZEN`)

Both changes also apply to `NFTokenMint` when it creates an offer (see [XLS-20.5](../20.5-nftoken-mint-offer/README.md)).

### 3.2. Transaction: `NFTokenAcceptOffer`

No fields are added or removed.

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Data Verification

This adds a check after check 3 of parent [§3.8.3.1 Data Verification](../README.md#3831-data-verification):

4. `fixCleanup3_4_0`: `NFTokenBrokerFee` is an IOU with the currency code `XRP`. (`temBAD_CURRENCY`)

## 4. Rationale

The currency checks match the checks of other transactions that take an `Amount`. The issuer exemption matches the rule that an issuer is not subject to its own freeze for its own IOU.

## 5. Security Considerations

The freeze exemption applies only to the IOU issuer, for its own IOU. A frozen trust line of any other account still fails the check.
