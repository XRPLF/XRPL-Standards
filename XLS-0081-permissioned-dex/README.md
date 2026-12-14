<pre>
  xls: 81
  title: Permissioned DEXes
  description: A permissioned DEX system for the XRPL to enable regulated financial institutions to participate while adhering to compliance requirements
  implementation: https://github.com/XRPLF/rippled/pull/5404
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  requires: XLS-70, XLS-80
  created: 2024-09-12
  updated: 2026-12-07
</pre>

# Permissioned DEXes

## 1. Abstract

This proposal introduces a permissioned DEX system for the XRPL. By integrating permissioning features directly within the DEX protocol, regulated financial institutions gain the ability to participate in the XRPL's DEX while still adhering to their compliance requirements.

## 2. Motivation

Decentralized Exchanges (DEXes) are revolutionizing finance due to their ability to offer significant benefits such as intermediary elimination, lower transaction costs, enhanced security, and user asset custody. These advantages align perfectly with the growing demand for efficient financial systems. However, a major hurdle hinders wider adoption by traditional institutions: the anonymity of a DEX makes it difficult to comply with Anti-Money Laundering (AML) and Know Your Customer (KYC) regulations.

This challenge highlights a critical need for the development of a permissioned system within DEXes. Such a system would allow institutions to adhere to regulations while still benefiting from the core advantages of blockchain technology.

This approach avoids the drawbacks of isolated, permissioned tokens or private blockchains, ensuring a vibrant and liquid marketplace that facilitates seamless arbitrage opportunities. Ultimately, this permissioned DEX system paves the way for wider institutional adoption of XRPL, fostering a more inclusive and efficient financial landscape.

### 2.1. Background: The Current State of Permissioning and Compliance on the XRPL

The XRPL has made significant strides toward a compliance-by-design framework, incorporating several features to enhance transparency and control. These tools aim to facilitate regulatory adherence while preserving the platform's decentralized ethos.

They include:

- **Deposit Auth:** Offers granular control over incoming funds, allowing issuers to define specific conditions for accepting deposits.
- **Authorized Trustlines:** Enables precise management of asset trustlines, providing issuers with greater oversight over asset distribution.
- **Clawback:** Provides a mechanism for issuers to reclaim issued assets under specific circumstances, enhancing control and risk mitigation.
- **Freezing:** Allows accounts to be restricted from sending or receiving funds, aiding in compliance with regulatory requirements.
- **Multisign:** Introduces additional layers of authorization, enhancing security and compliance for sensitive transactions.
- **Payment Paths:** Offers flexible transaction routing, which can be leveraged for compliance purposes, such as ensuring funds pass through specific intermediaries.

While these features provide an excellent foundation for compliance, they fall short in one crucial area: the use of the DEX.

### 2.2. Amendments

- `PermissionedDEX` (`featurePermissionedDEX`): the original amendment. It adds the `DomainID` field to `OfferCreate`, `Payment`, `Offer`, and offer `DirectoryNode` entries, hybrid offers, and the domain order books. The rules in this document apply under `PermissionedDEX` unless they name a later amendment.
- `fixCleanup3_1_3`, as described in [XLS-81.1](./81.1-fix-cleanup-3_1_3/README.md):
  - a hybrid offer must have exactly one `AdditionalBooks` entry, in the invariant and in the domain offer check
- `fixCleanup3_2_0`, as described in [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md):
  - `OfferCreate` and `Payment` fail with `temMALFORMED` if `DomainID` is zero
  - a hybrid offer goes into the open book directory at its original quality
  - adds an invariant that the first page of a new domain or hybrid offer book directory has a matching `ExchangeRate`
  - the invariant does not count deleted open offers
- `fixCleanup3_3_0`, as described in [XLS-81.3](./81.3-fix-cleanup-3_3_0/README.md):
  - the domain membership of an offer owner is checked only in a domain order book
  - AMM liquidity is not used to estimate the quality of a domain order book
- `fixCleanup3_4_0`, as described in [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md):
  - `OfferCreate` and `Payment` delete the expired credentials of their domain members, and fail with `tecEXPIRED` if no valid credential remains
  - an offer in a domain order book that does not have the `DomainID` of that book makes the strand dry, and the offer is not used
  - the invariant does not count deleted domain offers and directories
- `MPTokensV2`, as described in [XLS-81.5](./81.5-mptokens-v2/README.md) and [XLS-82](../XLS-0082-mpt-dex/README.md). At rippled 3.5.0 it is not supported (`Supported::No`), and this document does not include its rules:
  - a domain offer, a domain order book, and a `Payment` with a `DomainID` can use an MPT

## 3. Specification

This proposal builds on top of [XLS-80, Permissioned Domains](../XLS-0080-permissioned-domains/README.md#31-ledger-entry-permissioneddomain), as Permissioned Domains are needed to handle the permissioning aspect.

We propose:

- Modifying the `Offer` ledger object.
- Modifying the `OfferCreate` transaction.
- Modifying the `Payment` transaction.

This feature requires the `PermissionedDEX` amendment. The orderbook and pathing-related RPCs are also updated.

For the transactions in this proposal, an account is a member of a domain if it is the domain owner, or if it has a valid credential for the domain as defined in [XLS-80 §3.1.2.2](../XLS-0080-permissioned-domains/README.md#3122-domain-membership). The domain owner does not need a credential ([XLS-80.1 §3.1.1](../XLS-0080-permissioned-domains/80.1-permissioned-dex/README.md#311-domain-membership)).

**Terminology:**

- **Offer Crossing**: Two offers **cross** if one is selling a token at a price that's actually lower than or equal to the price the other is offering to buy it at.
- **Offer Filling**: Two offers **fill** each other if the trade executes and the sale goes through. Offers can be partially filled, based on the flags (settings) of the offers.
- **Permissioned DEX**: The subset of the DEX that operates within the rules of a specific domain.
- **Open DEX**: The un-permissioned DEX that has no restrictions.
- **Permissioned Orderbook**: An orderbook that operates within the rules of a specific domain.
- **Open Orderbook**: An un-permissioned orderbook that has no restrictions.
- **Permissioned Offer/Payment** or **Closed Offer/Payment**: An offer/cross-currency payment that can only be filled by offers that are a part of a specific domain.
- **Open Offer/Payment** or **Unpermissioned Offer/Payment**: An offer/cross-currency payment that is able to trade on the open DEX or potentially in permissioned DEXes, but doesn't have any restrictions itself.
- **Valid Domain Offer/Payment**: An offer/cross-currency payment that satisfies the rules of a domain (i.e. the account is a domain member). This must be a permissioned offer.

[Appendix B](#appendix-b-basic-flow) shows a basic flow.

### 3.1. Ledger Entry: `Offer`

The `Offer` object tracks an offer placed on the CLOB DEX. This object type already exists on the XRPL, but is being extended as a part of this spec to also support permissioned DEX domains.

A permissioned offer will only be filled by valid domain offers.

An open offer can be filled by any open offer on the open DEX, but cannot be filled by a permissioned offer. Likewise, any permissioned offer cannot be filled by an open offer.

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

<details>
<summary>

As a reference, [here](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/offer) are the existing fields for the `Offer` object.

</summary>

| Field Name          | Required? | JSON Type | Internal Type | Description                                                                                                                                   |
| ------------------- | --------- | --------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `Account`           | ✔️        | `string`  | `AccountID`   | The address of the account that owns this offer.                                                                                              |
| `BookDirectory`     | ✔️        | `string`  | `Hash256`     | The ID of the offer directory that links to this offer.                                                                                       |
| `BookNode`          | ✔️        | `string`  | `UInt64`      | A hint indicating which page of the offer directory links to this entry, in case the directory consists of multiple pages.                    |
| `Expiration`        |           | `number`  | `UInt32`      | Indicates the time after which this offer is considered unfunded.                                                                             |
| `LedgerEntryType`   | ✔️        | `string`  | `UInt16`      | The value `0x006F`, mapped to the string `Offer`, indicates that this is an offer entry.                                                      |
| `OwnerNode`         | ✔️        | `string`  | `UInt64`      | A hint indicating which page of the owner directory links to this entry, in case the directory consists of multiple pages.                    |
| `PreviousTxnID`     | ✔️        | `string`  | `Hash256`     | The identifying hash of the transaction that most recently modified this entry.                                                               |
| `PreviousTxnLgrSeq` | ✔️        | `number`  | `UInt32`      | The ledger index that contains the transaction that most recently modified this object.                                                       |
| `Sequence`          | ✔️        | `number`  | `UInt32`      | The `Sequence` value of the `OfferCreate` transaction that created this offer. Used in combination with the `Account` to identify this offer. |
| `TakerPays`         | ✔️        | `object`  | `Amount`      | The remaining amount and type of currency requested by the offer creator.                                                                     |
| `TakerGets`         | ✔️        | `object`  | `Amount`      | The remaining amount and type of currency being provided by the offer creator.                                                                |

</details>

This spec proposes adding the following fields:

| Field Name      | Constant | Required    | Internal Type | Default Value | Description                                                                                                                     |
| --------------- | -------- | ----------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| DomainID        | Yes      | Conditional | HASH256       | N/A           | The domain that the offer must be a part of. Required for a permissioned offer, and so for a hybrid offer.                      |
| AdditionalBooks | Yes      | Conditional | ARRAY         | N/A           | An additional list of order book directories that this offer belongs to. Currently this field only applicable to hybrid offers. |

##### 3.1.2.1. `DomainID`

A permissioned offer has a `DomainID` field included. It is the `DomainID` of the `OfferCreate` transaction that created the offer.

An open offer does not include a `DomainID` field.

##### 3.1.2.2. `AdditionalBooks`

This is an array of inner objects referencing a specific page of an offer directory, and is currently only used if the offer is hybrid (which links to two directories). Each inner object is a `Book` object. `OfferCreate` sets the array on a hybrid offer with exactly 1 entry: the open book directory. An offer that is not hybrid does not have this field.

> Note: For a hybrid offer, its domain directory is stored in the outer `BookDirectory` and `BookNode`, and its open directory is stored in `AdditionalBooks`.

When an offer is deleted, it is removed from its `BookDirectory` and from each directory in `AdditionalBooks`.

| Field Name    | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                |
| ------------- | -------- | --------- | ------------- | ------------- | -------------------------------------------------------------------------------------------------------------------------- |
| BookDirectory | Yes      | string    | HASH256       | N/A           | The ID of the offer directory that links to this offer.                                                                    |
| BookNode      | Yes      | string    | UINT64        | N/A           | A hint indicating which page of the offer directory links to this entry, in case the directory consists of multiple pages. |

#### 3.1.3. Flags

One new flag `lsfHybrid` is introduced:

| Flag Name   | Flag Value   | Description                                                                              |
| ----------- | ------------ | ---------------------------------------------------------------------------------------- |
| `lsfHybrid` | `0x00040000` | Indicates the offer is hybrid. (meaning it is part of both a domain and open order book) |

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The reserves of this ledger entry do not change.

#### 3.1.6. Deletion

A permissioned offer on the orderbook can become invalid if:

1. The domain specified by the `DomainID` field is deleted.
2. The offer's owner is no longer a member of the domain. For example, the credential that allows the owner to be a member expires or is deleted. The domain owner is always a member.
3. The offer is hybrid and does not have the `AdditionalBooks` field. `fixCleanup3_1_3` changes this rule (see [XLS-81.1](./81.1-fix-cleanup-3_1_3/README.md)).

An invalid offer will be processed similarly to an unfunded offer: the payment engine does not use it, and marks it for removal. A `Payment` removes it only if the payment succeeds. An `OfferCreate` removes it if the transaction succeeds or fails with `tecKILLED` or `tecOVERSIZE`. The check does not change credentials: a transaction does not delete an expired credential when it finds an invalid offer.

Under `PermissionedDEX`, the payment engine checks each offer that has a `DomainID` when it processes the offer, in any order book. A hybrid offer in the open order book is checked as well. `fixCleanup3_3_0` limits the check to domain order books (see [XLS-81.3](./81.3-fix-cleanup-3_3_0/README.md)). `fixCleanup3_4_0` adds a check of the offer's `DomainID` against the domain of the book (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).

#### 3.1.7. Invariants

The order book structure gives these properties: a permissioned offer is in the order book of its own domain, an open offer is only in the open order book, and a permissioned transaction only uses the order book of its domain.

The invariant checks a successful `OfferCreate` or `Payment`. It checks each `Offer` and `DirectoryNode` object that the transaction creates, modifies, or deletes:

1. An `OfferCreate` does not create, modify, or delete a hybrid offer that has no `DomainID`, has no `AdditionalBooks`, or has more than 1 entry in `AdditionalBooks`. `fixCleanup3_1_3` requires exactly 1 entry (see [XLS-81.1](./81.1-fix-cleanup-3_1_3/README.md)).
2. If the transaction has a `DomainID`, that domain exists after the transaction.
3. If the transaction has a `DomainID`, each `Offer` and `DirectoryNode` object with a `DomainID` has the `DomainID` of the transaction. This includes deleted objects. `fixCleanup3_4_0` excludes deleted objects (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).
4. If the transaction has a `DomainID`, it does not affect an open offer. This includes deleted offers. `fixCleanup3_2_0` excludes deleted offers (see [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md)).

A transaction that breaks one of these rules fails with `tecINVARIANT_FAILED`.

The invariant checker is `ValidPermissionedDEX`. It has no amendment gate of its own. `fixCleanup3_1_3`, `fixCleanup3_2_0`, and `fixCleanup3_4_0` change checks 1, 4, and 3.

#### 3.1.8. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.9. Example JSON

This is the hybrid offer that the `OfferCreate` in [§3.3.6.1](#3361-placing-a-permissioned-offer) creates with `tfHybrid` if nothing crosses it. The `DomainID` is the domain of [§3.3.6](#336-example-json). `BookDirectory` is the first page of the domain book directory, and `AdditionalBooks` holds the first page of the open book directory. Both keys end in the quality `54204C22370C8BA3` (10 EUR / 11 USD). The `PreviousTxnID` and `PreviousTxnLgrSeq` values are examples.

```json
{
  "LedgerEntryType": "Offer",
  "Flags": 262144,
  "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Sequence": 8,
  "TakerGets": {
    "currency": "USD",
    "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf",
    "value": "11"
  },
  "TakerPays": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "DomainID": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67",
  "BookDirectory": "58E155C6E02AA0DAD828305A25602FF3B2ED1276DB9B115654204C22370C8BA3",
  "BookNode": "0",
  "AdditionalBooks": [
    {
      "Book": {
        "BookDirectory": "968421C3671EB919699AC8EE08BFF84419332DE43522612954204C22370C8BA3",
        "BookNode": "0"
      }
    }
  ],
  "OwnerNode": "0",
  "PreviousTxnID": "03CCB7EB8A2A5756079FC3CAC0A0EA2D42EB23CF19D4E871CF0FF3EAF8B21AA5",
  "PreviousTxnLgrSeq": 1234567,
  "index": "3706C39484205AA357B9E08B78BEBC3A8EE2D5AC59A05744B559EC83A669A2D3"
}
```

### 3.2. Ledger Entry: `DirectoryNode`

The `DirectoryNode` ledger entry type provides a list of links to other entries in the ledger's state data. A single conceptual _Directory_ takes the form of a doubly linked list, with one or more `DirectoryNode` entries each containing up to 32 [IDs of other entries](https://xrpl.org/docs/references/protocol/ledger-data/common-fields/). The first `DirectoryNode` entry is called the root of the directory, and all entries other than the root can be added or deleted as necessary.

This object type already exists on the XRPL, but is being extended as a part of this spec to also support permissioned DEX domains.

There are three types of [directories](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/directorynode): owner directories (for the objects an account owns), offer directories (for offers in the orderbook), and NFT offer directories (for NFT offers). The proposed modifications only concern offer directories.

#### 3.2.1. Object Identifier

_The proposed modification is in bold._

There are three different formulas for creating the ID of a DirectoryNode, depending on which of the following the DirectoryNode represents:

- The first page (also called the root) of an Owner or NFT Offer directory
- The first page of an Offer directory
- Later pages of either type

The first page of an Offer directory has a special ID: the higher 192 bits define the order book, and the remaining 64 bits define the exchange rate of the offers in that directory. (The ID is big-endian, so the book is in the more significant bits, which come first, and the quality is in the less significant bits which come last.) This provides a way to iterate through an order book from best offers to worst. Specifically: the first 192 bits are the first 192 bits of the [SHA-512Half](https://xrpl.org/docs/references/protocol/data-types/basic-data-types#hashes) of the following values, concatenated in order:

- The Book directory space key (`0x0042`)
- The 160-bit currency code from the `TakerPaysCurrency`
- The 160-bit currency code from the `TakerGetsCurrency`
- The AccountID from the `TakerPaysIssuer`
- The AccountID from the `TakerGetsIssuer`
- **The `DomainID` of the orderbook, if applicable**

The lower 64 bits of an Offer directory's ID represent the `TakerPays` amount divided by `TakerGets` amount from the offer(s) in that directory as a 64-bit number in the XRP Ledger's internal amount format.

If the DirectoryNode is not the first page in the directory, it has an ID that is the [SHA-512Half](https://xrpl.org/docs/references/protocol/data-types/basic-data-types#hashes) of the following values, concatenated in order:

- The DirectoryNode space key (`0x0064`)
- The ID of the root DirectoryNode
- The page number of this object. (Since 0 is the root DirectoryNode, this value is an integer 1 or higher.)

#### 3.2.2. Fields

<details>
<summary>

As a reference, [here](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/directorynode#directorynode-fields) are the existing fields for the `DirectoryNode` object.

</summary>

| Field Name          | Required? | JSON Type | Internal Type | Description                                                                                                                                        |
| ------------------- | --------- | --------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Flags`             | ✔️        | `number`  | `UInt32`      | A bit-map of boolean flags enabled for this object. Currently, the protocol defines no flags for `DirectoryNode` objects. The value is always `0`. |
| `Indexes`           | ✔️        | `array`   | `Vector256`   | The contents of this directory: an array of IDs of other objects.                                                                                  |
| `IndexNext`         |           | `string`  | `UInt64`      | If this directory consists of multiple pages, this ID links to the next object in the chain, wrapping around at the end.                           |
| `IndexPrevious`     |           | `string`  | `UInt64`      | If this directory consists of multiple pages, this ID links to the previous object in the chain, wrapping around at the beginning.                 |
| `LedgerEntryType`   | ✔️        | `string`  | `UInt16`      | The value `0x0064`, mapped to the string `DirectoryNode`, indicates that this object is part of a directory.                                       |
| `RootIndex`         | ✔️        | `string`  | `Hash256`     | The ID of root object for this directory.                                                                                                          |
| `TakerGetsCurrency` | ✔️        | `string`  | `Hash160`     | The currency code of the `TakerGets` amount from the offers in this directory.                                                                     |
| `TakerGetsIssuer`   | ✔️        | `string`  | `Hash160`     | The issuer of the `TakerGets` amount from the offers in this directory.                                                                            |
| `TakerPaysCurrency` | ✔️        | `string`  | `Hash160`     | The currency code of the `TakerPays` amount from the offers in this directory.                                                                     |
| `TakerPaysIssuer`   | ✔️        | `string`  | `Hash160`     | The issuer of the `TakerPays` amount from the offers in this directory.                                                                            |

</details>

This spec proposes these additions:

| Field Name | Constant | Required    | Internal Type | Default Value | Description                                       |
| ---------- | -------- | ----------- | ------------- | ------------- | ------------------------------------------------- |
| DomainID   | Yes      | Conditional | HASH256       | N/A           | The domain that the offer directory is a part of. |

##### 3.2.2.1. `DomainID`

A domain has its own set of orderbooks. `OfferCreate` sets `DomainID` on each page of a domain offer directory when it creates the page, together with the `TakerPays` and `TakerGets` asset fields and `ExchangeRate`. The pages of the open book directory of a hybrid offer do not have a `DomainID`.

#### 3.2.3. Ownership

The ownership of this ledger entry does not change.

#### 3.2.4. Reserves

The reserves of this ledger entry do not change.

#### 3.2.5. Deletion

The deletion rules of this ledger entry do not change.

#### 3.2.6. Invariants

The `Offer` invariant in [§3.1.7](#317-invariants) also checks `DirectoryNode` objects with a `DomainID`. `fixCleanup3_2_0` adds a check that the first page of a new domain or hybrid offer book directory has a matching `ExchangeRate` (see [XLS-81.2 §3.2.1](./81.2-fix-cleanup-3_2_0/README.md#321-invariants)).

#### 3.2.7. RPC Name

The RPC name of this ledger entry does not change.

#### 3.2.8. Example JSON

The first page of the domain offer directory that holds the offer in [§3.1.9](#319-example-json). `ExchangeRate` is equal to the lower 64 bits of the ID.

```json
{
  "LedgerEntryType": "DirectoryNode",
  "Flags": 0,
  "RootIndex": "58E155C6E02AA0DAD828305A25602FF3B2ED1276DB9B115654204C22370C8BA3",
  "Indexes": [
    "3706C39484205AA357B9E08B78BEBC3A8EE2D5AC59A05744B559EC83A669A2D3"
  ],
  "TakerPaysCurrency": "0000000000000000000000004555520000000000",
  "TakerPaysIssuer": "B5F762798A53D543A014CAF8B297CFF8F2F937E8",
  "TakerGetsCurrency": "0000000000000000000000005553440000000000",
  "TakerGetsIssuer": "AA066C988C712815CC37AF71472B7CBBBD4E2A0A",
  "ExchangeRate": "54204C22370C8BA3",
  "DomainID": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67",
  "index": "58E155C6E02AA0DAD828305A25602FF3B2ED1276DB9B115654204C22370C8BA3"
}
```

### 3.3. Transaction: `OfferCreate`

The `OfferCreate` transaction creates an offer on the CLOB DEX. This transaction type already exists on the XRPL, but is being extended as a part of this spec to also support permissioned DEX domains.

#### 3.3.1. Fields

<details>
<summary>

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/offercreate) are the existing fields for the `OfferCreate` transaction.

</summary>

| Field Name      | Required? | JSON Type | Internal Type | Description                                                                        |
| --------------- | --------- | --------- | ------------- | ---------------------------------------------------------------------------------- |
| `Expiration`    |           | `number`  | `UInt32`      | Time after which the offer is no longer active, in seconds since the Ripple Epoch. |
| `OfferSequence` |           | `number`  | `UInt32`      | An offer to delete first, specified in the same way as `OfferCancel`.              |
| `TakerGets`     | ✔️        | `string`  | `Amount`      | The amount and type of currency being sold.                                        |
| `TakerPays`     | ✔️        | `string`  | `Amount`      | The amount and type of currency being bought.                                      |

</details>

We propose a new field:

| Field Name | Required    | JSON Type | Internal Type | Default Value | Description                                                                 |
| ---------- | ----------- | --------- | ------------- | ------------- | --------------------------------------------------------------------------- |
| DomainID   | Conditional | string    | HASH256       | N/A           | The domain that the offer must be a part of. Required if `tfHybrid` is set. |

#### 3.3.2. Flags

This spec proposes an additional flag, `tfHybrid`, to indicate whether the offer should consider only the `DomainID`'s Permissioned DEX or also include the open DEX.

| Flag Name  | Flag Value   | Description                                                                                   |
| ---------- | ------------ | --------------------------------------------------------------------------------------------- |
| `tfHybrid` | `0x00100000` | Indicates the offer is hybrid. This flag cannot be set if the offer doesn't have a `DomainID` |

Without `PermissionedDEX`, `tfHybrid` is an invalid flag (`temINVALID_FLAG`).

#### 3.3.3. Transaction Fee

The fee for this transaction does not change.

#### 3.3.4. Failure Conditions

The existing set of failure conditions for `OfferCreate` will continue to exist. The following will be added.

##### 3.3.4.1. Data Verification

1. `DomainID` is included and the `PermissionedDEX` amendment is not enabled. (`temDISABLED`)
2. A hybrid offer with flag `tfHybrid` is attempted to be created without specifying the `DomainID`. (`temINVALID_FLAG`)
3. `fixCleanup3_2_0`: `DomainID` is zero (see [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md)). (`temMALFORMED`)

##### 3.3.4.2. Protocol-Level Failures

1. The domain doesn't exist. (`tecNO_PERMISSION`)
2. The domain offer creator is neither a member of the domain nor the domain owner. (`tecNO_PERMISSION`) `fixCleanup3_4_0` changes this check (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).

These checks use the membership rules of [§3](#3-specification). They do not delete expired credentials.

#### 3.3.5. State Changes

The existing set of state changes for `OfferCreate` will continue to exist.

1. If the `DomainID` is included in the `OfferCreate` transaction, the DEX will use the domain-specific orderbook to process the offer. This applies to hybrid offers as well - hybrid offers will only use the domain-specific order book by default for offer crossing in the execution of that transaction (it can be crossed by open offers later). The offer does not cross AMM liquidity.
2. If the offer owner is no longer part of the domain, the offer will be treated as "unfunded" whenever it is attempted to be crossed. Like existing unfunded offers, it will be automatically removed. `fixCleanup3_3_0` limits this to domain order books (see [§3.1.6](#316-deletion)).
3. If the offer is placed in the order book, and `DomainID` is included, the new `Offer` has that `DomainID`. It goes into the domain book directory at the original quality of the offer. If the directory is new, its first page gets the `DomainID`.
4. If the offer is hybrid, the new `Offer` also has the `lsfHybrid` flag. It also goes into the open book directory, which does not get a `DomainID`. `AdditionalBooks` has 1 entry for the open book directory. Under `PermissionedDEX`, the quality of the open book directory comes from the `TakerPays` and `TakerGets` that remain after crossing. `fixCleanup3_2_0` changes this (see [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md)).
5. If a book directory cannot take another entry, the transaction fails with `tecDIR_FULL`.

#### 3.3.6. Example JSON

These examples use the domain in the example of [XLS-80 §3.1.8](../XLS-0080-permissioned-domains/README.md#318-example-json). Its owner is Owen (`rPT1Sjq2YGrBMTttX4GZHjKu9dyfzbpAYe`), and it accepts one credential: `CredentialType` `4B5943` (`KYC`) from Isabel (`rJbrMBUWTVD2h7zijckhWcPePPUAxk93CA`).

```json
{
  "LedgerEntryType": "PermissionedDomain",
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
  "index": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

The domain ID is `3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67`.

Both Tracy (`rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn`) and Marko (`rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY`) have an accepted `KYC` credential from Isabel. The USD issuer is `rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf`, and the EUR issuer is `rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh`.

##### 3.3.6.1. Placing a Permissioned Offer

In this sample `OfferCreate` transaction, Tracy is trading USD for EUR within Owen's domain.

```json
{
  "TransactionType": "OfferCreate",
  "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "TakerGets": {
    "currency": "USD",
    "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf",
    "value": "11"
  },
  "TakerPays": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "DomainID": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67",
  "Fee": "12",
  "Sequence": 8
}
```

To make this offer hybrid, add `"Flags": 1048576` (`tfHybrid`).

##### 3.3.6.2. Placing an Unpermissioned Offer

In this sample `OfferCreate` transaction, Marko is trading EUR for USD on the open USD-EUR orderbook. This offer **will not cross** Tracy's offer, since Tracy's offer is inside the domain.

```json
{
  "TransactionType": "OfferCreate",
  "Account": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "TakerGets": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "TakerPays": {
    "currency": "USD",
    "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf",
    "value": "11"
  },
  "Fee": "12",
  "Sequence": 3
}
```

### 3.4. Transaction: `Payment`

A `Payment` transaction represents a transfer of value from one account to another, and can involve currency conversions and crossing the orderbook. This transaction type already exists on the XRPL, but is being extended as a part of this spec to also support permissioned DEX domains.

#### 3.4.1. Fields

<details>
<summary>

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/types/payment) are the existing fields for the `Payment` transaction.

</summary>

| Field Name       | Required? | JSON Type            | Internal Type | Description                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------------- | --------- | -------------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `Amount`         | ✔️        | `string`             | `Amount`      | The maximum amount of currency to deliver. For non-XRP amounts, the nested field names MUST be lower-case. If the `tfPartialPayment` flag is set, deliver _up to_ this amount instead.                                                                                                                                                                                                                                               |
| `DeliverMin`     |           | `string`             | `Amount`      | The minimum amount of destination currency this transaction should deliver. Only valid if this is a partial payment. For non-XRP amounts, the nested field names are lower-case.                                                                                                                                                                                                                                                     |
| `Destination`    | ✔️        | `string`             | `AccountID`   | The unique address of the account receiving the payment.                                                                                                                                                                                                                                                                                                                                                                             |
| `DestinationTag` |           | `number`             | `UInt32`      | An arbitrary tag that identifies the reason for the payment to the destination, or a hosted recipient to pay.                                                                                                                                                                                                                                                                                                                        |
| `InvoiceID`      |           | `string`             | `Hash256`     | An arbitrary 256-bit hash representing a specific reason or identifier for this payment.                                                                                                                                                                                                                                                                                                                                             |
| `Paths`          |           | `array`              | `PathSet`     | Array of payment paths to be used for this transaction. Must be omitted for XRP-to-XRP transactions.                                                                                                                                                                                                                                                                                                                                 |
| `SendMax`        |           | `string` or `object` | `Amount`      | Highest amount of source currency this transaction is allowed to cost, including transfer fees, exchange rates, and [slippage](http://en.wikipedia.org/wiki/Slippage_%28finance%29). Does not include the XRP destroyed as a cost for submitting the transaction. For non-XRP amounts, the nested field names MUST be lower-case. Must be supplied for cross-currency/cross-issue payments. Must be omitted for XRP-to-XRP payments. |

</details>

We propose these additions:

| Field Name | Required | JSON Type | Internal Type | Default Value | Description                                                                                        |
| ---------- | -------- | --------- | ------------- | ------------- | -------------------------------------------------------------------------------------------------- |
| DomainID   | No       | string    | HASH256       | N/A           | The domain the sender intends to use. Both the sender and destination must be part of this domain. |

##### 3.4.1.1. `DomainID`

The `DomainID` can be included if the sender intends it to be a cross-currency payment (i.e. if the payment is going to interact with the DEX). The domain will only play it's role if there is a path that crossing an orderbook.

> Note: it's still possible that `DomainID` is included but the payment does not interact with DEX, it simply means that the `DomainID` will be ignored during payment paths.

An existing hybrid offer can be consumed like a regular offer on the ledger. To consume a hybrid offer using the open orderbook, omit the `DomainID` from `Payment` and include a valid `path` involving the hybrid offer. To consume a hybrid offer using domain orderbook, include the `DomainID` in `Payment`.

If `DomainID` is included, each order book step of the payment uses the order book of that domain, and does not use AMM liquidity. `fixCleanup3_3_0` also removes AMM liquidity from the quality estimate of a domain order book step (see [XLS-81.3](./81.3-fix-cleanup-3_3_0/README.md)). The domain does not apply to the other steps of a path, for example rippling through a trust line of an intermediate account.

#### 3.4.2. Transaction Fee

The fee for this transaction does not change.

#### 3.4.3. Failure Conditions

The existing set of failure conditions for `Payment` will continue to exist.

##### 3.4.3.1. Data Verification

1. `DomainID` is included and the `PermissionedDEX` amendment is not enabled. (`temDISABLED`)
2. `fixCleanup3_2_0`: `DomainID` is zero (see [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md)). (`temMALFORMED`)

##### 3.4.3.2. Protocol-Level Failures

There will also be the following in addition, if the `DomainID` is included. These checks apply to every `Payment` with a `DomainID`, also one that does not use the DEX:

1. The domain doesn't exist. (`tecNO_PERMISSION`)
2. The `Account` or `Destination` is not a domain member. (`tecNO_PERMISSION`) `fixCleanup3_4_0` changes this check (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).

These checks use the membership rules of [§3](#3-specification). They do not delete expired credentials.

If an offer owner in the domain order book is no longer a member of the domain, the payment engine does not use the offer (see [§3.1.6](#316-deletion)). If no other liquidity is available, the payment fails with the result that the payment engine gives for a dry path, for example `tecPATH_DRY` or `tecPATH_PARTIAL`. A failed payment does not remove the offer.

#### 3.4.4. State Changes

The existing set of state changes for a successful `Payment` transaction will continue to exist.

1. This transaction will not delete expired credentials of offer owners as it traverses offers on the permissioned order book.
2. Under `PermissionedDEX`, it does not delete expired credentials of the `Account` or `Destination`. `fixCleanup3_4_0` changes this (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).

#### 3.4.5. Example JSON

In this sample `Payment` transaction, Tracy pays Marko 10 EUR, and spends up to 11 USD through the order books of Owen's domain (see [§3.3.6](#336-example-json)).

```json
{
  "TransactionType": "Payment",
  "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Destination": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "Amount": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "SendMax": {
    "currency": "USD",
    "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf",
    "value": "11"
  },
  "DomainID": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67",
  "Fee": "12",
  "Sequence": 9
}
```

### 3.5. RPC: `book_offers`

The [`book_offers` RPC method](https://xrpl.org/book_offers.html) already exists on the XRPL. This proposal suggests some modifications to also support permissioned DEX domains.

#### 3.5.1. Request Fields

As a reference, here are the fields that `book_offers` currently accepts:

| Field Name   | Required | JSON Type        | Description                                                                                                                                                                                                 |
| ------------ | -------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| taker_gets   | Yes      | object           | The asset the account taking the Offer would receive, as a currency without an amount.                                                                                                                      |
| taker_pays   | Yes      | object           | The asset the account taking the Offer would pay, as a currency without an amount.                                                                                                                          |
| ledger_hash  | No       | string           | A 32-byte hex string for the ledger version to use.                                                                                                                                                         |
| ledger_index | No       | number or string | The ledger index of the ledger to use, or a shortcut string to choose a ledger automatically.                                                                                                               |
| limit        | No       | number           | The maximum number of Offers to return. The response may include fewer results.                                                                                                                             |
| taker        | No       | string           | The address of an account to use as a perspective. The response includes this account's offers even if they are unfunded. (You can use this to see what offers are above or below yours in the order book.) |

This proposal puts forward the following addition:

| Field Name | Required | JSON Type | Description                                                                                                                                                                                                                                                                                                                           |
| ---------- | -------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| domain     | No       | string    | The object ID of a `PermissionedDomain` object. If this field is provided, the response will include the offers in the order book of that specific domain, which includes hybrid offers of that domain. If omitted, the response will include only hybrid and open offers for the trading pair, excluding all domain-specific offers. |

#### 3.5.2. Response Fields

This proposal does not suggest any changes to the response fields. As a reference, here are the fields that `book_offers` currently returns:

| Field Name           | Always Present? | JSON Type        | Description                                                                                              |
| -------------------- | --------------- | ---------------- | -------------------------------------------------------------------------------------------------------- |
| ledger_current_index | No              | number or string | The ledger index of the current in-progress ledger version, which was used to retrieve this information. |
| ledger_index         | No              | number or string | The ledger index of the ledger version that was used when retrieving this data, as requested.            |
| ledger_hash          | No              | string           | The identifying hash of the ledger version that was used when retrieving this data, as requested.        |
| offers               | Yes             | array            | Array of offer objects, each of which has the fields of an Offer object.                                 |

The response does not check that the owners of the offers are domain members, and does not check that the domain exists. An offer whose owner is no longer a member stays in the response until a transaction removes it (see [§3.1.6](#316-deletion)).

#### 3.5.3. Failure Conditions

The existing failure conditions of `book_offers` continue to exist. In addition:

1. `domain` is not a string, or is not a 64-character hex string. (`domainMalformed`) The string `"0"` is accepted and selects the zero domain, which has no offers.

#### 3.5.4. Example Request

```json
{
  "command": "book_offers",
  "taker_gets": {
    "currency": "USD",
    "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf"
  },
  "taker_pays": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh"
  },
  "domain": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

#### 3.5.5. Example Response

The response format does not change. `offers` holds the offers of the domain order book, for example the hybrid offer in [§3.1.9](#319-example-json).

### 3.6. RPC: `path_find`

The [`path_find` RPC method](https://xrpl.org/path_find.html) already exists on the XRPL. This proposal suggests some modifications to also support permissioned DEX domains.

Only the `create` subcommand will be affected.

#### 3.6.1. Request Fields

As a reference, here are the fields that the `path_find` `create` subcommand currently accepts:

| Field Name          | Required | JSON Type        | Description                                                                                                                                                                                                                   |
| ------------------- | -------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| subcommand          | Yes      | string           | Use `"create"` to send the create sub-command                                                                                                                                                                                 |
| source_account      | Yes      | string           | The address of the account to find a path from. (In other words, the account that would be sending a payment.)                                                                                                                |
| destination_account | Yes      | string           | The address of the account to find a path to. (In other words, the account that would receive a payment.)                                                                                                                     |
| destination_amount  | Yes      | string or object | The currency amount that the destination account would receive in a transaction.                                                                                                                                              |
| send_max            | No       | string or object | The currency amount that would be spent in the transaction.                                                                                                                                                                   |
| paths               | No       | array            | Array of arrays of objects, representing payment paths to check. You can use this to keep updated on changes to particular paths you already know about, or to check the overall cost to make a payment along a certain path. |

This proposal puts forward the following addition:

| Field Name | Required | JSON Type | Description                                                                                                                                                                                                                                                               |
| ---------- | -------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| domain     | No       | string    | The object ID of a `PermissionedDomain` object. If this field is included, the order book steps of each path use the order books of the domain. Pathfinding does not check that the source and destination accounts are members of the domain, or that the domain exists. |

#### 3.6.2. Response Fields

As a reference, here are the fields that `path_find` currently returns:

| Field Name          | Always Present? | JSON Type        | Description                                                                                                                                                                                                                                                                                                                                              |
| ------------------- | --------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| alternatives        | Yes             | array            | An array of objects with suggested paths to take, as described below. If empty, then no paths were found connecting the source and destination accounts.                                                                                                                                                                                                 |
| destination_account | Yes             | string           | The address of the account that would receive a transaction.                                                                                                                                                                                                                                                                                             |
| destination_amount  | Yes             | string or object | The currency amount that the destination would receive in a transaction.                                                                                                                                                                                                                                                                                 |
| source_account      | Yes             | string           | The address that would send a transaction.                                                                                                                                                                                                                                                                                                               |
| full_reply          | Yes             | boolean          | If `false`, this is the result of an incomplete search. A later reply may have a better path. If `true`, then this is the best path found. (It is still theoretically possible that a better path could exist, but `rippled` won't find it.) Until you close the pathfinding request, `rippled` continues to send updates each time a new ledger closes. |

This proposal does not change the response fields. The response does not include the `domain` of the request.

#### 3.6.3. Failure Conditions

The existing failure conditions of `path_find` continue to exist. In addition:

1. `domain` is not a string, or is not a 64-character hex string. (`domainMalformed`) The string `"0"` is accepted and selects the zero domain, which has no offers.

#### 3.6.4. Example Request

```json
{
  "command": "path_find",
  "subcommand": "create",
  "source_account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "destination_account": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "destination_amount": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "domain": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

#### 3.6.5. Example Response

The response format does not change. `alternatives` holds only paths whose order book steps use the order books of the domain.

### 3.7. RPC: `ripple_path_find`

The [`ripple_path_find` RPC method](https://xrpl.org/ripple_path_find.html) already exists on the XRPL. This proposal suggests some modifications to also support permissioned DEX domains.

#### 3.7.1. Request Fields

As a reference, here are the fields that `ripple_path_find` currently accepts:

| Field Name          | Required | JSON Type        | Description                                                                                                                                                                                                                 |
| ------------------- | -------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| source_account      | Yes      | string           | The address of the account that would send funds in a transaction                                                                                                                                                           |
| destination_account | Yes      | string           | The address of the account that would receive funds in a transaction                                                                                                                                                        |
| destination_amount  | Yes      | string or object | The currency amount that the destination account would receive in a transaction.                                                                                                                                            |
| send_max            | No       | string or object | The currency amount that would be spent in the transaction. Cannot be used with `source_currencies`.                                                                                                                        |
| source_currencies   | No       | array            | An array of currencies that the source account might want to spend. Each entry in the array should be a JSON object with a mandatory `currency` field and optional `issuer` field, like how currency amounts are specified. |
| ledger_hash         | No       | string           | A 32-byte hex string for the ledger version to use.                                                                                                                                                                         |
| ledger_index        | No       | string or number | The ledger index of the ledger to use, or a shortcut string to choose a ledger automatically.                                                                                                                               |

This proposal puts forward the following addition:

| Field Name | Required | JSON Type | Description                                                                                                                                                                                                                                                               |
| ---------- | -------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| domain     | No       | string    | The object ID of a `PermissionedDomain` object. If this field is included, the order book steps of each path use the order books of the domain. Pathfinding does not check that the source and destination accounts are members of the domain, or that the domain exists. |

#### 3.7.2. Response Fields

This proposal does not suggest any changes to the response fields. As a reference, here are the fields that `ripple_path_find` currently returns:

| Field Name             | Always Present? | JSON Type | Description                                                                                                                                            |
| ---------------------- | --------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| alternatives           | Yes             | array     | An array of objects with possible paths to take, as described below. If empty, then there are no paths connecting the source and destination accounts. |
| destination_account    | Yes             | string    | The address of the account that would receive a payment transaction.                                                                                   |
| destination_currencies | Yes             | array     | Array of strings representing the currencies that the destination accepts.                                                                             |

#### 3.7.3. Failure Conditions

The existing failure conditions of `ripple_path_find` continue to exist. In addition:

1. `domain` is not a string, or is not a 64-character hex string. (`domainMalformed`) The string `"0"` is accepted and selects the zero domain, which has no offers.

#### 3.7.4. Example Request

```json
{
  "command": "ripple_path_find",
  "source_account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "destination_account": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "destination_amount": {
    "currency": "EUR",
    "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "value": "10"
  },
  "domain": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

#### 3.7.5. Example Response

The response format does not change. `alternatives` holds only paths whose order book steps use the order books of the domain.

The `sign` and `submit` methods with `build_path` also use the `DomainID` of `tx_json` to find paths. The `sign_for` and `submit_multisigned` methods do not support `build_path`: they fail with `invalidParams`, before they check `DomainID`. For a `Payment` in `tx_json`, the `sign`, `sign_for`, `submit`, and `submit_multisigned` methods fail with `domainMalformed` if `DomainID` is not a string or not a 64-character hex string, also without `build_path`.

### 3.8. RPC: `books` Subscription

The [`books` subscription option](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/subscription-methods/subscribe#request-format) already exists on the XRPL. This proposal suggests some modifications to also support permissioned DEX domains.

#### 3.8.1. Request Fields

As a reference, here are the fields that `books` currently accepts:

| Field Name | Required | JSON Type | Description                                                                                                                   |
| ---------- | -------- | --------- | ----------------------------------------------------------------------------------------------------------------------------- |
| taker_gets | Yes      | object    | Specification of which currency the account taking the Offer would receive.                                                   |
| taker_pays | Yes      | object    | Specification of which currency the account taking the Offer would pay.                                                       |
| taker      | No       | string    | Unique account address to use as a perspective for viewing offers. (This affects the funding status and fees of Offers.)      |
| snapshot   | No       | boolean   | If `true`, return the current state of the order book once when you subscribe before sending updates. The default is `false`. |
| both       | No       | boolean   | If `true`, return both sides of the order book. The default is `false`.                                                       |

This proposal puts forward the following addition:

| Field Name | Required | JSON Type | Description                                                                                                                            |
| ---------- | -------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| domain     | No       | string    | The object ID of a `PermissionedDomain` object. If this field is included, then the subscription is for the order book of that domain. |

#### 3.8.2. Response Fields

This proposal does not suggest any changes to the response fields. As a reference, here are the fields that the [`books` subscription currently returns](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/subscription-methods/subscribe#order-book-streams) (as an array):

| Field Name            | Always Present? | JSON Type | Description                                                                                                                                                 |
| --------------------- | --------------- | --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| type                  | Yes             | string    | `transaction` indicates this is the notification of a transaction stream, which could come from several possible streams.                                   |
| engine_result         | Yes             | string    | String transaction result code.                                                                                                                             |
| engine_result_code    | Yes             | number    | Numeric transaction response code, if applicable.                                                                                                           |
| engine_result_message | Yes             | string    | Human-readable explanation for the transaction response.                                                                                                    |
| ledger_hash           | Yes             | string    | The identifying hash of the ledger version that includes this transaction.                                                                                  |
| ledger_index          | Yes             | number    | The ledger index of the ledger version that includes this transaction.                                                                                      |
| meta                  | Yes             | object    | The transaction metadata, which shows the exact outcome of the transaction in detail.                                                                       |
| transaction           | Yes             | object    | The definition of the transaction in JSON format.                                                                                                           |
| validated             | Yes             | boolean   | If `true`, this transaction is included in a validated ledger and its outcome is final. Responses from the `transaction` stream should always be validated. |

With `domain`, the snapshot holds the offers of the domain order book. Without `domain`, the snapshot holds the offers of the open order book, which include hybrid offers.

The stream finds the book of each changed offer in the transaction metadata: the `NewFields` of a created offer, the `FinalFields` of a deleted offer, and the `PreviousFields` of a modified offer. `DomainID` does not change, so it is never in `PreviousFields`. As a result:

- A transaction that creates or deletes an offer with a `DomainID` goes to the subscribers of that domain book. This includes a hybrid offer that the open book consumed.
- A transaction that modifies an offer, for example a partial cross, goes to the subscribers of the open book, also if the offer has a `DomainID`.

The stream and the snapshot do not check that the owners of the offers are domain members.

The `unsubscribe` method accepts the same `domain` field in each `books` entry.

#### 3.8.3. Failure Conditions

The existing failure conditions of the `books` subscription continue to exist. In addition:

1. `domain` is not a string, or is not a 64-character hex string. (`domainMalformed`) The string `"0"` is accepted and selects the zero domain, which has no offers.

#### 3.8.4. Example Request

```json
{
  "command": "subscribe",
  "books": [
    {
      "taker_gets": {
        "currency": "USD",
        "issuer": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf"
      },
      "taker_pays": {
        "currency": "EUR",
        "issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh"
      },
      "domain": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67",
      "snapshot": true
    }
  ]
}
```

#### 3.8.5. Example Response

The response format does not change.

### 3.9. RPC: `book_changes`

The [`book_changes` RPC method](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/path-and-order-book-methods/book_changes) already exists on the XRPL. This proposal suggests some modifications to also support permissioned DEX domains.

These changes also apply to the [`book_changes` subscription stream](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/subscription-methods/subscribe#book-changes-stream).

#### 3.9.1. Request Fields

This proposal does not suggest any changes to the request fields. As a reference, here are the fields that `book_changes` currently accepts:

| Field Name   | Required | JSON Type | Description                                                                                                               |
| ------------ | -------- | --------- | ------------------------------------------------------------------------------------------------------------------------- |
| ledger_hash  | No       | string    | A 32-byte hex string for the ledger version to use.                                                                       |
| ledger_index | No       | string    | The ledger index of the ledger to use, or a shortcut string to choose a ledger automatically. The default is `validated`. |

#### 3.9.2. Response Fields

As a reference, here are the fields that the [`book_changes` subscription currently returns](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/subscription-methods/subscribe#book-changes-stream):

This proposal puts forward the following addition:

| Field Name | Always Present? | JSON Type | Description                                                                                         |
| ---------- | --------------- | --------- | --------------------------------------------------------------------------------------------------- |
| domain     | No              | string    | The object ID of a `PermissionedDomain` object, if the orderbook changes are for a specific domain. |

Each entry of `changes` is for one pair of assets. The entry is not split by domain: the changes of offers in all the order books of the pair, open and domain, are added together in one entry. `domain` is the `DomainID` of the last offer in the ledger that changed the entry. It is absent if that offer has no `DomainID`.

#### 3.9.3. Failure Conditions

The failure conditions of `book_changes` do not change.

#### 3.9.4. Example Request

The request format does not change.

#### 3.9.5. Example Response

An entry of `changes` after a domain payment fully consumes the offer in [§3.1.9](#319-example-json). `currency_a` is the asset whose string is lower, and the rates are `volume_a` / `volume_b`.

```json
{
  "currency_a": "rGWrZyQqhTp9Xu7G5Pkayo7bXjH4k4QYpf/USD",
  "currency_b": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh/EUR",
  "volume_a": "11",
  "volume_b": "10",
  "high": "1.1",
  "low": "1.1",
  "open": "1.1",
  "close": "1.1",
  "domain": "3C2580B608A67434F32E05517B72C0EF3618F6D7EB7D3F86BCAC62B031E1AF67"
}
```

## 4. Rationale

### 4.1. Alternate Designs

The Platonic ideal design would involve one orderbook per pair of assets. The trader indicates what domain they want to participate in, and the DEX automatically figures out what offers are okay for that domain to accept and what offers are not, based on the contents of the offer and the account that placed it.

This was essentially one design considered, which involved all of the offers staying in one orderbook. If an offer needed to be in a domain, each offer that crossed it would be checked for offer membership individually (in the same way that offers are checked on whether they're funded). This idea was scrapped due to performance concerns - a permissioned offer might have to iterate through the whole orderbook before finding a matching offer (if one exists).

## 5. Security Considerations

The trust assumptions are the same as with [permissioned domains](../XLS-0080-permissioned-domains/README.md#6-security-considerations).

# Appendix

## Appendix A: FAQ

### A.1: How are AMMs handled?

AMMs are not supported within permissioned DEXes in this proposal. A domain order book step does not use AMM liquidity. They could be added to permissioned DEXes in a future proposal.

### A.2: How will performance/TPS be affected from all these additional checks?

Performance tests will need to be conducted once the implementation is done. The spec may be modified if such tests show serious performance reduction.

### A.3: Why do you need a domain? Why not just indicate what credentials you accept on the offer itself?

It's much easier to specify a single domain instead of a list of credentials every time, especially since using an incorrect list of credentials would result in accessing a different orderbook.

### A.4: Will an account with Deposit Authorization enabled be forced to use Permissioned DEXes?

No.

### A.5: Can NFT offers use domains?

This proposal does not include support for NFT offers in domains. However, that could be added later.

### A.6: Can an offer be part of multiple domains?

No, multiple offers would need to be placed for it to be in multiple domains.

### A.7: Can direct IOU payments be permissioned?

No, because they don't go through the DEX. The issuer and destination can be directly verified for compliance and trust.

### A.8: Why doesn't Payment transaction delete expired credentials?

This is about the credentials of offer owners. `fixCleanup3_4_0` makes `OfferCreate` and `Payment` delete the expired credentials of the `Account` and `Destination` (see [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md)).

Each domain can have up to 10 credentials. This means that when a payment traverses the order book, it could potentially delete up to 10 credential objects for each offer. This would substantially increase the transaction metadata size and could impact ledger throughput. Adding this functionality would require additional performance evaluation.

## Appendix B: Basic Flow

### B.1: Initial Setup

- Owen, a domain owner, creates his domain with a set of KYC credentials.
- Tracy, a trader, is operating in Owen's regulatory environment and has strict regulatory requirements - she cannot receive liquidity from non-KYCed accounts. She has one of Owen's accepted KYC credentials, and will only be placing permissioned offers.
- Marko, a market maker, wants to arbitrage offers in Owen's domain, as there is often a significant price difference inside and outside. He obtains one of the KYC credentials that Owen's domain accepts. He will be placing both permissioned _and_ open offers.

### B.2: Trading Scenario 1

- Tracy places a permissioned offer on the XRP-USD orderbook. There are no other offers on that orderbook that are a part of the domain.
- Marko notices that there is a significant price difference between Tracy's offer and the rest of the orderbook. He now submits a permissioned offer to cross and fill Tracy's offer.

### B.3: Trading Scenario 2

- Marko has placed open offers on the XRP-EUR orderbook.
- Tracy places an offer on the XRP-EUR orderbook that crosses one of Marko's offers. Her offer cannot be filled by his, since hers is a permissioned offer and his is an open offer.

## Appendix C: Changelog

- [XLS-81.1](./81.1-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. A hybrid offer must have exactly one `AdditionalBooks` entry.
- [XLS-81.2](./81.2-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. Zero `DomainID`, hybrid open-book quality, the `ExchangeRate` check of new domain and hybrid book directories, and deleted open offers in the invariant.
- [XLS-81.3](./81.3-fix-cleanup-3_3_0/README.md): `fixCleanup3_3_0`. Domain membership checked only in domain order books, and no AMM liquidity in domain book quality.
- [XLS-81.4](./81.4-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Deletion of expired credentials in `OfferCreate` and `Payment`, the `DomainID` check of offers in domain books, and deleted objects in the invariant.
- [XLS-81.5](./81.5-mptokens-v2/README.md): `MPTokensV2` (XLS-82, Draft). MPT assets in domain offers, domain order books, and domain payments.
