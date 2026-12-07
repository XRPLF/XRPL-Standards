<pre>
  xls: 7.4
  title: On-Chain Credentials
  description: Issuance, storage, and verification of credentials directly on the XRP Ledger while supporting privacy needs
  implementation: https://github.com/XRPLF/rippled/pull/5103
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/202
  created: 2024-06-04
  updated: 2026-12-07
</pre>

# 7.4 On-Chain Credentials

## 1. Abstract

The `Credentials` amendment adds the `Credential` ledger entry and the `CredentialIDs` field ([XLS-70](../../XLS-0070-credentials/README.md)). XLS-70 holds the full specification. This patch lists the parts of [XLS-7](../README.md) that it changes:

- `AccountDelete` has an optional `CredentialIDs` field. The credentials can authorize the deposit of the remaining XRP to a `Destination` that has `lsfDepositAuth`.
- `AccountDelete` deletes each `Credential` in the owner directory of the account.

## 2. Motivation

A `Destination` with `lsfDepositAuth` can preauthorize a set of credentials instead of an account. An account that holds those credentials must be able to delete itself and send its XRP to that `Destination`.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds `Credential` to the types that `AccountDelete` deletes ([XLS-7 §3.1.5](../README.md#315-deletion)). A `Credential` is in the owner directory of its issuer, and also of its subject if the subject is not the issuer. `AccountDelete` removes it from both directories, and reduces the `OwnerCount` of the account that owns it (the subject if accepted, else the issuer).

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. Fields

| Field Name    | Required | JSON Type | Internal Type | Default Value | Description                                              |
| ------------- | -------- | --------- | ------------- | ------------- | -------------------------------------------------------- |
| CredentialIDs | No       | array     | VECTOR256     | N/A           | Credentials that authorize the deposit to `Destination`. |

#### 3.2.2. Failure Conditions

##### 3.2.2.1. Data Verification

Adds to [XLS-7 §3.2.3.1](../README.md#3231-data-verification):

- `CredentialIDs` is present and `Credentials` is not enabled. (`temDISABLED`)
- `CredentialIDs` is empty, has more than 8 entries, or has a duplicate entry. (`temMALFORMED`)

`fixCleanup3_4_0` adds a check for a zero entry ([XLS-70.6](../../XLS-0070-credentials/70.6-fix-cleanup-3_4_0/README.md)).

##### 3.2.2.2. Protocol-Level Failures

Adds to [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures), after the destination tag check:

- An entry of `CredentialIDs` does not exist, does not have `Account` as its subject, or is not accepted. (`tecBAD_CREDENTIALS`)

If `CredentialIDs` is present, the deposit authorization check runs when the transaction is applied, after the owner directory checks:

- One of the credentials is expired. The transaction deletes each expired credential in the list, and this deletion stays in the ledger. (`tecEXPIRED`) For a failed deletion, see [XLS-70.3](../../XLS-0070-credentials/70.3-fix-cleanup-3_1_3/README.md).
- `Destination` has `lsfDepositAuth`, and `Destination` has not preauthorized `Account` or the set of credentials. (`tecNO_PERMISSION`)

#### 3.2.3. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: each `Credential` in the owner directory is deleted.

## 4. Rationale

See [XLS-70 §3.1.6](../../XLS-0070-credentials/README.md#316-deletion) and [XLS-70 Appendix A.5](../../XLS-0070-credentials/README.md#a5-can-a-credential-issuer-delete-their-account).

## 5. Security Considerations

See [XLS-70 §5](../../XLS-0070-credentials/README.md#5-security-considerations).
