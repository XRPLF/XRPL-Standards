<pre>
  xls: 70.8
  title: Credential Array Element Checks
  description: Rejects an AuthorizeCredentials or UnauthorizeCredentials entry that is not a Credential object
  implementation: https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/202
  created: 2026-12-05
  updated: 2026-12-06
</pre>

# 70.8 Credential Array Element Checks

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, a transaction fails with `temMALFORMED` if an entry of an array field is not the inner object that the array declares. For [XLS-70 §3.6.1.1](../README.md#3611-authorizecredentials-and-unauthorizecredentials), each entry of `AuthorizeCredentials` and `UnauthorizeCredentials` in a `DepositPreauth` transaction must be a `Credential` object.

## 2. Motivation

The binary format lets an array hold any inner object. The `DepositPreauth` transactor reads only the `Issuer` and `CredentialType` fields of each entry, and does not check the name of the entry. Without this amendment, the transaction engine accepts an entry with a different name that has those fields. The local checks of a server already reject such a transaction, so the result can depend on the path by which the transaction reaches the ledger.

The check applies to every array field of every transaction. This patch describes only its effect on the transactions in XLS-70.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `DepositPreauth`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to [XLS-70 §3.6.3.1](../README.md#3631-data-verification), before the other checks:

- With `fixCleanup3_5_0`: an entry of `AuthorizeCredentials` or `UnauthorizeCredentials` is not a `Credential` object. (`temMALFORMED`)
- Without `fixCleanup3_5_0`: the transaction engine does not check the name of an entry. The local checks of a server reject the transaction before it is relayed.

The check runs with the common transaction checks, after the flag check and before the checks of the `DepositPreauth` transaction.

## 4. Rationale

The check uses the element field that each array field declares in the protocol definitions. `AuthorizeCredentials`, `UnauthorizeCredentials`, and `AcceptedCredentials` all declare `Credential`.

## 5. Security Considerations

The change only rejects transactions that the local checks of a server already reject. It does not change any ledger state.
