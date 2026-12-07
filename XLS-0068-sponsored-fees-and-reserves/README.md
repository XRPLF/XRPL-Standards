<pre>
  xls: 68
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-07
</pre>

# Sponsored Fees and Reserves

## 1. Abstract

This proposal adds a process for users to maintain control over their keys and account, but to have another account (e.g. a platform) submit the transaction and pay the transaction fee and/or reserves on their behalf. This proposal supports both account and object reserves.

Similar features on other chains are often called "sponsored transactions", "meta-transactions", or "relays".

## 2. Motivation

As the blockchain industry grows, many projects want to be able to build on the blockchain, but abstract away the complexities of using the blockchain - users don't need to submit transactions or deal with transaction fees themselves, they can just pay the platform to handle all that complexity (though, of course, the users still control their own keys).

Some projects also want to onboard users more easily, allowing users to create accounts without needing to pay for their own account reserve or needing to gift accounts free XRP to cover the reserve (this could get rather expensive if it is exploited).

The primary motivation for this design is to enable companies, token issuers, and other entities to reduce onboarding friction for end users by covering transaction fees and reserve requirements on their behalf. Today, users must self-fund both, or companies must essentially donate XRP to users with no controls over how they use it, before interacting with the XRPL. This creates a barrier to entry for use cases such as token distribution, NFT minting, or enterprise onboarding. Sponsorship provides a mechanism for entities with established XRP balances to subsidize these costs while maintaining strong on-chain accountability.

### 2.1. Amendments

- `Sponsor` (`featureSponsor`, [rippled #7350](https://github.com/XRPLF/rippled/pull/7350)): the amendment that enables this specification. It also changes [XLS-56](../XLS-0056-batch/README.md) in [XLS-56.1](../XLS-0056-batch/56.1-sponsor/README.md) and [XLS-39](../XLS-0039-clawback/README.md) in [XLS-39.5](../XLS-0039-clawback/39.5-sponsor/README.md).
- `fixCleanup3_4_0`, as described in [XLS-68.1](./68.1-fix-cleanup-3_4_0/README.md):
  - gives `SponsorSignature` its own signature prefixes, and makes a `SponsorshipTransfer` that ends the sponsorship of an object check that the owner can hold the object reserve.
- `fixCleanup3_5_0`, as described in [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md):
  - rejects weak Ed25519 keys, an empty `SigningPubKey` next to `Signers`, and a `Signers` entry that is not a `Signer` object in `SponsorSignature`, and rejects a `SponsorshipTransfer` with a zero `ObjectID` in preflight.
- `Cosign` (`Supported::No`, not enabled on any network), as described in [XLS-68.3](./68.3-cosign/README.md) (Draft):
  - lets a `TransactionProposal` have a sponsored reserve, adds `TransactionProposalCreate` to the `spfSponsorReserve` allow-list, and skips the `SponsorSignature` presence check when `TransactionProposalCreate` checks a proposed `SponsorshipTransfer`. The full specification is [XLS-103 §3.2.4](../XLS-0103-onchain-cosigner/README.md#324-reserves).

## 3. Specification

### 3.1. Overview

Accounts can include signatures from sponsors in their transactions that will allow the sponsors to pay the transaction fee for the transaction, and/or the reserve for any accounts/objects created in the transaction.

Sponsors can also pre-fund fees or reserves, if they do not want to deal with the burden of co-signing every sponsored transaction.

We propose:

- Modifying the ledger entry common fields
- Creating the `Sponsorship` ledger entry
- Modifying the `AccountRoot` ledger entry
- Modifying the `RippleState` ledger entry
- Modifying the transaction common fields
- Creating the `SponsorshipSet` transaction type
- Creating the `SponsorshipTransfer` transaction type
- Modifying the `Payment` transaction type (only flags)
- Modifying the `AccountDelete` transaction type (behavior only, not fields)
- Modifying the `Batch` transaction type (behavior only, not fields)

In addition, there is a new `sponsored` filter on the `account_objects` RPC method and a new `sponsorship` object type for the `ledger_entry` RPC method. rippled does not have an `account_sponsoring` RPC method (see [Appendix C](#appendix-c-proposed-account_sponsoring-rpc-method)).

This feature requires the `Sponsor` amendment.

#### 3.1.1. Terminology

- **Sponsor**: The account that is covering the reserve or paying the transaction fee on behalf of another account.
- **Sponsee**: The account that the sponsor is paying a transaction fee or reserve on behalf of.
- **Owner**: The account that owns a given object (or the account itself). This is often the same as the sponsee.
- **Sponsored account**: An account that a sponsor is covering the reserve for (currently priced at 1 XRP).
- **Sponsored object**: A non-account ledger object that a sponsor is covering the reserve for (currently priced at 0.2 XRP).
- **Sponsor relationship**: The relationship between a sponsor and sponsee.
- **Sponsorship type**: The "type" of sponsorship - sponsoring transaction fees vs. sponsoring reserves.

#### 3.1.2. The Sponsorship Flow (Not Pre-Funded)

In this scenario, the sponsor, Spencer, wants to pay the transaction fee and/or reserve for the sponsee Alice's transaction.

- Alice constructs her transaction and autofills it (so that all fields, including the fee and sequence number, are included in the transaction). She adds Spencer's account and sponsorship type to the transaction as well.
- Spencer signs the transaction and provides his signature to Alice.
- Alice adds Spencer's public key and signature to her transaction.
- Alice signs and submits her transaction as normal.

#### 3.1.3. The Sponsorship Flow (Pre-Funded)

In this scenario, the sponsor, Spencer, wants to pay the transaction fee and/or reserve for the sponsee Alice's transaction, but would prefer to pre-fund the XRP necessary, so that he does not have to co-sign every single one of Alice's transactions.

- Spencer submits a transaction to initialize the sponsorship relationship and pre-fund Alice's sponsorship (note: these funds are not sent directly to Alice. She may only use the allocated funds for fees and reserves, and these are separate buckets).
  - Alice does not need to do anything to accept this.
- Alice constructs her transaction and autofills it (so that all fields, including the fee and sequence number, are included in the transaction). She adds Spencer's account and sponsorship type to the transaction as well.
- Alice signs and submits her transaction as normal.

_Note that Spencer does not need to be a part of Alice's signing and submission flow in this example._

#### 3.1.4. Recouping a Sponsored Object Reserve

In this scenario, the sponsor, Spencer, would like to re-obtain the reserve that is currently trapped due to his sponsorship of Alice's object.

Spencer can submit a `SponsorshipTransfer` transaction, which allows him to pass the onus of the reserve back to Alice, or pass it onto another sponsor.

#### 3.1.5. Recouping a Sponsored Account Reserve

In this scenario, the sponsor, Spencer, would like to retrieve his reserve from sponsoring Alice's account.

There are two ways in which he could do this:

- If Alice is done using her account, she can submit an `AccountDelete` transaction, which will send all remaining funds in the account back to Spencer.
- If Alice would like to keep using her account, or would like to switch to a different provider, she (or Spencer) can submit a `SponsorshipTransfer` transaction to either remove sponsorship or transfer it to the new provider.

#### 3.1.6. Sponsorship Resolution Rules

This subsection consolidates the rules that determine _which_ sponsorship source is used and _when_ sponsorship is allowed at all, so that the behavior can be reasoned about in one place. Each rule is stated normatively in the section referenced alongside it.

1. **A `Sponsorship` object always governs, and there is no fallback.** If a `Sponsorship` object exists between the sponsor and the sponsee, it is always the authoritative source for that sponsorship: its budgets (`FeeAmount`, `RemainingOwnerCount`) are the ones checked and consumed, and its limits (`MaxFee`) always apply. This holds even when the sponsor also co-signs the transaction; a co-signature never bypasses the object's budget and never falls back to the sponsor's `AccountRoot.Balance`. If the budget is exhausted, the transaction fails rather than charging the sponsor's balance. This keeps the accounting predictable; by creating the object, the sponsor has opted into explicit budgets, and those budgets are the single source of truth for what the sponsee may spend. A sponsor who wants to co-sign directly from their balance again can delete the `Sponsorship` object via `SponsorshipSet`. See [sections 3.6.3.2](#3632-fee-sponsorship-failures), [3.6.3.3](#3633-reserve-sponsorship-failures), and [4.2](#42-pre-funded-vs-co-signed-sponsorship).
2. **Authorization comes from exactly one of two mechanisms.** Either a populated `SponsorSignature` (co-signature), or an existing `Sponsorship` object whose relevant `lsfSponsorshipRequireSignFor*` flag is unset. There is no third mechanism — in particular, there is no granular delegation permission that authorizes sponsorship. See [section 3.12](#312-sponsor-authorization-mechanism). (An inner transaction of a `Batch` is authorized differently still, via the outer transaction's `BatchSigners` array instead of a populated `SponsorSignature`; see [section 3.11.3](#3113-inner-transactions).)
3. **A co-signed fee may not draw the sponsor below its reserve.** Unlike an ordinary, non-sponsored fee (which may draw the paying account below its reserve), a co-signed sponsored fee is capped at the sponsor's `Balance - accountReserve`. The pre-funded path has no reserve interaction — it spends from `Sponsorship.FeeAmount`, capped by `MaxFee`. In both cases a shortfall is an outright failure rather than a partial charge. See [section 3.6.3.2](#3632-fee-sponsorship-failures).
4. **Delegation.** If the transaction is submitted by a `Delegate` ([XLS-75 §3.3.1.1](../XLS-0075-permission-delegation/README.md#3311-delegate)):
   - **Fee sponsorship** is permitted. The pre-funded relationship that is consulted is the one recorded against the `Delegate` (the transaction's initiator), not against `tx.Account`. Rule 1 still applies to that relationship.
   - **Reserve sponsorship** is unconditionally rejected with `temINVALID` when `spfSponsorReserve` and `Delegate` are both present. The combinatorial test surface across every transaction type is too large to cover confidently in V1; this is a candidate for a future amendment.
   - See [section 3.14.1](#3141-permissioned-delegation).
5. **Not everything can be sponsored.** Reserve sponsorship is restricted to an explicit allow-list of transaction types and ledger entry types, and is disallowed for the outer transaction of a `Batch`. It has no effect on objects that a pseudo-account owns. See [sections 3.2.3.1](#3231-allowed-ledger-entry-types) and [3.6.3.4](#3634-transactions-that-cannot-be-sponsored).

#### 3.1.7. Codes

| Name                       | Kind                    | Code                       |
| -------------------------- | ----------------------- | -------------------------- |
| `SponsorshipTransfer`      | Transaction type        | `90`                       |
| `SponsorshipSet`           | Transaction type        | `91`                       |
| `Sponsorship`              | Ledger entry type       | `0x0090`                   |
| `SponsoredOwnerCount`      | `UInt32` field          | `70`                       |
| `SponsoringOwnerCount`     | `UInt32` field          | `71`                       |
| `SponsoringAccountCount`   | `UInt32` field          | `72`                       |
| `RemainingOwnerCount`      | `UInt32` field          | `73`                       |
| `SponsorFlags`             | `UInt32` field          | `74`                       |
| `SponseeNode`              | `UInt64` field          | `33`                       |
| `ObjectID`                 | `Hash256` field         | `41`                       |
| `RemainingOwnerCountDelta` | `Int32` field           | `2`                        |
| `FeeAmount`                | `Amount` field          | `32`                       |
| `MaxFee`                   | `Amount` field          | `33`                       |
| `FeeAmountDelta`           | `Amount` field          | `34`                       |
| `Sponsor`                  | `AccountID` field       | `27`                       |
| `HighSponsor`              | `AccountID` field       | `28`                       |
| `LowSponsor`               | `AccountID` field       | `29`                       |
| `CounterpartySponsor`      | `AccountID` field       | `30`                       |
| `Sponsee`                  | `AccountID` field       | `31`                       |
| `SponsorSignature`         | `STObject` field        | `38` (not a signing field) |
| `tecNO_SPONSOR_PERMISSION` | Transaction result code | `200`                      |

### 3.2. Ledger Entries: Common Fields

This section describes the changes to the common fields of ledger entries, to indicate whether or not they are sponsored, and if so, who the sponsor is.

#### 3.2.1. Fields

As a reference, here are the fields that all ledger objects currently have:

| Field Name        | Constant? | Required? | Default Value | JSON Type | Internal Type | Description                             |
| ----------------- | --------- | --------- | ------------- | --------- | ------------- | --------------------------------------- |
| `LedgerEntryType` | Yes       | Yes       | N/A           | `string`  | `UInt16`      | The type of ledger entry.               |
| `Flags`           | Yes       | Yes       | N/A           | `number`  | `UInt32`      | Set of bit-flags for this ledger entry. |

This spec proposes one additional field:

| Field Name | Constant? | Required? | Default Value | JSON Type | Internal Type | Description                                                                                                                                                                        |
| ---------- | --------- | --------- | ------------- | --------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Sponsor`  | No        | No        | N/A           | `string`  | `AccountID`   | The sponsor paying the owner reserve for a given ledger object. When present, it indicates that the reserve burden for that object has been shifted from the owner to the sponsor. |

#### 3.2.2. Ownership

Any sponsored object is still owned by the original owner, and the sponsor is not added as an additional owner.

#### 3.2.3. Invariant Checks

_NOTE: "Invariant Checks" sections in this spec (here and in [3.3.7](#337-invariants), [3.4.7](#347-invariants), [3.5.6](#356-invariants)) mix two kinds of rules: true runtime invariants, enforced on every transaction as a last line of defense (see [section 3.15](#315-invariants)), and ordinary transactor preconditions, enforced only by the specific transaction type that could violate them. Both are stated together here for readability, but they are checked by different code paths._

##### 3.2.3.1. Allowed Ledger Entry Types

For v1, the `Sponsor` field **may** appear only on the following, explicitly-scoped ledger entry types:

- `AccountRoot` (for account reserve sponsorship)
- `Check`
- `Escrow`
- `PayChannel`
- `DepositPreauth`
- `MPToken`
- `MPTokenIssuance`
- `Delegate`
- `SignerList`
- `Credential`

`RippleState` objects also participate in reserve sponsorship, but use the dedicated `HighSponsor`/`LowSponsor` fields (section 3.5.2) instead of the common `Sponsor` field.

This is a deliberately narrow, hard-coded allow-list rather than "every reserve-contributing type" — types such as `Offer`, `Ticket`, `NFTokenPage`, `NFTokenOffer`, `AMM`, `Bridge`, `XChainOwnedClaimID`, `XChainOwnedCreateAccountClaimID`, and `DID` are **not** supported in v1 and may be considered in a future amendment.

The `Sponsor` field **must not** appear on:

- Any ledger entry type not listed above (e.g. `Offer`, `Ticket`, `NFTokenPage`, `NFTokenOffer`, `AMM`, `Bridge`, `XChainOwnedClaimID`, `XChainOwnedCreateAccountClaimID`, `DID`)
- `DirectoryNode` objects (these do not have reserves)
- `Amendments` objects (global ledger objects)
- `FeeSettings` objects (global ledger objects)
- `NegativeUNL` objects (global ledger objects)
- Objects owned by [pseudo-accounts](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) (e.g. AMM, Vault/SAV/LP, Loan).
- Pseudo-accounts themselves (e.g. for AMM, SAV, Loan). See [section 3.14.3](#3143-pseudo-accounts).

##### 3.2.3.2. Constraints

- The field **must** be omitted when there is no sponsor.
- When present, the field **must** contain a valid `AccountID` that exists on the ledger.
- The field is added when sponsorship is established (either at object creation or via `SponsorshipTransfer`).
- The field is removed when sponsorship is dissolved via `SponsorshipTransfer`.
- The `Sponsor` must have a `SponsoringOwnerCount` that is greater than 0.
- The `Sponsor` value **must** differ from the object's owner (as indicated by the `Owner` or `Account` field). An account **may not** sponsor its own objects.
- The sponsor account **must** have sufficient XRP to meet its reserve requirements when creating/sponsoring new objects, including reserves for all objects and accounts it sponsors.

_NOTE: A sponsor may also be a sponsee._

##### 3.2.3.3. Authoritative Indication

The presence or absence of `Sponsor` is the authoritative indication of whether an object is sponsored for reserves. The presence of this field triggers the following behaviors:

- The object's reserve is counted against the sponsor's `SponsoringOwnerCount` (or `SponsoringAccountCount` for `AccountRoot`). The owner's `OwnerCount` still counts the object, but the owner's `SponsoredOwnerCount` removes it from the owner's reserve (see [section 3.4.5](#345-account-reserve-calculation)).
- The sponsor's `SponsoringOwnerCount` (or `SponsoringAccountCount` for `AccountRoot`) is incremented.
- When a sponsored object is created, the owner's `OwnerCount` and `SponsoredOwnerCount` are incremented (for non-`AccountRoot` objects). When a `SponsorshipTransfer` adds the `Sponsor` field to an existing object, `OwnerCount` does not change (see [section 3.8.6](#386-state-changes)).
- The reserve calculation for both sponsor and owner accounts is adjusted accordingly.

_NOTE: These values are likely not recalculated later due to performance issues, and the implementation should make sure that the `SponsoringOwnerCount`, `SponsoredOwnerCount`, and `SponsoringAccountCount` fields in all accounts are updated appropriately. The accuracy will only be verifiable via off-chain mechanisms._

### 3.3. Ledger Entry: `Sponsorship`

`Sponsorship` is an object that reflects a sponsoring relationship between two accounts, `Sponsor` and `Sponsee`. This allows sponsors to "pre-fund" sponsees, if they so desire.

_Note: this object does not need to be created in order to sponsor accounts. It is an offered convenience, so that sponsors do not have to co-sign every sponsored transaction if they don't want to, especially for transaction fees. It also allows them to set a maximum balance even if they still want to co-sign transactions._

#### 3.3.1. Object Identifier

##### 3.3.1.1. Key Space

The `Sponsorship` ledger entry has a dedicated ledger entry type value, `ltSPONSORSHIP = 0x0090`, and a dedicated keylet namespace character, `Sponsorship = '>'` (`0x3E`), used in the ID calculation below.

##### 3.3.1.2. ID Calculation Algorithm

The unique identifier for a `Sponsorship` object is calculated using [`SHA512-Half`](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#hashes) of the following values concatenated in order:

1. The `Sponsorship` space key (`'>'`)
2. The `AccountID` of the `Owner` (sponsor)
3. The `AccountID` of the `Sponsee`

This ensures that there can be at most one `Sponsorship` object per sponsor-sponsee pair, preventing duplicate relationships.

#### 3.3.2. Fields

| Field Name            | Constant? | Required? | Default Value | JSON Type | Internal Type | Description                                                                                                                                                                      |
| --------------------- | --------- | --------- | ------------- | --------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `LedgerEntryType`     | Yes       | Yes       | N/A           | `string`  | `UInt16`      | The value `"Sponsorship"` (JSON) or `0x0090` (internal) indicates this is a `Sponsorship` ledger object.                                                                         |
| `Flags`               | No        | Yes       | `0`           | `number`  | `UInt32`      | A bit-map of boolean flags enabled for this object. Always present, per the common-fields rule in [section 3.2.1](#321-fields); its value defaults to `0` when no flags are set. |
| `Owner`               | Yes       | Yes       | N/A           | `string`  | `AccountID`   | The sponsor associated with this relationship. This account also pays for the reserve of this object.                                                                            |
| `Sponsee`             | Yes       | Yes       | N/A           | `string`  | `AccountID`   | The sponsee associated with this relationship.                                                                                                                                   |
| `FeeAmount`           | No        | No        | N/A           | `string`  | `Amount`      | The (remaining) amount of XRP that the sponsor has provided for the sponsee to use for fees.                                                                                     |
| `MaxFee`              | No        | No        | N/A           | `string`  | `Amount`      | The maximum fee per transaction that will be sponsored. This is to prevent abuse/excessive draining of the sponsored fee pool.                                                   |
| `RemainingOwnerCount` | No        | No        | `0`           | `number`  | `UInt32`      | The (remaining) number of `OwnerCount` that the sponsor has provided for the sponsee to use for reserves.                                                                        |
| `OwnerNode`           | Yes       | Yes       | N/A           | `string`  | `UInt64`      | A hint indicating which page of the sponsor's owner directory links to this object, in case the directory consists of multiple pages.                                            |
| `SponseeNode`         | Yes       | Yes       | N/A           | `string`  | `UInt64`      | A hint indicating which page of the sponsee's owner directory links to this object, in case the directory consists of multiple pages.                                            |
| `PreviousTxnID`       | No        | Yes       | N/A           | `string`  | `Hash256`     | The identifying hash of the transaction that most recently modified this entry.                                                                                                  |
| `PreviousTxnLgrSeq`   | No        | Yes       | N/A           | `number`  | `UInt32`      | The ledger index that contains the transaction that most recently modified this object.                                                                                          |

#### 3.3.3. Flags

There are two flags on this object:

| Flag Name                             | Flag Value   | Modifiable? | Description                                                                                                                                                                                                    |
| ------------------------------------- | ------------ | ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfSponsorshipRequireSignForFee`     | `0x00010000` | Yes         | If set, indicates that every use of this sponsor for sponsoring fees requires a signature from the sponsor. If unset, no signature is necessary (the existence of the `Sponsorship` object is sufficient).     |
| `lsfSponsorshipRequireSignForReserve` | `0x00020000` | Yes         | If set, indicates that every use of this sponsor for sponsoring reserves requires a signature from the sponsor. If unset, no signature is necessary (the existence of the `Sponsorship` object is sufficient). |

#### 3.3.4. Ownership

The object is owned by `Owner`, who also pays the reserve for this object.

#### 3.3.5. Reserves

**Reserve Requirement:** Standard

The reserve is charged to the sponsor's account (the `Owner` field).

#### 3.3.6. Deletion

##### 3.3.6.1. Deletion Transactions

`SponsorshipSet` with the `tfDeleteObject` flag

##### 3.3.6.2. Deletion Conditions

Either the sponsor or the sponsee may delete the `Sponsorship` object via the `SponsorshipSet` transaction (creating and updating the object is restricted to the sponsor).

- The `tfDeleteObject` flag must be enabled.
- Exactly one of `CounterpartySponsor` or `Sponsee` must still be specified, so that the target `Sponsorship` object can be identified (per the standard `SponsorshipSet` rules in [section 3.7.4.1](#3741-data-verification), item 3). The budget/limit fields — `FeeAmountDelta`, `MaxFee`, `RemainingOwnerCountDelta` — and the require-sign flag fields must **not** be included on a deletion transaction.
- **Note:** Non-zero `FeeAmount` and `RemainingOwnerCount` values **are** permitted at deletion time. Any remaining XRP in `FeeAmount` is returned to the sponsor's account upon deletion.

##### 3.3.6.3. Account Deletion Blocker

This object is a [deletion blocker](https://xrpl.org/docs/concepts/accounts/deleting-accounts/#requirements) for **both** the sponsor and the sponsee — it appears in both accounts' owner directories (via `OwnerNode` and `SponseeNode`; see [section 3.3.2](#332-fields)), so attempting to delete either account while a `Sponsorship` object still exists between them fails with `tecHAS_OBLIGATIONS`.

The object must be deleted before either party can be deleted. Either the sponsor or the sponsee may submit `SponsorshipSet` with `tfDeleteObject` to delete it (see [section 3.3.6.2](#3362-deletion-conditions)).

**Note on Existing Sponsored Objects:** Deleting a `Sponsorship` object **does not** affect already-sponsored ledger entries or accounts. Those existing sponsored objects/accounts will retain their `Sponsor` field and continue to be sponsored. To dissolve sponsorship for existing objects, the `SponsorshipTransfer` transaction must be used.

#### 3.3.7. Invariants

The following rules must always hold for a `Sponsorship` object. The `SponsorshipSet` checks in [section 3.7.4](#374-failure-conditions) enforce them. No invariant checker tests them (see [section 3.15](#315-invariants)), except that the "XRP is not created" invariant counts `FeeAmount` as XRP.

- `Owner != Sponsee` (an account cannot create a `Sponsorship` object with itself as both sponsor and sponsee)
- `FeeAmount >= 0` AND `FeeAmount` is denominated in XRP (drops)
- `RemainingOwnerCount >= 0` (it is a `UInt32`)
- A `SponsorshipSet` that creates or updates the object must leave a positive `FeeAmount` or a positive `RemainingOwnerCount` (see [section 3.7.4.2](#3742-protocol-level-failures), items 5 and 6). This is a `SponsorshipSet` precondition, not a runtime invariant: sponsored fees and sponsored reserves can later bring both values to `0`. The object then stays in the ledger, with no budget, until it is deleted.
- Both `Owner` and `Sponsee` must be valid `AccountID` values that exist on the ledger

_NOTE: The invariants in [3.2.3](#323-invariant-checks) also apply to `Sponsorship` objects, as they apply to all objects._

#### 3.3.8. RPC Name

The `snake_case` form of the ledger object name is `sponsorship`.

#### 3.3.9. Example JSON

```json
{
  "LedgerEntryType": "Sponsorship",
  "Owner": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "Sponsee": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "FeeAmount": "1000000",
  "MaxFee": "1000",
  "RemainingOwnerCount": 5,
  "Flags": 0,
  "OwnerNode": "0000000000000000",
  "SponseeNode": "0000000000000000",
  "PreviousTxnID": "1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF",
  "PreviousTxnLgrSeq": 12345678
}
```

In this example, `FeeAmount` is 1 XRP (1,000,000 drops) and `MaxFee` is 1,000 drops.

### 3.4. Ledger Entry: `AccountRoot`

An [`AccountRoot` ledger entry](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/accountroot) type describes a single [account](https://xrpl.org/docs/concepts/accounts), its settings, and XRP balance.

#### 3.4.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.4.2. Fields

As a reference, [here](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/accountroot#accountroot-fields) are the fields that the `AccountRoot` ledger object currently has.

This spec proposes these additional fields:

| Field Name               | Constant? | Required? | Default Value | JSON Type | Internal Type | Description                                                                   |
| ------------------------ | --------- | --------- | ------------- | --------- | ------------- | ----------------------------------------------------------------------------- |
| `Sponsor`                | No        | No        | N/A           | `string`  | `AccountID`   | The sponsor that is paying the account reserve for this account.              |
| `SponsoredOwnerCount`    | No        | No        | `0`           | `number`  | `UInt32`      | The number of objects the account owns that are being sponsored by a sponsor. |
| `SponsoringOwnerCount`   | No        | No        | `0`           | `number`  | `UInt32`      | The number of objects the account is sponsoring the reserve for.              |
| `SponsoringAccountCount` | No        | No        | `0`           | `number`  | `UInt32`      | The number of accounts that the account is sponsoring the reserve for.        |

##### 3.4.2.1. `Sponsor`

The `Sponsor` field is already added in the ledger common fields (see section [3.2.1](#321-fields)), but it has some additional rules associated with it on the `AccountRoot` object.

This field is included if the account was created with a sponsor paying its account reserve. If this sponsored account is deleted, the destination of the `AccountDelete` transaction must equal `Sponsor`, so that the sponsor can recoup their fees.

_Note: The `Destination` field of `AccountDelete` will still work as-is if the account is not sponsored, where it can be set to any account._

#### 3.4.3. Ownership

The ownership of this ledger entry does not change.

#### 3.4.4. Reserves

See [Account Reserve Calculation](#345-account-reserve-calculation).

#### 3.4.5. Account Reserve Calculation

The existing reserve calculation is:

$$ acctReserve + objReserve \* acct.OwnerCount $$

The total account reserve should now be calculated as:

$$
\displaylines{
(acct.Sponsor \text{ ? } 0 : acctReserve) +
objReserve * (acct.OwnerCount + acct.SponsoringOwnerCount - acct.SponsoredOwnerCount) +
acctReserve * acct.SponsoringAccountCount
}
$$

_Note: Some transactions waive the object reserve for a sponsee under certain conditions (e.g. the first two trust lines when `OwnerCount < 2`). These carve-outs apply only to the sponsee's own reserve obligation and **do not** carry over to the sponsor — the sponsor always pays the full object reserve when sponsoring. See [section 3.14.2](#3142-reserve-carve-outs)._

#### 3.4.6. Deletion

An `AccountRoot` is deleted with `AccountDelete`. Sponsorship adds these rules (see [section 3.10](#310-transaction-accountdelete)):

- If the account has a `Sponsor`, the `Destination` of the `AccountDelete` must be the `Sponsor`.
- An account that has a non-zero `SponsoringOwnerCount` or `SponsoringAccountCount` cannot be deleted.
- A `Sponsorship` object in the account's owner directory, as sponsor or as sponsee, is a deletion blocker (see [section 3.3.6.3](#3363-account-deletion-blocker)).

#### 3.4.7. Invariants

The following rules must hold for `AccountRoot` objects with sponsorship fields:

- `SponsoredOwnerCount <= OwnerCount` (cannot have more sponsored objects than total owned objects). The `SponsorshipOwnerCountsMatch` invariant checker tests this (see [section 3.15.5](#3155-ownercount-covers-sponsoredownercount)).
- If `Sponsor` is present, it must be a valid `AccountID` that exists on the ledger. The transactor checks enforce this. No invariant checker tests it.
- The reserve calculation must always result in a non-negative value. All the counts are unsigned, so the result cannot be negative.
- The `Sponsor`'s `SponsoringAccountCount` must be greater than 0. The transactor checks enforce this. The `SponsorshipAccountCountMatchesField` invariant checker tests only that the two values change together (see [section 3.15.4](#3154-sponsoringaccountcount-matches-sponsor-field-presence)).

**Global Invariant (referenced in section 3.15.2):**

Across all accounts in the ledger:

$$\sum_{accounts} SponsoredOwnerCount = \sum_{accounts} SponsoringOwnerCount$$

This ensures that every sponsored object is properly accounted for on both the sponsee and sponsor sides. In practice this is enforced as a **per-transaction delta equality** — no node computes a ledger-wide sum directly; the equality holds inductively from genesis because each transaction's `SponsoredOwnerCount` delta is checked against its `SponsoringOwnerCount` delta (see [section 3.15.2](#3152-balancing-sponsoredownercount-and-sponsoringownercount)).

#### 3.4.8. RPC Name

The RPC name of this ledger entry does not change.

#### 3.4.9. Example JSON

```json
{
  "LedgerEntryType": "AccountRoot",
  "Account": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "Balance": "100000000",
  "OwnerCount": 5,
  "Sponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "SponsoredOwnerCount": 2,
  "SponsoringOwnerCount": 1,
  "SponsoringAccountCount": 1,
  "PreviousTxnID": "1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF",
  "PreviousTxnLgrSeq": 12345679
}
```

In this example, `Balance` is 100 XRP. The account itself is sponsored, it owns 5 objects of which 2 are sponsored, and it sponsors 1 object and 1 account. Its reserve is `0 + objReserve * (5 + 1 - 2) + acctReserve * 1`.

### 3.5. Ledger Entry: `RippleState`

A `RippleState` ledger entry represents a [trust line](https://xrpl.org/docs/concepts/tokens/fungible-tokens) between two accounts. Each account can change its own limit and other settings, but the balance is a single shared value. A trust line that is entirely in its default state is considered the same as a trust line that does not exist and is automatically deleted. You can create or modify a trust line with a [TrustSet transaction](https://xrpl.org/docs/references/protocol/transactions/types/trustset).

#### 3.5.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.5.2. Fields

As a reference, [here](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/ripplestate#ripplestate-fields) are the fields that the `RippleState` ledger object currently has.

This spec proposes these additional fields:

| Field Name    | Constant? | Required? | Default Value | JSON Type | Internal Type | Description                                                                              |
| ------------- | --------- | --------- | ------------- | --------- | ------------- | ---------------------------------------------------------------------------------------- |
| `HighSponsor` | No        | No        | N/A           | `string`  | `AccountID`   | The sponsor that is paying the reserve on behalf of the "high" account on the trustline. |
| `LowSponsor`  | No        | No        | N/A           | `string`  | `AccountID`   | The sponsor that is paying the reserve on behalf of the "low" account on the trustline.  |

These additional fields are necessary for a trustline since the reserve for this object may be held by two accounts (in the case of a bidirectional trustline).

#### 3.5.3. Ownership

The ownership of this ledger entry does not change.

#### 3.5.4. Reserves

Each side of a trust line holds its own reserve, as shown by `lsfLowReserve` and `lsfHighReserve`. Sponsorship applies to each side separately:

- When a reserve-sponsored `TrustSet` sets the reserve for the side of `tx.Account`, the sponsor pays that side's reserve, and the matching `LowSponsor` or `HighSponsor` field is set to the sponsor. The reserve of the other side is never sponsored by `tx.Sponsor`.
- When the reserve of a side is cleared, the matching `LowSponsor` or `HighSponsor` field is removed, and the sponsor's `SponsoringOwnerCount` and the account's `SponsoredOwnerCount` are decremented.
- The trust line reserve carve-out (no reserve check while the account's owner count is below 2) does not apply when the transaction has a reserve sponsor. The sponsor always pays the full object reserve (see [section 3.14.2](#3142-reserve-carve-outs)).

#### 3.5.5. Deletion

The deletion rules of this ledger entry do not change.

#### 3.5.6. Invariants

Existing invariants remain.

- The common field `Sponsor` **must not** be on any `RippleState` objects (they must use `HighSponsor` and `LowSponsor` instead).
- If `LowSponsor` is included, `lsfLowReserve` **must** be enabled.
- If `HighSponsor` is included, `lsfHighReserve` **must** be enabled.

The transactor checks enforce these rules. No invariant checker tests them.

_NOTE: The invariants in [3.2.3](#323-invariant-checks) also apply to `RippleState` objects, as they apply to all objects._

#### 3.5.7. RPC Name

The RPC name of this ledger entry does not change.

#### 3.5.8. Example JSON

```json
{
  "LedgerEntryType": "RippleState",
  "Balance": {
    "currency": "USD",
    "issuer": "rwi5NAb7CcfYBL15sPTJko9QJPbvbr98sv",
    "value": "-10"
  },
  "HighLimit": {
    "currency": "USD",
    "issuer": "rBfkw6FqKvWoaB13SzDxxfJMV6xxHfdEz6",
    "value": "100"
  },
  "LowLimit": {
    "currency": "USD",
    "issuer": "rwi5NAb7CcfYBL15sPTJko9QJPbvbr98sv",
    "value": "0"
  },
  "HighSponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "LowSponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "Flags": 196608,
  "HighNode": "0000000000000000",
  "LowNode": "0000000000000000",
  "PreviousTxnID": "ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789",
  "PreviousTxnLgrSeq": 12345680
}
```

`Flags` is `lsfLowReserve` (`0x00010000`) and `lsfHighReserve` (`0x00020000`). One sponsor pays the reserve for both sides.

### 3.6. Transactions: Common Fields

#### 3.6.1. Fields

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/common-fields/) are the fields that all transactions currently have.

We propose these modifications:

| Field Name         | Required?   | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                           |
| ------------------ | ----------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Sponsor`          | No          | `string`  | `AccountID`   | N/A           | The sponsoring account.                                                                                                                                                                                                               |
| `SponsorFlags`     | Conditional | `number`  | `UInt32`      | N/A           | Flags on the sponsorship, indicating what type of sponsorship this is (fee vs. reserve). Required if `Sponsor` is included; must not be included otherwise.                                                                           |
| `SponsorSignature` | Conditional | `object`  | `STObject`    | N/A           | This field contains all the signing information for the sponsorship happening in the transaction. It is required unless a `Sponsorship` object authorizes the sponsorship (see [section 3.12](#312-sponsor-authorization-mechanism)). |

##### 3.6.1.1. `SponsorFlags`

The `SponsorFlags` field allows the user to specify which sponsorship type(s) they wish to participate in. This field **must** be included if the `Sponsor` field is included in a transaction, and at least one flag **must** be specified if the `Sponsor` field is included in a transaction. The `SponsorFlags` field **must not** be included if the `Sponsor` field is not included in a transaction.

There are two flag values that are supported:

| Flag Name           | Flag Value   | Description                                                        |
| ------------------- | ------------ | ------------------------------------------------------------------ |
| `spfSponsorFee`     | `0x00000001` | Sponsoring (paying for) the fee of the transaction.                |
| `spfSponsorReserve` | `0x00000002` | Sponsoring the reserve for any objects created in the transaction. |

##### 3.6.1.2. `SponsorSignature`

`SponsorSignature` is an inner object (`STObject`) with the following fields:

- `SigningPubKey` (Conditional, `string` / `STBlob`) — The `SigningPubKey` for `Sponsor`, if single-signing.
- `TxnSignature` (Conditional, `string` / `STBlob`) — A signature of the transaction from the sponsor, to indicate their approval of this transaction, if single-signing.
- `Signers` (Conditional, `array` / `STArray`) — An array of signatures of the transaction from the sponsor's signers to indicate their approval of this transaction, if the sponsor is multi-signing.

###### 3.6.1.2.1. `SigningPubKey`, `TxnSignature` and `Signers`

Either `TxnSignature` or `Signers` must be included in the final transaction.

There will be no additional transaction fee required for the use of the `TxnSignature` field.

`SponsorSignature` is not a signing field. The account's signature and the sponsor's signature do not cover it or any of its fields, including `SigningPubKey`. It is still part of the stored transaction and of the transaction ID.

Either `SigningPubKey`+`TxnSignature` or `Signers` must be included in the transaction. There is one exception to this: if a `Sponsorship` object exists and `lsfSponsorshipRequireSignForFee`/`lsfSponsorshipRequireSignForReserve` are not enabled for the type(s) of sponsorship in the transaction.

###### 3.6.1.2.2. Signature Prefixes

The bytes that a `SponsorSignature` signs over are prefixed with a role-specific hash prefix, distinct from the account's own signature prefix and from other role signatures (e.g. the `CounterpartySignature` used in [XLS-66 §3.8.1.1](../XLS-0066-lending-protocol/README.md#3811-counterpartysignature)):

| Signing mode                                      | Hash prefix |
| ------------------------------------------------- | ----------- |
| Single-signing (`SigningPubKey` + `TxnSignature`) | `SPN`       |
| Multi-signing (`Signers`)                         | `SPM`       |

The prefix depends on the amendments:

- `Sponsor`: `SponsorSignature` uses the same prefixes as the account's own signature (`STX` for single-signing, `SMT` for multi-signing). All signatures on a transaction cover the same bytes, so a signature made for one slot can be moved into another.
- `fixCleanup3_4_0`: `SponsorSignature` uses the `SPN` and `SPM` prefixes in the table above. A signature made for one role, or for the account itself, does not verify in `SponsorSignature`, and the reverse is also true. See [XLS-68.1](./68.1-fix-cleanup-3_4_0/README.md).

#### 3.6.2. Transaction Fee

If the `SponsorSignature.Signers` field is necessary, then the total fee of the transaction will be increased, due to the extra signatures that need to be processed. This is similar to the additional fees for [multisigning](https://xrpl.org/docs/concepts/accounts/multi-signing/). The minimum fee will be $(|signatures|+1)*base\textunderscore fee$.

The total fee calculation for signatures will now be $( 1+|tx.Signers| + |tx.SponsorSignature.Signers|) * base\textunderscore fee$ (plus transaction-specific fees).

#### 3.6.3. Failure Conditions

##### 3.6.3.1. General Failures

###### 3.6.3.1.1. Data Verification

These checks run in preflight, in this order, before the checks of the transaction type:

1. `Sponsor`, `SponsorFlags`, or `SponsorSignature` is included and the `Sponsor` amendment is not enabled (`temDISABLED`).
2. Exactly one of `Sponsor` and `SponsorFlags` is included (they must either both be included, if the transaction is sponsored, or neither, if it is not) (`temINVALID_FLAG`).
3. `SponsorSignature` is included but `Sponsor` and `SponsorFlags` are missing (`temMALFORMED`).
4. `SponsorFlags` is `0` or includes invalid flags — currently, the only two valid flags are `spfSponsorFee` and `spfSponsorReserve` (`temINVALID_FLAG`).
5. `SponsorFlags` includes `spfSponsorReserve`, and the transaction type is not on the reserve sponsorship allow-list (see section [3.6.3.4](#3634-transactions-that-cannot-be-sponsored)) (`temINVALID_FLAG`).
6. `Sponsor` is equal to `tx.Account` (an account may not sponsor its own transaction) (`temMALFORMED`).
7. `fixCleanup3_5_0`: The transaction is not a `Batch` inner transaction, and `SponsorSignature` has a `Signers` field and an empty `SigningPubKey` field (`temBAD_SIGNATURE`). See [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md).
8. `SponsorSignature.SigningPubKey`, or the `SigningPubKey` of an entry in `SponsorSignature.Signers`, is not empty and is not a valid public key (`temBAD_SIGNATURE`).
9. `fixCleanup3_5_0`: `SponsorSignature.SigningPubKey`, or the `SigningPubKey` of an entry in `SponsorSignature.Signers`, is a weak Ed25519 key (`temBAD_SIGNATURE`). Items 8 and 9 are checked together for each key. See [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md).
10. `fixCleanup3_5_0`: An entry in `SponsorSignature.Signers` is not a `Signer` object (`temMALFORMED`). See [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md).
11. `SponsorSignature.TxnSignature` does not verify, or the signing fields of `SponsorSignature` are not a valid combination (for example, both single-signing and multi-signing fields, or a `Signers` array that is not sorted or has the wrong size). This is checked with the transaction signature, after the checks of the transaction type, so the result is the one for an invalid transaction signature (`temINVALID`). A `Batch` inner transaction skips this check.

###### 3.6.3.1.2. Protocol-Level Failures

These checks run in preclaim, before the fee check. The delegation check in [section 3.6.3.3.1](#36331-data-verification), item 2, runs first, then item 1. Then the `Sponsorship` checks in [sections 3.6.3.2](#3632-fee-sponsorship-failures) and [3.6.3.3](#3633-reserve-sponsorship-failures) that return `terNO_PERMISSION` run, then the delegation permission check, then items 2 to 5. The account's own signature is checked after items 2 to 5:

1. The `Sponsor` doesn't exist on the ledger (`terNO_ACCOUNT`).
2. The `Sponsor` is a [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) and `SponsorSignature` is included. A pseudo-account cannot sign (`tefBAD_AUTH`). This check applies when `LendingProtocol`, `BatchV1_1`, or `fixCleanup3_3_0` is enabled.
3. `SponsorSignature.Signers` is included and the `Sponsor` has no signer list (`tefNOT_MULTI_SIGNING`).
4. `SponsorSignature.Signers` is invalid — a signer is not on the `Sponsor`'s signer list, or a signer's key does not match that signer's account (`tefBAD_SIGNATURE`), a signer signs with its master key and that master key is disabled (`tefMASTER_DISABLED`), or the signer weights do not reach the quorum (`tefBAD_QUORUM`).
5. `SponsorSignature.SigningPubKey` doesn't match the `Sponsor`'s master key or regular key (`tefBAD_AUTH`), or it is the master key and the master key is disabled (`tefMASTER_DISABLED`).

A `Batch` inner transaction skips items 2 to 5. Its sponsor signs in the outer `BatchSigners` array instead (see [section 3.11.3](#3113-inner-transactions)).

##### 3.6.3.2. Fee Sponsorship Failures

1. The sponsor's account does not have enough XRP to cover the sponsored transaction fee (`terINSUF_FEE_B`, or `tecINSUFF_FEE` if some — but not enough — XRP is available when the transaction is applied to a closed ledger).
2. On the **co-signed** path, the amount spendable from the sponsor's `AccountRoot.Balance` is `Balance - accountReserve(sponsor)`: a co-signed sponsored fee will _not_ [go below the sponsor's reserve requirement](https://xrpl.org/docs/concepts/accounts/reserves#going-below-the-reserve-requirement) (`terINSUF_FEE_B` / `tecINSUFF_FEE`). This is unlike an ordinary, non-sponsored fee, which may draw the paying account below its reserve. On the **pre-funded** path there is no reserve interaction at all — the fee is drawn from `Sponsorship.FeeAmount`, which is XRP already moved off the sponsor's balance when the budget was funded; the spendable amount there is `min(FeeAmount, MaxFee)`.

If a `Sponsorship` object exists (it is [always used if it exists](#316-sponsorship-resolution-rules)):

1. The `lsfSponsorshipRequireSignForFee` flag is enabled and there is no sponsor signature included (`terNO_PERMISSION`).
2. There is not enough XRP in the `FeeAmount` to pay for the transaction (`terINSUF_FEE_B` / `tecINSUFF_FEE`). An absent `FeeAmount` counts as `0`. The transaction errors; it does **not** fall back to the sponsor's main `AccountRoot.Balance`, even if the sponsor co-signed the transaction.
3. The fee in `tx.Fee` is greater than `Sponsorship.MaxFee` (`terINSUF_FEE_B` / `tecINSUFF_FEE` — `MaxFee` caps the amount spendable from `FeeAmount`).

If a `Sponsorship` object does not exist:

1. There is no sponsor signature included (`terNO_PERMISSION`).

_Note: if a transaction doesn't charge a fee (such as an account's first `SetRegularKey` transaction), the transaction will still succeed._

##### 3.6.3.3. Reserve Sponsorship Failures

###### 3.6.3.3.1. Data Verification

1. The transaction does not support reserve sponsorship — see [section 3.6.3.4](#3634-transactions-that-cannot-be-sponsored) (`temINVALID_FLAG`).
2. The transaction includes an `sfDelegate` field and `spfSponsorReserve` is enabled (reserve sponsorship combined with permissioned delegation is disallowed, see [section 3.14.1](#3141-permissioned-delegation)) (`temINVALID`). This check runs in preclaim, before the `Sponsor` existence check in [section 3.6.3.1.2](#36312-protocol-level-failures).

###### 3.6.3.3.2. Protocol-Level Failures

1. The sponsor does not have enough XRP to cover the reserve. The specific `tec` code depends on the path:
   - `tecINSUFFICIENT_RESERVE` — the default (e.g. MPT authorizations, generic object creation).
   - `tecINSUF_RESERVE_LINE` — `TrustSet` paths that set the low/high reserve on an already-existing trust line.
   - `tecNO_LINE_INSUF_RESERVE` — paths that create a new trust line for the recipient as a side effect: `TrustSet` line-creation, `CheckCash` (IOU), and `EscrowFinish` / `EscrowCancel` (IOU).
   - `tecINSUFFICIENT_RESERVE` also applies to `CheckCash` (MPT), when the `MPToken` of the destination is created.
   - `tecUNFUNDED` — `SponsorshipSet` (documented separately in [section 3.7.4.2](#3742-protocol-level-failures)).

   The sponsor's balance is compared with the sponsor's reserve, with the new objects added to the sponsor's `SponsoringOwnerCount`.

2. `EscrowCreate` (XRP) and `PaymentChannelCreate`: the reserve sponsor covers only the new object, not the locked amount. After the amount is locked, the source must still hold its own reserve, without the new object (`tecUNFUNDED`). `PaymentChannelFund` uses the same rule with the source's current reserve (`tecUNFUNDED`).

If a `Sponsorship` object exists (it is [always used if it exists](#316-sponsorship-resolution-rules)):

1. The `lsfSponsorshipRequireSignForReserve` flag is enabled and there is no sponsor signature included (`terNO_PERMISSION`).
2. There is not enough remaining count in the `RemainingOwnerCount` to pay for the transaction (same code as item 1, i.e. the path-specific `tec` variant), even if the sponsor co-signed the transaction.

If a `Sponsorship` object does not exist:

1. There is no sponsor signature included (`terNO_PERMISSION`).

Note: if a transaction doesn't charge a reserve (such as `AccountSet`), the transaction will still succeed.

##### 3.6.3.4. Transactions that cannot be sponsored

All transactions (other than pseudo-transactions) may use the `spfSponsorFee` flag, since they all have a fee.

`spfSponsorReserve`, however, is only supported on a hard-coded, explicitly-scoped **allow-list** of transaction types for v1, rather than being available on every transaction that creates a reserve-bearing object. The allow-list is:

`AccountSet`, `CheckCancel`, `CheckCash`, `CheckCreate`, `Clawback`, `CredentialAccept`, `CredentialCreate`, `CredentialDelete`, `DelegateSet`, `DepositPreauth`, `EscrowCancel`, `EscrowCreate`, `EscrowFinish`, `MPTokenAuthorize`, `MPTokenIssuanceCreate`, `MPTokenIssuanceDestroy`, `MPTokenIssuanceSet`, `Payment`, `PaymentChannelClaim`, `PaymentChannelCreate`, `PaymentChannelFund`, `SetRegularKey`, `SignerListSet`, `SponsorshipTransfer`, and `TrustSet`.

`Payment` is allow-listed, but with an important carve-out: `spfSponsorReserve` on a `Payment` **never** sponsors the newly created account. Account creation is controlled entirely by the `tfSponsorCreatedAccount` flag (see [section 3.9](#39-transaction-payment)), which always sponsors the new account from `tx.Account`, never from `tx.Sponsor`. `spfSponsorReserve` on a `Payment` does still apply to any non-account ledger entry that the payment auto-creates on `tx.Account`'s side (for example, an `MPToken` auto-created for the sender when receiving an MPT), consistent with the general rule in [section 3.6.4.2](#3642-reserve-sponsorship-state-changes) that a reserve sponsor only covers objects owned by `tx.Account`.

Several of these (`CheckCancel`, `CheckCash`, `EscrowCancel`, `EscrowFinish`, `PaymentChannelClaim`, `PaymentChannelFund`) do not themselves create a sponsorable object in the common case, but are allow-listed because they can create or re-create one (e.g. an `EscrowFinish` or `CheckCash` that establishes a trust line for the destination). `SponsorshipTransfer` is allow-listed because `spfSponsorReserve` is how it names the incoming sponsor on the `tfSponsorshipCreate`/`tfSponsorshipReassign` paths (see [section 3.8.1.2](#3812-sponsor)).

Transaction types not on this list (e.g. `OfferCreate`, `TicketCreate`, `NFTokenMint`, `NFTokenCreateOffer`, `DIDSet`, `AMMCreate`, `AMMClawback`, and all `XChain*` transactions) reject `spfSponsorReserve` outright with `temINVALID_FLAG`, matching the ledger-entry-type restrictions in [section 3.2.3.1](#3231-allowed-ledger-entry-types). Some of these may be added to the allow-list in a future amendment.

`spfSponsorReserve` is additionally disallowed, regardless of transaction type, in the following cases:

- The outer transaction of a `Batch` ([XLS-56 §2.2](../XLS-0056-batch/README.md#22-transaction-batch)).
  - `Batch` does not create any objects on its own, and therefore its use in the outer transaction would be confusing, as users may think that that means that all inner transactions are sponsored. The inner transactions should use `spfSponsorReserve` instead. See [section 3.11](#311-transaction-batch) for the full rules on sponsorship of `Batch` and its inner transactions.
- All [pseudo-transactions](https://xrpl.org/docs/references/protocol/transactions/pseudo-transaction-types/pseudo-transaction-types) (currently `EnableAmendment`, `SetFee`, and `UNLModify`)
  - They are not on the allow-list, and they have no fee and create no reserve for any one account.
- Transactions whose `tx.Account` is a [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts). A pseudo-account cannot sign a transaction. For a ledger object owned by a pseudo-account, `spfSponsorReserve` has no effect: the object is not sponsored, and the transaction does not fail. See [section 3.14.3](#3143-pseudo-accounts).
- `SponsorshipSet` itself — the reserve for a newly-created `Sponsorship` object cannot be sponsored via `spfSponsorReserve` on the outer transaction (though the outer transaction's _fee_ can still be sponsored via `spfSponsorFee`; see [section 3.7.5](#375-state-changes)).

Also, many transactions, such as `AccountSet`, will have no change in output when using the `spfSponsorReserve` flag, if they do not create any new objects or accounts.

#### 3.6.4. State Changes

##### 3.6.4.1. Fee Sponsorship State Changes

If a `Sponsorship` object exists, the `tx.Fee` value is decremented from the `Sponsorship.FeeAmount`. If the result is `0`, the `FeeAmount` field is removed.

If a `Sponsorship` object does not exist, the `tx.Fee` value is decremented from the sponsor's `AccountRoot.Balance`.

If the transaction fails with a `tec` code and its other changes are discarded, the fee is charged again. A sponsor's fee charge is then capped: to `MaxFee` and `FeeAmount` for a `Sponsorship` object, or to `Balance - accountReserve(sponsor)` for a co-signed sponsor.

##### 3.6.4.2. Reserve Sponsorship State Changes

1. Any non-account ledger entry created as part of the transaction whose owner is `tx.Account` will have a `Sponsor` field pointing at `tx.Sponsor`. **Account** creation is a separate mechanism: a new `AccountRoot` is only sponsored when the creating `Payment` sets `tfSponsorCreatedAccount` (see [section 3.9.2](#392-flags)), and its `Sponsor` is unconditionally `tx.Account`, not `tx.Sponsor`. There is no third-party `spfSponsorReserve` path for account creation; `spfSponsorReserve` on a `Payment` only affects objects created for `tx.Account` (see [section 3.6.3.4](#3634-transactions-that-cannot-be-sponsored)).
2. A reserve sponsor only ever covers objects owned by `tx.Account`. If an allow-listed transaction creates or modifies a ledger object whose owner is some other account (e.g. `Clawback` adjusting the holder's trust line), that object's reserve is simply left **unsponsored** and its own owner continues to bear it — this is not an error, and the transaction still succeeds. The same is true for objects owned by a [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts); see [section 3.14.3](#3143-pseudo-accounts).
3. The sponsor's `SponsoringOwnerCount` field will be incremented by the number of objects that are sponsored as a part of the transaction, and the `SponsoringAccountCount` field will be incremented by the number of new accounts that are sponsored as a part of the transaction.
4. The sponsee's `SponsoredOwnerCount` field will be incremented by the number of objects that are sponsored as a part of the transaction.
5. The `SponsoredOwnerCount`, `SponsoringOwnerCount`, and `SponsoringAccountCount` fields will be decremented when those objects/accounts are deleted.
6. If a `Sponsorship` object exists between the sponsor and `tx.Account`, its `RemainingOwnerCount` is decremented by the same amount. This also applies when the sponsor co-signed the transaction. **This budget is one-way: it is consumed when a sponsored object is created, but it is _not_ credited back when that object is later deleted, or when its sponsorship is transferred away via `SponsorshipTransfer`.** `RemainingOwnerCount` is therefore a cumulative allowance of sponsorships granted, not a live count of currently-sponsored objects; the sponsor's `SponsoringOwnerCount` (which _is_ decremented on deletion) is the live count. A sponsor who wants to extend the allowance must top it up explicitly with a positive `RemainingOwnerCountDelta` via `SponsorshipSet`.
7. `CredentialAccept` moves the reserve of a `Credential` from the issuer to the subject. The issuer's sponsor (if any) is released, and the `Sponsor` field is then set to the reserve sponsor of the `CredentialAccept` transaction (if any).
8. When a sponsored object is deleted, or a `RippleState` side is cleared, the sponsor recorded on the object is released, whatever transaction deletes it.

### 3.7. Transaction: `SponsorshipSet`

This transaction creates, updates, and deletes the `Sponsorship` object.

_Note: This transaction may still be fee-sponsored, via the standard `Sponsor` field. This sponsor may be distinct from the sponsor who owns the `Sponsorship` object, who is referred to as the `CounterpartySponsor` in this case._

#### 3.7.1. Fields

| Field Name                 | Required?   | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------- | ----------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`          | Yes         | `string`  | `UInt16`      | N/A           | The transaction type (`SponsorshipSet`).                                                                                                                                                                                                                                                                                                                                                                                  |
| `Account`                  | Yes         | `string`  | `AccountID`   | N/A           | The account sending the transaction. This may be either the counterparty sponsor or the sponsee.                                                                                                                                                                                                                                                                                                                          |
| `Flags`                    | No          | `number`  | `UInt32`      | `0`           | A bit-map of boolean flags enabled for this transaction. The flags are defined in [section 3.7.2](#372-flags).                                                                                                                                                                                                                                                                                                            |
| `CounterpartySponsor`      | Conditional | `string`  | `AccountID`   | N/A           | The counterparty sponsor associated with this relationship. This account also pays for the reserve of this object. If this field is included, the `Account` is assumed to be the `Sponsee`. Exactly one of `CounterpartySponsor`/`Sponsee` must be included.                                                                                                                                                              |
| `Sponsee`                  | Conditional | `string`  | `AccountID`   | N/A           | The sponsee associated with this relationship. If this field is included, the `Account` is assumed to be the `CounterpartySponsor`. Exactly one of `CounterpartySponsor`/`Sponsee` must be included.                                                                                                                                                                                                                      |
| `FeeAmountDelta`           | No          | `string`  | `Amount`      | N/A           | The change (positive or negative) to apply to the `Sponsorship.FeeAmount` field. A positive value adds to the sponsee's fee budget (deducted from the counterparty sponsor's balance); a negative value removes from it (refunded to the counterparty sponsor's balance, clamped so the result never goes below zero). If the object doesn't yet exist, this value must be positive (it becomes the initial `FeeAmount`). |
| `MaxFee`                   | No          | `string`  | `Amount`      | N/A           | The maximum fee per transaction that will be sponsored. This is to prevent abuse/excessive draining of the sponsored fee pool.                                                                                                                                                                                                                                                                                            |
| `RemainingOwnerCountDelta` | No          | `number`  | `Int32`       | N/A           | The change (positive or negative) to apply to the `Sponsorship.RemainingOwnerCount` field. A positive value increases the sponsee's reserve budget; a negative value decreases it, clamped so the result never goes below zero.                                                                                                                                                                                           |

`SponsorshipSet` is delegable. A `Delegate` may submit this transaction on behalf of `Account`, subject to the delegation permission checks in [XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks).

#### 3.7.2. Flags

| Flag Name                                 | Flag Value   | Description                                                                                                                                 |
| ----------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `tfSponsorshipSetRequireSignForFee`       | `0x00010000` | Adds the restriction that every use of this counterparty sponsor for sponsoring fees requires a signature from the counterparty sponsor.    |
| `tfSponsorshipClearRequireSignForFee`     | `0x00020000` | Removes the restriction that every use of this counterparty sponsor for sponsoring fees requires a signature from the counterparty sponsor. |
| `tfSponsorshipSetRequireSignForReserve`   | `0x00040000` | Adds the restriction every use of this counterparty sponsor for sponsoring reserves requires a signature from the counterparty sponsor.     |
| `tfSponsorshipClearRequireSignForReserve` | `0x00080000` | Removes the restriction every use of this counterparty sponsor for sponsoring reserves requires a signature from the counterparty sponsor.  |
| `tfDeleteObject`                          | `0x00100000` | Removes the ledger object.                                                                                                                  |

#### 3.7.3. Transaction Fee

**Fee Structure:** Standard

This transaction uses the standard transaction fee (currently 10 drops, subject to Fee Voting changes).

#### 3.7.4. Failure Conditions

##### 3.7.4.1. Data Verification

These checks run in preflight, in this order:

1. Both `tfSponsorshipSetRequireSignForFee` and `tfSponsorshipClearRequireSignForFee` are enabled (`temINVALID_FLAG`)
2. Both `tfSponsorshipSetRequireSignForReserve` and `tfSponsorshipClearRequireSignForReserve` are enabled (`temINVALID_FLAG`)
3. Both `CounterpartySponsor` and `Sponsee` are specified, or neither is specified (`temMALFORMED`)
4. `CounterpartySponsor == Sponsee`, that is, the named counterparty is `tx.Account` (self-sponsorship) (`temMALFORMED`)
5. If `tfDeleteObject` is enabled:
   1. Any of `tfSponsorshipSetRequireSignForFee`, `tfSponsorshipClearRequireSignForFee`, `tfSponsorshipSetRequireSignForReserve`, or `tfSponsorshipClearRequireSignForReserve` is enabled (`temINVALID_FLAG`)
   2. Any of `FeeAmountDelta`, `RemainingOwnerCountDelta`, or `MaxFee` is specified (`temMALFORMED`)
6. If `tfDeleteObject` is not enabled:
   1. `CounterpartySponsor` is specified (which means that the `Sponsee` is submitting the transaction), as only the counterparty sponsor can create/update the `Sponsorship` object (`temMALFORMED`)
   2. `FeeAmountDelta` is not denominated in XRP, or is zero (`temBAD_AMOUNT`)
   3. `MaxFee` is not denominated in XRP, or is negative (`temBAD_AMOUNT`)
   4. `RemainingOwnerCountDelta` is zero (`temINVALID`)
   5. No modification is requested at all — none of `FeeAmountDelta`, `MaxFee`, or `RemainingOwnerCountDelta` is present, and no flags other than `tfFullyCanonicalSig` and `tfInnerBatchTxn` are set (`temREDUNDANT`)

##### 3.7.4.2. Protocol-Level Failures

These checks run in preclaim, in this order:

1. The `CounterpartySponsor` (the sponsor) or the `Sponsee` does not exist on the ledger (`tecNO_DST`)
2. `Sponsee` **or** `CounterpartySponsor` is a [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) (`tecPSEUDO_ACCOUNT` — see [section 3.14.3](#3143-pseudo-accounts))
3. If `tfDeleteObject` is enabled, the `Sponsorship` object does not exist (`tecNO_ENTRY`)
4. Applying `RemainingOwnerCountDelta` to the object's current `RemainingOwnerCount` would overflow past the maximum `UInt32` value (`tecLIMIT_EXCEEDED`)
5. On creation, `FeeAmountDelta` is present and not positive, or `RemainingOwnerCountDelta` is present and not positive — each is checked independently, so a negative value on either field fails even if the other field would establish a valid budget (`tecNO_PERMISSION`)
6. The resulting `Sponsorship` object would have no budget at all — neither a positive `FeeAmount` nor a positive `RemainingOwnerCount` once `FeeAmountDelta`/`RemainingOwnerCountDelta` (or, for omitted fields, a delta of `0`) are applied to the object's existing stored values (`tecNO_PERMISSION`). For this check, a negative `FeeAmountDelta` is not clamped.

These checks run when the transaction is applied:

7. On creation, a `FeeAmountDelta` is greater than the sponsor's current balance (after this transaction's fee, if the sponsor pays it) (`tecUNFUNDED`)
8. On creation, the sponsor's current balance, less `FeeAmountDelta`, is below its reserve with the new `Sponsorship` object included (`tecUNFUNDED`). The reserve of the new object is not sponsored (see [section 3.6.3.4](#3634-transactions-that-cannot-be-sponsored)).
9. On an update, a positive `FeeAmountDelta` is greater than the sponsor's current balance (`tecUNFUNDED`)
10. On an update with `FeeAmountDelta`, the sponsor's balance after the delta is applied is below its reserve (`tecUNFUNDED`). This check also runs for a negative `FeeAmountDelta` (a refund): a sponsor that is still below its reserve after the refund cannot reduce `FeeAmount`. `tfDeleteObject` runs no reserve check and returns all of `FeeAmount` to the sponsor.

#### 3.7.5. State Changes

If creating a new `Sponsorship` object:

- Create the `Sponsorship` ledger entry. Since the object has no prior `FeeAmount`/`RemainingOwnerCount`, `FeeAmountDelta` and `RemainingOwnerCountDelta` are each checked independently against `0`: if present, `FeeAmountDelta` must be positive, and if present, `RemainingOwnerCountDelta` must be positive — a non-positive value on _either_ field fails the transaction outright (see [section 3.7.4.2](#3742-protocol-level-failures), item 5), even if the other field would establish a valid budget. Omitting a field (rather than setting it non-positive) is what results in it being left absent from the new object.
- If `FeeAmountDelta` is present, set `FeeAmount` to it and deduct the same amount of XRP from the counterparty sponsor's balance.
- `MaxFee` is stored on the new object only if positive; a value of `0` (or an absent field) results in `MaxFee` being omitted, meaning the sponsorship is uncapped.
- If `RemainingOwnerCountDelta` is present, set `RemainingOwnerCount` to it.
- Set `lsfSponsorshipRequireSignForFee` if `tfSponsorshipSetRequireSignForFee` is enabled, and `lsfSponsorshipRequireSignForReserve` if `tfSponsorshipSetRequireSignForReserve` is enabled. The clear flags have no effect on creation.
- Increment the counterparty sponsor's `OwnerCount` by 1
- Add the object to both the counterparty sponsor's and sponsee's owner directories
- The object reserve is counted in the counterparty sponsor's reserve (its `OwnerCount`)

If updating an existing `Sponsorship` object:

- The update is **partial** — fields that are omitted from the transaction are left unchanged on the ledger entry (equivalent to a delta of `0` for `FeeAmountDelta`/`RemainingOwnerCountDelta`). `MaxFee` is still a direct-set field: it is replaced with the transaction's value if present, and cleared (removed) if present with the value `0`.

* `FeeAmountDelta` is added to the existing `Sponsorship.FeeAmount` (treated as `0` if absent):
  - If the delta is omitted, `FeeAmount` is left unchanged.
  - If the delta is negative and its magnitude exceeds the current `FeeAmount`, it is clamped so that the result is exactly `0` (i.e. the sponsee cannot be left with a negative fee budget, and the counterparty sponsor is only refunded up to the amount currently held).
  - If the resulting `FeeAmount` is `0`, the field is cleared (removed) from the object.
  - Otherwise, `FeeAmount` is set to the resulting (clamped) sum.
* `RemainingOwnerCountDelta` is added to the existing `Sponsorship.RemainingOwnerCount` (treated as `0` if absent), using signed 64-bit arithmetic to avoid unsigned wraparound:
  - If the delta is omitted, `RemainingOwnerCount` is left unchanged.
  - Overflow past the maximum `UInt32` value is rejected in `preclaim` (`tecLIMIT_EXCEEDED`); it does not clamp.
  - If a negative delta would bring the result to `0` or below, it is clamped to `0` and the field is cleared (removed) from the object.
  - Otherwise, `RemainingOwnerCount` is set to the resulting (clamped) sum.
* Update flags based on `tfSponsorshipSetRequireSignForFee`, `tfSponsorshipClearRequireSignForFee`, `tfSponsorshipSetRequireSignForReserve`, and `tfSponsorshipClearRequireSignForReserve`. Set/clear flags are only applied when the corresponding tx flag is enabled; otherwise the existing object flag is left unchanged.
* If the net `FeeAmountDelta` (after clamping) is positive, deduct that amount of XRP from the counterparty sponsor's balance.
* If the net `FeeAmountDelta` (after clamping) is negative, return that amount of XRP to the counterparty sponsor's balance.
* The `Sponsorship` object's `OwnerCount` contribution and owner directories do not change.

_Note: If the outer transaction is itself sponsored (via the standard `Sponsor` / `SponsorSignature` fields, as described in [section 3.6](#36-transactions-common-fields)), that outer sponsor pays the transaction fee. `spfSponsorReserve` is not supported on `SponsorshipSet` (see [section 3.6.3.4](#3634-transactions-that-cannot-be-sponsored)), so the reserve for the newly created `Sponsorship` object is always paid by the `CounterpartySponsor` (`Sponsorship.Owner`), never by the outer sponsor. The outer sponsor and the `CounterpartySponsor` are distinct roles._

If deleting the `Sponsorship` object (`tfDeleteObject` flag):

- Delete the `Sponsorship` ledger entry
- Return all remaining XRP in `FeeAmount` to the counterparty sponsor's balance
- Decrement the counterparty sponsor's `OwnerCount` by 1
- Remove the object from both the counterparty sponsor's and sponsee's owner directories
- The object reserve is no longer counted in the counterparty sponsor's reserve

_Note: Deleting a `Sponsorship` object does not affect already-sponsored ledger entries or accounts. Those existing sponsored objects/accounts will retain their `Sponsor` field and continue to be sponsored. To dissolve sponsorship for existing objects, the `SponsorshipTransfer` transaction must be used._

#### 3.7.6. Example JSON

```json
{
  "TransactionType": "SponsorshipSet",
  "Account": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "Sponsee": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "FeeAmountDelta": "1000000",
  "MaxFee": "1000",
  "RemainingOwnerCountDelta": 5,
  "Fee": "12",
  "Sequence": 42
}
```

### 3.8. Transaction: `SponsorshipTransfer`

This transaction transfers a sponsor relationship for a particular ledger object's reserve. The sponsor relationship can either be passed on to a new sponsor, or dissolved entirely (with the sponsee taking on the reserve). Either the sponsor or sponsee may submit this transaction at any point in time.

There are three valid transfer scenarios:

- Transferring from sponsor to sponsee (sponsored to unsponsored)
  - Either the sponsor or sponsee may submit this transaction. Both have the right to end the relationship on that object at any time.
- Transferring from sponsee to sponsor (unsponsored to sponsored)
  - Only the sponsee may submit this transaction. It follows a standard sponsoring flow in terms of signing.
- Transferring from sponsor to new sponsor
  - Only the sponsee may submit this transaction. The old sponsor is not directly involved, and the new sponsor provides their signature via the standard signing flow.

#### 3.8.1. Fields

| Field Name         | Required?   | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                                           |
| ------------------ | ----------- | --------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`  | Yes         | `string`  | `UInt16`      | N/A           | The transaction type (`SponsorshipTransfer`).                                                                                                                                                                                                                                                                         |
| `Account`          | Yes         | `string`  | `AccountID`   | N/A           | The account sending the transaction. This may be either the current sponsor or the current sponsee.                                                                                                                                                                                                                   |
| `Flags`            | Yes         | `number`  | `UInt32`      | N/A           | A bit-map of boolean flags enabled for this transaction. These flags represent the transfer scenario. Exactly one of `tfSponsorshipEnd`/`tfSponsorshipCreate`/`tfSponsorshipReassign` must be enabled.                                                                                                                |
| `ObjectID`         | Conditional | `string`  | `Hash256`     | N/A           | The ID of the object to transfer sponsorship. Included only when transferring sponsorship of an object rather than an account.                                                                                                                                                                                        |
| `Sponsor`          | Conditional | `string`  | `AccountID`   | N/A           | The new sponsor of the object. Required on the Create/Reassign paths; excluded on the End path.                                                                                                                                                                                                                       |
| `Sponsee`          | Conditional | `string`  | `AccountID`   | N/A           | The sponsee whose sponsorship is being ended (of either an object or an account). Only valid on the `tfSponsorshipEnd` path when the current sponsor (`tx.Account`) is ending a sponsorship on behalf of another account; see [section 3.8.3.1](#3831-transferring-from-sponsor-to-sponsee-sponsored-to-unsponsored). |
| `SponsorFlags`     | Conditional | `number`  | `UInt32`      | N/A           | Flags on the sponsorship, indicating what type of sponsorship this is (fee vs. reserve). Required on the Create/Reassign paths; excluded on the End path.                                                                                                                                                             |
| `SponsorSignature` | Conditional | `object`  | `STObject`    | N/A           | This field contains all the signing information for the sponsorship happening in the transaction. It is included if the transaction is fee- and/or reserve-sponsored.                                                                                                                                                 |

##### 3.8.1.1. `ObjectID`

This field should be included if this transaction is dealing with sponsored object, rather than on a sponsored account. This field indicates which object the relationship is changing for.

If it is not included, then it refers to the account sending the transaction.

##### 3.8.1.2. `Sponsor`

The `Sponsor` field is already added in the transaction common fields (see section [3.6.1](#361-fields)), but it has some additional rules associated with it on the `SponsorshipTransfer` transaction.

In this case, if `Sponsor` is included with the `spfSponsorReserve` flag, then the reserve sponsorship for the provided object will be transferred to the `Sponsor` instead of passing back to the ledger object's owner.

If there is no `Sponsor` field, or if the `spfSponsorReserve` flag is not included, then the burden of the reserve will be passed back to the ledger object's owner (the former sponsee).

#### 3.8.2. Flags

| Flag Name               | Value        | Description                                                                                                           |
| ----------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------- |
| `tfSponsorshipEnd`      | `0x00010000` | The sponsor or sponsee is ending the sponsorship, transferring the responsibility of the reserve back to the sponsee. |
| `tfSponsorshipCreate`   | `0x00020000` | The sponsee is creating a new sponsored object, transferring the responsibility of the reserve to a sponsor.          |
| `tfSponsorshipReassign` | `0x00040000` | The sponsee is reassigning a sponsorship, transferring the responsibility of the reserve from one sponsor to another. |

**Exactly one of these flags must be enabled.**

#### 3.8.3. Sponsorship Transfer Scenarios

##### 3.8.3.1. Transferring from Sponsor to Sponsee (Sponsored to Unsponsored)

This scenario ends the sponsorship for a sponsored ledger object or account. The sponsor and sponsee both have the right to end the relationship at any time. It is indicated by the `tfSponsorshipEnd` flag.

The following fields are used in this scenario:

- `ObjectID` must be included (if ending sponsorship of an object)
- `Sponsee` must be included if the **sponsor** is submitting the transaction against a target (account or object) owned by another account — this rule applies to **both** account- and object-level ends. It names the account whose sponsorship is being ended; for object-level ends, that account is verified to be the object's owner (via `isLedgerEntryOwner`), and `tecNO_PERMISSION` is returned otherwise. If the **sponsee** is ending their own sponsorship, `Sponsee` must be omitted and the target defaults to `tx.Account`. If provided, `Sponsee` must not equal `tx.Account`.
- `Sponsor` must be excluded
- `SponsorFlags` must be excluded. Because `Sponsor` is not allowed, a `tfSponsorshipEnd` transaction cannot be fee-sponsored either.
- The object specified by `ObjectID` (or the account specified by `Sponsee` / `tx.Account`) must have a `Sponsor` field

##### 3.8.3.2. Transferring from Sponsee to Sponsor (Unsponsored to Sponsored)

This scenario sponsors an object or account that was not previously sponsored. Only the sponsee can submit this transaction. It is indicated by the `tfSponsorshipCreate` flag.

The following fields are used in this scenario:

- `ObjectID` must be included (if sponsored object)
- `Sponsor` must be included
- `SponsorFlags.spfSponsorReserve` must be included
- The object specified by `ObjectID` must **not** have a `Sponsor` field

##### 3.8.3.3. Transferring from Sponsor to New Sponsor

This scenario migrates the sponsorship for a sponsored object or account to a new sponsor. Only the sponsee can submit this transaction. It is indicated by the `tfSponsorshipReassign` flag.

The following fields are used in this scenario:

- `ObjectID` must be included (if sponsored object)
- `Sponsor` must be included
- `SponsorFlags.spfSponsorReserve` must be included
- The object specified by `ObjectID` must have a `Sponsor` field

_NOTE: The only difference between this scenario and the one specified in [3.8.3.2](#3832-transferring-from-sponsee-to-sponsor-unsponsored-to-sponsored) is that in this case, the object specified by `ObjectID` must already have a `Sponsor` field._

##### 3.8.3.4. Sponsorship Transfer for Accounts

The same 3 scenarios above apply to accounts as well. The only difference is that for accounts, the `ObjectID` field is not included, and instead the `Account` field is used to specify which account the sponsorship is changing for.

#### 3.8.4. Transaction Fee

**Fee Structure:** Standard

This transaction uses the standard transaction fee (currently 10 drops, subject to Fee Voting changes).

#### 3.8.5. Failure Conditions

All failure conditions mentioned in [section 3.6.3](#363-failure-conditions) still apply here. `SponsorshipTransfer` is **not delegable** ([XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions)). A `SponsorshipTransfer` with a `Delegate` field fails with `temINVALID` (or `temDISABLED` if `PermissionDelegationV1_1` is not enabled).

Additional failure conditions specific to `SponsorshipTransfer`:

##### 3.8.5.1. Data Verification

These checks run in preflight, in this order, after the common checks in [section 3.6.3.1.1](#36311-data-verification):

1. Not exactly one of `tfSponsorshipEnd`, `tfSponsorshipCreate`, and `tfSponsorshipReassign` is set (`temINVALID_FLAG`)
2. (Create and Reassign paths) `Sponsor` is missing (`temMALFORMED`). If only `SponsorFlags` is present, the common check in [section 3.6.3.1.1](#36311-data-verification), item 2, fails first (`temINVALID_FLAG`).
3. (Create and Reassign paths) `SponsorFlags` does not include `spfSponsorReserve` (`temINVALID_FLAG`)
4. (Create and Reassign paths) `Sponsee` is present (`temMALFORMED`)
5. (End path) `Sponsor` is present (`temMALFORMED`). `SponsorFlags` without `Sponsor` fails the common check first (`temINVALID_FLAG`).
6. (End path) `Sponsee` is equal to `tx.Account` (`temMALFORMED`)
7. (Create and Reassign paths) `ObjectID` is not specified (account-level) and `SponsorSignature` is not included (`temMALFORMED`) — account-level creation and reassignment always require a co-signature; object-level creation may instead rely on a pre-funded `Sponsorship` object.
8. `fixCleanup3_5_0`: `ObjectID` is present and is zero (`temMALFORMED`). See [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md).

##### 3.8.5.2. Protocol-Level Failures

The common check in [section 3.6.3.1.2](#36312-protocol-level-failures) returns `terNO_ACCOUNT` if the new sponsor (`Sponsor`) does not exist. These checks run in preclaim, in this order:

1. (End path) `Sponsee` is present and the account does not exist (`terNO_ACCOUNT`).
2. `ObjectID` is specified but does not exist on the ledger (`tecNO_ENTRY`)
3. `ObjectID` refers to a ledger entry type that is not supported by `SponsorshipTransfer` (`tecNO_PERMISSION`). The supported types are `RippleState` and the non-`AccountRoot` types listed in [section 3.2.3.1](#3231-allowed-ledger-entry-types); account-level sponsorship transfers instead omit `ObjectID` entirely, per [section 3.8.1.1](#3811-objectid). `Sponsorship` objects (which are not in the [section 3.2.3.1](#3231-allowed-ledger-entry-types) list) are also not transferable — to change the holder of a `Sponsorship` object's reserve, delete it via `SponsorshipSet` and create a new one. Other unsupported types (e.g. `Ticket`, `DID`, `NFTokenPage`, `Vault`, `Loan`/`LoanBroker`) fail with the same code.
4. The object is not owned by the sponsee (`tecNO_PERMISSION`). The sponsee is `Sponsee` if present, and `tx.Account` otherwise. On the Create and Reassign paths, `Sponsee` is not allowed, so only the owner can submit the transaction. For a `RippleState`, the owner is a side of the trust line that has its reserve flag (`lsfLowReserve` or `lsfHighReserve`) set.
5. (Create path) The object/account specified already has a `Sponsor` field (`HighSponsor`/`LowSponsor` for the owner's side of a `RippleState`) (`tecNO_PERMISSION`)
6. (Reassign path) The object/account specified has no `Sponsor` field (`tecNO_PERMISSION`)
7. (Reassign path) The new sponsor is the same as the object/account's current sponsor (reassigning to the currently-assigned sponsor is disallowed, since it would double-count against that sponsor's budget) (`tecNO_PERMISSION`)
8. (End path) The object/account specified has no `Sponsor` field (`tecNO_PERMISSION`)
9. (End path) `tx.Account` is neither the current sponsor nor the sponsee (`tecNO_PERMISSION`)

These checks run when the transaction is applied:

10. (Create and Reassign paths) The new sponsor does not have enough XRP to cover the reserve for this object/account, with its current sponsorships included (`tecINSUFFICIENT_RESERVE`). For an object, the same code is returned if a `Sponsorship` object exists between the new sponsor and the sponsee and its `RemainingOwnerCount` is less than the object's owner count.
11. (End path) The sponsee does not have enough XRP to cover the reserve on its own once sponsorship ends (`tecINSUFFICIENT_RESERVE`):
    - `Sponsor`: The check applies only to an account-level sponsorship.
    - `fixCleanup3_4_0`: The check also applies to an object-level sponsorship. See [XLS-68.1](./68.1-fix-cleanup-3_4_0/README.md).

    If the sponsee is `tx.Account`, the check uses its balance before the transaction fee. Otherwise, it uses the sponsee's current balance.

#### 3.8.6. State Changes

The state change applied to the `Sponsor` field is driven purely by the transaction's flag, not by comparing `tx.Sponsor` to the object's current owner (since `Sponsor` is never present on the `tfSponsorshipEnd` path — see the failure conditions above):

1. `tfSponsorshipEnd`: the `Sponsor` field on the object specified by `ObjectID` (or on the sponsored `AccountRoot`) is unconditionally removed.
2. `tfSponsorshipCreate` / `tfSponsorshipReassign`: the `Sponsor` field is unconditionally set to `tx.Sponsor`.
3. The old sponsor (if applicable) has its `SponsoringOwnerCount`/`SponsoringAccountCount` decremented, and the new sponsor (if applicable) has it incremented. For account-level transfers this delta is always 1. For object-level transfers, the delta is the object's owner-count contribution (usually 1, but `2 + len(SignerEntries)` for a legacy, pre-`MultiSignReserve` `SignerList`).
4. For object-level transfers, the owner's `SponsoredOwnerCount` is incremented by the same delta on the `tfSponsorshipCreate` path and decremented by the same delta on the `tfSponsorshipEnd` path. The owner's `OwnerCount` does not change.
5. For object-level transfers on the `tfSponsorshipCreate`/`tfSponsorshipReassign` paths, if a `Sponsorship` object exists between the new sponsor and the sponsee, its `RemainingOwnerCount` is checked and decremented by the same delta. Account-level transfers do not use or change `RemainingOwnerCount`. Consistent with [section 3.6.4.2](#3642-reserve-sponsorship-state-changes), the old sponsor's `RemainingOwnerCount` is **not** credited back on a reassignment.

#### 3.8.7. Example JSON

```json
{
  "TransactionType": "SponsorshipTransfer",
  "Account": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "Flags": 262144,
  "ObjectID": "13F1A9B5C2D3E4F613F1A9B5C2D3E4F613F1A9B5C2D3E4F613F1A9B5C2D3E4F6",
  "Sponsor": "r4jGSuizbHNi8iaPJUpxLs7VSt1iLNU1dP",
  "SponsorFlags": 2,
  "Fee": "12",
  "Sequence": 43,
  "SigningPubKey": "<sponsee public key>",
  "TxnSignature": "<sponsee signature>"
}
```

`Flags` is `tfSponsorshipReassign`, and `SponsorFlags` is `spfSponsorReserve`. No `SponsorSignature` is included, so a `Sponsorship` object must exist between the new sponsor and the sponsee, without `lsfSponsorshipRequireSignForReserve`. The signature values are placeholders.

### 3.9. Transaction: `Payment`

A Payment transaction represents a transfer of value from one account to another. (Depending on the path taken, this can involve additional exchanges of value, which occur atomically.) This transaction type can be used for several [types of payments](https://xrpl.org/docs/references/protocol/transactions/types/payment#types-of-payments).

Payments are also the only way to [create accounts](https://xrpl.org/docs/references/protocol/transactions/types/payment#creating-accounts).

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/payment) are the fields that `Payment` currently has.

#### 3.9.1. Fields

This amendment proposes no changes to the fields, only to the flags and behavior.

#### 3.9.2. Flags

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/payment#payment-flags) are the flags that `Payment` currently has:

| Flag Name          | Flag Value   | Description                                                                                                                                                                                                                                             |
| ------------------ | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tfNoRippleDirect` | `0x00010000` | Do not use the default path; only use paths included in the `Paths` field. This is intended to force the transaction to take arbitrage opportunities. Most clients do not need this.                                                                    |
| `tfPartialPayment` | `0x00020000` | If the specified `Amount` cannot be sent without spending more than `SendMax`, reduce the received amount instead of failing outright. See [Partial Payments](https://xrpl.org/docs/concepts/payment-types/partial-payments) for more details.          |
| `tfLimitQuality`   | `0x00040000` | Only take paths where all the conversions have an input:output ratio that is equal or better than the ratio of `Amount`:`SendMax`. See [Limit Quality](https://xrpl.org/docs/references/protocol/transactions/types/payment#limit-quality) for details. |

This spec proposes the following additions:

| Flag Name                 | Flag Value   | Description                                                                                                                                         |
| ------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tfSponsorCreatedAccount` | `0x00080000` | This flag is only valid if the `Payment` is used to create an account. If it is enabled, the created account will be sponsored by the `tx.Account`. |

#### 3.9.3. Transaction Fee

The fee for this transaction does not change.

#### 3.9.4. Failure Conditions

Existing failure conditions still apply (see [Payment documentation](https://xrpl.org/docs/references/protocol/transactions/types/payment)), with one exception:

1. If `tfSponsorCreatedAccount` is enabled, the XRP amount does not need to be greater than or equal to the account reserve requirement.

Additional failure conditions when `tfSponsorCreatedAccount` is enabled:

##### 3.9.4.1. Data Verification

These checks run in preflight, in this order:

1. The `Sponsor` amendment is not enabled (`temDISABLED`)
2. `tfNoRippleDirect`, `tfPartialPayment`, or `tfLimitQuality` are enabled (`temINVALID_FLAG`)
3. `SendMax` or `Paths` is included (`temINVALID`)
4. `Amount` specifies a non-XRP currency (`temBAD_AMOUNT`)

##### 3.9.4.2. Protocol-Level Failures

1. `Destination` already exists (`tecNO_SPONSOR_PERMISSION`)
2. `Account` (the sponsor) does not have enough XRP to fund the payment: its balance before the fee is less than `Amount` plus `max(reserve, Fee)` when `Account` also pays the fee, or less than `Amount` plus its reserve when another account pays the fee. The reserve includes the account reserve of the new account (`tecUNFUNDED_PAYMENT`). Note: the usual `tecNO_DST_INSUF_XRP` check (that a direct-XRP payment to a new account must be at least the account reserve) is waived when this flag is set, not replaced by a new check — `tecUNFUNDED_PAYMENT` is simply the ordinary insufficient-funds failure that already applies to any direct XRP payment.

#### 3.9.5. State Changes

Existing state changes still apply (see [Payment documentation](https://xrpl.org/docs/references/protocol/transactions/types/payment)).

If `tfSponsorCreatedAccount` is enabled, the created account's `AccountRoot` will have a `Sponsor` field pointing to the `tx.Account`, and the `SponsoringAccountCount` of `tx.Account` is incremented by 1.

In a direct XRP payment, the reserve that the source must keep is computed with the sponsorship formula in [section 3.4.5](#345-account-reserve-calculation). If the fee is sponsored, the source does not need to also cover the fee.

#### 3.9.6. Example JSON

```json
{
  "TransactionType": "Payment",
  "Account": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "Destination": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "Amount": "1",
  "Flags": 524288,
  "Fee": "10",
  "Sequence": 3
}
```

`Destination` is the new sponsored account. `Amount` is 1 drop, the minimum. `Flags` is `tfSponsorCreatedAccount`.

### 3.10. Transaction: `AccountDelete`

This transaction deletes an account.

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/accountdelete) are the fields that `AccountDelete` currently has.

#### 3.10.1. Fields

This amendment proposes no changes to the fields, only to the behavior.

#### 3.10.2. Transaction Fee

The fee for this transaction does not change.

#### 3.10.3. Failure Conditions

Existing failure conditions still apply (see [AccountDelete documentation](https://xrpl.org/docs/references/protocol/transactions/types/accountdelete)).

Additional failure conditions for sponsored accounts:

These checks run in preclaim. Items 1 and 2 run after the checks for issued and owned NFTs and before the `tecTOO_SOON` sequence check. Item 3 runs with the owner directory scan, after the other preclaim checks:

1. If the `AccountRoot` associated with `tx.Account` has a `Sponsor` field, the `Destination` is not equal to `AccountRoot.Sponsor` (`tecNO_SPONSOR_PERMISSION` - sponsored account funds must go to sponsor)
2. If the `AccountRoot` associated with `tx.Account` has a non-zero `SponsoringOwnerCount` or `SponsoringAccountCount` field, the transaction fails with `tecHAS_OBLIGATIONS` (account is currently sponsoring other accounts or objects and cannot be deleted until those sponsorships are transferred or dissolved)
3. The owner directory of `tx.Account` holds a `Sponsorship` object (as sponsor or as sponsee). `AccountDelete` cannot delete a `Sponsorship` object, so the transaction fails with `tecHAS_OBLIGATIONS`.

#### 3.10.4. State Changes

Existing state changes still apply, including rules around deletion blockers.

Additional state changes:

1. If the `AccountRoot` associated with the `tx.Account` has a `Sponsor` field, the `Sponsor`'s `AccountRoot.SponsoringAccountCount` is decremented by 1, and the `Sponsor` field is removed.
2. If the `AccountRoot` associated with the `tx.Account` has a `SponsoredOwnerCount` field (i.e. has some sponsored objects), the associated sponsors' `SponsoringOwnerCount` are decremented for each object they have sponsored that is owned by `tx.Account` and that `AccountDelete` deletes (for example, a sponsored `SignerList`, `DepositPreauth`, `Credential`, or `Delegate`).

#### 3.10.5. Example JSON

```json
{
  "TransactionType": "AccountDelete",
  "Account": "rWYkbWkCeg8dP6rXALnjgZSjjLyih5NXm",
  "Destination": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "Fee": "200000",
  "Sequence": 2470665
}
```

`Destination` is the sponsor of the deleted account. The `Fee` is one owner reserve (0.2 XRP at the current reserve).

### 3.11. Transaction: `Batch`

`Batch` ([XLS-56 §2.2](../XLS-0056-batch/README.md#22-transaction-batch)) groups multiple transactions into a single atomic unit. Sponsorship interacts with `Batch` in a few specific ways.

#### 3.11.1. Fields

This amendment proposes no changes to the fields of the outer `Batch` transaction. Inner transactions may use the common sponsorship fields described in [section 3.6.1](#361-fields) (`Sponsor`, `SponsorFlags`), subject to the constraints in [section 3.11.3](#3113-inner-transactions).

#### 3.11.2. Outer Transaction

The outer `Batch` transaction itself does not create any ledger objects, so reserve sponsorship on the outer transaction is meaningless and is disallowed: the outer `Batch` transaction **must not** include `SponsorFlags.spfSponsorReserve`. Fee sponsorship of the outer transaction (`spfSponsorFee`) follows the standard rules in [section 3.6](#36-transactions-common-fields).

#### 3.11.3. Inner Transactions

Inner transactions inside a `Batch` may individually use `Sponsor` and `SponsorFlags` to declare a sponsor for that inner transaction. However, sponsor signatures for inner transactions are not provided as a populated `SponsorSignature` on the inner transaction itself — that authorization instead comes from the outer `Batch` transaction's `BatchSigners` array.

Specifically:

- An inner transaction **may** include `Sponsor` and `SponsorFlags` to identify its sponsor and sponsorship type.
- An inner transaction that needs its sponsor to authorize the sponsorship **must** include an empty `SponsorSignature` placeholder object. The presence of that placeholder (not its contents) is what requires the named sponsor to have an entry in the outer transaction's `BatchSigners`.
  - An inner transaction that does not need to be co-signed for sponsorship omits `SponsorSignature` entirely, and its sponsor then needs no `BatchSigners` entry.
  - An inner transaction's `SponsorSignature` **must not** have any of `SigningPubKey`, `TxnSignature`, or `Signers` populated; a populated field is rejected (see failure conditions below). Any signature authorizing sponsorship of an inner transaction is provided via the outer `Batch` transaction's `BatchSigners` list instead.
- Where a `BatchSigners` entry is required per the rule above, the required set is matched exactly: every required sponsor must appear, no extras are permitted, and the array must be sorted and free of duplicates. One signer entry authorizes the sponsorship of every inner transaction that names that account as `Sponsor`. A sponsor that is the outer `Batch` account itself is not added to the required set — the outer account already signs the `Batch` — and in fact **must not** appear in `BatchSigners`.
- Fee and reserve resolution for an inner transaction otherwise follows the standard rules in [sections 3.6.3.2](#3632-fee-sponsorship-failures), [3.6.3.3](#3633-reserve-sponsorship-failures), and [section 3.14](#314-feature-interactions).
- Inner transactions **must not** have `SponsorFlags.spfSponsorFee` enabled, as the outer `Batch` transaction pays the fee for all inner transactions.

#### 3.11.4. Transaction Fee

The fee for this transaction does not change.

#### 3.11.5. Failure Conditions

In addition to the general failures in [section 3.6.3](#363-failure-conditions):

##### 3.11.5.1. Data Verification

These checks run in the preflight of the outer `Batch`, in this order:

1. The outer `Batch` transaction includes `SponsorFlags.spfSponsorReserve` (`temINVALID_FLAG`).
2. An inner transaction's `SponsorSignature.TxnSignature` is populated (`temBAD_SIGNATURE`).
3. An inner transaction's `SponsorSignature.Signers` is populated (`temBAD_SIGNER`).
4. An inner transaction's `SponsorSignature.SigningPubKey` is non-empty (`temBAD_REGKEY`).
5. An inner transaction has `SponsorFlags.spfSponsorFee` enabled (`temINVALID_FLAG`).
6. An inner transaction fails the common checks in [section 3.6.3.1.1](#36311-data-verification) or its own preflight checks (`temINVALID_INNER_BATCH`).
7. The outer transaction's `BatchSigners` array does not exactly match the set of required signers, which includes the sponsors required by the inner transactions (`temBAD_SIGNER`). This check runs after the outer signature is verified.

##### 3.11.5.2. Protocol-Level Failures

1. An inner transaction names a `Sponsor` with no `SponsorSignature` placeholder and no pre-funded `Sponsorship` object (`terNO_PERMISSION`). The inner transaction fails, and the `Batch` mode decides the effect on the other inner transactions.

#### 3.11.6. State Changes

State changes for `Batch` are the sum of the state changes of its inner transactions, applied per the rules in [section 3.6.4](#364-state-changes) for each inner transaction's declared sponsorship. The outer `Batch` transaction itself only triggers fee sponsorship state changes (see [section 3.6.4.1](#3641-fee-sponsorship-state-changes)) when `spfSponsorFee` is set.

#### 3.11.7. Example JSON

```json
{
  "TransactionType": "Batch",
  "Account": "rMKoME6jDuGe7WfHj7eeC1KYTmTRgKLrdz",
  "Flags": 65536,
  "Fee": "50",
  "Sequence": 5,
  "SigningPubKey": "<outer account public key>",
  "TxnSignature": "<outer account signature>",
  "RawTransactions": [
    {
      "RawTransaction": {
        "TransactionType": "CheckCreate",
        "Account": "rMKoME6jDuGe7WfHj7eeC1KYTmTRgKLrdz",
        "Destination": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
        "SendMax": "1000000",
        "Flags": 1073741824,
        "Sponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
        "SponsorFlags": 2,
        "SponsorSignature": {},
        "Sequence": 6,
        "Fee": "0",
        "SigningPubKey": ""
      }
    },
    {
      "RawTransaction": {
        "TransactionType": "Payment",
        "Account": "rMKoME6jDuGe7WfHj7eeC1KYTmTRgKLrdz",
        "Destination": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
        "Amount": "1000000",
        "Flags": 1073741824,
        "Sequence": 7,
        "Fee": "0",
        "SigningPubKey": ""
      }
    }
  ],
  "BatchSigners": [
    {
      "BatchSigner": {
        "Account": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
        "SigningPubKey": "<sponsor public key>",
        "TxnSignature": "<sponsor signature>"
      }
    }
  ]
}
```

In this example, the outer `Flags` value is `tfAllOrNothing`, and each inner `Flags` value is `tfInnerBatchTxn`. The `CheckCreate` inner transaction is reserve-sponsored (`spfSponsorReserve`). Its empty `SponsorSignature` makes the sponsor a required signer, and the sponsor signs in `BatchSigners`. The `Fee` is 50 drops at a 10-drop base fee: two base fees for the outer `Batch`, one for each of the two inner transactions, and one for the batch signer. The signature values are placeholders.

### 3.12. Sponsor Authorization Mechanism

_NOTE: There are no `SponsorFee` or `SponsorReserve` granular permissions ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)). The mechanism below does not use the delegation permission checks of [XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks)._

#### 3.12.1. Description

A transaction's sponsor is authorized through exactly one of two mechanisms:

1. **Direct co-signature.** If the transaction includes a populated `SponsorSignature` (`SigningPubKey`+`TxnSignature`, or `Signers`), that signature is verified and it is sufficient authorization on its own. If a `Sponsorship` object also exists for this sponsor/sponsee pair, the co-signature makes that object's `lsfSponsorshipRequireSignFor*` flags moot — but the object's **budget** still governs, per rule 1 of [section 3.1.6](#316-sponsorship-resolution-rules) (`FeeAmount`, `MaxFee`, and `RemainingOwnerCount` are still checked and consumed; a co-signature never falls back to the sponsor's `AccountRoot.Balance`).
2. **Pre-funded `Sponsorship` object without a co-signature.** If `SponsorSignature` is not populated, a `Sponsorship` object keyed by `(Sponsor, tx.Account)` (or the transaction's initiator, if delegated) must exist, and the relevant `lsfSponsorshipRequireSignFor*` flag on that object must be unset. If the flag is set but no signature was provided, the transaction fails with `terNO_PERMISSION`.

If neither condition is satisfied, the transaction fails with `terNO_PERMISSION`, whether the `Sponsorship` object is missing or its flags require a signature that is missing — see [section 3.6.3.2](#3632-fee-sponsorship-failures) and [section 3.6.3.3](#3633-reserve-sponsorship-failures).

#### 3.12.2. Interaction with Permissioned Delegation

There is no separate granular permission that bypasses either of the two mechanisms above. Reserve sponsorship (`spfSponsorReserve`) combined with `sfDelegate` is unconditionally rejected with `temINVALID`, regardless of any granted permissions (see [section 3.14.1](#3141-permissioned-delegation)). Fee sponsorship (`spfSponsorFee`) is unaffected by delegation.

### 3.13. RPC: `account_objects`

The [`account_objects` RPC method](https://xrpl.org/account_objects.html) already exists on the XRPL. This spec proposes an addition to the `account_objects` RPC method, to better support sponsored accounts.

#### 3.13.1. Request Fields

As a reference, [here](https://xrpl.org/account_objects.html#request-format) are the fields that `account_objects` currently accepts.

This spec proposes one additional request field:

| Field Name  | Required? | JSON Type | Description                                                                                                                                                                                      |
| ----------- | --------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `sponsored` | No        | `boolean` | Filters the returned objects by sponsorship state. If `true`, only objects that carry a sponsor are returned; if `false`, only objects that do not. If omitted, objects are returned regardless. |

The filter can be combined with the existing `type` and `deletion_blockers_only` filters. For `RippleState` objects, an object counts as sponsored if _either_ `HighSponsor` or `LowSponsor` is present, regardless of which side the queried account is on. An object of a type that cannot be sponsored (for example `Offer`, `Ticket`, or `Sponsorship`) counts as not sponsored. `NFTokenPage` objects are checked for a `Sponsor` field.

With `deletion_blockers_only`, the response also includes `Sponsorship` objects, because a `Sponsorship` object is a deletion blocker.

#### 3.13.2. Response Fields

The response fields remain the same.

#### 3.13.3. Failure Conditions

1. `sponsored` is present but is not a boolean (`invalidParams`, reported as an expected-field-type error naming `sponsored`).

_Note: `limit` continues to bound the number of directory entries **scanned**, not the number returned. A filtered request may therefore return fewer than `limit` objects while still supplying a `marker`; clients should page until no `marker` is returned rather than until a short page arrives._

#### 3.13.4. Example Request

```json
{
  "command": "account_objects",
  "account": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "sponsored": true,
  "ledger_index": "validated",
  "type": "state"
}
```

#### 3.13.5. Example Response

```json
{
  "account": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
  "account_objects": [
    {
      "Balance": {
        "currency": "USD",
        "issuer": "rrrrrrrrrrrrrrrrrrrrBZbvji",
        "value": "100"
      },
      "Flags": 131072,
      "HighLimit": {
        "currency": "USD",
        "issuer": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
        "value": "1000"
      },
      "HighNode": "0000000000000000",
      "HighSponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
      "LedgerEntryType": "RippleState",
      "LowLimit": {
        "currency": "USD",
        "issuer": "rwi5NAb7CcfYBL15sPTJko9QJPbvbr98sv",
        "value": "0"
      },
      "LowNode": "0000000000000000",
      "PreviousTxnID": "1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF",
      "PreviousTxnLgrSeq": 12345678,
      "index": "ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890"
    }
  ],
  "ledger_hash": "FEDCBA0987654321FEDCBA0987654321FEDCBA0987654321FEDCBA0987654321",
  "ledger_index": 56789012,
  "validated": true
}
```

In this example, the queried account is the high side of the trust line. It holds the reserve (`lsfHighReserve`, `0x00020000`), and the sponsor pays that reserve. The hash values are placeholders.

#### 3.13.6. Related: `ledger_entry` Sponsorship Lookup

In addition to the `account_objects` filter above, the existing [`ledger_entry` RPC method](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/ledger-methods/ledger_entry) gains a new object-lookup shape for `Sponsorship` objects, alongside its existing `signer_list`, `check`, etc. sub-objects. It accepts a `sponsorship` request field of the form `{"sponsor": "...", "sponsee": "..."}` and resolves it to the `Sponsorship` object keyed by that sponsor/sponsee pair (see [section 3.3.1.2](#3312-id-calculation-algorithm)). The `sponsorship` field can also be the object ID as a hex string. If `sponsor` or `sponsee` is missing, the request fails with `malformedRequest`. If `sponsor` is not a valid account (or is the zero account), it fails with `malformedSponsor`. If `sponsee` is not a valid account, it fails with `malformedSponsee`. All three errors have the `invalidParams` error code. The object type name `sponsorship` can also be used as the `type` filter of `account_objects` and `ledger_data`.

```json
{
  "command": "ledger_entry",
  "sponsorship": {
    "sponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
    "sponsee": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ"
  },
  "ledger_index": "validated"
}
```

### 3.14. Feature Interactions

Sponsorship is a cross-cutting feature that touches almost every transaction type and interacts with several other XRPL features. This section is a catch-all for those interactions. The normative mechanics live in the per-feature sections above; this section consolidates the resolution rules so they can be reasoned about in one place.

#### 3.14.1. Permissioned Delegation

Sponsorship and permissioned delegation ([XLS-75 §3.3.1.1](../XLS-0075-permission-delegation/README.md#3311-delegate)) can both appear on the same transaction. The rules are as follows:

- **Pre-funded sponsorship follows the transaction signer.** When a Delegate submits a transaction on behalf of `tx.Account`, the resolved sponsor is the one recorded against the delegate, regardless of who submitted the transaction. The `tx.Account`'s own sponsors are not consulted. The sponsor relationship with the Delegate is the one that is used.
- **Reserve sponsorship + Delegation is blocked** (for now). If `spfSponsorReserve` and `tx.Delegate` are both included, the transaction fails with `temINVALID` (see [section 3.6.3.3.1](#36331-data-verification)). The combinatorial test surface across every transaction type is too large to cover confidently in V1; this case is a candidate for a future amendment.

#### 3.14.2. Reserve Carve-outs

The base protocol grants several reserve carve-outs to ordinary accounts — for example, the first two trust lines are free (`OwnerCount < 2`), and certain transactions skip the reserve check entirely. These carve-outs interact with sponsorship as follows:

- **Carve-outs do not transfer to the sponsor.** Carve-outs are properties of the sponsee's own reserve obligation. When a sponsor exists, the sponsor pays the full object reserve — the sponsee's "first two free" allowance does not reduce what the sponsor owes. The sponsor's `SponsoringOwnerCount` is incremented in all cases.
- **Reserve check timing is inconsistent, and not uniformly "after the fee."** Most XRPL transactions check the reserve **before** the fee is deducted. `SponsorshipTransfer`'s End-path reserve check (see [section 3.8.5.2](#3852-protocol-level-failures), item 11) follows the same pre-fee convention when the sponsee is `tx.Account` itself; when the sponsee is a third party, it simply reads that account's current balance, which this transaction's own fee never touches. Other sponsorship-related reserve checks use the balance after the fee. For example, `SponsorshipSet` compares the sponsor's current balance with its reserve. The difference is at most the fee of the transaction. This inconsistency is a known issue and is deferred to a future amendment.
- **`EscrowFinish` releases the escrow first.** With `Sponsor` (or `fixCleanup3_4_0`), `EscrowFinish` releases the escrow's owner count, and its sponsor, before it creates a trust line or `MPToken` for the destination. The reserve check for the new holding therefore does not count the escrow.

The per-transaction sections (§3.9+) document the specific reserve behavior for each transaction type.

#### 3.14.3. Pseudo-Accounts

[Pseudo-accounts](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) (AMM, Vault/SAV/LP, Loan, and any future pseudo-account types) interact with sponsorship under two rules:

1. **Pseudo-accounts cannot be sponsored, and cannot act as a `CounterpartySponsor`.** A pseudo-account's `AccountRoot` may not carry a `Sponsor` field, and a pseudo-account may not appear as the sponsee or the `CounterpartySponsor` in a sponsorship (whether co-signed or via a `Sponsorship` object).
2. **Objects owned by pseudo-accounts cannot be sponsored.** Any ledger entry whose owner is a pseudo-account is excluded from the sponsorable types in [section 3.2.3.1](#3231-allowed-ledger-entry-types), regardless of the entry's type.

**Reserve waiver:** in the rare case where a pseudo-account is the sole owner of an object, the reserve for that object is waived entirely. This is unchanged from existing pseudo-account semantics and is not a sponsorship behavior.

#### 3.14.4. `simulate` and the Transaction Queue

- **`simulate` autofill.** The [`simulate` RPC method](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/transaction-methods/simulate) autofills empty `SponsorSignature.SigningPubKey`/`Signers` fields for a sponsored transaction, the same way it autofills the primary transaction's own signing fields. This allows a sponsored transaction to be dry-run without a real sponsor signature. If `SponsorSignature` is not an object, or it already has a non-empty `TxnSignature`, the request fails (`invalidParams` or `transactionSigned`).
- **Fee-sponsored transactions cannot be queued.** A transaction with `spfSponsorFee` enabled is not eligible for the [transaction queue](https://xrpl.org/docs/concepts/transactions/transaction-queue) — it is rejected with `telCAN_NOT_QUEUE` if it would otherwise need to be queued, the same treatment given to delegated (`sfDelegate`) transactions. A fee-sponsored transaction that doesn't clear the open ledger must be resubmitted rather than waiting in the queue.

### 3.15. Invariants

An [invariant](https://xrpl.org/docs/concepts/consensus-protocol/invariant-checking/) is a statement, usually an equation, that must always be true for every valid ledger state on the XRPL. Invariant checks serve as a last line of defense against bugs; the `tecINVARIANT_FAILED` error is thrown if an invariant is violated (which ideally should never happen).

These invariant checkers test sponsorship at rippled 3.5.0:

| Invariant checker                     | What it checks                                                                                                                                                                                 | Enforced when                                                                     |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `SponsorshipOwnerCountsMatch`         | [Sections 3.15.2](#3152-balancing-sponsoredownercount-and-sponsoringownercount), [3.15.3](#3153-per-object-owner-count-cross-check), and [3.15.5](#3155-ownercount-covers-sponsoredownercount) | Always (no amendment gate)                                                        |
| `SponsorshipAccountCountMatchesField` | [Section 3.15.4](#3154-sponsoringaccountcount-matches-sponsor-field-presence)                                                                                                                  | Always (no amendment gate)                                                        |
| `AccountRootsDeletedClean`            | [Section 3.15.6](#3156-pseudo-accounts-and-deleted-accounts), deleted accounts                                                                                                                 | `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol` is enabled |
| `ValidPseudoAccounts`                 | [Section 3.15.6](#3156-pseudo-accounts-and-deleted-accounts), pseudo-accounts                                                                                                                  | `SingleAssetVault` is enabled                                                     |
| `XRPNotCreated`                       | [Section 3.15.7](#3157-xrp-is-not-created)                                                                                                                                                     | Always                                                                            |

No invariant checker tests the rules in [sections 3.2.3.2](#3232-constraints), [3.3.7](#337-invariants), and [3.5.6](#356-invariants) (for example, that a `Sponsor` account exists, that `Owner != Sponsee`, or that `LowSponsor` needs `lsfLowReserve`). The transactor checks enforce them.

#### 3.15.1. Tracking Owner Counts

A transaction that creates an unsponsored ledger object increments the owner's `OwnerCount` by the object's owner count (usually 1). A transaction that creates a sponsored ledger object also increments the owner's `SponsoredOwnerCount` and the sponsor's `SponsoringOwnerCount` by the same amount. The opposite happens when a ledger object is deleted.

The equivalent also should happen with `SponsoringAccountCount` and the `Sponsor` field of an `AccountRoot`.

No invariant checker tests the `OwnerCount` changes directly. [Sections 3.15.2](#3152-balancing-sponsoredownercount-and-sponsoringownercount) to [3.15.5](#3155-ownercount-covers-sponsoredownercount) test the sponsorship counts.

#### 3.15.2. Balancing `SponsoredOwnerCount` and `SponsoringOwnerCount`

$$\sum_{accounts} Account.SponsoredOwnerCount = \sum_{accounts} Account.SponsoringOwnerCount$$

In other words, the sum of all accounts' `SponsoredOwnerCount`s must be equal to the sum of all accounts' `SponsoringOwnerCount`s. This ensures that every sponsored object is logged as being sponsored and also has a sponsor. This holds inductively rather than being checked directly: the invariant checker verifies it per-transaction (each transaction's `SponsoredOwnerCount` delta must equal its `SponsoringOwnerCount` delta), not as a full ledger scan.

#### 3.15.3. Per-Object Owner-Count Cross-Check

In addition to the aggregate balance in [section 3.15.2](#3152-balancing-sponsoredownercount-and-sponsoringownercount), the transaction-level delta of `SponsoredOwnerCount` must equal the transaction-level delta of the owner-count contribution of the sponsored ledger entries actually created/deleted/modified in that transaction (computed per-ledger-entry-type: each of `HighSponsor` and `LowSponsor` on a `RippleState` contributes 1, and any other entry with `Sponsor` contributes its owner count, for example `2 + len(SignerEntries)` for a legacy `SignerList`). This cross-checks the counters against the real sponsored objects, not just against each other.

#### 3.15.4. `SponsoringAccountCount` Matches `Sponsor` Field Presence

The transaction-level delta of `SponsoringAccountCount` (summed across all accounts) must equal the transaction-level delta of the number of `AccountRoot` objects that have a `Sponsor` field present. This ensures every account-level sponsorship recorded via `SponsoringAccountCount` corresponds to exactly one sponsored `AccountRoot`.

#### 3.15.5. `OwnerCount` Covers `SponsoredOwnerCount`

For every `AccountRoot` that a transaction creates or modifies (and does not delete), `OwnerCount` must be greater than or equal to `SponsoredOwnerCount`.

#### 3.15.6. Pseudo-Accounts and Deleted Accounts

- A [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) must not have a `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount`, or `SponsoringAccountCount` field.
- An `AccountRoot` that a transaction deletes must not have a `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount`, or `SponsoringAccountCount` field.

#### 3.15.7. XRP Is Not Created

The XRP in `Sponsorship.FeeAmount` is part of the total XRP that the "XRP is not created" invariant counts, with the XRP in `AccountRoot.Balance`, `PayChannel`, and `Escrow`. A transaction that moves XRP between an account balance and a `FeeAmount` does not change the total.

### 3.17. Example Flows

In the examples in this section, the public keys and signatures are historical examples. They were not made for these accounts and do not verify.

#### 3.17.1. Fee Sponsorship

##### 3.17.1.1. The Unsigned Transaction

<details open>

```typescript
{
  TransactionType: "Payment",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  Amount: "20000000",
  Sequence: 3,
  Fee: "10",
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 1
}
```

</details>

##### 3.17.1.2. The Signed Transaction

<details open>

```typescript
{
  TransactionType: "Payment",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  Amount: "20000000",
  Sequence: 3,
  Fee: "10",
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 1,
  SponsorSignature: {
    SigningPubKey: "03072BBE5F93D4906FC31A690A2C269F2B9A56D60DA9C2C6C0D88FB51B644C6F94", // rSponsor's public key
    TxnSignature: "3045022100C15AFB7C0C4F5EDFEC4667B292DAB165B96DAF3FFA6C7BBB3361E9EE19E04BC70220106C04B90185B67DB2C67864EB0A11AE6FB62280588954C6E4D9C1EF3710904D"
  },
  SigningPubKey: "03A8D0093B0CD730F25E978BF414CA93084B3A2CBB290D5E0E312021ED2D2C1C8B", // rAccount's public key
  TxnSignature: "3045022100F2AAF90D8F9BB6C94C0C95BA31E320FC601C7BAFFF536CC07076A2833CB4C7FF02203F3C76EB34ABAD61A71CEBD42307169CDA65D9B3CA0EEE871210BEAB824E524B"
}
```

</details>

#### 3.17.2. Account Sponsorship

The only way an account can be created is via a `Payment` transaction. Account reserve sponsorship is a special case: it is controlled entirely by the `tfSponsorCreatedAccount` flag ([section 3.9.2](#392-flags)), and the created account is always sponsored by `tx.Account` itself — there is no third-party `Sponsor`/`SponsorFlags.spfSponsorReserve` mechanism for it (see [section 3.6.3.4](#3634-transactions-that-cannot-be-sponsored)). A third party (Spencer) _can_ still sponsor the transaction **fee** of an account-creating `Payment`, via the standard `Sponsor`/`spfSponsorFee` mechanism, independent of who is sponsoring the new account's reserve. The example below shows both together: Spencer sponsors the fee, while the new account's reserve is sponsored by `tx.Account` via `tfSponsorCreatedAccount`.

##### 3.17.2.1. The Unsigned Transaction

<details open>

```typescript
{
  TransactionType: "Payment",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  Amount: "20000000",
  Sequence: 3,
  Fee: "10",
  Flags: 0x00080000, // tfSponsorCreatedAccount (reserve sponsored by tx.Account)
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 1, // spfSponsorFee — Spencer sponsors only the transaction fee
}
```

</details>

##### 3.17.2.2. The Signed Transaction

<details open>

```typescript
{
  TransactionType: "Payment",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  Amount: "20000000",
  Sequence: 3,
  Fee: "10",
  Flags: 0x00080000, // tfSponsorCreatedAccount (reserve sponsored by tx.Account)
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 1, // spfSponsorFee — Spencer sponsors only the transaction fee
  SponsorSignature: {
    SigningPubKey: "03072BBE5F93D4906FC31A690A2C269F2B9A56D60DA9C2C6C0D88FB51B644C6F94", // rSponsor's public key
    TxnSignature: "30440220702ABC11419AD4940969CC32EB4D1BFDBFCA651F064F30D6E1646D74FBFC493902204E5B451B447B0F69904127F04FE71634BD825A8970B9467871DA89EEC4B021F8"
  },
  SigningPubKey: "03BC74CA0B765281E31E342017D97B3F6743A05FBA23D2114B98FC8AD26D92856C", // rAccount's public key
  TxnSignature: "30440220245217F931FDA0C5E68B935ABB4920211D5B6182878583124DE4663B19F00BEC022070BE036264760551CF40E9DAFC8B84036FA70E7EE7257BB7E39AEB7354B2EB86"
}
```

</details>

#### 3.17.3. Object Sponsorship

##### 3.17.3.1. The Unsigned Transaction

<details open>

```typescript
{
  TransactionType: "CheckCreate",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  SendMax: "100000000",
  Sequence: 3,
  Fee: "10",
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 2,
}
```

</details>

##### 3.17.3.2. The Signed Transaction

<details open>

```typescript
{
  TransactionType: "CheckCreate",
  Account: "rArpS5UXxVgoqYkNPfMP3M9Aigs5xiuge",
  Destination: "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  SendMax: "100000000",
  Sequence: 3,
  Fee: "10",
  Sponsor: "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  SponsorFlags: 2,
  SponsorSignature: {
    SigningPubKey: "03072BBE5F93D4906FC31A690A2C269F2B9A56D60DA9C2C6C0D88FB51B644C6F94", // rSponsor's public key
    TxnSignature: "30450221009878F3A321250341886FE344E0B50700C8020ABAA25301925BD84DDB5421D432022002A3C72C54BACB5E7DAEC48E2A1D75DCBB8BA3B2212C7FC22F070CCABAF76EC1"
  },
  SigningPubKey: "03BC74CA0B765281E31E342017D97B3F6743A05FBA23D2114B98FC8AD26D92856C", // rAccount's public key
  TxnSignature: "3044022047CB72DA297B067C0E69045B7828AD660F8198A6FA03982E31CB6D27F0946DDE022055844EB63E3BFF7D9ABFB26645AA4D2502E143F4ABEE2DE57EB87A1E5426E010"
}
```

</details>

## 4. Rationale

This section explains the key technical design decisions, why particular choices were made, and how this design compares to similar features on other chains.

### 4.1. Related Work

Sponsored transactions and reserves are a common feature across blockchain ecosystems:

- **Stellar** implements [sponsored reserves](https://developers.stellar.org/docs/learn/encyclopedia/sponsored-reserves) using a "sandwich transaction" pattern with `BeginSponsoringFutureReserves` and `EndSponsoringFutureReserves` operations wrapped around the sponsored operations.
- **Ethereum** supports meta-transactions through various standards (EIP-2771, EIP-3009) and account abstraction (ERC-4337), where a relayer submits transactions on behalf of users and pays the gas fees.
- **Solana** allows fee payers to be specified separately from the transaction signer.

This proposal draws inspiration from these implementations while adapting the concepts to fit the XRPL's account-based model and existing transaction structure.

### 4.2. Pre-Funded vs. Co-Signed Sponsorship

The design supports two modes of sponsorship: pre-funded (via the `Sponsorship` ledger object) and co-signed (via the `Sponsor` transaction field). This dual approach was chosen to accommodate different use cases:

- **Co-signed sponsorship** gives sponsors fine-grained control over each transaction, ideal for high-value or sensitive operations.
- **Pre-funded sponsorship** reduces operational overhead for sponsors who want to enable many transactions without being involved in each one, while still maintaining limits via `MaxFee` and `RemainingOwnerCount`.

When both modes are available for the same sponsor/sponsee pair, the `Sponsorship` object always governs and there is no fallback to the sponsor's balance (see [section 3.1.6](#316-sponsorship-resolution-rules)). The alternative — letting a co-signature "top up" from the sponsor's balance when the pre-funded budget runs out — was rejected because it makes the sponsor's exposure unbounded in exactly the case where they took an explicit step to bound it. The budgets in the object are meant to be a ceiling, not a hint, so they are the single source of truth for what the sponsee may spend.

### 4.3. Other Designs Considered

#### 4.3.1. Per-Transaction Sponsorship vs. Account-Level Sponsorship

An earlier design involved updating `AccountSet` to allow users to add a `Sponsor` to their account (with a signature from the sponsor as well). The sponsor would then sponsor every object from that account while the field was active, and either the sponsor or the account could remove the sponsorship at any time.

This approach was rejected because it made more sense for the relationship to be specific to a specific transaction(s), to prevent abuse—the sponsor should decide what objects they want to support and what objects they don't want to support. This philosophy (that the sponsorship relationship should be ephemeral to prevent abuse) aligns with Stellar's design.

The current design also supports having different sponsors for different objects, which allows users to use a broad set of services and platforms, instead of being locked into one.

<!--Stellar uses this philosophy ("the relationship should be ephemeral to prevent abuse") for their sponsored reserves design, which I like.-->

#### 4.3.2. Inner Object vs. Wrapper Transaction

An alternative design considered was a wrapper transaction (tentatively named `Relay`), similar to `Batch` in [XLS-56](../XLS-0056-batch/README.md), that the sponsor would sign. It would contain a sub-transaction from the sponsee.

It would look something like this:

| Field Name        | Required | JSON Type | Internal Type | Description                                                              |
| ----------------- | -------- | --------- | ------------- | ------------------------------------------------------------------------ |
| `TransactionType` | Yes      | `string`  | `UInt16`      | The transaction type (`Relay`).                                          |
| `Account`         | Yes      | `string`  | `AccountID`   | The sponsor of the transaction.                                          |
| `Transaction`     | Yes      | `object`  | `STTx`        | The sponsee's transaction.                                               |
| `Fee`             | Yes      | `string`  | `STAmount`    | The fee for the transaction. This should match the fee in `Transaction`. |

This was inspired by Stellar's sandwich transaction design, but the current inner object design felt cleaner. From an implementation perspective, it's easier to have the fee payer as a part of the existing transaction rather than as a part of a wrapper transaction, since that info needs to somehow get passed down the stack. Also, while the wrapper transaction paradigm will be used in XLS-56, they should be used sparingly in designs—only when necessary—as their flow is rather complicated in the `rippled` code.

In addition, the signing process becomes complicated (as discovered in the process of developing XLS-56). You have to somehow prevent the sponsor from submitting the as-is signed transaction to the network, without including it in the wrapper transaction.

#### 4.3.3. Create-Accept-Cancel Flow

Another design considered was to have a new set of transactions (e.g. `SponsorCreate`/`SponsorAccept`/`SponsorCancel`/`SponsorFinish`) where a sponsor could take on the reserve for an existing object.

This design was never seriously considered, as it felt too complicated and introduced several new transactions. It also doesn't support adding a sponsor to the object at object creation time, which is a much smoother UX and never requires the owner/sponsee to hold enough XRP for the reserve.

## 5. Backwards Compatibility

This amendment introduces new functionality while maintaining compatibility with existing ledger states and transactions.

### 5.1. Pre-Amendment Ledgers and Transactions

All ledgers and transactions created before the `Sponsor` amendment are activated remain valid. The amendment does not modify or invalidate any existing ledger entries or historical transactions.

### 5.2. Changes to `AccountDelete` Behavior

The `AccountDelete` transaction has two new behavioral changes:

1. **Destination Constraint for Sponsored Accounts**: If an account being deleted has a `Sponsor` field (indicating the account reserve is sponsored), the `Destination` field of the `AccountDelete` transaction must equal the `Sponsor`. This ensures sponsors can recoup their reserve. Accounts without sponsorship can still use `AccountDelete` with any valid destination as before.

2. **New Failure Condition**: `AccountDelete` will fail with `tecHAS_OBLIGATIONS` if the account has non-zero `SponsoringOwnerCount` or `SponsoringAccountCount` fields, indicating the account is currently sponsoring other accounts or objects. This prevents sponsors from deleting their accounts while they have active sponsorship obligations.

### 5.3. Reserve Accounting Changes

The amendment introduces new fields that affect reserve calculations:

- **New AccountRoot Fields**: `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount`, and `SponsoringAccountCount` modify how an account's required XRP reserve is calculated.
- **New Ledger Entry Fields**: The `Sponsor` field (and `HighSponsor`/`LowSponsor` for `RippleState`) indicates when an object's reserve is sponsored.
- **Reserve Calculation**: The reserve formula changes from `acctReserve + objReserve * OwnerCount` to account for sponsored objects and sponsorship obligations (see section 3.4.5).

Accounts without these new fields continue to use the existing reserve calculation, ensuring backward compatibility.

### 5.4. Impact on Tooling and Applications

Legacy tooling that does not understand the new sponsorship fields may experience the following:

- **Display Issues**: Tools may not correctly display or interpret `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount`, and `SponsoringAccountCount` fields.
- **Reserve Calculations**: Tools that calculate required reserves may produce incorrect results if they do not account for the new reserve formula.
- **RPC Methods**: The `sponsored` filter on `account_objects` and the `sponsorship` object of `ledger_entry` will not be available in tools that have not been updated. The proposed `account_sponsoring` method is not implemented (see [Appendix C](#appendix-c-proposed-account_sponsoring-rpc-method)).
- **Transaction Construction**: Tools will need updates to support constructing transactions with the `Sponsor` field and handling the dual-signature flow.

Applications should be updated to recognize and handle these new fields to provide accurate information to users.

### 5.5. Amendment Activation

The `Sponsor` amendment must be enabled via the standard amendment process. Once activated:

- New transactions can include the `Sponsor` field to enable fee and reserve sponsorship.
- New ledger entries can include sponsorship-related fields.
- The new `Sponsorship` ledger entry type becomes available.
- The new `SponsorshipSet` and `SponsorshipTransfer` transaction types become available.
- The `Payment` transaction accepts the new `tfSponsorCreatedAccount` flag.

Before activation, transactions attempting to use these features will be rejected.

Some behaviors within this feature are additionally gated on separate fix amendments, rather than on `Sponsor` alone. See [section 2.1](#21-amendments):

- `fixCleanup3_4_0` ([XLS-68.1](./68.1-fix-cleanup-3_4_0/README.md)) adds the `SponsorSignature` signature prefixes and the object-level reserve check on the `tfSponsorshipEnd` path of `SponsorshipTransfer` (see [section 3.8.5.2](#3852-protocol-level-failures), item 11). Until then, ending an object's sponsorship does not check whether the sponsee can carry the reserve on its own.
- `fixCleanup3_5_0` ([XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md)) adds the `SponsorSignature` key and `Signers` checks and the zero `ObjectID` check on `SponsorshipTransfer`.

## 6. Test Plan

This section outlines the testing strategy for the sponsored fees and reserves feature. A comprehensive test plan is essential to ensure the correctness and security of this amendment.

### 6.1. Unit Tests for Ledger Entries

**`Sponsorship` Object Tests:**

- Creation of `Sponsorship` objects via `SponsorshipSet` with various field combinations
- Updates to existing `Sponsorship` objects (modifying `FeeAmount` via `FeeAmountDelta`, `MaxFee`, `RemainingOwnerCount` via `RemainingOwnerCountDelta`)
- Deletion of `Sponsorship` objects via `SponsorshipSet` with `tfDeleteObject` flag
- Validation of invariants: `Owner != Sponsee`, `FeeAmount >= 0` and denominated in XRP, `RemainingOwnerCount >= 0`
- Proper handling of `lsfSponsorshipRequireSignForFee` and `lsfSponsorshipRequireSignForReserve` flags
- Verification that `Sponsorship` objects are deletion blockers

**`AccountRoot` Field Tests:**

- Addition and removal of `Sponsor` field on accounts
- Correct tracking of `SponsoredOwnerCount`, `SponsoringOwnerCount`, and `SponsoringAccountCount`
- Reserve calculation with new fields (see section 3.4.5)
- Interaction between sponsored and unsponsored objects on the same account

**`RippleState` Field Tests:**

- Addition and removal of `HighSponsor` and `LowSponsor` fields
- Verification that `Sponsor` common field is not used on `RippleState` objects
- Proper handling of bidirectional trust line sponsorship

### 6.2. Unit Tests for Transactions

**`SponsorshipSet` Transaction Tests:**

- Creating new `Sponsorship` objects with valid and invalid parameters
- Updating existing `Sponsorship` objects
- Deleting `Sponsorship` objects and verifying fund return to sponsor
- Failure conditions: invalid account combinations, invalid fee/reserve values, conflicting flags
- Proper increment/decrement of owner counts and sponsorship counters

**`SponsorshipTransfer` Transaction Tests:**

- Transferring sponsorship of objects to new sponsors
- Dissolving sponsorship (returning reserve burden to owner)
- Transferring sponsorship of accounts
- Failure conditions: insufficient reserves, invalid accounts, unauthorized submitters
- Proper updates to `SponsoringOwnerCount`, `SponsoringAccountCount`, and `SponsoredOwnerCount`

**`Payment` Transaction Tests:**

- Creating sponsored accounts using `tfSponsorCreatedAccount` flag
- Fee sponsorship via `Sponsor` field with `spfSponsorFee` flag
- Reserve sponsorship for new accounts via the `tfSponsorCreatedAccount` flag (which always sponsors from `tx.Account`, not from `tx.Sponsor`)
- Combined fee sponsorship (via `Sponsor` + `spfSponsorFee`) and account-reserve sponsorship (via `tfSponsorCreatedAccount`) on the same account-creating `Payment`
- Failure conditions: invalid sponsor signatures, insufficient sponsor funds

**`AccountDelete` Transaction Tests:**

- Deleting sponsored accounts with correct destination (must be sponsor)
- Failure when destination is not the sponsor for sponsored accounts
- Failure with `tecHAS_OBLIGATIONS` when account has non-zero `SponsoringOwnerCount` or `SponsoringAccountCount`
- Proper decrement of sponsor's counters upon successful deletion

**Common Transaction Field Tests:**

- Valid and invalid `Sponsor` field structures
- Single-signature sponsorship (`SigningPubKey` + `TxnSignature`)
- Multi-signature sponsorship (`Signers` array)
- Validation of `spfSponsorFee` and `spfSponsorReserve` flags
- Fee calculation with sponsor signatures (multi-sig overhead)
- Pre-funded sponsorship (using `Sponsorship` object) vs. co-signed sponsorship
- Signature validation and replay attack prevention

### 6.3. Invariant Tests

**Owner Count Balancing:**

- Verify that creating a sponsored object increments `OwnerCount`, `SponsoringOwnerCount`, and `SponsoredOwnerCount`, and that creating an unsponsored object increments only `OwnerCount`
- Verify that object deletion decrements the appropriate counters
- Test the per-transaction delta invariant that inductively establishes `Σ SponsoredOwnerCount = Σ SponsoringOwnerCount` across a sequence of transactions (there is no direct, full-ledger-scan check of the global sum)

**Account Count Balancing:**

- Verify that sponsored account creation increments `SponsoringAccountCount` on sponsor
- Verify that sponsored account deletion decrements `SponsoringAccountCount` on sponsor

**Reserve Consistency:**

- Verify that accounts always have sufficient XRP to meet their reserve requirements
- Test edge cases where sponsorship changes affect reserve calculations

### 6.4. Integration Tests

**End-to-End Co-Signed Sponsorship Flow:**

- Sponsee constructs and autofills transaction
- Sponsor signs transaction
- Sponsee adds sponsor signature and signs transaction
- Transaction is submitted and validated
- Verify correct state changes and fee/reserve handling

**End-to-End Pre-Funded Sponsorship Flow:**

- Sponsor creates `Sponsorship` object with `SponsorshipSet`
- Sponsee constructs transaction with `Sponsor` field
- Transaction is submitted without sponsor signature (using pre-funded amounts)
- Verify `FeeAmount` and `RemainingOwnerCount` are decremented correctly
- Test exhaustion of pre-funded amounts

**Error Case Testing:**

- Insufficient sponsor funds for fees
- Insufficient sponsor reserves for objects
- Exceeding `MaxFee` limit in `Sponsorship` object
- Exceeding `RemainingOwnerCount` limit in `Sponsorship` object
- Invalid or missing sponsor signatures
- Signature replay attempts

**Sponsorship Transfer Flows:**

- Sponsor transfers object sponsorship to new sponsor
- Sponsor dissolves sponsorship, returning burden to owner
- Owner transfers sponsorship to new sponsor
- Test with insufficient reserves on receiving party

### 6.5. RPC Tests

**`account_objects` with `sponsored` Filter:**

- Retrieve only sponsored objects (`sponsored: true`)
- Retrieve only unsponsored objects (`sponsored: false`)
- Retrieve all objects (omit `sponsored` parameter)
- Test pagination with `sponsored` filter
- Test interaction with `type` filter

### 6.6. Performance and Stress Tests

- Create maximum number of sponsored objects per account
- Test with large `Sponsorship` object counts
- Verify performance of reserve calculations with many sponsored objects
- Test transaction throughput with sponsored transactions

### 6.7. Amendment Activation Tests

- Verify that sponsorship features are unavailable before amendment activation
- Verify that sponsorship features become available after amendment activation
- Test that pre-amendment ledgers and transactions remain valid post-activation

## 7. Reference Implementation

- https://github.com/XRPLF/rippled/pull/5887 (initial)
- https://github.com/XRPLF/rippled/pull/7350 (continuation)
- https://github.com/XRPLF/rippled/pull/8162 (`fixCleanup3_4_0` signature prefixes)
- https://github.com/XRPLF/rippled/pull/8044 (`fixCleanup3_4_0` reserve check when an object sponsorship ends)
- https://github.com/XRPLF/rippled/pull/7801 (`AccountRootsDeletedClean` enforced with `Sponsor`)
- https://github.com/XRPLF/rippled/pull/8254 (`fixCleanup3_5_0` zero `ObjectID` check)
- https://github.com/XRPLF/rippled/commit/ae2c8c62c4dcd0a781e46c31b44c975ec658d28a (`fixCleanup3_5_0` weak Ed25519 key checks)
- https://github.com/XRPLF/rippled/commit/c2b95e777c6ac8450d5d47bdbd34d2e0e523ec2c (`fixCleanup3_5_0` empty `SigningPubKey` check)
- https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e (`fixCleanup3_5_0` array element check)

## 8. Security Considerations

### 8.1. Security Axioms

Both the sponsee _and_ the sponsor must agree to enter into a sponsor relationship. The sponsee must actively consent to the sponsor handling the reserve, and the sponsor must be willing to take on that reserve. A signature from both parties ensures that this is the case.

A sponsor that no longer wants to support a sponsee's account or object can submit a `SponsorshipTransfer` transaction to end the relationship at any point. This is not, however, guaranteed to succeed immediately: ending a sponsorship requires the sponsee to be able to carry the reserve on its own, so the transaction fails with `tecINSUFFICIENT_RESERVE` if the sponsee cannot. See [A.7](#a7-what-happens-if-the-sponsor-tries-to-sponsorshiptransfer-but-the-sponsee-doesnt-have-enough-funds-to-cover-the-reserve) for how a sponsor can work around this.

The sponsor's signature must _always_ include the `Account` and `Sequence` fields, to prevent signature replay attacks (where the sponsor's signature can be reused to sponsor an object or account that they did not want to sponsor).

When sponsoring transaction fees, the sponsor must approve of the `Fee` value of the transaction, since that is the amount that they will be paying.

When sponsoring reserves, the sponsor's signature must include any aspects of the transaction that involve a potential account/object reserve. This would include the `Destination` field of a `Payment` transaction (and whether it is a new account), since the whole transaction is signed.

A sponsee cannot take advantage of the generosity of their sponsor. The sponsor must sign every transaction it sponsors, unless it created a `Sponsorship` object. A `Sponsorship` object limits what the sponsee can spend to its `FeeAmount`, `MaxFee`, and `RemainingOwnerCount`, and its `lsfSponsorshipRequireSignFor*` flags can still require a signature. A sponsee also must not be able to change the sponsorship type that the sponsor is willing to engage in.

An axiom that is out of scope: the sponsee may not have any control over a sponsorship transfer (the sponsor may transfer a sponsorship without the sponsee's consent). This is akin to a loanee having no control over a bank selling their mortgage to some other company, or a lender selling debt to a debt collection agency.

### 8.2. Signatures

Since a fee sponsorship must approve of the `Fee` field, and a reserve sponsorship must approve of a broad set of transaction fields, the sponsor must always sign the whole transaction. This also avoids needing to have different sponsorship processes for different sponsorship types. The same is true for the sponsee's transaction signature; the sponsee must approve of the sponsor and sponsorship type.

A sponsor's `TxnSignature` cannot be replayed or attached to a different transaction, since the whole transaction (including the `Account` and `Sequence` values) must be signed.

# Appendix

## Appendix A: FAQ

### A.1: Does the sponsee receive any XRP for the reserve?

No, there is no XRP transfer to the sponsee in a sponsorship relationship - the XRP stays in the sponsor's account. The burden of the reserve for that object/account is just transferred to the sponsor. The only XRP that leaves the sponsor's account is the fee budget (`FeeAmount`) of a `Sponsorship` object, which can be used only for the sponsee's fees.

### A.2: Can a sponsor sponsor both fees and reserves for a transaction?

Yes, a sponsor can sponsor both fees and reserves for a transaction, by specifying both the `spfSponsorFee` and `spfSponsorReserve` flags. The sponsor can also sponsor just one or the other.

### A.3: What happens if you try to delete your account and you have sponsored objects?

If the account itself is sponsored, then it can be deleted, but the destination of the `AccountDelete` transaction (in other words, where the leftover XRP goes) **must** be the sponsor's account. This ensures that the sponsor gets their reserve back, and the sponsee cannot run away with those funds.

If the sponsee still has sponsored objects, those objects will follow the same rules of [deletion blockers](https://xrpl.org/docs/concepts/accounts/deleting-accounts/#requirements). Whether or not they are sponsored is irrelevant.

If the sponsee is the counterparty on any `Sponsorship` objects (i.e., a sponsor has pre-funded a fee/reserve budget against them), those must also be deleted first — a `Sponsorship` object is a deletion blocker on **both** the sponsor and sponsee sides (see [section 3.3.6.3](#3363-account-deletion-blocker)). Either party may delete the object via `SponsorshipSet` with `tfDeleteObject`.

If a sponsored object is deleted (either due to normal object deletion processes or, in the case of objects that aren't deletion blockers, because the owner account is deleted), the sponsor's reserve becomes available again.

### A.4: What if a sponsor that is sponsoring a few objects wants to delete their account?

An account cannot be deleted if it is sponsoring **any** existing accounts or objects. They will need to either delete those objects (by asking the owner to do so, as they cannot do so directly) or use the `SponsorshipTransfer` transaction to relinquish control of them.

### A.5: Does a sponsor have any powers over an object they pay the reserve for? I.e. can they delete the object?

No. If a sponsor no longer wants to support an object, they can always use the `SponsorshipTransfer` transaction instead to transfer the reserve burden back to the sponsee.

### A.6: What if a sponsee refuses to delete their account when a sponsor wants to stop supporting their account?

The sponsor will have the standard problem of trying to get ahold of a debtor to make them pay. They may use the `SponsorshipTransfer` transaction to put the onus on the sponsee — but this is not guaranteed to succeed on its own. Ending a sponsorship requires the sponsee to be able to carry the reserve themselves; if they cannot, the `SponsorshipTransfer` fails with `tecINSUFFICIENT_RESERVE` (see [section 3.8.5.2](#3852-protocol-level-failures), item 11). For account-level sponsorships this check is unconditional; for object-level sponsorships it is gated on the `fixCleanup3_4_0` amendment. See [A.7](#a7-what-happens-if-the-sponsor-tries-to-sponsorshiptransfer-but-the-sponsee-doesnt-have-enough-funds-to-cover-the-reserve) for how a sponsor can work around this by topping up the sponsee and transferring atomically via a `Batch`.

### A.7: What happens if the sponsor tries to `SponsorshipTransfer` but the sponsee doesn't have enough funds to cover the reserve?

If the sponsor really needs to get out of the sponsor relationship ASAP without recouping the value of the reserve, they can pay the sponsee the amount of XRP they need to cover the reserve. These steps can be executed atomically via a `Batch` transaction in `ALLORNOTHING` mode ([XLS-56 §2.2.2.1](../XLS-0056-batch/README.md#2221-allornothing)), to ensure that the sponsee can't do something else with the funds before the `SponsorshipTransfer` transaction is validated.

### A.8: Would sponsored accounts carry a lower reserve?

No, they would still carry a reserve of 1 XRP at current levels.

### A.9: Can an existing unsponsored ledger object/account be sponsored?

Yes, with the `SponsorshipTransfer` transaction.

### A.10: Can a sponsored account be a sponsor for other accounts/objects?

Yes, though they will have to use their own XRP for this (not from another sponsor).

### A.11: Can a sponsored account hold unsponsored objects, or objects sponsored by a different sponsor?

Yes, and yes.

### A.12: What if I want different sponsors to sponsor the transaction fee vs. the reserve for the same transaction?

That will not be supported by this proposal. If you have a need for this, please provide example use-cases.

### A.13: Won't it be difficult to add two signatures to a transaction?

This is something that good tooling can solve. It could work similarly to how multisigning is supported in various tools.

### A.14: Why not use a different design instead?

See [section 4.3](#43-other-designs-considered) for the alternate designs that were considered and why this one was preferred.

### A.15: How is this account sponsorship model different from/better than [XLS-23, Lite Accounts](../XLS-0023-lite-accounts/README.md)?

- Sponsored accounts do not have any restrictions, and can hold objects.
- Sponsored accounts require the same reserve as a normal account (this was one of the objections to the Lite Account proposal).
- Lite accounts can be deleted by their sponsor.

### A.16: How will this work for objects like trustlines, where multiple accounts might be holding reserves for it?

`RippleState` (trust line) objects carry two reserve holders, one per side, so they use two dedicated fields instead of a single `Sponsor` field: `LowSponsor` and `HighSponsor`. See [section 3.5](#35-ledger-entry-ripplestate) for the full field definitions and flag requirements.

### A.17: How does this proposal work in conjunction with [XLS-49](../XLS-0049-multiple-signer-lists/README.md)? What signer list(s) have the power to sponsor fees or reserves?

Currently, only the global signer list is supported. Another `SignerListID` value could be added to support sponsorship. Transaction values can only go up to $2^{16}$, since the `TransactionType` field is a `UInt16`, but the `SignerListID` field goes up to $2^{32}$, so there is room in the design for additional values that do not correlate to a specific transaction type.

## Appendix B: Changelog

- [XLS-56.1](../XLS-0056-batch/56.1-sponsor/README.md): `Sponsor`. The sponsor of an inner transaction of a `Batch` signs through `BatchSigners`.
- [XLS-39.5](../XLS-0039-clawback/39.5-sponsor/README.md): `Sponsor`. Fee sponsorship and the reserve-sponsorship allow-list for `Clawback` and `AccountSet`.
- [XLS-68.1](./68.1-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. `SponsorSignature` signature prefixes, and the reserve check when a `SponsorshipTransfer` ends the sponsorship of an object.
- [XLS-68.2](./68.2-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. `SponsorSignature` key and `Signers` checks, and the zero `ObjectID` check on `SponsorshipTransfer`.
- [XLS-68.3](./68.3-cosign/README.md): `Cosign` (Draft). Reserve sponsorship of a `TransactionProposal`, and the `SponsorshipTransfer` check of a proposed transaction.

## Appendix C: Proposed `account_sponsoring` RPC Method

The `account_sponsoring` RPC method is used to fetch a list of objects that an account is sponsoring; namely, a list of objects where the `Sponsor` is the given account. It has a very similar API to the [`account_objects` method](https://xrpl.org/account_objects.html).

_NOTE: This method is not part of the `Sponsor` amendment, and no server implements it. rippled does not have it, because it would need another database to keep track of the sponsorship relationships, which would be too expensive to maintain in rippled. It is a proposed method for Clio, and Clio does not implement it yet. The rest of this appendix is the proposed design. Until a server implements it, use `account_objects` with `sponsored: true` on the sponsee, or scan the ledger with `ledger_data`._

### C.1: Request Fields

| Field Name               | Required? | JSON Type            | Description                                                                                                             |
| ------------------------ | --------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `account`                | Yes       | `string`             | The sponsor in question.                                                                                                |
| `deletion_blockers_only` | No        | `boolean`            | If `true`, the response only includes objects that would block this account from being deleted. The default is `false`. |
| `ledger_hash`            | No        | `string`             | A hash representing the ledger version to use.                                                                          |
| `ledger_index`           | No        | `number` or `string` | The ledger index of the ledger to use, or a shortcut string to choose a ledger automatically.                           |
| `limit`                  | No        | `number`             | The maximum number of objects to include in the results.                                                                |
| `marker`                 | No        | `any`                | Value from a previous paginated response. Resume retrieving data where that response left off.                          |
| `type`                   | No        | `string`             | Filter results by a ledger entry type. Some examples are `offer` and `escrow`.                                          |

### C.2: Response Fields

The response fields are nearly identical to `account_objects`.

| Field Name             | Always Present? | JSON Type | Description                                                                                                                                                                                                                                                                                                                                                                                                              |
| ---------------------- | --------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `account`              | Yes             | `string`  | The account this request corresponds to.                                                                                                                                                                                                                                                                                                                                                                                 |
| `sponsored_objects`    | Yes             | `array`   | Array of ledger entries for which the queried `account` is the reserve sponsor — i.e. entries whose `Sponsor` field (or `HighSponsor`/`LowSponsor`, for `RippleState`) equals the given account — plus sponsored `AccountRoot`s and `Sponsorship` objects owned by this account. Each member is a ledger entry in its raw ledger format. This may contain fewer entries than the maximum specified in the `limit` field. |
| `ledger_hash`          | No              | `string`  | The identifying hash of the ledger that was used to generate this response.                                                                                                                                                                                                                                                                                                                                              |
| `ledger_index`         | No              | `number`  | The ledger index of the ledger that was used to generate this response.                                                                                                                                                                                                                                                                                                                                                  |
| `ledger_current_index` | No              | `number`  | The ledger index of the open ledger that was used to generate this response.                                                                                                                                                                                                                                                                                                                                             |
| `limit`                | No              | `number`  | The limit that was used in this request, if any.                                                                                                                                                                                                                                                                                                                                                                         |
| `marker`               | No              | `any`     | Server-defined value indicating the response is paginated. Pass this to the next call to resume where this call left off. Omitted when there are no additional pages after this one.                                                                                                                                                                                                                                     |
| `validated`            | No              | `boolean` | If `true`, the information in this response comes from a validated ledger version. Otherwise, the information is subject to change.                                                                                                                                                                                                                                                                                      |

### C.3: Failure Conditions

1. Any of the [universal error types](https://xrpl.org/docs/references/http-websocket-apis/api-conventions/error-formatting#universal-errors).
2. `invalidParams` - One or more fields are specified incorrectly, or one or more required fields are missing.
3. `actNotFound` - The [address](https://xrpl.org/docs/references/protocol/data-types/basic-data-types#addresses) specified in the `account` field of the request does not correspond to an account in the ledger.
4. `lgrNotFound` - The ledger specified by the `ledger_hash` or `ledger_index` does not exist, or it does exist but the server does not have it.

### C.4: Example Request

```json
{
  "command": "account_sponsoring",
  "account": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "ledger_index": "validated",
  "limit": 10
}
```

### C.5: Example Response

```json
{
  "account": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
  "sponsored_objects": [
    {
      "Balance": {
        "currency": "USD",
        "issuer": "rrrrrrrrrrrrrrrrrrrrBZbvji",
        "value": "100"
      },
      "Flags": 131072,
      "HighLimit": {
        "currency": "USD",
        "issuer": "rQrXobBmM2sfYftynh1U2kT8eFfFyfSLDQ",
        "value": "1000"
      },
      "HighNode": "0000000000000000",
      "HighSponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
      "LedgerEntryType": "RippleState",
      "LowLimit": {
        "currency": "USD",
        "issuer": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
        "value": "0"
      },
      "LowNode": "0000000000000000",
      "PreviousTxnID": "E3FE6EA3D48F0C2B639448020EA4F03D4F4F8FFDB243A852A0F59177921B4879",
      "PreviousTxnLgrSeq": 14090896,
      "index": "9ED4406351B7A511A012A9B5E7FE4059FA2F7650621379C0013492C315E25B97"
    },
    {
      "Account": "rMXRPSjSGtR4Jz7wRbwy4NqcTCUTTSqDLp",
      "Balance": "1000000",
      "Flags": 0,
      "LedgerEntryType": "AccountRoot",
      "OwnerCount": 3,
      "PreviousTxnID": "0D5FB50FA65C9FE1538FD7E398FFFE9D1908DFA4576D8D7A020040686F93C77D",
      "PreviousTxnLgrSeq": 14091574,
      "Sequence": 1,
      "Sponsor": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
      "index": "13F1A95D7AAB7108D5CE7EEAF504B2894B8C674E6D68499076441C4837282BF8"
    },
    {
      "LedgerEntryType": "Sponsorship",
      "Owner": "rpovzf6QeFY2WWHZqQJJcTNGC7Wtv3ev95",
      "Sponsee": "rGbcDiTQCUUNqRthSqjyX6LXyadpCEXASH",
      "FeeAmount": "5000000",
      "MaxFee": "10000",
      "RemainingOwnerCount": 5,
      "OwnerNode": "0000000000000000",
      "SponseeNode": "0000000000000000",
      "Flags": 0,
      "PreviousTxnID": "B044D38610A1B2C3D4E5F60718293A4B5C6D7E8F90A1B2C3D4E5F60718293A4B",
      "PreviousTxnLgrSeq": 14091600,
      "index": "2B42F8F4E3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3"
    }
  ],
  "ledger_hash": "4C99E5F63C0D0B1C2283D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3D3",
  "ledger_index": 14091625,
  "validated": true
}
```

The hash values in this example are placeholders.
