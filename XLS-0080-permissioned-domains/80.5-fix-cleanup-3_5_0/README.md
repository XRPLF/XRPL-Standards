<pre>
  xls: 80.5
  title: Accepted Credentials Element Check
  description: Rejects an AcceptedCredentials entry that is not a Credential object
  implementation: https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/228
  created: 2026-12-06
  updated: 2026-12-06
</pre>

# 80.5 Accepted Credentials Element Check

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, a transaction fails with `temMALFORMED` if an entry of an array field is not the inner object that the array declares. For [XLS-80](../README.md), each entry of `AcceptedCredentials` in a `PermissionedDomainSet` transaction must be a `Credential` object.

## 2. Motivation

The binary format lets an array hold any inner object. The `PermissionedDomainSet` transactor reads only the `Issuer` and `CredentialType` fields of each entry, and does not check the name of the entry. Without this amendment, the transaction engine accepts an entry with a different name that has those fields. The local checks of a server already reject such a transaction, so the result can depend on the path by which the transaction reaches the ledger.

The check applies to every array field of every transaction. This patch describes only its effect on the transactions in XLS-80.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `PermissionedDomainSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to [XLS-80](../README.md) §3.2.3.1, after check 3:

- With `fixCleanup3_5_0`: an entry of `AcceptedCredentials` is not a `Credential` object. (`temMALFORMED`)
- Without `fixCleanup3_5_0`: the transaction engine does not check the name of an entry. The local checks of a server reject the transaction before it is relayed.

The check runs with the common transaction checks, after the flag check and before the checks of the `PermissionedDomainSet` transaction.

The `PermissionedDomain` object always stores `Credential` entries, with or without this amendment, because `PermissionedDomainSet` builds new entries from the `Issuer` and `CredentialType` values.

## 4. Rationale

The check uses the element field that each array field declares in the protocol definitions. `AcceptedCredentials` declares `Credential`. [XLS-70.8 §3.1.1.1](../../XLS-0070-credentials/70.8-fix-cleanup-3_5_0/README.md#3111-data-verification) states the same check for the credential arrays of `DepositPreauth`.

## 5. Security Considerations

The change only rejects transactions that the local checks of a server already reject. It does not change any ledger state.
