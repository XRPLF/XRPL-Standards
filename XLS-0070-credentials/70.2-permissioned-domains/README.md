<pre>
  xls: 70.2
  title: Permissioned Domains
  description: Creation of controlled environments with specific rules and restrictions to bridge decentralized blockchain and regulatory requirements
  implementation: https://github.com/XRPLF/rippled/pull/5161
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/228
  created: 2024-09-12
  updated: 2026-12-06
</pre>

# 70.2 Permissioned Domains

## 1. Abstract

The `PermissionedDomains` amendment uses credentials to define the members of a domain. [XLS-80](../../XLS-0080-permissioned-domains/README.md) holds the full specification. This patch lists the parts of [XLS-70](../README.md) that it changes.

## 2. Motivation

Domain checks read and delete `Credential` objects. A reader of XLS-70 must know which transactions other than those in XLS-70 can delete a credential.

## 3. Specification

### 3.1. Ledger Entry: `Credential`

#### 3.1.1. Domain Membership

An account is a member of a domain if it is the subject of a credential that is accepted, is not expired, and matches an `Issuer` and `CredentialType` pair in the domain's `AcceptedCredentials` ([XLS-80 §3.1.2.2](../../XLS-0080-permissioned-domains/README.md#3122-domain-membership)). One matching credential is enough. `CredentialIDs` is not used. The credential is found from the subject, issuer, and type ([XLS-70 §3.1.1](../README.md#311-object-identifier)).

#### 3.1.2. Deletion

Adds to [XLS-70 §3.1.6](../README.md#316-deletion): a transaction that checks domain membership when it is applied deletes each expired credential of the account that matches the domain. The deletion stays in the ledger although the transaction can fail with `tecEXPIRED`. The transactions that do this are defined in their own specifications, and some are gated by later amendments, for example a `Payment` or `OfferCreate` with a `DomainID` under `fixCleanup3_4_0`, a `VaultDeposit` into a private Vault, a `LoanSet` with a private `LoanBroker` ([XLS-70.8](../70.8-lending-protocol-v1_2/README.md)), and an MPT authorization for an MPT issuance with a `DomainID`.

When such a check runs, it deletes every expired matching credential, even if another matching credential is accepted and not expired. It then returns `tesSUCCESS` if an accepted matching credential remains. Otherwise it returns `tecEXPIRED` if it found an expired credential, and `tecNO_PERMISSION` if not. A `Payment` or `OfferCreate` with a `DomainID` skips the check for the domain owner, which is a member without a credential.

A check that runs before the transaction is applied cannot delete credentials. It does not count an expired credential as a match.

#### 3.1.3. Domain Rules

`PermissionedDomainSet` ([XLS-80 §3.2.3.1](../../XLS-0080-permissioned-domains/README.md#3231-data-verification)) requires the `Credentials` amendment. Each entry of its `AcceptedCredentials` uses the same `Issuer` and `CredentialType` checks as `AuthorizeCredentials` ([XLS-70 §3.6.3.1](../README.md#3631-data-verification)), with a maximum of 10 entries.

## 4. Rationale

The rules are in XLS-80 so that a domain has one definition for all the transactions that use it.

## 5. Security Considerations

See [XLS-80 §6](../../XLS-0080-permissioned-domains/README.md#6-security-considerations).
