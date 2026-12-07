<pre>
  xls: 75.7
  title: ElGamal Key Rotation for Confidential MPTs
  description: Defines ElGamal key rotation for issuer, auditor, and holder roles in the Confidential MPT protocol, with key loss recovery mechanisms.
  author: Aanchal Malhotra <amalhotra@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/599
  requires: XLS-0096, XLS-0033
  created: 2026-04-01
  updated: 2026-12-07
</pre>

# 75.7 ElGamal Key Rotation for Confidential MPTs

## 1. Abstract

The `ConfidentialMPTKeyRotation` amendment, specified in [XLS-99](../../XLS-0099-confidential-mpt-key-rotation/README.md), adds the `ConfidentialMPTMirrorUpdate` and `ConfidentialMPTHolderKeyUpdate` transactions. `ConfidentialMPTMirrorUpdate` is delegable. `ConfidentialMPTHolderKeyUpdate` is not delegable. This patch states the change to the non-delegable list in the parent [XLS-75](../README.md). The full rules are in [XLS-99 §3.13](../../XLS-0099-confidential-mpt-key-rotation/README.md#313-permission-confidentialmptmirrorupdate) and [XLS-99 §3.14](../../XLS-0099-confidential-mpt-key-rotation/README.md#314-permission-confidentialmptholderkeyupdate). This patch does not repeat them.

`ConfidentialMPTKeyRotation` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

The parent states that all transaction types that it does not list as non-delegable are delegable. `ConfidentialMPTHolderKeyUpdate` registers a holder encryption key, so it must not be delegable, the same as `ConfidentialMPTConvert`.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `DelegateSet`

#### 3.1.1. Non-Delegable Transactions

Add to parent [§3.2.3.3](../README.md#3233-non-delegable-transactions):

- With `ConfidentialMPTKeyRotation`: `ConfidentialMPTHolderKeyUpdate` is not delegable. A `DelegateSet` that names it as a tx-level permission fails with `temMALFORMED` (parent [§3.2.3.1](../README.md#3231-data-verification) item 6). A transaction of this type with a `Delegate` field fails with `temINVALID` (parent [§3.3.3.1](../README.md#3331-data-verification) item 3).
- With `ConfidentialMPTKeyRotation`: `ConfidentialMPTMirrorUpdate` is delegable. Without the amendment, a `DelegateSet` that names it fails with `temMALFORMED`, because a tx-level permission is accepted only when the amendment of its transaction type is enabled (parent [§3.2.3.1](../README.md#3231-data-verification) item 7).

## 4. Rationale

See [XLS-99 §3.13.1](../../XLS-0099-confidential-mpt-key-rotation/README.md#3131-permission-description) and [XLS-99 §3.14.1](../../XLS-0099-confidential-mpt-key-rotation/README.md#3141-permission-description). `ConfidentialMPTMirrorUpdate` carries no encryption key, so a delegate cannot use it to read or move funds.

## 5. Security Considerations

See [XLS-99 §6](../../XLS-0099-confidential-mpt-key-rotation/README.md#6-security-considerations).
