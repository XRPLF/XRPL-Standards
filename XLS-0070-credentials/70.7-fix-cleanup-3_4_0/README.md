<pre>
  xls: 70.7
  title: Zero Credential IDs
  description: Rejects a zero entry in the CredentialIDs field
  implementation: https://github.com/XRPLF/rippled/pull/7971
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/202
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 70.7 Zero Credential IDs

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, a transaction fails with `temMALFORMED` if an entry of its `CredentialIDs` field is zero. This applies to every transaction that has the field.

## 2. Motivation

A zero ID cannot name a `Credential` object. Without this amendment, the transaction looks up the zero key in the ledger and fails later with `tecBAD_CREDENTIALS`.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: Common Fields

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to [XLS-70 §3.7.3.1](../README.md#3731-data-verification), after the size check and before the duplicate check:

- An entry of `CredentialIDs` is zero. (`temMALFORMED`)

Without the amendment, a zero entry passes data verification and fails the existence check in §3.7.3.2 with `tecBAD_CREDENTIALS`.

The `deposit_authorized` RPC treats a zero ID as a credential that does not exist (`badCredentials`), with or without the amendment.

## 4. Rationale

The check finds the error before the transaction is applied, so the transaction does not pay a fee.

## 5. Security Considerations

The change only rejects transactions that fail with or without it.
