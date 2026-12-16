<pre>
  xls: 96.2
  title: Key Rotation Changes to Confidential MPTs
  description: Lists the changes that the ConfidentialMPTKeyRotation amendment makes to the XLS-96 ledger entries and transactions
  author: Aanchal Malhotra <amalhotra@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/599
  created: 2026-04-01
  updated: 2026-12-15
</pre>

# 96.2 Key Rotation Changes to Confidential MPTs

## 1. Abstract

The `ConfidentialMPTKeyRotation` amendment lets an issuer replace the `IssuerEncryptionKey` and `AuditorEncryptionKey` of an `MPTokenIssuance`, and lets a holder replace or recover its confidential key. [XLS-99](../../XLS-0099-confidential-mpt-key-rotation/README.md) is the full specification. It also adds the transactions `ConfidentialMPTMirrorUpdate` and `ConfidentialMPTHolderKeyUpdate` ([XLS-99 §3.6](../../XLS-0099-confidential-mpt-key-rotation/README.md#36-transaction-confidentialmptmirrorupdate) and [§3.7](../../XLS-0099-confidential-mpt-key-rotation/README.md#37-transaction-confidentialmptholderkeyupdate)). The holder key recovery and its cancellation are flags of `ConfidentialMPTHolderKeyUpdate`. This patch lists only the parts of [XLS-96](../README.md) that the amendment changes.

## 2. Motivation

Under `ConfidentialTransfer`, an encryption key cannot change after it is set, and an issuer cannot add an auditor key after the issuer key. A participant cannot rotate a key or recover from the loss of a key.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds `IssuerKeyEpoch`, `AuditorKeyEpoch` and `InitialIssuerEncryptionKey` ([XLS-99 §3.3.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#332-fields)). Changes parent [§3.4.2](../README.md#342-fields).

### 3.2. Ledger Entry: `MPToken`

#### 3.2.1. Fields

Adds `IssuerKeyMirrorEpoch`, `AuditorKeyMirrorEpoch`, `IssuerMirrorEncryptionKey` and `RecoveryKey` ([XLS-99 §3.4.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#342-fields)). Changes parent [§3.5.2](../README.md#352-fields).

### 3.3. Transaction: `ConfidentialMPTConvert`

#### 3.3.1. Failure Conditions

Adds to parent [§3.6.4.2](../README.md#3642-protocol-level-failures), after item 4 and before item 5: the holder's `MPToken` has `IssuerEncryptedBalance`, and its issuer mirror or its required auditor mirror is not current. (`tecNO_PERMISSION`) See [XLS-99 §3.9.3.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#3932-protocol-level-failures).

#### 3.3.2. State Changes

Adds to parent [§3.6.5](../README.md#365-state-changes): on the first conversion, the mirror epochs of the `MPToken` are set to the key epochs of the issuance ([XLS-99 §3.9.4](../../XLS-0099-confidential-mpt-key-rotation/README.md#394-state-changes)).

### 3.4. Transaction: `ConfidentialMPTSend`

#### 3.4.1. Failure Conditions

Adds to parent [§3.7.4.2](../README.md#3742-protocol-level-failures), after item 12 and before item 13: the issuer mirror or the required auditor mirror of the sender or of the destination is not current. (`tecNO_PERMISSION`) See [XLS-99 §3.10.3.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#31032-protocol-level-failures).

### 3.5. Transaction: `ConfidentialMPTConvertBack`

#### 3.5.1. Failure Conditions

Adds to parent [§3.9.5.2](../README.md#3952-protocol-level-failures), after item 5 and before item 6: the holder's issuer mirror or required auditor mirror is not current. (`tecNO_PERMISSION`) See [XLS-99 §3.11.3.2](../../XLS-0099-confidential-mpt-key-rotation/README.md#31132-protocol-level-failures).

### 3.6. Transaction: `ConfidentialMPTClawback`

#### 3.6.1. State Changes

Adds to parent [§3.10.5](../README.md#3105-state-changes): the issuer mirror and an existing auditor mirror of the holder's `MPToken` are set to an encrypted zero under the current keys, and their mirror epochs are set to the current key epochs. The clawback proof is verified against the current `IssuerEncryptionKey` and the issuer mirror. The mirror epochs are not checked. If the issuer mirror is encrypted under a different key, the proof fails with `tecBAD_PROOF`. An issuer mirror with a stale epoch that is encrypted under the current key can verify. A holder with no auditor mirror has none after the clawback, even if the issuance has an `AuditorEncryptionKey`.

### 3.7. Transaction: `MPTokenIssuanceSet`

#### 3.7.1. Failure Conditions

Changes parent [§3.11.5](../README.md#3115-failure-conditions):

1. Data verification item 5 does not apply. `AuditorEncryptionKey` without `IssuerEncryptionKey` does not fail with `temMALFORMED`. A first `AuditorEncryptionKey` fails with `tecNO_PERMISSION` only if the issuance has no `IssuerEncryptionKey` and the transaction does not set one.
2. Protocol-level item 4 does not apply. A key that the issuance already has can be replaced. The transaction fails with `tecDUPLICATE` if the new key is equal to the current key, and with `tecNO_PERMISSION` if the key epoch is 4294967295.
3. Protocol-level item 7 applies only to `tfMPTSetCanHoldConfidentialBalance`. A key can be set while `ConfidentialOutstandingAmount` is greater than 0.

The full list is in [XLS-99 §3.5.3](../../XLS-0099-confidential-mpt-key-rotation/README.md#353-failure-conditions).

#### 3.7.2. State Changes

Adds to parent [§3.11.6](../README.md#3116-state-changes): a key replacement increments `IssuerKeyEpoch` or `AuditorKeyEpoch`. The first replacement of the issuer key stores the replaced key in `InitialIssuerEncryptionKey` ([XLS-99 §3.5.4](../../XLS-0099-confidential-mpt-key-rotation/README.md#354-state-changes)).

## 4. Rationale

The rotation model, the new transactions and the proofs are in XLS-99. This patch records only the changes to the XLS-96 entries and transactions.

## 5. Security Considerations

See [XLS-99 §6](../../XLS-0099-confidential-mpt-key-rotation/README.md#6-security-considerations).
