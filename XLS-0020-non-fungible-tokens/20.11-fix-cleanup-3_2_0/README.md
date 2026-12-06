<pre>
  xls: 20.11
  title: Reject Zero NFToken Offer IDs
  description: NFTokenCancelOffer rejects a zero offer ID
  implementation: https://github.com/XRPLF/rippled/pull/7391
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.11 Reject Zero NFToken Offer IDs

## 1. Abstract

With the `fixCleanup3_2_0` amendment, `NFTokenCancelOffer` fails with `temMALFORMED` if an entry of `NFTokenOffers` is zero.

## 2. Motivation

A zero ID cannot identify a ledger entry. Before the amendment, the transaction reads the ledger with a zero key.

## 3. Specification

### 3.1. Transaction: `NFTokenCancelOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

This adds a check to parent [§3.7.3.1 Data Verification](../README.md#3731-data-verification), between check 1 and check 2:

1. `fixCleanup3_2_0`: An entry of `NFTokenOffers` is zero. (`temMALFORMED`)

## 4. Rationale

The check rejects a malformed transaction before it reads the ledger. `NFTokenAcceptOffer` already fails a zero offer ID with `tecOBJECT_NOT_FOUND`.

## 5. Security Considerations

The amendment rejects only transactions that cannot cancel any offer. It does not change which accounts can cancel an offer.
