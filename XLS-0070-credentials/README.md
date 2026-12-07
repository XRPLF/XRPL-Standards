<pre>
  xls: 70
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

# On-Chain Credentials

## 1. Abstract

This proposal outlines the issuance, storage, and verification of credentials directly on the XRP Ledger, while still supporting the privacy needs of users. This design adds support for creating, accepting, and deleting credentials. It also extends the existing [Deposit Authorization](https://xrpl.org/docs/concepts/accounts/depositauth) feature, allowing accounts to not only allowlist specific accounts, but also allowlist accounts with specific credentials.

## 2. Motivation

The XRPL DID (Digital Identifier) amendment ([XLS-40](https://github.com/XRPLF/XRPL-Standards/tree/master/XLS-0040-decentralized-identity)) empowers users to manage their digital identities on the XRP Ledger. While this amendment adds support for on-chain identity management and simplifies off-chain credential usage, maximizing blockchain technology's full potential for credential handling requires on-chain solutions. This document proposes a design to bridge this gap.

On-chain credentialing can streamline various processes within the XRPL ecosystem. For example, financial institutions can issue credentials on the XRP Ledger, attesting to a user's identity and compliance. This eliminates the need for repeated [KYC (Know Your Customer)](https://en.wikipedia.org/wiki/Know_your_customer) checks across different platforms, fostering a smoother user experience. By enabling secure credential management, this proposal unlocks the potential for a new wave of trust-based applications within the XRPL ecosystem.

### 2.1. Background: DIDs and Verifiable Credentials (VCs)

A [verifiable credential](https://en.wikipedia.org/wiki/Verifiable_credentials) (VC), as defined by the [W3C specification](https://www.w3.org/TR/vc-data-model-2.0/), is a secure and tamper-evident way to represent information about a subject, such as an individual, organization, or even an IoT device. These credentials are issued by a trusted entity and can be verified by third parties without directly involving the issuer at all.

For a clearer understanding of the relationship between [DIDs (Decentralized Identifiers)](https://en.wikipedia.org/wiki/Decentralized_identifier) and VCs, consider the following analogy. A DID serves as a unique identifier for an entity, similar to a fingerprint or a photo of a person (their physical characteristics). In contrast, a VC acts as a verifiable piece of information associated with that DID, much like a driver's license or passport. When a third party needs to verify an identity claim, they can examine the VC presented by the entity and ensure it aligns with the corresponding DID (such as comparing the photo on a driver's license to the physical characteristics of the person to whom it supposedly belongs).

### 2.2. Basic Flow

This example scenario features three parties with different roles:

- Verity is a regulated business that wants to interact only with properly KYC'd accounts, to ensure legal compliance. This makes Verity an _authorizer_ or _verifier_ because they configure which accounts are allowed (authorized) to interact with them.
- Isabel is a credential issuer that vets accounts and issues credentials on-chain attesting that the accounts are who they say they are.
- Alice is a user who wants to interact with Verity.

The authorization flow in this scenario works as follows:

1. Verity sets up her account so that only authorized accounts can interact with it. Since she trusts Isabel to properly vet accounts and issue credentials attesting to that, she configures her account to accept credentials issued by Isabel.
2. Alice submits her KYC documents to Isabel privately, off-chain.
3. Isabel examines Alice's documents and creates a credential on-chain attesting to Alice's trustworthiness.
4. Alice accepts the credential, making it valid.
5. Alice can now interact with/send funds to Verity.

Importantly, the KYC documents that Alice sends to Isabel can include personally identifiable or private information that's needed to verify Alice's identity, but this information is never published or stored on-chain and Verity never needs to see it. Also, other businesses that trust Isabel can accept the same credentials so Alice does not need to repeatedly re-verify for every party she wants to interact with.

### 2.3. Amendments

- `Credentials` (`featureCredentials`): the original amendment. It adds the `Credential` ledger entry, the `CredentialCreate`, `CredentialAccept`, and `CredentialDelete` transactions, the `AuthorizeCredentials` and `UnauthorizeCredentials` fields of `DepositPreauth`, and the `CredentialIDs` field. The rules in this document apply under `Credentials` unless they name a later amendment.
- `fixInvalidTxFlags`, as described in [XLS-70.1](./70.1-fix-invalid-tx-flags/README.md):
  - `CredentialCreate`, `CredentialAccept`, and `CredentialDelete` fail with `temINVALID_FLAG` if a non-universal flag is set
- `fixDirectoryLimit`, as described in [XLS-70.3](./70.3-fix-directory-limit/README.md):
  - removes the 262,144-page owner-directory limit that can make `CredentialCreate` and `DepositPreauth` fail with `tecDIR_FULL`
- `fixCleanup3_1_3`, as described in [XLS-70.4](./70.4-fix-cleanup-3_1_3/README.md):
  - a transaction stops and returns the error if it cannot delete an expired credential
- `fixCleanup3_3_0`, as described in [XLS-70.5](./70.5-fix-cleanup-3_3_0/README.md):
  - `CredentialCreate` cannot name a pseudo-account as `Subject`, and `DepositPreauth` cannot authorize a pseudo-account
- `fixCleanup3_4_0`, as described in [XLS-70.7](./70.7-fix-cleanup-3_4_0/README.md):
  - a zero entry in `CredentialIDs` fails with `temMALFORMED`
- `fixCleanup3_5_0`, as described in [XLS-70.8](./70.8-fix-cleanup-3_5_0/README.md):
  - an entry of `AuthorizeCredentials` or `UnauthorizeCredentials` that is not a `Credential` object fails with `temMALFORMED`
- Later feature amendments that have their own XLS and change Credentials behavior:
  - `Sponsor` ([XLS-68 §3.2](../XLS-0068-sponsored-fees-and-reserves/README.md#32-ledger-entries-common-fields)), as described in [XLS-70.6](./70.6-sponsor/README.md): a sponsor can carry the reserve of a `Credential` or a credential `DepositPreauth`
  - `PermissionedDomains` ([XLS-80 §3.1.2.2](../XLS-0080-permissioned-domains/README.md#3122-domain-membership)), as described in [XLS-70.2](./70.2-permissioned-domains/README.md): domain membership is a set of accepted credentials, and domain checks delete expired credentials
- Draft amendments (`Supported::No` in rippled 3.5.0) that change Credentials behavior:
  - `SmartEscrow` ([XLS-100 §3.5.3.2](../XLS-0100-smart-escrows/README.md#3532-protocol-level-failures)), as described in [XLS-70.9](./70.9-smart-escrow/README.md): `EscrowFinish` runs the credential deletion and preauthorization checks before its crypto-condition check
  - `LendingProtocolV1_2` ([XLS-66.7.2 §3.3.1](../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md#331-failure-conditions)), as described in [XLS-70.10](./70.10-lending-protocol-v1_2/README.md): a `LoanSet` with a private `LoanBroker` deletes expired credentials of the Borrower

## 3. Specification

We propose:

- Creating a `Credential` ledger object
- Creating a `CredentialCreate` transaction type
- Creating a `CredentialAccept` transaction type
- Creating a `CredentialDelete` transaction type
- Modifying the `DepositPreauth` ledger object
- Modifying the `DepositPreauth` transaction
- Modifying other transactions that are affected by Deposit Authorization

This feature requires the `Credentials` amendment. Later amendments change some of these rules (see [Amendments](#23-amendments)).

`CredentialCreate`, `CredentialAccept`, `CredentialDelete`, and `DepositPreauth` can be delegated as whole transactions under `PermissionDelegationV1_1` ([XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions)). The `PaymentMint` and `PaymentBurn` granular permissions allow the `CredentialIDs` field ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)). All four transactions can be inner transactions of a `Batch` ([XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)). Those specifications hold the rules.

This proposal only supports blocking the interactions that Deposit Authorization supports, such as direct payments. However, future proposals could add support for credential-gating in other parts of the XRPL, such as AMMs or lending pools.

**Terminology:**

- **Credential**: A representation of one or more assertions made by an issuer. For example, a passport is a representation of the assertion that a person is a citizen of a given country.
- **Issuer**: The account that creates (issues) the credential. For example, a passport is issued by a country's government.
- **Subject**: The account that the credential is issued to. For example, a passport is issued to a specific person.
- **Allowlist**: A list of accounts that are allowed to do a given action, or (if used as a verb) the action of adding an account to said list.
- **Preauthorization**: Essentially the same thing as allowlisting.

_Note: These definitions do not directly match the definitions listed in the [W3C Verifiable Credentials spec](https://www.w3.org/TR/vc-data-model-2.0/#terminology). These terms are used in a slightly different way in the context of this spec._

In the Example JSON sections, a trusted issuer, Isabel, is issuing a credential that indicates that Alice is KYC'd. Verity is setting up her account to only interact with accounts that Isabel has attested to being properly KYC'd. For ease of reading, some of the common transaction fields, such as signatures and public keys, have been left out of these examples.

### 3.1. Ledger Entry: `Credential`

This ledger object is an on-chain representation of a credential.

#### 3.1.1. Object Identifier

**Key Space:** `0x0044` (`'D'`)

**Ledger Entry Type:** `0x0081`

**ID Calculation Algorithm:** The ID of this object is the `SHA512-Half` of the key space as a 16-bit big-endian integer, the 20-byte `Subject`, the 20-byte `Issuer`, and the bytes of `CredentialType` (with no length prefix), in that order.

#### 3.1.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                                                                             |
| ----------------- | -------- | -------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `Credential`  | The ledger object's type (`Credential`).                                                                                                                                                |
| Flags             | No       | Yes      | UINT32        | `0`           | Flag values associated with this object.                                                                                                                                                |
| Sponsor           | No       | No       | ACCOUNT       | N/A           | `Sponsor` amendment: the account that carries the reserve of this object. See [XLS-70.6](./70.6-sponsor/README.md).                                                                     |
| Subject           | Yes      | Yes      | ACCOUNT       | N/A           | The account that the credential is for.                                                                                                                                                 |
| Issuer            | Yes      | Yes      | ACCOUNT       | N/A           | The issuer of the credential.                                                                                                                                                           |
| CredentialType    | Yes      | Yes      | BLOB          | N/A           | A (hex-encoded) value to identify the type of credential from the issuer. This field is limited to a maximum length of 64 bytes.                                                        |
| Expiration        | Yes      | No       | UINT32        | N/A           | Optional credential expiration.                                                                                                                                                         |
| URI               | Yes      | No       | BLOB          | N/A           | Optional additional data about the credential (such as a link to the VC document). This field isn't checked for validity and is limited to a maximum length of 256 bytes.               |
| SubjectNode       | No       | No       | UINT64        | N/A           | A hint indicating which page of the subject's owner directory links to this object, in case the directory consists of multiple pages. Not present if `Subject` is the same as `Issuer`. |
| IssuerNode        | No       | Yes      | UINT64        | N/A           | A hint indicating which page of the issuer's owner directory links to this object, in case the directory consists of multiple pages.                                                    |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | The identifying hash of the transaction that most recently modified this object.                                                                                                        |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | The index of the ledger that contains the transaction that most recently modified this object.                                                                                          |

##### 3.1.2.1. `CredentialType`

This value is similar to the NFT `Taxon` value, where the value's meaning will be decided by the issuer. It may be the same as a claim in a VC, but could also represent a subset of such a claim.

It has a maximum length of 64 bytes, and cannot be an empty string.

##### 3.1.2.2. `Expiration`

`Expiration` is in seconds since the Ripple Epoch. A credential is expired when the parent ledger's close time is greater than `Expiration`. A credential without `Expiration` never expires.

#### 3.1.3. Flags

| Flag Name     | Flag Value   | Description                                                        |
| ------------- | ------------ | ------------------------------------------------------------------ |
| `lsfAccepted` | `0x00010000` | Whether the subject of the credential has accepted the credential. |

The `lsfAccepted` flag represents whether the subject of the credential has accepted the credential. If this flag is disabled, the issuer is responsible for this ledger entry's reserve; if the flag is enabled, the subject of the credential is responsible for the reserve instead. This flag is disabled by default, but is enabled as the result of a successful `CredentialAccept` transaction.

A credential should not be considered "valid" until it has been accepted.

#### 3.1.4. Ownership

**Directory Registration:** The `Credential` object is in the owner directories of both the `Subject` and the `Issuer` (similar to a trust line or escrow). If `Subject` and `Issuer` are the same account, the object is in that account's owner directory one time, and `SubjectNode` is not present.

#### 3.1.5. Reserves

**Reserve Requirement:** Standard

This object costs one owner reserve for either the issuer or the subject of the credential, depending on whether the subject has accepted it. A self-issued credential (`Subject` is the same as `Issuer`) costs one owner reserve for that account.

#### 3.1.6. Deletion

**Deletion Transactions:** `CredentialDelete` (see [Transaction: `CredentialDelete`](#35-transaction-credentialdelete) for who can send it). An expired credential is also deleted by `CredentialAccept` and by the transactions in [Transaction: Common Fields](#37-transaction-common-fields). These transactions delete the expired credential and fail with `tecEXPIRED`. The deletion stays in the ledger although the transaction fails. Under `PermissionedDomains`, transactions that check domain membership also delete expired credentials (see [XLS-70.2](./70.2-permissioned-domains/README.md)). Under `LendingProtocolV1_2`, a `LoanSet` with a private `LoanBroker` also deletes expired credentials (see [XLS-70.10](./70.10-lending-protocol-v1_2/README.md)).

**Account Deletion Blocker:** No

The `Credential` object is not a [deletion blocker](https://xrpl.org/docs/concepts/accounts/deleting-accounts/#requirements).

In other words, if the `Subject` or `Issuer` deletes their account, the `Credential` object will automatically be deleted (rather than prevent them from deleting their account).

#### 3.1.7. Invariants

The following rules hold for every `Credential` object. No invariant checker tests them. The checks in `CredentialCreate`, `CredentialAccept`, and `CredentialDelete` enforce them.

1. If the `lsfAccepted` flag is off, the burden of reserve is with the issuer. The credential is in the issuer's owner directory, and also in the subject's owner directory if the subject is a different account.
2. If the `lsfAccepted` flag is on, the burden of reserve is with the subject. The credential is in the owner directories of both the subject and the issuer. A self-issued credential always has `lsfAccepted` on, and is in that account's owner directory one time.

These general invariant checkers also apply to `Credential` and `DepositPreauth` objects:

| Checker                       | What it checks                                                                                                                                                                              | Gate                                                                                                           |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `LedgerEntryTypesMatch`       | A transaction does not change the type of an entry, and adds only known entry types.                                                                                                        | None                                                                                                           |
| `AccountRootsDeletedClean`    | A deleted account has a zero owner count and leaves none of the objects that `AccountDelete` must delete.                                                                                   | Enforced with `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol`; before them, logged only |
| `SponsorshipOwnerCountsMatch` | The change in the reserve that sponsors carry matches the change in the `Sponsor` fields of objects, including `Credential` and `DepositPreauth`. See [XLS-70.6](./70.6-sponsor/README.md). | `Sponsor` (the field cannot be set before it)                                                                  |
| `ValidPseudoAccounts`         | Each new entry in the owner directory of a pseudo-account belongs to its AMM, Vault, or LoanBroker. A `Credential` with a pseudo-account subject fails this check.                          | `fixCleanup3_5_0`. `CredentialCreate` rejects such a subject first, under `fixCleanup3_3_0`.                   |
| `ValidPermissionedDomain`     | The `AcceptedCredentials` of a domain have 1 to 10 entries, with no duplicates, in sorted order. See [XLS-70.2](./70.2-permissioned-domains/README.md).                                     | `PermissionedDomains`; the checks of failed and unrelated transactions need `fixCleanup3_1_3`                  |

The three credential transactions and `DepositPreauth` have no transaction-specific invariant checks.

#### 3.1.8. RPC Name

The RPC name is `credential`. The `ledger_entry` method accepts `credential` as an object ID, or as an object with `subject`, `issuer`, and `credential_type` (hex) fields.

#### 3.1.9. Example JSON

This is the object that the `CredentialCreate` transaction in [its example](#335-example-json) creates. `CredentialType` is `KYC` in hex, `URI` is `isabel.com/credentials/kyc/alice` in hex, and `Expiration` is the end of 2024. The `PreviousTxnID` and `PreviousTxnLgrSeq` values are examples.

```json
{
  "LedgerEntryType": "Credential",
  "Flags": 0,
  "Subject": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
  "CredentialType": "4B5943",
  "Expiration": 789004799,
  "URI": "69736162656C2E636F6D2F63726564656E7469616C732F6B79632F616C696365",
  "IssuerNode": "0",
  "SubjectNode": "0",
  "PreviousTxnID": "03CCB7EB8A2A5756079FC3CAC0A0EA2D42EB23CF19D4E871CF0FF3EAF8B21AA5",
  "PreviousTxnLgrSeq": 1234567,
  "index": "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
}
```

### 3.2. Ledger Entry: `DepositPreauth`

The `DepositPreauth` object tracks a preauthorization from one account to another. This object already exists on the XRPL, but is being extended as a part of this spec to also support credential preauthorization.

#### 3.2.1. Object Identifier

**Key Space:** `0x0070` (`'p'`) for an account-based object, and `0x0050` (`'P'`) for a credential-based object. The ledger entry type is `0x0070` for both.

**ID Calculation Algorithm:** An account-based `DepositPreauth` object has the existing ID: the `SHA512-Half` of the key space `'p'`, the `Account`, and the `Authorize` account. A credential-based `DepositPreauth` object has a different key space (`'P'`), so that the two kinds cannot collide. Its ID is the `SHA512-Half` of these values, in this order:

1. The key space `'P'`, as a 16-bit big-endian integer.
2. The 20-byte `Account`.
3. One 32-byte hash for each credential in `AuthorizeCredentials`. Each hash is the `SHA512-Half` of the 20-byte `Issuer` and the bytes of `CredentialType` (with no length prefix). The hashes are in the order of the credentials sorted by `Issuer`, then by `CredentialType`. Both sorts compare bytes, and a `CredentialType` that is a prefix of a longer one comes first.
4. The number of credentials, as a 64-bit big-endian integer.

#### 3.2.2. Fields

<details>
<summary>

As a reference, [here](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/depositpreauth/#depositpreauth-fields) are the existing fields for the `DepositPreauth` object.

</summary>

| Field Name          | Required? | JSON Type | Internal Type | Description                                                                                                                                                                                                                                                                                  |
| ------------------- | --------- | --------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Account`           | ✔️        | `string`  | `AccountID`   | The account that granted the preauthorization (the destination of the preauthorized payments).                                                                                                                                                                                               |
| `Authorize`         | ✔️        | `string`  | `AccountID`   | The account that received the preauthorization (the sender of the preauthorized payments).                                                                                                                                                                                                   |
| `LedgerEntryType`   | ✔️        | `string`  | `UInt16`      | The value `0x0070`, mapped to the string `"DepositPreauth"`, indicates that this is a `DepositPreauth` object.                                                                                                                                                                               |
| `OwnerNode`         | ✔️        | `string`  | `UInt64`      | A hint indicating which page of the sender's owner directory links to this object, in case the directory consists of multiple pages. Note: The object does not contain a direct link to the owner directory containing it, since that value can be derived from the `Account.PreviousTxnID`. |
| `PreviousTxnID`     | ✔️        | `string`  | `Hash256`     | The identifying hash of the transaction that most recently modified this object.                                                                                                                                                                                                             |
| `PreviousTxnLgrSeq` | ✔️        | `number`  | `UInt32`      | The index of the ledger that contains the transaction that most recently modified this object.                                                                                                                                                                                               |

</details>

We propose these modifications:

| Field Name           | Constant | Required    | Internal Type | Default Value | Description                                                                                                                                     |
| -------------------- | -------- | ----------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Authorize            | Yes      | Conditional | ACCOUNT       | N/A           | The account that received the preauthorization (the sender of the preauthorized payments). This field already exists, but is becoming optional. |
| AuthorizeCredentials | Yes      | Conditional | ARRAY         | N/A           | The credential(s) that received the preauthorization. (Any account with these credentials can send preauthorized payments).                     |
| Sponsor              | No       | No          | ACCOUNT       | N/A           | `Sponsor` amendment: the account that carries the reserve of this object. See [XLS-70.6](./70.6-sponsor/README.md).                             |

A valid `DepositPreauth` object must have **exactly one of** the `Authorize` field or the `AuthorizeCredentials` field.

##### 3.2.2.1. `AuthorizeCredentials`

This field is an array of `Credential` inner objects. The contents of these inner objects determine the credential(s) that are accepted. The object stores them sorted by `Issuer`, then by `CredentialType`, in the byte order of [Object Identifier](#321-object-identifier).

If more than one credential is included in the list, all of those credentials must be included (effectively ANDing them together).

The list has a minimum size of 1 and a maximum size of 8 credentials.

| Field Name     | Required | JSON Type | Internal Type | Description                                                               |
| -------------- | -------- | --------- | ------------- | ------------------------------------------------------------------------- |
| Issuer         | Yes      | string    | ACCOUNT       | The issuer of the credential.                                             |
| CredentialType | Yes      | string    | BLOB          | A (hex-encoded) value to identify the type of credential from the issuer. |

#### 3.2.3. Ownership

The ownership of this ledger entry does not change.

#### 3.2.4. Reserves

The reserves of this ledger entry do not change.

#### 3.2.5. Deletion

The deletion rules of this ledger entry do not change.

#### 3.2.6. Invariants

The following rules hold for every `DepositPreauth` object. No invariant checker tests them. The checks in the `DepositPreauth` transaction enforce them. The general checkers in [Invariants](#317-invariants) also apply.

1. A `DepositPreauth` ledger object always has exactly one of the `Authorize` field and the `AuthorizeCredentials` field.
2. If the `AuthorizeCredentials` field is included, the array contains between 1 and 8 credentials, with no duplicates.

#### 3.2.7. RPC Name

The RPC name (`deposit_preauth`) does not change. The `ledger_entry` method accepts `deposit_preauth` as an object ID, or as an object with `owner` and exactly one of `authorized` (an account) and `authorized_credentials` (an array of objects with `issuer` and `credential_type`).

#### 3.2.8. Example JSON

This is the object that the `DepositPreauth` transaction in [its example](#365-example-json) creates. The `PreviousTxnID` and `PreviousTxnLgrSeq` values are examples.

```json
{
  "LedgerEntryType": "DepositPreauth",
  "Flags": 0,
  "Account": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "AuthorizeCredentials": [
    {
      "Credential": {
        "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
        "CredentialType": "4B5943"
      }
    }
  ],
  "OwnerNode": "0",
  "PreviousTxnID": "EBB5B683BDA8D1FF0D89E886D133C3FC1AC73C207227342C7454A145DCBC7F07",
  "PreviousTxnLgrSeq": 1234570,
  "index": "A21A8FAA696997F3567B9C868D79B642340515C4C17E8728EE39979B73843E10"
}
```

### 3.3. Transaction: `CredentialCreate`

This transaction creates a `Credential` object. It must be sent by the issuer.

#### 3.3.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value      | Description                                                                        |
| --------------- | -------- | --------- | ------------- | ------------------ | ---------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `CredentialCreate` | The transaction type (`CredentialCreate`).                                         |
| Account         | Yes      | string    | ACCOUNT       | N/A                | The issuer of the credential.                                                      |
| Subject         | Yes      | string    | ACCOUNT       | N/A                | The subject of the credential.                                                     |
| CredentialType  | Yes      | string    | BLOB          | N/A                | A (hex-encoded) value to identify the type of credential from the issuer.          |
| Expiration      | No       | number    | UINT32        | N/A                | Optional credential expiration.                                                    |
| URI             | No       | string    | BLOB          | N/A                | Optional additional data about the credential (such as a link to the VC document). |

#### 3.3.2. Transaction Fee

The standard transaction fee applies.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. `fixInvalidTxFlags`: a flag other than the universal transaction flags is set. (`temINVALID_FLAG`) This check runs with the common transaction checks, before the other checks in this list. See [XLS-70.1](./70.1-fix-invalid-tx-flags/README.md).
2. `Subject` is the zero account. (`temMALFORMED`)
3. The `URI` field is present and is empty or too long (limit 256 bytes). (`temMALFORMED`)
4. The `CredentialType` field is empty or too long (limit 64 bytes). (`temMALFORMED`)

##### 3.3.3.2. Protocol-Level Failures

1. The account in `Subject` doesn't exist. (`tecNO_TARGET`)
2. A credential with the same `Subject`, `Issuer`, and `CredentialType` already exists. (`tecDUPLICATE`)
3. `fixCleanup3_3_0`: the account in `Subject` is a pseudo-account. (`tecPSEUDO_ACCOUNT`) See [XLS-70.5](./70.5-fix-cleanup-3_3_0/README.md).
4. `Expiration` is present and is less than the parent ledger's close time. (`tecEXPIRED`)
5. The issuer doesn't have enough reserve for one more owned object. (`tecINSUFFICIENT_RESERVE`)
6. The object cannot be added to the issuer's or the subject's owner directory. (`tecDIR_FULL`) `fixDirectoryLimit` removes the page limit; see [XLS-70.3](./70.3-fix-directory-limit/README.md).

#### 3.3.4. State Changes

**On Success (`tesSUCCESS`):**

1. The `Credential` object is created with `Subject`, `Issuer` (the `Account`), `CredentialType`, and, if present in the transaction, `Expiration` and `URI`.
2. The object is added to the issuer's owner directory, `IssuerNode` is set, and the issuer's owner count goes up by 1.
3. If `Subject` is the same as `Account` (the subject and issuer are the same account), then the `lsfAccepted` flag is enabled.
4. Otherwise, the object is also added to the subject's owner directory and `SubjectNode` is set. The subject's owner count does not change.

#### 3.3.5. Example JSON

Isabel creates the credential for Alice, after confirming her KYC status off-chain.

`CredentialType` is `KYC` in hex, `URI` is `isabel.com/credentials/kyc/alice` in hex, and `Expiration` is the end of 2024 in seconds since the Ripple Epoch.

```json
{
  "TransactionType": "CredentialCreate",
  "Account": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
  "Subject": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "CredentialType": "4B5943",
  "Expiration": 789004799,
  "URI": "69736162656C2E636F6D2F63726564656E7469616C732F6B79632F616C696365",
  "Fee": "10",
  "Sequence": 5
}
```

### 3.4. Transaction: `CredentialAccept`

This transaction accepts a credential issued to the `Account` (i.e. the `Account` is the `Subject` of the `Credential` object). The credential is not considered valid until it has been transferred/accepted.

#### 3.4.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value      | Description                                                               |
| --------------- | -------- | --------- | ------------- | ------------------ | ------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `CredentialAccept` | The transaction type (`CredentialAccept`).                                |
| Account         | Yes      | string    | ACCOUNT       | N/A                | The subject of the credential.                                            |
| Issuer          | Yes      | string    | ACCOUNT       | N/A                | The issuer of the credential.                                             |
| CredentialType  | Yes      | string    | BLOB          | N/A                | A (hex-encoded) value to identify the type of credential from the issuer. |

#### 3.4.2. Transaction Fee

The standard transaction fee applies.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

1. `fixInvalidTxFlags`: a flag other than the universal transaction flags is set. (`temINVALID_FLAG`) This check runs with the common transaction checks, before the other checks in this list. See [XLS-70.1](./70.1-fix-invalid-tx-flags/README.md).
2. `Issuer` is the zero account. (`temINVALID_ACCOUNT_ID`)
3. The `CredentialType` field is empty or too long (limit 64 bytes). (`temMALFORMED`)

##### 3.4.3.2. Protocol-Level Failures

1. The account in `Issuer` doesn't exist. (`tecNO_ISSUER`)
2. There is no credential with the `Account` as subject and the given `Issuer` and `CredentialType`. (`tecNO_ENTRY`)
3. The credential has already been accepted. (`tecDUPLICATE`)
4. The `Account` doesn't have enough reserve for one more owned object. (`tecINSUFFICIENT_RESERVE`)
5. The credential has expired. The credential is deleted, and the deletion stays in the ledger. (`tecEXPIRED`) If the deletion fails, the transaction fails with the result of the deletion (for example `tefBAD_LEDGER`). This rule does not depend on `fixCleanup3_1_3`.

#### 3.4.4. State Changes

**On Success (`tesSUCCESS`):**

1. The `lsfAccepted` flag is turned on in the credential.
2. The burden of reserve for the `Credential` object is moved from the issuer to the subject: the issuer's owner count goes down by 1, and the subject's owner count goes up by 1.

**On `tecEXPIRED`:** the `Credential` object is deleted from both owner directories and from the ledger, and the issuer's owner count goes down by 1.

#### 3.4.5. Example JSON

Alice accepts the credential, thereby making it valid.

```json
{
  "TransactionType": "CredentialAccept",
  "Account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
  "CredentialType": "4B5943",
  "Fee": "10",
  "Sequence": 3
}
```

### 3.5. Transaction: `CredentialDelete`

This transaction deletes a `Credential` object.

It can be executed by:

- The issuer, anytime.
- The account, anytime.
- Anyone, after the expiration time is up.

Deleting a credential is also how a credential is un-accepted.

#### 3.5.1. Fields

| Field Name      | Required    | JSON Type | Internal Type | Default Value      | Description                                                                                |
| --------------- | ----------- | --------- | ------------- | ------------------ | ------------------------------------------------------------------------------------------ |
| TransactionType | Yes         | string    | UINT16        | `CredentialDelete` | The transaction type (`CredentialDelete`).                                                 |
| Account         | Yes         | string    | ACCOUNT       | N/A                | The transaction submitter.                                                                 |
| Subject         | Conditional | string    | ACCOUNT       | `Account`          | The person that the credential is for. If omitted, `Account` is assumed to be the subject. |
| Issuer          | Conditional | string    | ACCOUNT       | `Account`          | The issuer of the credential. If omitted, `Account` is assumed to be the issuer.           |
| CredentialType  | Yes         | string    | BLOB          | N/A                | A (hex-encoded) value to identify the type of credential from the issuer.                  |

_Note: If an account is deleting a credential it issued to itself, then either `Subject` or `Issuer` can be specified, but at least one must be._

#### 3.5.2. Transaction Fee

The standard transaction fee applies.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

1. `fixInvalidTxFlags`: a flag other than the universal transaction flags is set. (`temINVALID_FLAG`) This check runs with the common transaction checks, before the other checks in this list. See [XLS-70.1](./70.1-fix-invalid-tx-flags/README.md).
2. Neither `Subject` nor `Issuer` is specified. (`temMALFORMED`)
3. `Subject` or `Issuer` is present and is the zero account. (`temINVALID_ACCOUNT_ID`)
4. The `CredentialType` field is empty or too long (limit 64 bytes). (`temMALFORMED`)

##### 3.5.3.2. Protocol-Level Failures

1. The credential described by the `Subject`, `Issuer`, and `CredentialType` fields doesn't exist. (`tecNO_ENTRY`)
2. The `Account` isn't the issuer or subject, and the credential has not expired. (`tecNO_PERMISSION`)

#### 3.5.4. State Changes

**On Success (`tesSUCCESS`):**

1. The `Credential` object is deleted from the issuer's owner directory and, if the subject is a different account, from the subject's owner directory.
2. The owner count of the account that carries the reserve goes down by 1: the issuer if `lsfAccepted` is off or the credential is self-issued, otherwise the subject.

#### 3.5.5. Example JSON

Isabel deletes the credential that she issued to Alice.

```json
{
  "TransactionType": "CredentialDelete",
  "Account": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
  "Subject": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "CredentialType": "4B5943",
  "Fee": "10",
  "Sequence": 6
}
```

### 3.6. Transaction: `DepositPreauth`

This transaction currently creates and deletes `DepositPreauth` objects, thereby allowlisting and un-allowlisting accounts.

This spec extends that functionality to also support allowlisting and un-allowlisting credentials.

#### 3.6.1. Fields

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/depositpreauth/#depositpreauth-fields) are the existing fields for the `DepositPreauth` transaction. `Authorize` and `Unauthorize` are existing fields. This proposal adds two new fields, `AuthorizeCredentials` and `UnauthorizeCredentials`:

| Field Name             | Required    | JSON Type | Internal Type | Default Value | Description                                                                  |
| ---------------------- | ----------- | --------- | ------------- | ------------- | ---------------------------------------------------------------------------- |
| Authorize              | Conditional | string    | ACCOUNT       | N/A           | The XRP Ledger address of the sender to preauthorize.                        |
| Unauthorize            | Conditional | string    | ACCOUNT       | N/A           | The XRP Ledger address of a sender whose preauthorization should be revoked. |
| AuthorizeCredentials   | Conditional | array     | ARRAY         | N/A           | The credential(s) to preauthorize.                                           |
| UnauthorizeCredentials | Conditional | array     | ARRAY         | N/A           | The credential(s) whose preauthorization should be revoked.                  |

**Exactly one of** the `Authorize`, `Unauthorize`, `AuthorizeCredentials`, and `UnauthorizeCredentials` fields must be included.

##### 3.6.1.1. `AuthorizeCredentials` and `UnauthorizeCredentials`

These fields follow the same rules outlined in [section 3.2.2.1](#3221-authorizecredentials) for the `DepositPreauth` object's `AuthorizeCredentials` field.

#### 3.6.2. Transaction Fee

The fee for this transaction does not change.

#### 3.6.3. Failure Conditions

Existing failure conditions for `DepositPreauth` will still be obeyed.

##### 3.6.3.1. Data Verification

1. `AuthorizeCredentials` or `UnauthorizeCredentials` is included and the `Credentials` amendment is not enabled. (`temDISABLED`)
2. None or more than one of `Authorize`, `Unauthorize`, `AuthorizeCredentials`, and `UnauthorizeCredentials` are included (i.e. there must be exactly one of these fields included). (`temMALFORMED`)
3. If authorizing/unauthorizing a credential, the array is empty (i.e. has no credentials). (`temARRAY_EMPTY`)
4. If authorizing/unauthorizing a credential, the array is too long (i.e. has more than 8 credentials). (`temARRAY_TOO_LARGE`)
5. If authorizing/unauthorizing a credential, the `Issuer` of a credential is the zero account. (`temINVALID_ACCOUNT_ID`)
6. If authorizing/unauthorizing a credential, the `CredentialType` of a credential is empty or too long (limit 64 bytes). (`temMALFORMED`)
7. If authorizing/unauthorizing a credential, there are duplicates (same `Issuer` and `CredentialType`) in the list provided. (`temMALFORMED`)

Checks 3 and 4 run first. Then checks 5, 6, and 7 run for each entry in turn.

`fixCleanup3_5_0`: an entry of `AuthorizeCredentials` or `UnauthorizeCredentials` is not a `Credential` object. (`temMALFORMED`) This check runs with the common transaction checks, before the checks in this list. See [XLS-70.8](./70.8-fix-cleanup-3_5_0/README.md).

##### 3.6.3.2. Protocol-Level Failures

1. If `AuthorizeCredentials` is included, the issuer of a credential doesn't exist. (`tecNO_ISSUER`)
2. If `AuthorizeCredentials` is included, the credentials are already authorized. (`tecDUPLICATE`)
3. If `UnauthorizeCredentials` is included, the credentials are not currently authorized. (`tecNO_ENTRY`)
4. If `AuthorizeCredentials` is included, the account doesn't have enough reserve for one more owned object. (`tecINSUFFICIENT_RESERVE`)
5. If `AuthorizeCredentials` is included, the object cannot be added to the account's owner directory. (`tecDIR_FULL`) `fixDirectoryLimit` removes the page limit; see [XLS-70.3](./70.3-fix-directory-limit/README.md).
6. `fixCleanup3_3_0`: if `Authorize` is included, the authorized account is a pseudo-account. (`tecPSEUDO_ACCOUNT`) This check runs after the existing check that the account exists (`tecNO_TARGET`) and before the existing duplicate check (`tecDUPLICATE`). See [XLS-70.5](./70.5-fix-cleanup-3_3_0/README.md).

#### 3.6.4. State Changes

**On Success (`tesSUCCESS`):**

1. With `AuthorizeCredentials`, a `DepositPreauth` object is created with `Account` and `AuthorizeCredentials`, and added to the account's owner directory. The account's owner count goes up by 1.
2. The `DepositPreauth` object stores the credentials sorted by `Issuer`, then by `CredentialType`. The order in the transaction does not change the object or its ID.
3. With `UnauthorizeCredentials`, the `DepositPreauth` object for that set of credentials is deleted from the owner directory and the ledger. The account's owner count goes down by 1.

#### 3.6.5. Example JSON

Verity sets up her account to only interact with accounts that Isabel has KYC'd.

```json
{
  "TransactionType": "DepositPreauth",
  "Account": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "AuthorizeCredentials": [
    {
      "Credential": {
        "Issuer": "rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA",
        "CredentialType": "4B5943"
      }
    }
  ],
  "Fee": "10",
  "Sequence": 8
}
```

### 3.7. Transaction: Common Fields

These fields apply to any transaction affected by Deposit Authorization. The `Credentials` amendment adds this field to these transactions:

- `Payment`
- `EscrowFinish`
- `PaymentChannelClaim`
- `AccountDelete`

Later amendments add the same field, with the same rules, to other transactions:

- `VaultWithdraw` (`fixCleanup3_4_0`, [XLS-65.5 §3.3](../XLS-0065-single-asset-vault/65.5-fix-cleanup-3_4_0/README.md#33-transaction-vaultwithdraw))
- `LoanBrokerCoverWithdraw` (`fixCleanup3_4_0`, [XLS-66.5 §3.4](../XLS-0066-lending-protocol/66.5-fix-cleanup-3_4_0/README.md#34-transaction-loanbrokercoverwithdraw))
- `ConfidentialMPTSend` (`ConfidentialTransfer`, [XLS-96 §3.7.2](../XLS-0096-confidential-mpt/README.md#372-fields))

#### 3.7.1. Fields

| Field Name    | Required | JSON Type | Internal Type | Default Value | Description                                 |
| ------------- | -------- | --------- | ------------- | ------------- | ------------------------------------------- |
| CredentialIDs | No       | array     | VECTOR256     | N/A           | Credential(s) to attach to the transaction. |

##### 3.7.1.1. `CredentialIDs`

The list holds between 1 and 8 `Credential` object IDs, with no duplicates. The credentials included must not be expired.

#### 3.7.2. Transaction Fee

The fee for transactions does not change.

#### 3.7.3. Failure Conditions

If a credential isn't valid, the transaction fails.

##### 3.7.3.1. Data Verification

1. `CredentialIDs` is included and the `Credentials` amendment is not enabled. (`temDISABLED`)
2. `CredentialIDs` is empty or has more than 8 entries. (`temMALFORMED`)
3. `fixCleanup3_4_0`: an entry of `CredentialIDs` is zero. (`temMALFORMED`) See [XLS-70.7](./70.7-fix-cleanup-3_4_0/README.md).
4. There are duplicates in the list of `CredentialIDs`. (`temMALFORMED`)

##### 3.7.3.2. Protocol-Level Failures

These checks run in this order for each entry of `CredentialIDs`:

1. The entry isn't the ID of a `Credential` object that exists. This includes an ID of an object of a different type. (`tecBAD_CREDENTIALS`)
2. The credential's `Subject` isn't the `Account` sending the transaction. (`tecBAD_CREDENTIALS`)
3. The credential has not been accepted. (`tecBAD_CREDENTIALS`)

When the transaction does the transfer, these checks follow:

4. A credential in `CredentialIDs` has expired. Every expired credential in the list is deleted, and the deletions stay in the ledger. (`tecEXPIRED`) `fixCleanup3_1_3`: if a deletion fails, the transaction fails with that error; see [XLS-70.4](./70.4-fix-cleanup-3_1_3/README.md).
5. The destination has Deposit Authorization enabled, is not the sender, has not preauthorized the sender's account, and has no `DepositPreauth` object for exactly the set of credentials (`Issuer` and `CredentialType`) in `CredentialIDs`. (`tecNO_PERMISSION`)

There is an [existing exception](https://xrpl.org/docs/concepts/accounts/depositauth#precise-semantics) in the Deposit Auth design to allow an XRP payment to an account with Deposit Auth enabled that has a balance less than or equal to the base reserve requirement. This is to prevent an account from becoming "stuck" by being unable to send transactions but also unable to receive XRP. A direct XRP `Payment` that meets this exception (the amount and the destination's balance are both less than or equal to the base reserve) skips checks 4 and 5. It succeeds if `CredentialIDs` passes checks 1 to 3, even if the destination has not preauthorized those credentials, and it does not delete expired credentials.

_Note: the transaction will still fail if too many credentials are included. The exact list must be provided._

_Note: the transaction will succeed if (non-expired) credentials are included, but the account does not have Deposit Auth enabled._

#### 3.7.4. State Changes

1. If a credential is expired, the credential is deleted, and the transaction fails with `tecEXPIRED`.
2. If the transaction is pre-authorized (either via account or via credential), the transaction will succeed.

`PaymentChannelClaim` runs checks 4 and 5 only when it has a `Balance` field. `EscrowFinish` runs them after its time checks and its crypto-condition check (`SmartEscrow` changes this order; see [XLS-70.9](./70.9-smart-escrow/README.md)). A `Payment` runs them only for an XRP payment outside the reserve exception, or for a payment that uses the payment engine or sends an MPT.

For `AccountDelete`, with `CredentialIDs` present, the Deposit Authorization check runs when the transaction is applied, not before. Without `CredentialIDs`, the check runs before the transaction is applied, as before this amendment.

#### 3.7.5. Example JSON

In these examples, Verity has Deposit Authorization enabled and has the `DepositPreauth` object in [its example](#328-example-json). Bob does not have Deposit Authorization enabled. `CredentialIDs` holds the ID of Alice's accepted credential from Isabel. Each `Amount` is more than the base reserve.

This transaction will succeed, since Alice has attached the authorized credential from Isabel.

```json
{
  "TransactionType": "Payment",
  "Account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "Destination": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "Amount": "10000000",
  "CredentialIDs": [
    "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
  ],
  "Fee": "10",
  "Sequence": 4
}
```

This transaction will fail, since Alice has not attached the authorized credential from Isabel. This is akin to trying to go through airport security without a form of ID.

```json
{
  "TransactionType": "Payment",
  "Account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "Destination": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "Amount": "10000000",
  "Fee": "10",
  "Sequence": 4
}
```

This transaction will fail, since the attached credential isn't Bob's.

```json
{
  "TransactionType": "Payment",
  "Account": "rpqWrL9KmffA152aMvqu2CKCABB2f5KURv",
  "Destination": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "Amount": "10000000",
  "CredentialIDs": [
    "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
  ],
  "Fee": "10",
  "Sequence": 2
}
```

This transaction will fail, since Bob doesn't have a valid credential from Isabel.

```json
{
  "TransactionType": "Payment",
  "Account": "rpqWrL9KmffA152aMvqu2CKCABB2f5KURv",
  "Destination": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "Amount": "10000000",
  "Fee": "10",
  "Sequence": 2
}
```

This transaction will succeed, since Bob does not have Deposit Authorization enabled. The credential is valid, so it does not make the transaction fail.

```json
{
  "TransactionType": "Payment",
  "Account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "Destination": "rpqWrL9KmffA152aMvqu2CKCABB2f5KURv",
  "Amount": "10000000",
  "CredentialIDs": [
    "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
  ],
  "Fee": "10",
  "Sequence": 4
}
```

### 3.8. RPC: `deposit_authorized`

The [`deposit_authorized` RPC method](https://xrpl.org/deposit_authorized.html) already exists on the XRPL. This proposal suggests some modifications to also support credential authorization: it adds the `credentials` field.

#### 3.8.1. Request Fields

| Field Name          | Required | JSON Type        | Description                                                                                                                                                                            |
| ------------------- | -------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| source_account      | Yes      | string           | The sender of a possible payment.                                                                                                                                                      |
| destination_account | Yes      | string           | The recipient of a possible payment.                                                                                                                                                   |
| ledger_hash         | No       | string           | A hex string for the ledger version to use.                                                                                                                                            |
| ledger_index        | No       | string or number | The ledger index of the ledger to use, or a shortcut string to choose a ledger automatically.                                                                                          |
| credentials         | No       | array            | The object IDs of `Credential` objects. If this field is included, then the credential will be taken into account when analyzing whether the sender can send funds to the destination. |

#### 3.8.2. Response Fields

| Field Name           | Always Present? | JSON Type | Description                                                                                                                                                                                                                     |
| -------------------- | --------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| deposit_authorized   | Yes             | boolean   | Whether the specified source account is authorized to send payments directly to the destination account. If true, either the destination account does not require deposit authorization or the source account is preauthorized. |
| destination_account  | Yes             | string    | The destination account specified in the request.                                                                                                                                                                               |
| source_account       | Yes             | string    | The source account specified in the request.                                                                                                                                                                                    |
| ledger_hash          | No              | string    | The identifying hash of the ledger that was used to generate this response.                                                                                                                                                     |
| ledger_index         | No              | number    | The ledger index of the ledger version that was used to generate this response.                                                                                                                                                 |
| ledger_current_index | No              | number    | The ledger index of the current in-progress ledger version, which was used to generate this response.                                                                                                                           |
| validated            | No              | boolean   | If true, the information comes from a validated ledger version.                                                                                                                                                                 |
| credentials          | No              | array     | The object IDs of `Credential` objects. If this field is included, then the credential will be taken into account when analyzing whether the sender can send funds to the destination.                                          |

If the destination has Deposit Authorization enabled and is not the source, `deposit_authorized` is `true` if the destination has preauthorized the source account, or if `credentials` is present and the destination has a `DepositPreauth` object for exactly the set of credentials in `credentials`.

#### 3.8.3. Failure Conditions

1. `source_account` or `destination_account` is missing or is not a string. (`invalidParams`)
2. `source_account` or `destination_account` is not a valid address. (`actMalformed`) Checks 1 and 2 run for `source_account`, then for `destination_account`.
3. The ledger in `ledger_hash` or `ledger_index` is not valid or is not found. (the standard ledger lookup errors, for example `lgrNotFound`)
4. The source account doesn't exist in the ledger. (`srcActNotFound`)
5. The destination account doesn't exist in the ledger. (`dstActNotFound`)
6. `credentials` is not an array, or is empty. (`invalidParams`)
7. `credentials` has more than 8 entries. (`invalidParams`)
8. An entry of `credentials` is not a 256-bit hex string. (`invalidParams`)
9. A credential doesn't exist. A zero ID never names a credential. (`badCredentials`, "credentials don't exist")
10. A credential has not been accepted. (`badCredentials`, "credentials aren't accepted")
11. A credential has expired. (`badCredentials`, "credentials are expired")
12. A credential's `Subject` isn't the source account. (`badCredentials`, "credentials doesn't belong to the root account")
13. Two credentials have the same `Issuer` and `CredentialType`. (`badCredentials`, "duplicates in credentials")

Checks 8 to 13 run for each entry of `credentials` in turn. The method checks `credentials` also when the destination does not require authorization.

The RPC does not delete expired credentials.

#### 3.8.4. Example Request

```json
{
  "command": "deposit_authorized",
  "source_account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
  "destination_account": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
  "ledger_index": "validated",
  "credentials": [
    "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
  ]
}
```

#### 3.8.5. Example Response

The `ledger_hash` and `ledger_index` values are examples.

```json
{
  "result": {
    "credentials": [
      "2C6E4F623D6E03D7A62AF39671D35F28ADB2969630964A7F8BB86344D6655AA9"
    ],
    "deposit_authorized": true,
    "destination_account": "rfUSmZBJ7aYEbXtVtUN4YGJ55knSKioozV",
    "ledger_hash": "3FBE38D8CBD88A9F25133390172BFB882FAAEA30EB68C1E940870A7A847B01CA",
    "ledger_index": 1234580,
    "source_account": "rKW2pf6kpc6jPULbfKtozdm1jxBRCQ2NtN",
    "validated": true
  }
}
```

## 4. Rationale

### 4.1. Compliance with W3C Spec

This proposal prioritizes interoperability with the [W3C Verifiable Credential (VC) spec](https://www.w3.org/TR/vc-data-model/). The existing verification flow for XRPL-based Verifiable Credentials remains the primary method:

1. **DID Resolution:** Verifiers access the DID document from the DID ID (e.g., `did:xrpl:r....`). This document is stored in the account's [DID object](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/did).
2. **VC Access:** The DID document provides a link to the relevant Verifiable Credentials.
3. **VC Verification:** Based on access permissions, verifiers can then view and verify the retrieved VCs.

However, this proposal introduces an optional enhancement. Within the `Credential` object, the `URI` field can also point to the VC. It's important to note that this pointer is entirely optional, and the core verification process using DID resolution will still be the primary method for XRPL credential verification.

It is recommended that anyone who holds a credential also have a DID object, to increase compliance with the W3C VC spec.

Note that the issuer of the on-chain `Credential` does not have to be the same as the issuer of the VC, and the on-chain object can instead essentially serve as an on-chain attestation from the issuer for the VC.

### 4.2. Why not use NFTs instead, with a certain issuer-taxon combo and the `tfTransferable` flag unset?

Using NFTs instead wouldn't be as elegant, since it means that the NFT has to follow a specific format. It would make more sense for an off-ledger use-case, not directly on-ledger. In addition, an NFT serves different needs - e.g. NFTs don't have an expiration.

### 4.3. Why do I need to include the `CredentialIDs` field in my transaction? Shouldn't the XRPL be able to figure out whether I have a valid credential automatically?

There is no way for the XRPL to iterate through just the list of credentials an account has; it can only iterate through the entire list of account objects. This is an unbounded list of objects (it could be millions of objects). Even just the list of accepted credentials could theoretically be millions of objects long. It could cause serious performance issues if the system had to iterate through the whole list.

It's much faster to have the credential ID included - it's easy to make sure that that's a valid credential, and check that it's an authorized credential.

### 4.4. Does the list of credentials in `AuthorizeCredentials` _have_ to be AND-ed together? Can I instead use it as an OR list (i.e. only provide one of the credentials instead of all)? Or some complex combination?

No. You can OR credential(s) by putting them in separate `DepositPreauth` objects. For performance reasons, it is much easier to do a credential lookup if you need to have all of the credentials. Otherwise, you'd have to search the whole list. In addition, people who need to use this feature will likely not find the object reserve cost-prohibitive.

### 4.5. Why are `CredentialCreate` and `CredentialDelete` separate transactions?

It's easier and clearer to have those be separate operations.

## 5. Security Considerations

### 5.1. Trust Assumptions

You need to trust the issuer to only be issuing valid credentials, and to not delete a credential without a legitimate reason.

### 5.2. Data Privacy

No private data needs to be stored on-chain (e.g. all the KYC data). The actual VC can still be stored off-chain. It could be stored at a link in the `URI` field.

# Appendix

## Appendix A: FAQ

### A.1: Do I have to only use credentials with the Deposit Authorization feature? Can I also use them for off-chain purposes?

You can use credentials for any purpose you'd like, not just for Deposit Authorization.

### A.2: Do I need to use credentials for VCs or can I use them for other things?

You can use credentials for any purpose you'd like. The recommended usecase is VCs, but there are plenty of other usecases for them.

### A.3: Can an issuer issue a credential for themselves?

Yes.

### A.4: Can an issuer edit the details of a credential once it's created?

No, it would have to be deleted and recreated. This is similar to needing to get a new card if your license/passport expires. However, if the `Subject`, `Issuer`, and `CredentialType` stay the same, the object will still have the same ID as before.

### A.5: Can a credential issuer delete their account?

Yes, though the credentials they created will be deleted.

### A.6: Does a credential issuer have to have an on-chain account?

Yes.

### A.7: How do I get a list of credentials that an issuer has issued?

The `account_objects` RPC will return a list of all `Credential` objects an account is involved in - both as `Subject` and `Issuer`. To get a list of just the ones an account has issued, just filter that list for `Credential`s that have that account as the `Issuer`.

### A.8: How do I get a list of credentials that an account has been issued?

The `account_objects` RPC will return a list of all `Credential` objects an account is involved in - both as `Subject` and `Issuer`. To get a list of just the ones an account has been issued, just filter that list for `Credential`s that have that account as the `Subject`.

### A.9: Can I edit the list of credentials stored in `AuthorizeCredentials`?

No, you have to delete the `DepositPreauth` object and recreate it with the new list.

## Appendix B: Changelog

- [XLS-70.1](./70.1-fix-invalid-tx-flags/README.md): `fixInvalidTxFlags`. `CredentialCreate`, `CredentialAccept`, and `CredentialDelete` reject non-universal flags.
- [XLS-70.2](./70.2-permissioned-domains/README.md): `PermissionedDomains` (XLS-80). Domain membership by credentials, and deletion of expired credentials by domain checks.
- [XLS-70.3](./70.3-fix-directory-limit/README.md): `fixDirectoryLimit`. Removes the owner-directory page limit.
- [XLS-70.4](./70.4-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. A failure to delete an expired credential stops the transaction.
- [XLS-70.5](./70.5-fix-cleanup-3_3_0/README.md): `fixCleanup3_3_0`. Pseudo-accounts cannot be a credential subject or a preauthorized account.
- [XLS-70.6](./70.6-sponsor/README.md): `Sponsor` (XLS-68). Reserve sponsorship of `Credential` and `DepositPreauth` objects.
- [XLS-70.7](./70.7-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. A zero entry in `CredentialIDs` is malformed.
- [XLS-70.8](./70.8-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. An entry of `AuthorizeCredentials` or `UnauthorizeCredentials` must be a `Credential` object.
- [XLS-70.9](./70.9-smart-escrow/README.md): `SmartEscrow` (XLS-100, Draft). `EscrowFinish` check order.
- [XLS-70.10](./70.10-lending-protocol-v1_2/README.md): `LendingProtocolV1_2` (XLS-66.7.2, Draft). Deletion of expired credentials by `LoanSet` with a private `LoanBroker`.
