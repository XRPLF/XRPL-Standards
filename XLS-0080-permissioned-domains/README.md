<pre>
  xls: 80
  title: Permissioned Domains
  description: Creation of controlled environments with specific rules and restrictions to bridge decentralized blockchain and regulatory requirements
  implementation: https://github.com/XRPLF/rippled/pull/5161
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/228
  requires: XLS-70
  created: 2024-09-12
  updated: 2026-12-06
</pre>

# Permissioned Domains

## 1. Abstract

This proposal introduces the concept of permissioned domains. Permissioned domains enable the creation of controlled environments within a broader system where specific rules and restrictions can be applied to user interactions and asset flow.

This proposal creates a `PermissionedDomain` ledger object, a `PermissionedDomainSet` transaction, and a `PermissionedDomainDelete` transaction.

## 2. Motivation

This approach aims to bridge the gap between the transparency and security benefits of decentralized blockchain technology and the regulatory requirements of traditional financial institutions.

### 2.1. Amendments

- `PermissionedDomains` (`featurePermissionedDomains`): the original amendment. It adds the `PermissionedDomain` ledger entry and the `PermissionedDomainSet` and `PermissionedDomainDelete` transactions. `PermissionedDomainSet` also requires the `Credentials` amendment ([XLS-70 §2.3](../XLS-0070-credentials/README.md#23-amendments)). The rules in this document apply under `PermissionedDomains` unless they name a later amendment.
- `PermissionedDEX`, a later feature amendment with its own XLS ([XLS-81 §3](../XLS-0081-permissioned-dex/README.md#3-specification)), as described in [XLS-80.1](./80.1-permissioned-dex/README.md):
  - for offers and payments with a `DomainID`, the domain owner is a member of its own domain
- `fixDirectoryLimit`, as described in [XLS-80.2](./80.2-fix-directory-limit/README.md):
  - removes the 262,144-page owner-directory limit that can make `PermissionedDomainSet` fail with `tecDIR_FULL`
- `fixCleanup3_1_3`, as described in [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md):
  - a new domain takes its `Sequence` and ID from the `TicketSequence` if `PermissionedDomainSet` uses a ticket
  - the `PermissionedDomain` invariant applies to every transaction, not only to a successful `PermissionedDomainSet`
  - a membership check stops and returns the error if it cannot delete an expired credential
- `Sponsor`, a later feature amendment with its own XLS ([XLS-68 §3.2.3.1](../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)), as described in [XLS-80.4](./80.4-sponsor/README.md):
  - a sponsor can pay the fee of the domain transactions, but cannot carry the reserve of a `PermissionedDomain` object
- `fixCleanup3_5_0`, as described in [XLS-80.5](./80.5-fix-cleanup-3_5_0/README.md):
  - an entry of `AcceptedCredentials` that is not a `Credential` object fails with `temMALFORMED`

## 3. Specification

This proposal builds on top of [XLS-70 (Credentials)](../XLS-0070-credentials/README.md), as credentials are needed for permissioning.

`PermissionedDomainSet` and `PermissionedDomainDelete` can be delegated as whole transactions under `PermissionDelegationV1_1` ([XLS-75 §3.3](../XLS-0075-permission-delegation/README.md#33-transaction-common-fields)). Both transactions can be inner transactions of a `Batch` ([XLS-56 §2.1](../XLS-0056-batch/README.md#21-transaction-common-fields)). Those specifications hold the rules.

**Terminology:**

- **Domain**: A collection of rules indicating what accounts may be a part of it. This spec includes credential-gating, but more options could be added in the future. A domain is focused on "who can participate". The "how they can participate" (e.g. what tokens they may use) aspect can be done in other ways in the primitives they're used.
- **Domain Rules**: The set of rules that govern a domain, i.e. the credentials it accepts.
- **Domain Owner**: The account that created a domain, and is the only one that can modify its rules or delete it.
- **Domain Member**: An account that satisfies the rules of the domain (i.e. has one of the credentials that are accepted by the domain). There is no explicit joining step; as long as the account has a valid credential, it is a member. See [Domain Membership](#3122-domain-membership).

### 3.1. Ledger Entry: `PermissionedDomain`

This object represents a permissioned domain.

#### 3.1.1. Object Identifier

**Key Space:** `0x006D` (`'m'`)

**Ledger Entry Type:** `0x0082`

**ID Calculation Algorithm:** The ID of this object is the `SHA512-Half` of the `PermissionedDomain` space key (`0x006D`, 2 bytes), the `Owner` (20-byte account ID), and the `Sequence` (4 bytes, big-endian), in that order.

This value will be used wherever a `DomainID` is required. The `DomainID` field is a `HASH256` field with field code 34.

#### 3.1.2. Fields

| Field Name          | Constant | Required | Internal Type | Default Value                   | Description                                                                                                                                                                                                                                                                                      |
| ------------------- | -------- | -------- | ------------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| LedgerIndex         | Yes      | Yes      | HASH256       | N/A                             | The unique ID of the ledger object.                                                                                                                                                                                                                                                              |
| Flags               | No       | Yes      | UINT32        | `0`                             | Flag values associated with this object.                                                                                                                                                                                                                                                         |
| LedgerEntryType     | Yes      | Yes      | UINT16        | `PermissionedDomain` (`0x0082`) | The ledger object's type (`PermissionedDomain`).                                                                                                                                                                                                                                                 |
| Owner               | Yes      | Yes      | ACCOUNT       | N/A                             | The account that controls the settings of the domain.                                                                                                                                                                                                                                            |
| OwnerNode           | No       | Yes      | UINT64        | N/A                             | A hint indicating which page of the sender's owner directory links to this object, in case the directory consists of multiple pages.                                                                                                                                                             |
| Sequence            | Yes      | Yes      | UINT32        | N/A                             | The `Sequence` value of the `PermissionedDomainSet` transaction that created this domain. Used in combination with the `Owner` to identify this domain. `fixCleanup3_1_3`: if that transaction used a ticket, this is its `TicketSequence` (see [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md)). |
| AcceptedCredentials | No       | Yes      | ARRAY         | N/A                             | The credentials that are accepted by the domain. Ownership of one of these credentials automatically makes you a member of the domain.                                                                                                                                                           |
| PreviousTxnID       | No       | Yes      | HASH256       | N/A                             | The identifying hash of the transaction that most recently modified this entry.                                                                                                                                                                                                                  |
| PreviousTxnLgrSeq   | No       | Yes      | UINT32        | N/A                             | The ledger index that contains the transaction that most recently modified this object.                                                                                                                                                                                                          |

The object has no flags. `Flags` is always `0`. The common `Sponsor` field is defined for every ledger entry under `Sponsor`, but no transaction sets it on a `PermissionedDomain` object (see [XLS-80.4](./80.4-sponsor/README.md)).

`AcceptedCredentials` is an `ARRAY` field with field code 28. Each entry is a `Credential` inner object (`OBJECT`, field code 33).

##### 3.1.2.1. `AcceptedCredentials`

This is an array of inner objects referencing a type of credential. The maximum length of this array is 10.

The array is sorted by `Issuer`, and then by `CredentialType`, so that searching it for a match is more performant. `Issuer` is compared as the 20-byte account ID, not as the base58 string. `CredentialType` is compared byte by byte, and a shorter value that is a prefix of a longer value comes first. Each `Issuer` and `CredentialType` pair is unique in the array. Each element is a `Credential` inner object.

| Field Name     | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                          |
| -------------- | -------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Issuer         | Yes      | string    | ACCOUNT       | N/A           | The issuer of the credential.                                                                                                                                                        |
| CredentialType | Yes      | string    | BLOB          | N/A           | A (hex-encoded) value to identify the type of credential from the issuer. The maximum length is 64 bytes ([XLS-70 §3.1.2.1](../XLS-0070-credentials/README.md#3121-credentialtype)). |

##### 3.1.2.2. Domain Membership

An account is a member of a domain if it has a valid credential for the domain. A valid credential is a `Credential` object ([XLS-70 §3.1](../XLS-0070-credentials/README.md#31-ledger-entry-credential)) that has these properties:

1. Its `Subject` is the account.
2. Its `Issuer` and `CredentialType` match one entry of the domain's `AcceptedCredentials`.
3. It has the `lsfAccepted` flag.
4. It is not expired: it has no `Expiration`, or the parent ledger's close time is not greater than its `Expiration`.

One valid credential is enough. The domain owner is not a member unless it has a valid credential. `PermissionedDEX` changes this for its transactions (see [XLS-80.1](./80.1-permissioned-dex/README.md)).

A transaction that uses a domain checks membership in one of two ways:

1. A check that does not change the ledger (for example, in preclaim) does not count an expired credential as a match. If the domain does not exist, the result is `tecOBJECT_NOT_FOUND`. If no match is valid, the result is `tecEXPIRED` if a matching credential is expired, and `tecNO_AUTH` if not.
2. A check that is part of the state changes first deletes each expired credential of the account that matches the domain. This includes a matching credential that is not accepted. If the transaction fails with `tecEXPIRED`, the deletions stay in the ledger. If it fails with a different result, they are discarded. If the domain does not exist, the result is `tecOBJECT_NOT_FOUND`. If an accepted matching credential remains, the account is a member. If not, the result is `tecEXPIRED` if a credential was deleted, and `tecNO_PERMISSION` if not. `fixCleanup3_1_3`: if the deletion of a credential fails, the check returns that error (see [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md)).

The transactions that use these checks, and the result codes that they return, are defined in their own specifications.

#### 3.1.3. Ownership

**Owner:** `Owner`

**Directory Registration:** The object is linked from the owner directory of the `Owner` account. `OwnerNode` holds the page of that directory.

#### 3.1.4. Reserves

**Reserve Requirement:** Standard

This object costs one owner reserve for the `Owner` account. The `Owner`'s `OwnerCount` goes up by 1 when the object is created, and down by 1 when it is deleted. `Sponsor` changes how the reserve check counts objects (see [XLS-80.4](./80.4-sponsor/README.md)).

#### 3.1.5. Deletion

**Deletion Transactions:** [`PermissionedDomainDelete`](#33-transaction-permissioneddomaindelete)

**Deletion Conditions:**

1. The account that sends the `PermissionedDomainDelete` transaction is the domain owner.

No other transaction deletes a `PermissionedDomain` object. A domain can be deleted while other objects (for example offers, Vaults, MPT issuances, or LoanBrokers) hold its ID in a `DomainID` field. After that, a membership check for the domain fails with `tecOBJECT_NOT_FOUND` (see [Domain Membership](#3122-domain-membership)), or with the result that the specification of that transaction defines.

**Account Deletion Blocker:** Yes

The `PermissionedDomain` object is a [deletion blocker](https://xrpl.org/docs/concepts/accounts/deleting-accounts/#requirements). An `AccountDelete` from an account that owns a domain fails with `tecHAS_OBLIGATIONS`.

#### 3.1.6. Invariants

Under `PermissionedDomains`, the `ValidPermissionedDomain` invariant checker checks each `PermissionedDomain` object that a successful `PermissionedDomainSet` creates or modifies. If a check fails, the transaction fails with `tecINVARIANT_FAILED`:

1. You cannot have a domain with no rules: `AcceptedCredentials` has at least 1 entry.
2. `AcceptedCredentials` has at most 10 entries.
3. The `Issuer` and `CredentialType` pairs in `AcceptedCredentials` are unique.
4. `AcceptedCredentials` is sorted by `Issuer`, and then by `CredentialType`.

`fixCleanup3_1_3` applies the invariant to every transaction (see [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md)).

The `PermissionedDomainSet` and `PermissionedDomainDelete` transactors have no transaction-specific invariant checks.

These general invariant checkers also apply to `PermissionedDomain` objects:

| Checker                       | What it checks                                                                                                                                                                                            | Gate                                                                                                           |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `LedgerEntryTypesMatch`       | A transaction does not change the type of an entry, and adds only known entry types.                                                                                                                      | None                                                                                                           |
| `AccountRootsDeletedClean`    | A deleted account has a zero owner count and leaves no owner directory behind.                                                                                                                            | Enforced with `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol`; before them, logged only |
| `ValidPermissionedDEX`        | A successful `Payment` or `OfferCreate` with a `DomainID` names a domain that exists after the transaction. See [XLS-81 §3.1.7](../XLS-0081-permissioned-dex/README.md#317-invariants).                   | `PermissionedDEX` (the field cannot be used before it)                                                         |
| `SponsorshipOwnerCountsMatch` | The change in the reserve that sponsors carry matches the change in the `Sponsor` fields of objects. A `PermissionedDomain` object never has a `Sponsor` field. See [XLS-80.4](./80.4-sponsor/README.md). | `Sponsor` (the field cannot be set before it)                                                                  |

No invariant checker tests that `Owner` and `Sequence` do not change after creation, or that the object ID matches `Owner` and `Sequence`. The transactors never change these fields.

#### 3.1.7. RPC Name

**RPC Type Name:** `permissioned_domain`

The `account_objects` and `ledger_data` methods accept `permissioned_domain` (or `PermissionedDomain`, not case-sensitive) as a type filter. `account_objects` with `deletion_blockers_only` includes `PermissionedDomain` objects.

The `ledger_entry` method accepts `permissioned_domain` as an object ID (64-character hex string), or as an object with `account` (the owner) and `seq` (the `Sequence`) fields. `seq` is an unsigned integer, or a string that holds a decimal unsigned 32-bit integer. The method fails with `malformedRequest` if the value is a string that is not a valid object ID, or is not a string or an object. With an object, it fails with `malformedRequest` if `account` or `seq` is missing or null, or if `seq` is not valid. It fails with `malformedAddress` if `account` is not a valid, nonzero account. If no ledger entry has the ID, the method fails with `entryNotFound`. If the entry with that ID is not a `PermissionedDomain`, it fails with `unexpectedLedgerType`.

#### 3.1.8. Example JSON

This is the object that the `PermissionedDomainSet` transaction in [its example](#325-example-json) creates, if that transaction has `Sequence` 5. `CredentialType` is `KYC` in hex. The `index` is computed from `Owner` and `Sequence`. The `OwnerNode`, `PreviousTxnID`, and `PreviousTxnLgrSeq` values are examples.

```json
{
  "LedgerEntryType": "PermissionedDomain",
  "Flags": 0,
  "Owner": "rPT1Sjq2YGrBMTttX4GZHjKu9dyfzbpAYe",
  "Sequence": 5,
  "AcceptedCredentials": [
    {
      "Credential": {
        "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
        "CredentialType": "4B5943"
      }
    }
  ],
  "OwnerNode": "0",
  "PreviousTxnID": "03CCB7EB8A2A5756079FC3CAC0A0EA2D42EB23CF19D4E871CF0FF3EAF8B21AA5",
  "PreviousTxnLgrSeq": 1234567,
  "index": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

### 3.2. Transaction: `PermissionedDomainSet`

This transaction creates or modifies a `PermissionedDomain` object.

**Transaction Type:** `62`

#### 3.2.1. Fields

| Field Name          | Required    | JSON Type | Internal Type | Default Value           | Description                                                                                                                                                                                                       |
| ------------------- | ----------- | --------- | ------------- | ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType     | Yes         | string    | UINT16        | `PermissionedDomainSet` | The transaction type (`PermissionedDomainSet`).                                                                                                                                                                   |
| Account             | Yes         | string    | ACCOUNT       | N/A                     | The account sending the transaction.                                                                                                                                                                              |
| DomainID            | Conditional | string    | HASH256       | N/A                     | The domain to modify. Must be included if modifying an existing domain.                                                                                                                                           |
| AcceptedCredentials | Yes         | array     | ARRAY         | N/A                     | The credentials that are accepted by the domain. Ownership of one of these credentials automatically makes you a member of the domain. The array has 1 to 10 entries. On modification, it replaces the full list. |

The inner objects of `AcceptedCredentials` have the fields in [`AcceptedCredentials`](#3121-acceptedcredentials). The array in the transaction does not need to be sorted.

The transaction has no flags of its own. Only the universal transaction flags are allowed.

#### 3.2.2. Transaction Fee

**Fee Structure:** Standard

#### 3.2.3. Failure Conditions

##### 3.2.3.1. Data Verification

1. The `PermissionedDomains` amendment is not enabled. (`temDISABLED`)
2. The `Credentials` amendment is not enabled. (`temDISABLED`)
3. `Flags` has a flag that is not a universal transaction flag. (`temINVALID_FLAG`)
4. The `AcceptedCredentials` array is empty. (`temARRAY_EMPTY`)
5. The `AcceptedCredentials` array is too long (limit 10). (`temARRAY_TOO_LARGE`)
6. Any credential in `AcceptedCredentials` has a zero `Issuer`. (`temINVALID_ACCOUNT_ID`)
7. Any credential in `AcceptedCredentials` has an empty `CredentialType`. (`temMALFORMED`)
8. Any credential in `AcceptedCredentials` has a `CredentialType` longer than 64 bytes ([XLS-70 §3.1.2.1](../XLS-0070-credentials/README.md#3121-credentialtype)). (`temMALFORMED`)
9. Two credentials in `AcceptedCredentials` have the same `Issuer` and `CredentialType`. (`temMALFORMED`)
10. `DomainID` is included and is zero. (`temMALFORMED`)

Checks 6 to 9 run on each entry in array order, so the first entry that fails a check decides the result. `fixCleanup3_5_0` adds a check after check 3 (see [XLS-80.5](./80.5-fix-cleanup-3_5_0/README.md)). The common transaction checks (for example of `Fee`, signatures, `Delegate`, and `Sponsor`) also apply.

##### 3.2.3.2. Protocol-Level Failures

1. `Issuer` doesn't exist on one or more of the credentials in `AcceptedCredentials`. (`tecNO_ISSUER`)
2. `DomainID` is included and that domain doesn't exist. (`tecNO_ENTRY`)
3. `DomainID` is included and the `Account` isn't the domain owner. (`tecNO_PERMISSION`)
4. `DomainID` is not included, and the `Account`'s XRP balance after the transaction fee is less than the reserve for its current owned objects plus one. (`tecINSUFFICIENT_RESERVE`)
5. `DomainID` is not included, and the `Account`'s owner directory is full. (`tecDIR_FULL`) `fixDirectoryLimit` changes when a directory is full (see [XLS-80.2](./80.2-fix-directory-limit/README.md)).

Checks 1 to 3 run before the transaction is applied. Check 1 runs on each entry in array order. Checks 4 and 5 run when the transaction is applied, after the fee is paid. A modification has no reserve check.

#### 3.2.4. State Changes

If the transaction is successful:

1. The `AcceptedCredentials` of the transaction are sorted by `Issuer`, and then by `CredentialType`.
2. If `DomainID` is included, the `AcceptedCredentials` of that `PermissionedDomain` object are replaced by the sorted list. No other field changes, except `PreviousTxnID` and `PreviousTxnLgrSeq`. Objects that hold the domain's ID in a `DomainID` field do not change.
3. If `DomainID` is not included, a new `PermissionedDomain` object is created with `Owner` set to the `Account`, `Sequence` set to the transaction's `Sequence`, `Flags` set to `0`, and the sorted `AcceptedCredentials`. Its ID is computed from `Owner` and `Sequence` (see [Object Identifier](#311-object-identifier)). The object is added to the last page of the `Account`'s owner directory, and `OwnerNode` is set to that page. The `Account`'s `OwnerCount` goes up by 1. `fixCleanup3_1_3` changes the `Sequence` if the transaction uses a ticket (see [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md)).

#### 3.2.5. Example JSON

This transaction creates a domain that accepts the `KYC` credential (`4B5943` in hex) from the issuer `rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA`. For ease of reading, the signature fields are left out.

```json
{
  "TransactionType": "PermissionedDomainSet",
  "Account": "rPT1Sjq2YGrBMTttX4GZHjKu9dyfzbpAYe",
  "Fee": "10",
  "Sequence": 5,
  "AcceptedCredentials": [
    {
      "Credential": {
        "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
        "CredentialType": "4B5943"
      }
    }
  ]
}
```

### 3.3. Transaction: `PermissionedDomainDelete`

This transaction deletes a `PermissionedDomain` object.

**Transaction Type:** `63`

#### 3.3.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value              | Description                                        |
| --------------- | -------- | --------- | ------------- | -------------------------- | -------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `PermissionedDomainDelete` | The transaction type (`PermissionedDomainDelete`). |
| Account         | Yes      | string    | ACCOUNT       | N/A                        | The account sending the transaction.               |
| DomainID        | Yes      | string    | HASH256       | N/A                        | The domain to delete.                              |

The transaction has no flags of its own. Only the universal transaction flags are allowed. `PermissionedDomainDelete` does not require the `Credentials` amendment.

#### 3.3.2. Transaction Fee

**Fee Structure:** Standard

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. The `PermissionedDomains` amendment is not enabled. (`temDISABLED`)
2. `Flags` has a flag that is not a universal transaction flag. (`temINVALID_FLAG`)
3. `DomainID` is zero. (`temMALFORMED`)

The common transaction checks (for example of `Fee`, signatures, `Delegate`, and `Sponsor`) also apply.

##### 3.3.3.2. Protocol-Level Failures

1. The domain specified in `DomainID` doesn't exist. (`tecNO_ENTRY`)
2. The account isn't the owner of the domain. (`tecNO_PERMISSION`)

A domain can be deleted while other objects hold its ID in a `DomainID` field. The transaction does not check for such objects.

#### 3.3.4. State Changes

If the transaction is successful:

1. It deletes the `PermissionedDomain` object, and removes it from the owner's owner directory. If that directory becomes empty, its root page stays.
2. The owner's `OwnerCount` goes down by 1.
3. Objects that hold the domain's ID in a `DomainID` field do not change.

#### 3.3.5. Example JSON

This transaction deletes the domain in the [`PermissionedDomain` example](#318-example-json). For ease of reading, the signature fields are left out.

```json
{
  "TransactionType": "PermissionedDomainDelete",
  "Account": "rPT1Sjq2YGrBMTttX4GZHjKu9dyfzbpAYe",
  "Fee": "10",
  "Sequence": 6,
  "DomainID": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

## 4. Rationale

The ledger object is named `PermissionedDomain`, not just `Domain`. The term `Domain` is already used in the [account settings](https://xrpl.org/docs/references/protocol/transactions/types/accountset/#domain), so it would be confusing to use just the term `Domain` for this.

A domain cannot AND credentials together, because it is difficult to make a clean design for that capability.

All the domain rules are in one object. A ledger object for each domain rule would remove any limitations on how many rules a domain could have, but this won't work. The ledger needs to be able to iterate through the domain rules to ensure that all of them are being adhered to. If a domain owner has millions of objects (or millions of rules), then iterating through all of those objects becomes prohibitively expensive from a performance standpoint.

## 5. Backwards Compatibility

This feature requires the `PermissionedDomains` amendment. Since this feature doesn't bring any functionality to the XRPL by itself, it will be gated by other amendments that use it instead.

## 6. Security Considerations

### 6.1. Issuer Trust

Relying on external issuers for credentials requires a degree of trust. If issuer credentials are compromised or forged, the system will be vulnerable.

### 6.2. Domain Creator Trust

While users can create their own domains, trust in the domain creator remains crucial. Malicious domain creators (or hackers) could potentially expose domain users to illegal liquidity.

# Appendix

## Appendix A: FAQ

### A.1: Can a domain owner also be a credential issuer?

Yes.

### A.2: Can other rule types be added to domains?

Yes, if there is a need (though they must be focused on "who can participate" rather than other aspects of participation, like tokens). If you have any in mind, please mention them below.

### A.3: Does the domain owner have any special powers over the accepted credentials?

No, unless they are also the issuer of said credential.

### A.4: Does the domain owner need to hold the credentials?

No, not to own the domain. To be a member of the domain, the owner needs a valid credential, the same as any other account. The transactions in [XLS-81 §3](../XLS-0081-permissioned-dex/README.md#3-specification) are an exception (see [XLS-80.1](./80.1-permissioned-dex/README.md)).

## Appendix B: Changelog

- [XLS-80.1](./80.1-permissioned-dex/README.md): `PermissionedDEX` ([XLS-81 §3](../XLS-0081-permissioned-dex/README.md#3-specification)). The domain owner is a member of its own domain for offers and payments.
- [XLS-80.2](./80.2-fix-directory-limit/README.md): `fixDirectoryLimit`. Removes the owner-directory page limit.
- [XLS-80.3](./80.3-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. Ticket sequence for new domains, an invariant for every transaction, and errors from expired-credential deletion.
- [XLS-80.4](./80.4-sponsor/README.md): `Sponsor` ([XLS-68 §3.2.3.1](../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)). A sponsor can pay the fee of the domain transactions, but cannot carry the reserve of a domain.
- [XLS-80.5](./80.5-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. An `AcceptedCredentials` entry must be a `Credential` object.
