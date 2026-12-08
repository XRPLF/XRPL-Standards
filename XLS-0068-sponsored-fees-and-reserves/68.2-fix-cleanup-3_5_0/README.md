<pre>
  xls: 68.2
  title: Sponsor Signature Key and ObjectID Checks
  description: Rejects an empty SigningPubKey field next to Signers in SponsorSignature, and a zero ObjectID in SponsorshipTransfer
  implementation: https://github.com/XRPLF/rippled/commit/c2b95e777c6ac8450d5d47bdbd34d2e0e523ec2c; https://github.com/XRPLF/rippled/pull/8254
  author: Yinyi Qian <yqian@ripple.com>, Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 68.2 Sponsor Signature Key and ObjectID Checks

## 1. Abstract

The `fixCleanup3_5_0` amendment makes two changes to sponsorship:

- **Empty key with `Signers`.** A `SponsorSignature` that has a `Signers` field must not also have an empty `SigningPubKey` field. This does not apply to a `Batch` inner transaction.
- **Zero `ObjectID`.** A `SponsorshipTransfer` with a zero `ObjectID` fails in preflight.

This patch changes the parent [XLS-68](../README.md) only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

A multi-signing `SponsorSignature` needs no `SigningPubKey`. An empty `SigningPubKey` next to a `Signers` array has no meaning, and the check makes the form of the field unique.

No ledger entry has a zero ID. Before the amendment, a `SponsorshipTransfer` with a zero `ObjectID` failed later, in preclaim, with `tecNO_ENTRY`, and paid a fee. The amendment rejects it before a fee is charged.

## 3. Specification

### 3.1. Transactions: Common Fields

#### 3.1.1. Failure Conditions

Add to parent [§3.6.3.1.1](../README.md#36311-data-verification), as item 7:

- `Sponsor`: The check does not apply.
- `fixCleanup3_5_0`: 7. The transaction is not a `Batch` inner transaction, and `SponsorSignature` has a `Signers` field and a `SigningPubKey` field that is empty (`temBAD_SIGNATURE`). A multi-signing `SponsorSignature` must omit `SigningPubKey`.

An inner transaction of a `Batch` has an empty `SponsorSignature` (parent [§3.11.3](../README.md#3113-inner-transactions)), so check 7 does not apply to it.

### 3.2. Transaction: `SponsorshipTransfer`

#### 3.2.1. Failure Conditions

Add to parent [§3.8.5.1](../README.md#3851-data-verification), as item 8:

- `Sponsor`: The check does not apply. A zero `ObjectID` fails in preclaim, because no entry exists with that ID (`tecNO_ENTRY`).
- `fixCleanup3_5_0`: `ObjectID` is present and is zero (`temMALFORMED`).

## 4. Rationale

These checks are stateless, so they belong in preflight. A transaction that fails them is not relayed and pays no fee.

## 5. Security Considerations

The empty `SigningPubKey` check makes the form of a multi-signing `SponsorSignature` unique. The `ObjectID` check changes only the result code and the fee of a transaction that already fails.
