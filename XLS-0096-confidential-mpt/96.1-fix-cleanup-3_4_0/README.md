<pre>
  xls: 96.1
  title: Zero Credential IDs in Confidential Sends
  description: Rejects a zero entry in the CredentialIDs field of ConfidentialMPTSend
  implementation: https://github.com/XRPLF/rippled/pull/7971
  author: Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/372
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 96.1 Zero Credential IDs in Confidential Sends

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, a `ConfidentialMPTSend` fails with `temMALFORMED` if an entry of its `CredentialIDs` field is zero. The same rule applies to every transaction that has the field ([XLS-70.7 §3.1.1.1](../../XLS-0070-credentials/70.7-fix-cleanup-3_4_0/README.md#3111-data-verification)).

This patch changes parent [XLS-96](../README.md) §3.7.4.1 only.

## 2. Motivation

A zero ID cannot name a `Credential` object. Without this amendment, the transaction looks up the zero key in the ledger and fails later with `tecBAD_CREDENTIALS`, after the fee is charged.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `ConfidentialMPTSend`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to parent [§3.7.4.1](../README.md#3741-data-verification), after the `CredentialIDs` size check and before the duplicate check:

- `ConfidentialTransfer`: the check does not apply. A zero entry fails the existence check in parent §3.7.4.2.1 item 1. (`tecBAD_CREDENTIALS`)
- `fixCleanup3_4_0`: an entry of `CredentialIDs` is zero. (`temMALFORMED`)

## 4. Rationale

The check finds the error before the transaction is applied, so the transaction does not pay a fee. It uses the shared credential check, so `ConfidentialMPTSend` and the other transactions that take `CredentialIDs` give the same result.

## 5. Security Considerations

The change only rejects transactions that fail with or without it.
