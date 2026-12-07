<pre>
  xls: 68.2
  title: Sponsor Signature Key and ObjectID Checks
  description: Rejects weak Ed25519 keys and empty SigningPubKey fields in SponsorSignature, and a zero ObjectID in SponsorshipTransfer
  implementation: https://github.com/XRPLF/rippled/commit/ae2c8c62c4dcd0a781e46c31b44c975ec658d28a; https://github.com/XRPLF/rippled/commit/c2b95e777c6ac8450d5d47bdbd34d2e0e523ec2c; https://github.com/XRPLF/rippled/pull/8254; https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e
  author: Yinyi Qian <yqian@ripple.com>, mrtcnk (@mrtcnk), Denis Angell (@dangell7), Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 68.2 Sponsor Signature Key and ObjectID Checks

## 1. Abstract

The `fixCleanup3_5_0` amendment makes four changes to sponsorship:

- **Empty key with `Signers`.** A `SponsorSignature` that has a `Signers` field must not also have an empty `SigningPubKey` field. This does not apply to a `Batch` inner transaction.
- **Weak Ed25519 key.** `SponsorSignature` must not use a weak Ed25519 key, in its own `SigningPubKey` or in its `Signers` array.
- **`Signers` element type.** A `Signers` entry in `SponsorSignature` that is not a `Signer` object fails in preflight.
- **Zero `ObjectID`.** A `SponsorshipTransfer` with a zero `ObjectID` fails in preflight.

This patch changes the parent [XLS-68](../README.md) only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

Some Ed25519 public key encodings are known to be weak. A signature check against such a key does not prove that the sponsor signed.

A multi-signing `SponsorSignature` needs no `SigningPubKey`. An empty `SigningPubKey` next to a `Signers` array has no meaning, and the check makes the form of the field unique.

No ledger entry has a zero ID. Before the amendment, a `SponsorshipTransfer` with a zero `ObjectID` failed later, in preclaim, with `tecNO_ENTRY`, and paid a fee. The amendment rejects it before a fee is charged.

The key checks and the array element check also apply to the account's own signature and to other transactions. This patch describes only their effect on sponsorship.

## 3. Specification

### 3.1. Transactions: Common Fields

#### 3.1.1. Failure Conditions

Add to parent [§3.6.3.1.1](../README.md#36311-data-verification), as items 7, 9, and 10:

- `Sponsor`: The checks do not apply.
- `fixCleanup3_5_0`:
  - 7. The transaction is not a `Batch` inner transaction, and `SponsorSignature` has a `Signers` field and a `SigningPubKey` field that is empty (`temBAD_SIGNATURE`). A multi-signing `SponsorSignature` must omit `SigningPubKey`.
  - 9. `SponsorSignature.SigningPubKey`, or the `SigningPubKey` of an entry in `SponsorSignature.Signers`, is a weak Ed25519 key (`temBAD_SIGNATURE`). A weak key is a 33-byte key that starts with `0xED` and is one of the known small-order point encodings, or whose y-coordinate is not reduced (greater than or equal to 2^255 - 19).
  - 10. An entry in `SponsorSignature.Signers` is not a `Signer` object (`temMALFORMED`). With `fixCleanup3_5_0`, every array field of a transaction must contain only elements of the type that the array declares; this item is the effect on sponsorship.

An inner transaction of a `Batch` has an empty `SponsorSignature` (parent [§3.11.3](../README.md#3113-inner-transactions)), so check 7 does not apply to it.

### 3.2. Transaction: `SponsorshipTransfer`

#### 3.2.1. Failure Conditions

Add to parent [§3.8.5.1](../README.md#3851-data-verification), as item 8:

- `Sponsor`: The check does not apply. A zero `ObjectID` fails in preclaim, because no entry exists with that ID (`tecNO_ENTRY`).
- `fixCleanup3_5_0`: `ObjectID` is present and is zero (`temMALFORMED`).

## 4. Rationale

These checks are stateless, so they belong in preflight. A transaction that fails them is not relayed and pays no fee.

## 5. Security Considerations

The key checks remove keys that do not prove authorization. Without them, a transaction could show a sponsor signature that the sponsor did not make. The `ObjectID` check changes only the result code and the fee of a transaction that already fails.
