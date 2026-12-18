<pre>
  xls: 33.10
  title: ElGamal Key Rotation for Confidential MPTs
  description: Defines ElGamal key rotation for issuer, auditor, and holder roles in the Confidential MPT protocol, with key loss recovery mechanisms.
  author: Aanchal Malhotra <amalhotra@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/599
  created: 2026-04-01
  updated: 2026-12-18
</pre>

# 33.10 ElGamal Key Rotation for Confidential MPTs

## 1. Abstract

The `ConfidentialMPTKeyRotation` amendment lets an issuer replace the `IssuerEncryptionKey` and `AuditorEncryptionKey` of an `MPTokenIssuance`, and lets a holder replace or recover its confidential key. [XLS-99](../../XLS-0099-confidential-mpt-key-rotation/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

Under `ConfidentialTransfer` ([XLS-33.6](../33.6-confidential-transfer/README.md)), an encryption key cannot change after it is set. A participant cannot rotate a key or recover from the loss of a key.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds `IssuerKeyEpoch`, `AuditorKeyEpoch` and `InitialIssuerEncryptionKey` ([XLS-99 §3.3.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#332-fields)). Changes parent [§3.1.2](../README.md#312-fields).

### 3.2. Ledger Entry: `MPToken`

#### 3.2.1. Fields

Adds `IssuerKeyMirrorEpoch`, `AuditorKeyMirrorEpoch`, `IssuerMirrorEncryptionKey` and `RecoveryKey` ([XLS-99 §3.4.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#342-fields)). Changes parent [§3.2.2](../README.md#322-fields).

### 3.3. Transaction: `MPTokenIssuanceSet`

#### 3.3.1. Fields

No fields are added or removed. `IssuerEncryptionKey` and `AuditorEncryptionKey` can replace a key that the issuance already has.

#### 3.3.2. Failure Conditions

Changes the `IssuerEncryptionKey` and `AuditorEncryptionKey` checks that [XLS-33.6](../33.6-confidential-transfer/README.md) adds to parent [§3.5.4](../README.md#354-failure-conditions):

1. `AuditorEncryptionKey` without `IssuerEncryptionKey` does not fail with `temMALFORMED`. A first `AuditorEncryptionKey` fails with `tecNO_PERMISSION` if the issuance has no `IssuerEncryptionKey` and the transaction does not set one. The check that confidential balances are enabled (`tecNO_PERMISSION`, [XLS-33.6](../33.6-confidential-transfer/README.md)) also applies.
2. A key that the issuance already has can be replaced. These checks run in this order, after item 1:
   1. `IssuerEncryptionKey` is equal to the current `IssuerEncryptionKey`. (`tecDUPLICATE`)
   2. `AuditorEncryptionKey` is equal to the current `AuditorEncryptionKey`. (`tecDUPLICATE`)
   3. `IssuerEncryptionKey` replaces a key and `IssuerKeyEpoch` is 4294967295. (`tecNO_PERMISSION`)
   4. `AuditorEncryptionKey` replaces a key and `AuditorKeyEpoch` is 4294967295. (`tecNO_PERMISSION`)

   A key that is equal to the current key at epoch 4294967295 therefore fails with `tecDUPLICATE`.

3. A key can be set while `ConfidentialOutstandingAmount` is greater than 0. The `tfMPTSetCanHoldConfidentialBalance` flag still fails with `tecNO_PERMISSION` while `ConfidentialOutstandingAmount` is greater than 0, so a key rotation on a live issuance must not set it.

The full list is in [XLS-99 §3.5.3](../../XLS-0099-confidential-mpt-key-rotation/README.md#353-failure-conditions).

#### 3.3.3. State Changes

Adds to parent [§3.5.5](../README.md#355-state-changes): a key replacement increments `IssuerKeyEpoch` or `AuditorKeyEpoch`. The first replacement of the issuer key stores the replaced key in `InitialIssuerEncryptionKey` ([XLS-99 §3.5.4](../../XLS-0099-confidential-mpt-key-rotation/README.md#354-state-changes)).

## 4. Rationale

The rotation model, the new transactions and the proofs are in XLS-99. This patch records only the changes to the XLS-33 entries and transactions.

## 5. Security Considerations

See [XLS-99 §6](../../XLS-0099-confidential-mpt-key-rotation/README.md#6-security-considerations).
