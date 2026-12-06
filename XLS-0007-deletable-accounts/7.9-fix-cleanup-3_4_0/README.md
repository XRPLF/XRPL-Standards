<pre>
  xls: 7.9
  title: Zero Credential IDs in AccountDelete
  description: Rejects an AccountDelete that has a zero entry in its CredentialIDs field
  implementation: https://github.com/XRPLF/rippled/pull/7971
  author: Scott Schurr <scott@ripple.com>, Nik Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/8
  created: 2026-12-06
  updated: 2026-12-06
</pre>

# 7.9 Zero Credential IDs in AccountDelete

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, an `AccountDelete` fails with `temMALFORMED` if an entry of its `CredentialIDs` field is zero. The same change applies to every transaction that has `CredentialIDs` ([XLS-70.5 §3.1.1.1](../../XLS-0070-credentials/70.5-fix-cleanup-3_4_0/README.md#3111-data-verification)).

## 2. Motivation

A zero ID cannot name a `Credential` object. Without this amendment, the transaction looks up the zero key in the ledger and fails later with `tecBAD_CREDENTIALS`, after it charges the fee.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AccountDelete`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds [XLS-7 §3.2.3.1](../README.md#3231-data-verification) check 4, after the size check and before the duplicate check:

- An entry of `CredentialIDs` is zero. (`temMALFORMED`)

Without the amendment, a zero entry passes data verification and fails [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures) check 5 with `tecBAD_CREDENTIALS`.

With the amendment, the later credential checks also test for a zero entry and fail with `tecINTERNAL` or `tefINTERNAL`. Data verification rejects a zero entry first, so these results cannot occur.

## 4. Rationale

A malformed transaction fails before it is applied, and it does not pay a fee.

## 5. Security Considerations

The change only rejects a transaction that would fail later.
