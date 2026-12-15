<pre>
  xls: 52.3
  title: NFTokenMint Offer Currency and Issuer Freeze
  description: Rejects the reserved XRP currency encoding in an IOU offer Amount in NFTokenMint, and exempts the IOU issuer from its own freeze check
  implementation: https://github.com/XRPLF/rippled/pull/7749
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 52.3 NFTokenMint Offer Currency and Issuer Freeze

## 1. Abstract

The `fixCleanup3_4_0` amendment makes two changes to `NFTokenMint` with an offer:

- **Reserved currency code.** The transaction fails with `temBAD_CURRENCY` if the `Amount` is an IOU with the 160-bit currency code `0000000000000000000000005852500000000000`. This is the encoding that the string `XRP` has in the standard currency format, and it is reserved. It is not the JSON currency `"XRP"`: that currency means native XRP, and an IOU object with it fails to parse.
- **Issuer freeze check.** The freeze check of `Account` does not apply when `Account` is the issuer of the `Amount`.

The same changes apply to `NFTokenCreateOffer`, see [XLS-20.11 §3.1.1](../../XLS-0020-non-fungible-tokens/20.11-fix-cleanup-3_4_0/README.md#311-failure-conditions).

## 2. Motivation

An IOU with the reserved currency code `0000000000000000000000005852500000000000` (the standard-format encoding of `XRP`) is not valid, and other transactions reject it. Before the amendment, `NFTokenMint` accepts it in the `Amount`.

An IOU issuer has no trust line for its own IOU. Before the amendment, a global freeze of the issuer makes the issuer fail its own freeze check (check 6 of the parent), so it cannot mint an NFT with a sell offer in its own IOU.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

This adds a check to parent [§3.1.3.1 Data Verification](../README.md#3131-data-verification), between check 3 and check 4:

1. `fixCleanup3_4_0`: The `Amount` is an IOU with the currency code `0000000000000000000000005852500000000000`. (`temBAD_CURRENCY`)

In JSON, the currency `"XRP"` is native XRP, and an IOU object with the currency `"XRP"` fails to parse. The server never reaches this check for that input and does not return `temBAD_CURRENCY`. An IOU can have the reserved code only when the currency is given as 40 hexadecimal characters.

##### 3.1.1.2. Protocol-Level Failures

This changes check 6 of parent [§3.1.3.2 Protocol-Level Failures](../README.md#3132-protocol-level-failures):

6. The `Amount` is an IOU, and it is frozen for `Account`. `fixCleanup3_4_0`: This check does not apply if `Account` is the issuer of the `Amount`. (`tecFROZEN`)

The exemption applies only to check 6. Check 4 of the parent (the freeze check for the issuer of the NFT) has no exemption: if the transfer fee of the NFT is not zero, the NFT does not have `tfTrustLine`, and the issuer of the `Amount` has `lsfGlobalFreeze`, check 4 returns `tecFROZEN` even when the issuer of the NFT is the issuer of the `Amount`.

## 4. Rationale

The currency check matches the checks of other transactions that take an `Amount`. The issuer exemption matches the rule that an issuer is not subject to its own freeze for its own IOU.

## 5. Security Considerations

The freeze exemption applies only to the IOU issuer, for its own IOU. A frozen trust line of any other account still fails the check.
