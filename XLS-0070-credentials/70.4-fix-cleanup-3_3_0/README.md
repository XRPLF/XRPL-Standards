<pre>
  xls: 70.4
  title: Pseudo-Account Credential Checks
  description: Prevents credentials for pseudo-accounts and deposit preauthorization of pseudo-accounts
  implementation: https://github.com/XRPLF/rippled/commit/d569f7db9e5869df2cfa7d365275ac25ef2852b2; https://github.com/XRPLF/rippled/commit/a12ab0496cb450fa6ea235a612cd15d2dc4937bc
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-15
</pre>

# 70.4 Pseudo-Account Credential Checks

## 1. Abstract

Under the `fixCleanup3_3_0` amendment:

- **No credentials for pseudo-accounts.** `CredentialCreate` fails with `tecPSEUDO_ACCOUNT` if `Subject` is a [pseudo-account](../../XLS-0064-pseudo-account/README.md#322-failure-conditions).
- **No preauthorization of pseudo-accounts.** `DepositPreauth` fails with `tecPSEUDO_ACCOUNT` if `Authorize` names a pseudo-account.

## 2. Motivation

A pseudo-account cannot sign a transaction. It can never accept a credential, and it can never send a payment that a preauthorization allows. Without this amendment, an issuer can create credentials for a pseudo-account. These credentials put objects in the pseudo-account's owner directory. The pseudo-account cannot use or remove them itself.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `CredentialCreate`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Adds to [XLS-70 §3.3.3.2](../README.md#3332-protocol-level-failures), after the duplicate check:

- The account in `Subject` is a pseudo-account. (`tecPSEUDO_ACCOUNT`)

### 3.2. Transaction: `DepositPreauth`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Adds to the `Authorize` checks in [XLS-70 §3.6.3.2](../README.md#3632-protocol-level-failures), after the check that the account exists:

- The account in `Authorize` is a pseudo-account. (`tecPSEUDO_ACCOUNT`)

The `AuthorizeCredentials` checks do not change.

## 4. Rationale

The checks use the pseudo-account definition in [XLS-64 §3.1](../../XLS-0064-pseudo-account/README.md#31-ledger-entry-accountroot). Credentials that already exist for a pseudo-account stay in the ledger. The issuer can delete them with `CredentialDelete`.

## 5. Security Considerations

The change prevents objects in a pseudo-account's owner directory that no person controls.
