<pre>
  xls: 33
  title: Multi-Purpose Tokens (MPTs)
  description: Extensions to the XRP Ledger to support a more multi-purpose token type as an alternative to trust lines
  implementation: https://github.com/XRPLF/rippled/pull/5143
  author: David Fuelling <fuelling@ripple.com>, Nikolaos Bougalis <nikb@bougalis.net>, Greg Weisbrod <gweisbrod@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/82
  created: 2022-08-05
  updated: 2026-12-18
</pre>

# Multi-Purpose Tokens (MPTs)

## 1. Abstract

[Trust lines](https://xrpl.org/trust-lines-and-issuing.html#trust-lines-and-issuing) are a fundamental building block for many XRP Ledger tokenization features, including [CBDCs](https://en.wikipedia.org/wiki/Central_bank_digital_currency) and [fiat-collateralized stablecoins](https://www.investopedia.com/terms/s/stablecoin.asp). However, as more and more token issuers embrace the XRP Ledger, the current size of each trust line will become an impediment to ledger stability and scalability.

This proposal introduces extensions to the XRP Ledger to support a more multi-purpose token (i.e., MPT) type, along with operations to enumerate, purchase, sell and hold such tokens.

Unlike trust lines, MPTs do not represent bidirectional debt relationships. Instead, MPTs function more like a unidirectional trust line with only one balance, making it simpler to support common tokenization requirements, including even non-monetary use cases such as tracking reputation points in an online game.

Perhaps as important, however, MPTs require less space than trust lines: 113 bytes for each MPT held by a token holder, as compared to _at least_ 211 bytes for every trust line. Counting the owner directory entries that each one needs, an MPT saves about 135 bytes for each token held, and a trust line takes roughly 1.6x to 1.9x the space of an MPT, depending on whether the ledger's state tree is counted (see [Appendix B.1](#b1-on-ledger-storage-requirements) for a more detailed comparison).

XLS-33 will only cover the addition of the new data structures for MPTs, integration with the **`Payment`** transaction such that users can make MPT to MPT payments (IE no cross currency payments), and several other incidental additions like new requirements for account deletion. Later amendments will integrate MPTs with other features of the XRPL such as the DEX.

## 2. Motivation

### 2.1. Advantages and Disadvantages

**Advantages**

- Uses a fixed-point balance representation instead of a floating-point representation, yielding the following benefits:
  - MPT balance amounts can easily be added to other ledger objects like escrows, checks, payment channels, and AMMs.
  - Enables reliable and easy enforcement of invariant checks and straightforward tracking of fees.
  - Eliminates edge case floating-point math involving very small amounts violating expected equality conditions (e.g., MPTs will never have to deal with cases where `A+B=A` for non-zero `B` or `(A+B)+C != A+(B+C)`).
- Simpler conceptual model (trust lines and rippling make it harder for developers to reason about the system, which increases the risk of errors or value loss).
- Reduces trust line storage requirements which allows more accounts to hold more tokens, for less cost.
- Reduces long-term infrastructure and storage burdens on node operators, increasing network resiliency.
- Improves node performance when processing large volumes of MPT transactions.

**Disadvantages**

- MPTs would introduce a third asset type on the ledger after XRP and IOUs, which complicates the Payment Engine implementation.
- New transaction and data types require new implementation code from client libraries and wallets to read, display, and transact.
- MPTs will represent a smaller overall balance amount as compared to trust lines (Trustlines can represent an enormous range, roughly between 10^-96 to 10^80).

### 2.2. Amendments

- `MPTokensV1`: the original MPT amendment. It introduced the `MPTokenIssuance` and `MPToken` ledger entries, the `MPTokenIssuanceCreate`, `MPTokenIssuanceDestroy`, `MPTokenIssuanceSet` and `MPTokenAuthorize` transactions, and MPT support in `Payment` and `Clawback`. That behavior is the parent of the patches below. The `Clawback` changes in this specification need the `Clawback` amendment, which is retired and always active.
- `TokenEscrow`, as described in [XLS-33.1](./33.1-token-escrow/README.md):
  - lets holders lock MPT balances in an `Escrow` ([XLS-85](../XLS-0085-token-escrow/README.md)), and adds `LockedAmount` to both MPT ledger entries
- `fixMPTDeliveredAmount`, as described in [XLS-33.2](./33.2-fix-mpt-delivered-amount/README.md):
  - records `DeliveredAmount` in the metadata of a direct MPT `Payment` that delivers less than `Amount`
- `SingleAssetVault`, as described in [XLS-33.3](./33.3-single-asset-vault/README.md):
  - changes `MPTokenIssuanceSet`, `MPTokenAuthorize` and `Clawback` checks for every MPT, and makes the invariant against an issuer `MPToken` enforcing ([XLS-65](../XLS-0065-single-asset-vault/README.md))
- `PermissionedDomains` and `SingleAssetVault` together, as described in [XLS-33.4](./33.4-permissioned-domains/README.md):
  - adds `DomainID` to `MPTokenIssuance`, so that a permissioned domain can authorize holders ([XLS-90](../XLS-0090-multi-purpose-token-domain/README.md))
- `DynamicMPT`, as described in [XLS-33.5](./33.5-dynamic-mpt/README.md):
  - lets the issuer change `MPTokenMetadata`, `TransferFee` and the capability flags after creation, and adds `ImmutableFlags` ([XLS-94](../XLS-0094-dynamic-MPT/README.md))
- `ConfidentialTransfer`, as described in [XLS-33.6](./33.6-confidential-transfer/README.md):
  - adds confidential balances and the `lsfMPTCanHoldConfidentialBalance` flag ([XLS-96](../XLS-0096-confidential-mpt/README.md))
- `fixCleanup3_4_0`, as described in [XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md):
  - refuses a holder's `MPTokenAuthorize` deletion of a locked `MPToken`, and makes the MPT balance and transfer invariants enforcing
- `fixCleanup3_5_0`, as described in [XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md):
  - computes the direct MPT `Payment` transfer fee in exact integer arithmetic, and adds invariants that issuance flags other than `lsfMPTLocked` are never cleared and that an `MPToken` is never deleted with a non-zero balance
- `MPTokensV2` (Draft), as described in [XLS-33.9](./33.9-mptokens-v2/README.md):
  - lets MPTs trade on the DEX and the AMM, sends every MPT `Payment` through the payment engine, and makes the MPT balance and transfer invariants enforcing ([XLS-82](../XLS-0082-mpt-dex/README.md))
- `ConfidentialMPTKeyRotation` (Draft), as described in [XLS-33.10](./33.10-confidential-mpt-key-rotation/README.md):
  - lets the issuer replace `IssuerEncryptionKey` and `AuditorEncryptionKey`, and adds the key epoch and recovery fields ([XLS-99](../XLS-0099-confidential-mpt-key-rotation/README.md))

Some later amendments change MPT behavior only for the MPTs and accounts that their own ledger entries use. Their own XLS specifies that behavior: `SingleAssetVault` for vault shares and _pseudo-account_ holders ([XLS-65 §3.1.10](../XLS-0065-single-asset-vault/README.md#3110-vault-shares), [XLS-64 §3.2.3](../XLS-0064-pseudo-account/README.md#323-authorization)), `LendingProtocol` for the MPTs that Lending transactions move ([XLS-66](../XLS-0066-lending-protocol/README.md)), and `Sponsor` for sponsored reserves ([XLS-68 §3.2](../XLS-0068-sponsored-fees-and-reserves/README.md#32-ledger-entries-common-fields)).

## 3. Specification

This specification introduces two new objects and one new ledger structure:

1. A **`MPTokenIssuance`** is a new object that describes a fungible token issuance created by an issuer.
1. A **`MPToken`** is a new object that describes a single account's holdings of an issued token.

This proposal introduces several new transactions to allow for the creation and deletion of MPT issuances. Likewise, this proposal introduce several new transactions for minting and redeeming discrete instances of MPTs. We define three transactions related to MPT Issuances: **`MPTokenIssuanceCreate`** and **`MPTokenIssuanceDestroy`** and **`MPTokenIssuanceSet`** for minting, destroying, and updating MPT _Issuances_ respectively on XRPL. All transactions introduced by this proposal incorporate the [common transaction fields](https://xrpl.org/transaction-common-fields.html) that are shared by all transactions. Common fields are not documented in this proposal unless needed because this proposal introduces new possible values for such fields.

In general, existing RPC functionality can be used to interact with MPTs (see the RPC Name subsections and [RPC: `ledger_entry`](#310-rpc-ledger_entry)). This specification introduces a new Clio RPC called `mpt_holders` to allow querying all the holders of an MPT.

### 3.1. Ledger Entry: `MPTokenIssuance`

The **`MPTokenIssuance`** object represents a single MPT issuance and holds data associated with the issuance itself. Token issuances are created using the **`MPTokenIssuanceCreate`** transaction and can, optionally, be destroyed by the **`MPTokenIssuanceDestroy`** transaction.

#### 3.1.1. Object Identifier

**Key Space:** `0x007E`

**ID Calculation Algorithm:** The key of an `MPTokenIssuance` object is computed using the SHA512-Half of the following values, concatenated in order:

- The `MPTokenIssuance` space key (0x007E).
- The `Sequence` of the `MPTokenIssuance` ([Sequence](#31210-sequence)): the `Sequence` of the `MPTokenIssuanceCreate` transaction that created the issuance, or its ticket number if it used a ticket.
- The `AccountID` of the MPT issuer.

The ID of an `MPTokenIssuance` object, a.k.a. `MPTokenIssuanceID`, is a 192-bit integer that contains the following
fields, concatenated in order:

- The `Sequence` of the `MPTokenIssuance` ([Sequence](#31210-sequence)): the `Sequence` of the `MPTokenIssuanceCreate` transaction that created the issuance, or its ticket number if it used a ticket.
- The `AccountID` of the MPT issuer.

This is represented graphically as follows:

```
┌──────────────────────────┐┌──────────────────────────┐
│                          ││                          │
│      Sequence            ││     Issuer AccountID     │
│      (32 bits)           ││        (160 bits)        │
│                          ││                          │
└──────────────────────────┘└──────────────────────────┘
```

**Note: `MPTokenIssuanceID` is utilized to specify a unique `MPTokenIssuance` object in JSON parameters for
transactions and APIs. Internally, the ledger splits the `MPTokenIssuanceID` into two components: `sequence`
and `issuer` address.**

#### 3.1.2. Fields

**`MPTokenIssuance`** objects have the following required and optional fields.

| Field Name        | Constant    | Required | Internal Type | Default Value           | Description                                                                                          |
| ----------------- | ----------- | -------- | ------------- | ----------------------- | ---------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes         | Yes      | UINT16        | `0x007E`                | Identifies this as a `MPTokenIssuance` object.                                                       |
| Flags             | Conditional | Yes      | UINT32        | N/A                     | Flags for this issuance. See [Flags](#313-flags).                                                    |
| Issuer            | Yes         | Yes      | ACCOUNT       | N/A                     | The account that issues the MPT.                                                                     |
| AssetScale        | Yes         | No       | UINT8         | `0`                     | The number of orders of magnitude between a standard unit and an MPT unit.                           |
| MaximumAmount     | Yes         | No       | UINT64        | `0x7FFF'FFFF'FFFF'FFFF` | The maximum number of MPTs that can be distributed to non-issuing accounts.                          |
| OutstandingAmount | No          | Yes      | UINT64        | `0`                     | The amount of the MPT that is currently outstanding.                                                 |
| TransferFee       | Conditional | No       | UINT16        | `0`                     | The fee, in tenths of a basis point, charged by the issuer for secondary sales.                      |
| MPTokenMetadata   | Conditional | No       | BLOB          | N/A                     | Arbitrary metadata about this issuance, in hex format.                                               |
| PreviousTxnID     | No          | Yes      | HASH256       | N/A                     | Identifies the transaction that most recently modified this object.                                  |
| PreviousTxnLgrSeq | No          | Yes      | UINT32        | N/A                     | The sequence of the ledger that contains the transaction that most recently modified this object.    |
| OwnerNode         | No          | Yes      | UINT64        | N/A                     | Identifies the page in the owner's directory where this item is referenced.                          |
| Sequence          | Yes         | Yes      | UINT32        | N/A                     | The `Sequence` of the `MPTokenIssuanceCreate` transaction, or its ticket number if it used a ticket. |

`Issuer` and `Sequence` are inputs to the object key (see [Object Identifier](#311-object-identifier)). Under `MPTokensV1`, `Flags` is constant except for `lsfMPTLocked`, and `TransferFee` and `MPTokenMetadata` are constant (see [Flags](#313-flags)). Under `DynamicMPT`, the issuer can change `TransferFee`, `MPTokenMetadata` and some flags ([XLS-33.5](./33.5-dynamic-mpt/README.md)).

Later amendments add these fields. Each one is specified in the linked XLS:

| Field Name                                                                     | Amendment                                    | Specified in                                                                                                                                  |
| ------------------------------------------------------------------------------ | -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `LockedAmount`                                                                 | `TokenEscrow`                                | [XLS-33.1](./33.1-token-escrow/README.md), [XLS-85 §2.3.2](../XLS-0085-token-escrow/README.md#232-fields)                                     |
| `DomainID`                                                                     | `PermissionedDomains` and `SingleAssetVault` | [XLS-33.4](./33.4-permissioned-domains/README.md), [XLS-90 §3.1.2.1](../XLS-0090-multi-purpose-token-domain/README.md#3121-domainid)          |
| `ImmutableFlags`                                                               | `DynamicMPT`                                 | [XLS-33.5](./33.5-dynamic-mpt/README.md), [XLS-94 §3.1.2.1](../XLS-0094-dynamic-MPT/README.md#3121-immutableflags)                            |
| `IssuerEncryptionKey`, `AuditorEncryptionKey`, `ConfidentialOutstandingAmount` | `ConfidentialTransfer`                       | [XLS-33.6](./33.6-confidential-transfer/README.md), [XLS-96 §3.4.2](../XLS-0096-confidential-mpt/README.md#342-fields)                        |
| `IssuerKeyEpoch`, `AuditorKeyEpoch`, `InitialIssuerEncryptionKey`              | `ConfidentialMPTKeyRotation` (Draft)         | [XLS-33.10](./33.10-confidential-mpt-key-rotation/README.md), [XLS-99 §3.3.2](../XLS-0099-confidential-mpt-key-rotation/README.md#332-fields) |
| `ReferenceHolding`                                                             | `fixCleanup3_2_0`                            | [XLS-65.2 §3.2.1](../XLS-0065-single-asset-vault/65.2-fix-cleanup-3_2_0/README.md#321-fields). Set only on vault share issuances.             |
| `Sponsor`                                                                      | `Sponsor`                                    | [XLS-68 §3.2.1](../XLS-0068-sponsored-fees-and-reserves/README.md#321-fields). Set only if a sponsor pays the reserve.                        |

##### 3.1.2.1. `LedgerEntryType`

The value 0x007E, mapped to the string `MPTokenIssuance`, indicates that this object describes a Multi-Purpose Token (MPT).

##### 3.1.2.2. `Issuer`

The address of the account that controls both the issuance amounts and characteristics of a particular fungible token.

##### 3.1.2.3. `AssetScale`

Every MPT asset has an off-ledger standard unit. For example, the standard unit for a USD
stablecoin is typically one US dollar. However, an MPT issuer might prefer to make the smallest unit of an MPT something
smaller than the asset's standard unit, to enable on-ledger fractionalization while adhering to the limitation that
MPTs only support whole numbers (i.e., MPT units must be integers). For example, an issuer might want each MPT unit to
represent one cent instead of a whole dollar. Using `AssetScale`, MPT issuers can represent this difference as the
number of orders of magnitude between a standard unit and an MPT unit.

More formally, the asset scale is a non-negative integer (`0`, `1,` `2`, …) such that one MPT unit equals $10^{-scale}$
of a corresponding standard unit.

The following equations formalize the relationship between an asset's standard unit and an assets MPT unit:

$${StdUnits} = {MptUnits} / 10^{scale} ⟺ {StdUnits} = {MptUnits} * 10^{-scale}$$

$${MptUnits} = {StdUnits} / 10^{-scale} ⟺ {MptUnits} = {StdUnits} * 10^{scale}$$

To solve for 1 unit of each, the following equations can be used:

$$1 MptUnit = 10^{-scale} StdUnits$$

$$1 StdUnit = 10^{scale} MptUnits$$

Mapping these equations to the USD stablecoin example above, an `MPTokenIssuance` with an `AssetScale` of `0` would mean
each MPT unit represents one standard unit. However, an `MPTokenIssuance` with an `AssetScale` of `2` would mean each
MPT unit represents `0.01` standard units, requiring `100` MPT units to equal one standard unit. More plainly, a
USD stablecoin `MPTokenIssuance` with an `AssetScale` of `2` would allow an issuer to create an MPT that represents
"cents", with applications being able to display amounts correctly (e.g., 1 unit would display as `$0.01`).

##### 3.1.2.4. `MaximumAmount`

An unsigned 64-bit number that specifies the maximum number of MPTs that can be distributed to non-issuing accounts (
i.e., `minted`). The default and maximum value is `0x7FFF'FFFF'FFFF'FFFF`. However, this limit may increase in the
future, so issuers that require a specific limit should always specify a custom value.

##### 3.1.2.5. `OutstandingAmount`

An unsigned 64-bit number that specifies the amount of the MPT that is currently outstanding, not the total amount ever
minted. This field is always present. `MPTokenIssuanceCreate` sets it to 0. This
value is increased whenever an issuer pays MPTs to a non-issuer account, and decreased whenever a non-issuer pays MPTs
into the issuing account. It also decreases when the issuer claws back an amount, and by the transfer fee of a payment
between two holders. The value of this field never exceeds `MaximumAmount`, or `0x7FFF'FFFF'FFFF'FFFF` if
`MaximumAmount` is absent.

##### 3.1.2.6. `TransferFee`

This value specifies the fee, in tenths of a [basis point](https://en.wikipedia.org/wiki/Basis_point), charged by the issuer for secondary sales of the token, if such sales are allowed at all. Valid values for this field are between 0 and 50,000 inclusive. A value of 1 is equivalent to 1/10 of a basis point or 0.001%, allowing transfer rates between 0% and 50%. A `TransferFee` of 50,000 corresponds to 50%. The default value for this field is 0. The fee applies only to a payment between two accounts that are not the issuer. The rounding rules below apply to a direct `Payment`. In an `EscrowFinish` under `TokenEscrow`, when a fee applies, the fee is taken from the escrowed amount, so the destination receives less than the escrowed amount ([XLS-85 §2.6.4](../XLS-0085-token-escrow/README.md#264-state-changes)). The rounding of a fee that is not a whole number of MPT units depends on the amendment:

- `MPTokensV1`: the amount that the sender pays is rounded to the nearest whole value, and an exact half rounds to the even value. Therefore, this fee may be rounded down to zero if the payment is very small.
- `fixCleanup3_5_0`: the amount that the sender pays is rounded up, and the amount that a partial payment delivers is rounded down ([XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)).

Issuers should make sure that their MPT's `AssetScale` is large enough to properly accommodate expected fee values.

##### 3.1.2.7. `PreviousTxnID`

Identifies the transaction ID of the transaction that most recently modified this object.

##### 3.1.2.8. `PreviousTxnLgrSeq`

The sequence of the ledger that contains the transaction that most recently modified this object.

##### 3.1.2.9. `OwnerNode`

Identifies the page in the owner's directory where this item is referenced.

##### 3.1.2.10. `Sequence`

A 32-bit unsigned integer that is used to ensure issuances from a given sender may only ever exist once, even if an
issuance is later deleted. Whenever a new issuance is created, this value must match the account's current Sequence
number.

[Tickets](https://xrpl.org/tickets.html) make some exceptions to these rules so that it is possible to send transactions
out of the normal order. Tickets represent sequence numbers reserved for later use; a transaction can use a Ticket
instead of a normal account Sequence number.

Whenever a transaction to create an MPT is included in a ledger, it uses up a sequence number (or Ticket) regardless of
whether the transaction executed successfully or failed with a [tec-class error code](https://xrpl.org/tec-codes.html).
Other transaction failures don't get included in ledgers, so they don't change the sender's sequence number (or have any
other effects).

It is possible for multiple unconfirmed MPT-creation transactions to have the same `Issuer` and sequence number. Such
transactions are mutually exclusive, and at most one of them can be included in a validated ledger (Any others
ultimately have no effect.)

#### 3.1.3. Flags

A set of flags indicating properties or other options associated with this **`MPTokenIssuance`** object. The type specific flags are:

| Flag Name           | Flag Value | Description                                                                                                                                                                                                                               |
| ------------------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfMPTLocked`      | `0x0001`   | If set, indicates that all balances are locked.                                                                                                                                                                                           |
| `lsfMPTCanLock`     | `0x0002`   | If set, indicates that the issuer can lock an individual balance or all balances of this MPT. If not set, the MPT cannot be locked in any way.                                                                                            |
| `lsfMPTRequireAuth` | `0x0004`   | If set, indicates that _individual_ holders must be authorized. This enables issuers to limit who can hold their assets.                                                                                                                  |
| `lsfMPTCanEscrow`   | `0x0008`   | If set, indicates that _individual_ holders can place their balances into an escrow.                                                                                                                                                      |
| `lsfMPTCanTrade`    | `0x0010`   | If set, indicates that _individual_ holders can trade their balances using the XRP Ledger DEX or AMM.                                                                                                                                     |
| `lsfMPTCanTransfer` | `0x0020`   | If set, indicates that tokens held by non-issuers may be transferred to other accounts. If not set, indicates that tokens held by non-issuers may not be transferred except back to the issuer; this enables use-cases like store credit. |
| `lsfMPTCanClawback` | `0x0040`   | If set, indicates that the issuer may use the `Clawback` transaction to clawback value from _individual_ holders.                                                                                                                         |

The `ConfidentialTransfer` amendment adds `lsfMPTCanHoldConfidentialBalance` (`0x0080`) ([XLS-33.6](./33.6-confidential-transfer/README.md)). The `lsfMPTCanEscrow` flag has an effect only under the `TokenEscrow` amendment ([XLS-33.1](./33.1-token-escrow/README.md)). The `lsfMPTCanTrade` flag has no effect on the transactions in this specification, because no enabled amendment lets an MPT trade on the DEX or AMM.

- `MPTokensV1`: except for `lsfMPTLocked`, which can be mutated via the **`MPTokenIssuanceSet`** transaction, these flags are **immutable** and can only be set once, at issuance creation, using the **`MPTokenIssuanceCreate`** transaction.
- `DynamicMPT`: the issuer can also set, but never clear, the other flags with `MPTokenIssuanceSet`, unless `ImmutableFlags` prevents it ([XLS-33.5](./33.5-dynamic-mpt/README.md)).

#### 3.1.4. Ownership

**Owner:** `Issuer`

**Directory Registration:** **`MPTokenIssuance`** objects are stored in the ledger and tracked in an [Owner Directory](https://xrpl.org/directorynode.html) owned by the issuer. See [Appendix C](#appendix-c-mptokenissuance-directory-lookup) for how an issuance is found in and added to that directory.

Any account may issue any number of Multi-Purpose Tokens.

#### 3.1.5. Reserves

**Reserve Requirement:** Standard

Each **`MPTokenIssuance`** costs an incremental reserve to the owner account. `MPTokenIssuanceCreate` fails with `tecINSUFFICIENT_RESERVE` if the issuer cannot pay it. Under `Sponsor`, with a reserve sponsor, the check is on the sponsor: the balance of the sponsor must cover the reserve of the sponsor for one more entry, and if a `Sponsorship` exists between the sponsor and the creator, it must have enough `RemainingOwnerCount`. The reserve of the creator is not checked ([XLS-68 §3.6.3.3](../XLS-0068-sponsored-fees-and-reserves/README.md#3633-reserve-sponsorship-failures)).

#### 3.1.6. Deletion

**Deletion Transactions:** `MPTokenIssuanceDestroy`

**Deletion Conditions:**

1. The **`OutstandingAmount`** is equal to 0.
2. `TokenEscrow`: `LockedAmount` is absent or 0 ([XLS-33.1](./33.1-token-escrow/README.md)).

**Account Deletion Blocker:** Yes. Accounts that have `MPTokenIssuance`s may not be deleted. These accounts will need to destroy each of their `MPTokenIssuances` using `MPTokenIssuanceDestroy` first before being able to delete their account.

#### 3.1.7. Freeze/Lock

**Lock Support:** Yes, if the issuance has `lsfMPTCanLock` set.

An issuer can lock an individual balance of an MPT, or the entire MPT, with the `MPTokenIssuanceSet` transaction (see [State Changes](#355-state-changes)). To lock an individual balance, the issuer indicates the MPT and the holder account that they wish to lock and sets the `tfMPTLock` flag. To lock the entire MPT, the holder account is not specified. Issuers can unlock by submitting another `MPTokenIssuanceSet` transaction with the `tfMPTUnlock` flag set.

Locking an entire MPT without locking other assets issued by an issuer is a new feature of MPTs.

#### 3.1.8. Invariants

These invariants are checked after each transaction:

1. `OutstandingAmount` is not greater than `MaximumAmount`, or `0x7FFF'FFFF'FFFF'FFFF` if `MaximumAmount` is absent.
2. For each MPT, the change in `OutstandingAmount` is equal to the sum of the changes in `MPTAmount` of all `MPToken` entries for that MPT. Under `TokenEscrow`, the sum also includes the changes in `LockedAmount`. Under `ConfidentialTransfer`, this invariant, invariant 1 and the `MPTAmount + LockedAmount` limit of invariant 8 do not apply to the confidential MPT transaction types, which use the rules in [XLS-96 §3.4.9](../XLS-0096-confidential-mpt/README.md#349-invariants) instead ([XLS-33.6](./33.6-confidential-transfer/README.md)).
3. A successful `MPTokenIssuanceCreate` creates exactly one `MPTokenIssuance` and deletes none.
4. A successful `MPTokenIssuanceDestroy` deletes exactly one `MPTokenIssuance` and creates none.
5. A successful `MPTokenAuthorize` creates and deletes no `MPTokenIssuance`.
6. A successful transaction of another type creates and deletes no `MPTokenIssuance`, unless a later amendment allows it (for example `VaultCreate` and `VaultDelete`, [XLS-65 §3.2.5](../XLS-0065-single-asset-vault/README.md#325-state-changes) and [§3.4.4](../XLS-0065-single-asset-vault/README.md#344-state-changes)).
7. A failed transaction creates and deletes no `MPTokenIssuance`.
8. The `OutstandingAmount` of each `MPTokenIssuance` and the `MPTAmount` of each `MPToken` is not greater than `0x7FFF'FFFF'FFFF'FFFF`. Under `TokenEscrow`, the same limit applies to `LockedAmount`, and the `LockedAmount` of an `MPTokenIssuance` is not greater than its `OutstandingAmount`. The sum `MPTAmount + LockedAmount` of an `MPToken` is not greater than the same limit. The other limits are checked for every transaction, also a failed one. The sum limit is checked for a successful transaction, and for a failed transaction only under `fixCleanup3_4_0`. A violation of the sum limit fails the transaction only under `fixCleanup3_4_0` or `MPTokensV2`, as for invariants 1 and 2.

Invariants 1 and 2 fail the transaction under these amendments:

- `fixCleanup3_4_0`: they are also checked for a failed transaction, and a violation fails the transaction ([XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md)).
- `MPTokensV2`: a violation fails the transaction ([XLS-33.9](./33.9-mptokens-v2/README.md)).

A violation of invariants 3 to 7 always fails the transaction. A violation of invariant 8 other than the sum limit always fails the transaction, except as follows. Before `fixCleanup3_1_3`, each `MPTokenIssuance` that has a `LockedAmount` resets the result of invariant 8 to its own check that `LockedAmount` is not greater than `OutstandingAmount`. This discards the limit checks on the same entry and any violation found for an entry before it.

`fixCleanup3_5_0` adds invariant 9: no transaction clears a flag of an existing `MPTokenIssuance` other than `lsfMPTLocked` ([XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)).

#### 3.1.9. RPC Name

**RPC Type Name:** `mpt_issuance`

The `type` field of the `account_objects` or `ledger_data` command can filter results by this value.

A `mpt_issuance_id` field is provided in JSON `MPTokenIssuance` objects (not available for binary). Every API that returns an `MPTokenIssuance` in JSON has it, for example `account_objects`, `ledger_data` and `ledger_entry`.

With `deletion_blockers_only`, `account_objects` returns `MPTokenIssuance` entries, because they block account deletion.

Example of an `account_objects` response:

```json
{
  "result": {
    "account": "rBT9cUqK6UvpvZhPFNQ2qpUTin8rDokBeL",
    "account_objects": [
      {
        "AssetScale": 2,
        "Flags": 64,
        "Issuer": "rBT9cUqK6UvpvZhPFNQ2qpUTin8rDokBeL",
        "LedgerEntryType": "MPTokenIssuance",
        "OutstandingAmount": "50",
        "OwnerNode": "0",
        "PreviousTxnID": "BDC5ECA6B115C74BF4DA83E36325A2F55DF9E2C968A5CC15EB4D009D87D5C7CA",
        "PreviousTxnLgrSeq": 308,
        "Sequence": 303,
        "index": "75EC6F2939ED6C5798A5F369A0221BC4F6DDC50F8614ECF72E3B976351057A63",
        "mpt_issuance_id": "0000012F72A341F09A988CDAEA4FF5BE31F25B402C550ABE"
      }
    ],
    "ledger_current_index": 309,
    "status": "success",
    "validated": false
  }
}
```

#### 3.1.10. Example JSON

```json
{
  "LedgerEntryType": "MPTokenIssuance",
  "Flags": 96,
  "Issuer": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
  "Sequence": 303,
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "OutstandingAmount": "5",
  "TransferFee": 50000,
  "MPTokenMetadata": "464F4F",
  "OwnerNode": "74",
  "PreviousTxnID": "BDC5ECA6B115C74BF4DA83E36325A2F55DF9E2C968A5CC15EB4D009D87D5C7CA",
  "PreviousTxnLgrSeq": 308
}
```

### 3.2. Ledger Entry: `MPToken`

The **`MPToken`** object represents an amount of a token held by an account that is **not** the token issuer. MPTs are
acquired via ordinary Payment or DEX transactions, and can optionally be redeemed or exchanged using these same types of
transactions.

#### 3.2.1. Object Identifier

**Key Space:** `0x0074`

**ID Calculation Algorithm:** The Key of an MPToken object is computed using the SHA512-Half of the following values, concatenated in order:

- The `MPToken` space key (0x0074).
- The 256-bit key of the `MPTokenIssuance` object of the issuance being held (see [Object Identifier](#311-object-identifier)). This is not the 192-bit `MPTokenIssuanceID`.
- The `AccountID` of the token holder.

#### 3.2.2. Fields

A **`MPToken`** object can have the following fields.

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                       |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `0x007F`      | Identifies this as a `MPToken` object.                                                            |
| Account           | Yes      | Yes      | ACCOUNT       | N/A           | The owner of the `MPToken`.                                                                       |
| MPTokenIssuanceID | Yes      | Yes      | UINT192       | N/A           | The `MPTokenIssuance` identifier.                                                                 |
| MPTAmount         | No       | No       | UINT64        | `0`           | The amount of tokens currently held by the owner.                                                 |
| Flags             | No       | Yes      | UINT32        | `0`           | Flags for this `MPToken`. See [Flags](#323-flags).                                                |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | Identifies the transaction that most recently modified this object.                               |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | The sequence of the ledger that contains the transaction that most recently modified this object. |
| OwnerNode         | No       | Yes      | UINT64        | N/A           | Identifies the page in the owner's directory where this item is referenced.                       |

`Account` and `MPTokenIssuanceID` are inputs to the object key (see [Object Identifier](#321-object-identifier)).

Later amendments add these fields. Each one is specified in the linked XLS:

| Field Name                                                                                                                                                          | Amendment                            | Specified in                                                                                                                                  |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `LockedAmount`                                                                                                                                                      | `TokenEscrow`                        | [XLS-33.1](./33.1-token-escrow/README.md), [XLS-85 §2.2.2](../XLS-0085-token-escrow/README.md#222-fields)                                     |
| `ConfidentialBalanceInbox`, `ConfidentialBalanceSpending`, `ConfidentialBalanceVersion`, `IssuerEncryptedBalance`, `AuditorEncryptedBalance`, `HolderEncryptionKey` | `ConfidentialTransfer`               | [XLS-33.6](./33.6-confidential-transfer/README.md), [XLS-96 §3.5.2](../XLS-0096-confidential-mpt/README.md#352-fields)                        |
| `IssuerKeyMirrorEpoch`, `AuditorKeyMirrorEpoch`, `IssuerMirrorEncryptionKey`, `RecoveryKey`                                                                         | `ConfidentialMPTKeyRotation` (Draft) | [XLS-33.10](./33.10-confidential-mpt-key-rotation/README.md), [XLS-99 §3.4.2](../XLS-0099-confidential-mpt-key-rotation/README.md#342-fields) |
| `Sponsor`                                                                                                                                                           | `Sponsor`                            | [XLS-68 §3.2.1](../XLS-0068-sponsored-fees-and-reserves/README.md#321-fields). Set only if a sponsor pays the reserve.                        |

##### 3.2.2.1. `LedgerEntryType`

The value 0x007F, mapped to the string `MPToken`, indicates that this object describes an individual account's holding of a MPT.

##### 3.2.2.2. `Account`

The owner of the `MPToken`.

##### 3.2.2.3. `MPTokenIssuanceID`

The `MPTokenIssuance` identifier.

##### 3.2.2.4. `MPTAmount`

An unsigned 64-bit number that specifies a positive amount of tokens currently held by the owner. This value can be
stored on ledger as a `default` type so that when its value is 0, it takes up less space on ledger. The maximum value of
this field is `0x7FFF'FFFF'FFFF'FFFF`, because the sum of all `MPTAmount` values of an MPT is not greater than its
`OutstandingAmount`. The sum is equal to `OutstandingAmount` when no tokens are escrowed (`LockedAmount`) and none are held as confidential balances.

##### 3.2.2.5. `PreviousTxnID`

Identifies the transaction ID of the transaction that most recently modified this object.

##### 3.2.2.6. `PreviousTxnLgrSeq`

The sequence of the ledger that contains the transaction that most recently modified this object.

##### 3.2.2.7. `OwnerNode`

Identifies the page in the owner's directory where this item is referenced.

#### 3.2.3. Flags

A set of flags indicating properties or other options associated with this **`MPToken`** object. The type specific flags are:

| Flag Name          | Flag Value | Description                                                                                                                                                                                                                                                                      |
| ------------------ | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfMPTLocked`     | `0x0001`   | If set, indicates that the MPT owned by this account is currently locked. The holder cannot send it to or receive it from another holder. Payments to and from the issuer, and `Clawback`, are still allowed.                                                                    |
| `lsfMPTAuthorized` | `0x0002`   | (Only applicable for allow-listing) If set, indicates that the issuer has authorized the holder for the MPT. This flag can be set using a `MPTokenAuthorize` transaction; it can also be "un-set" using a `MPTokenAuthorize` transaction specifying the `tfMPTUnauthorize` flag. |

`MPTokensV2` adds the `lsfMPTAMM` flag (`0x0004`). `AMMCreate` sets it on the `MPToken` of the AMM account ([XLS-33.9](./33.9-mptokens-v2/README.md)).

#### 3.2.4. Ownership

**Owner:** `Account`

**Directory Registration:** The `MPToken` is referenced in the owner directory of `Account`, on the page that `OwnerNode` identifies.

#### 3.2.5. Reserves

**Reserve Requirement:** Standard

Each **`MPToken`** costs an incremental reserve to the owner account. As for trust lines, the reserve is not checked when the effective owner count of the holder is less than two. The effective owner count is `OwnerCount` minus `SponsoredOwnerCount` plus `SponsoringOwnerCount` ([XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation)). `MPTokenAuthorize` fails with `tecINSUFFICIENT_RESERVE` if the effective owner count of the holder is two or more and the holder cannot pay the reserve. Under `Sponsor`, a sponsored `MPToken` always needs the reserve ([XLS-68 §3.14.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3142-reserve-carve-outs)).

#### 3.2.6. Deletion

**Deletion Transactions:** `MPTokenAuthorize` with the `tfMPTUnauthorize` flag set, submitted by the holder.

**Deletion Conditions:**

1. The `MPToken` has a zero `MPTAmount`.
2. `TokenEscrow`: `LockedAmount` is absent or 0 ([XLS-33.1](./33.1-token-escrow/README.md)).
3. The `MPToken` is not locked (`lsfMPTLocked`). This condition depends on the amendment:
   - `MPTokensV1`: not checked.
   - `SingleAssetVault`: checked ([XLS-33.3](./33.3-single-asset-vault/README.md)).
   - `fixCleanup3_4_0`: checked only if the `MPTokenIssuance` exists ([XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md)).
4. `ConfidentialTransfer`: the `MPToken` has neither `ConfidentialBalanceInbox` nor `ConfidentialBalanceSpending`, also if the encrypted balance is 0, while the issuance has a non-zero `ConfidentialOutstandingAmount` ([XLS-33.6](./33.6-confidential-transfer/README.md)).

Destroying an `MPTokenIssuance` does not remove associated `MPToken` objects from accounts that have held a
deleted token. These can instead be removed using an `MPTokenAuthorize` transaction.

**Account Deletion Blocker:** Yes. An account that owns an `MPToken` cannot be deleted. The holder must delete each `MPToken` with `MPTokenAuthorize` first.

#### 3.2.7. Invariants

These invariants are checked after each transaction:

1. A successful transaction creates no `MPToken` for the issuer of its MPT. Under `SingleAssetVault` or `LendingProtocol`, a violation fails the transaction ([XLS-33.3](./33.3-single-asset-vault/README.md)).
2. A successful `MPTokenAuthorize` submitted by the issuer (with `Holder`) creates and deletes no `MPToken`.
3. A successful `MPTokenAuthorize` submitted by a holder (without `Holder`) creates or deletes exactly one `MPToken`.
4. If a transaction moves an MPT from one holder to another, each holder whose balance changes is not locked and is authorized, and the issuance has `lsfMPTCanTransfer` set. A _pseudo-account_ is always authorized. With `fixCleanup3_4_0`, the locked check does not apply to the `LoanBroker` and `Vault` pseudo-accounts in a `LoanManage` default, for the `Vault` asset only ([XLS-66.5 §3.1.3](../XLS-0066-lending-protocol/66.5-fix-cleanup-3_4_0/README.md#313-invariants)). If the `MPTokenIssuance` does not exist, no `MPTAmount` of that MPT changes. A transaction that has the override-freeze privilege is not checked. No transaction in this specification has that privilege. A holder is locked when the issuance is locked, when the holder's `MPToken` is locked, or, for the shares of a Vault, when the underlying asset is frozen for the holder. The `lsfMPTCanTransfer` check does not apply to `AMMWithdraw`. With `fixCleanup3_2_0`, it also does not apply to `VaultWithdraw`, `LoanBrokerCoverWithdraw` and `LoanPay`. With `fixCleanup3_5_0`, it also does not apply to `LoanBrokerDelete`, and, if `fixCleanup3_4_0` is also enabled, to the MPT asset of a Loan default. In `AMMCreate`, `AMMDeposit`, `OfferCreate` and a `Payment` whose `SendMax` is in a different asset than `Amount`, the issuance must also have `lsfMPTCanTrade` set.
5. A successful `Payment` deletes no `MPToken`. A successful `MPTokenIssuanceSet`, `Clawback` or `AccountDelete` creates and deletes no `MPToken`. A failed transaction creates and deletes no `MPToken`.
6. A successful `Clawback` changes at most one `MPToken`. A failed `Clawback` changes no `MPToken`.
7. A successful `Payment`, `OfferCreate`, `CheckCash` or `AMMCreate` can create `MPToken`s and deletes none (`CheckCash` creates at most one, `AMMCreate` at most two). A successful `EscrowFinish` can create an `MPToken` for the destination. With `SingleAssetVault` or `LendingProtocol`, it creates no `MPToken` for the issuer and creates and deletes no `MPTokenIssuance`. With `LendingProtocol`, it also creates or deletes at most one `MPToken` in total ([XLS-85 §2.2.6](../XLS-0085-token-escrow/README.md#226-invariants)). A successful `AMMDelete` deletes at most two `MPToken`s and creates none. A successful `VaultClawback` deletes at most one `MPToken` and creates none. The AMM, Vault and Lending Protocol transactions that authorize MPTs have their own limits in their specifications.
8. `ConfidentialTransfer`: a successful transaction deletes no `MPToken` that has `ConfidentialBalanceInbox`, `ConfidentialBalanceSpending`, `IssuerEncryptedBalance` or `AuditorEncryptedBalance`, while the issuance has a `ConfidentialOutstandingAmount` greater than 0. Before `fixCleanup3_5_0`, the same applies to an `MPToken` whose `MPTAmount` was greater than 0 at the start of the transaction ([XLS-33.6](./33.6-confidential-transfer/README.md), [XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)).

Invariant 4 fails the transaction under these amendments:

- `fixCleanup3_4_0`: a violation fails the transaction. Also, a failed transaction must not delete an `MPToken` or change an `MPTAmount` ([XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md)).
- `MPTokensV2`: a violation fails the transaction ([XLS-33.9](./33.9-mptokens-v2/README.md)).

A violation of invariants 2, 3, 5, 6, 7 and 8 always fails the transaction.

`fixCleanup3_5_0` adds invariant 9, which also always fails the transaction: no `MPToken` is deleted with a non-zero `MPTAmount`. The `MPTAmount` is checked when the entry is deleted, not at the start of the transaction ([XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)). Later amendments relax invariant 4 for the MPTs that their own transactions move, for example `VaultWithdraw` ([XLS-65.2 §3.5.1](../XLS-0065-single-asset-vault/65.2-fix-cleanup-3_2_0/README.md#351-failure-conditions)).

#### 3.2.8. RPC Name

**RPC Type Name:** `mptoken`

The `type` field of the `account_objects` or `ledger_data` command can filter results by this value. With `deletion_blockers_only`, `account_objects` returns `MPToken` entries, because they block account deletion.

#### 3.2.9. Example JSON

```json
{
  "LedgerEntryType": "MPToken",
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Flags": 0,
  "MPTAmount": "100000000",
  "OwnerNode": "0",
  "PreviousTxnID": "BDC5ECA6B115C74BF4DA83E36325A2F55DF9E2C968A5CC15EB4D009D87D5C7CA",
  "PreviousTxnLgrSeq": 308
}
```

### 3.3. Transaction: `MPTokenIssuanceCreate`

The **`MPTokenIssuanceCreate`** transaction creates a **`MPTokenIssuance`** object and adds it to the relevant directory node of the creator account. This transaction is the only opportunity an `issuer` has to specify any token fields that are defined as immutable (e.g., MPT Flags).

#### 3.3.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value           | Description                                                                                          |
| --------------- | -------- | --------- | ------------- | ----------------------- | ---------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `MPTokenIssuanceCreate` | Indicates the new transaction type **`MPTokenIssuanceCreate`**. The integer value is `54`.           |
| Flags           | No       | number    | UINT32        | `0`                     | Specifies the flags for this transaction. See [Flags](#332-flags).                                   |
| AssetScale      | No       | number    | UINT8         | `0`                     | The difference, in orders of magnitude, between a standard unit and a corresponding fractional unit. |
| TransferFee     | No       | number    | UINT16        | `0`                     | The fee to charged by the issuer for secondary sales of the Token.                                   |
| MaximumAmount   | No       | string    | UINT64        | `0x7FFF'FFFF'FFFF'FFFF` | The maximum number of this token's units that should ever be issued.                                 |
| MPTokenMetadata | No       | string    | BLOB          | N/A                     | Arbitrary metadata about this issuance, in hex format. The limit for this field is 1024 bytes.       |

`ReferenceHolding` is not a field of this transaction. A transaction that has it is invalid. Only `VaultCreate` sets it on an issuance.

`PermissionedDomains` and `SingleAssetVault` together add the optional `DomainID` field ([XLS-33.4](./33.4-permissioned-domains/README.md)). `DynamicMPT` adds the optional `ImmutableFlags` field ([XLS-33.5](./33.5-dynamic-mpt/README.md)).

##### 3.3.1.1. `AssetScale`

An asset scale is the difference, in orders of magnitude, between a standard unit and a corresponding fractional unit. More formally, the asset scale is a non-negative integer (0, 1, 2, …) such that one fractional unit (one MPT unit) equals 10^(-scale) of a standard unit. If the fractional unit equals the standard unit, then the asset scale is 0. Note that this value is optional, and will default to `0` if not supplied.

##### 3.3.1.2. `TransferFee`

The value specifies the fee to charged by the issuer for secondary sales of the Token, if such sales are allowed. Valid values for this field are between 0 and 50,000 inclusive, allowing transfer rates of between 0.000% and 50.000% in increments of 0.001. The default value is 0 if this field is not specified.

A non-zero value MUST NOT be present if the `tfMPTCanTransfer` flag is not set.

##### 3.3.1.3. `MaximumAmount`

The maximum number of this token's units that should ever be issued. This field is optional. If present, it must be
between 1 and `0x7FFF'FFFF'FFFF'FFFF` inclusive. If omitted, the `MPTokenIssuance` has no `MaximumAmount` field, which
is interpreted at runtime as the current maximum allowed value (currently `0x7FFF'FFFF'FFFF'FFFF`).

Note that the maximum allowed value may increase in the future, so callers should specify a custom value if a specific
limit is required.

#### 3.3.2. Flags

In addition to the universal transaction flags that are applicable to all transactions (e.g., `tfFullyCanonicalSig`), the following transaction-specific flags are defined and used to set the appropriate fields in the Fungible Token:

| Flag Name          | Flag Value | Description                                                                                                                   |
| ------------------ | ---------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `tfMPTCanLock`     | `0x0002`   | If set, indicates that the MPT can be locked both individually and globally. If not set, the MPT cannot be locked in any way. |
| `tfMPTRequireAuth` | `0x0004`   | If set, indicates that _individual_ holders must be authorized. This enables issuers to limit who can hold their assets.      |
| `tfMPTCanEscrow`   | `0x0008`   | If set, indicates that _individual_ holders can place their balances into an escrow.                                          |
| `tfMPTCanTrade`    | `0x0010`   | If set, indicates that _individual_ holders can trade their balances using the XRP Ledger DEX.                                |
| `tfMPTCanTransfer` | `0x0020`   | If set, indicates that tokens may be transferred to other accounts that are not the issuer.                                   |
| `tfMPTCanClawback` | `0x0040`   | If set, indicates that the issuer may use the `Clawback` transaction to clawback value from _individual_ holders.             |

Each flag sets the `lsf` flag of the same name and value on the new `MPTokenIssuance`. There is no flag that sets `lsfMPTLocked`. The `ConfidentialTransfer` amendment adds `tfMPTCanHoldConfidentialBalance` (`0x0080`) ([XLS-33.6](./33.6-confidential-transfer/README.md)).

#### 3.3.3. Transaction Fee

The fee for this transaction is the standard transaction fee.

#### 3.3.4. Failure Conditions

##### 3.3.4.1. Data Verification

1. `MPTokensV1` is not enabled. (`temDISABLED`)
2. `Flags` has a bit set that is not a universal flag and is not in [Flags](#332-flags). (`temINVALID_FLAG`) The `tfMPTCanHoldConfidentialBalance` flag passes this check and fails with `temDISABLED` without `ConfidentialTransfer`.
3. `TransferFee` is greater than 50,000. (`temBAD_TRANSFER_FEE`)
4. `TransferFee` is greater than 0 and the `tfMPTCanTransfer` flag is not set. (`temMALFORMED`)
5. `MPTokenMetadata` is present and is empty or longer than 1024 bytes. (`temMALFORMED`)
6. `MaximumAmount` is present and is 0. (`temMALFORMED`)
7. `MaximumAmount` is greater than the maximum allowed value, `0x7FFF'FFFF'FFFF'FFFF`. (`temMALFORMED`)

[XLS-33.4](./33.4-permissioned-domains/README.md), [XLS-33.5](./33.5-dynamic-mpt/README.md) and [XLS-33.6](./33.6-confidential-transfer/README.md) add the checks for `DomainID`, `ImmutableFlags` and `tfMPTCanHoldConfidentialBalance`.

##### 3.3.4.2. Protocol-Level Failures

1. The account cannot pay the reserve for one more owned entry. Under `Sponsor`, with a reserve sponsor, the sponsor cannot pay it, or a `Sponsorship` exists and has not enough `RemainingOwnerCount`, and the reserve of the account is not checked ([XLS-68 §3.6.3.3](../XLS-0068-sponsored-fees-and-reserves/README.md#3633-reserve-sponsorship-failures)). (`tecINSUFFICIENT_RESERVE`)
2. The owner directory of the account cannot take another entry. (`tecDIR_FULL`)

#### 3.3.5. State Changes

**On Success (`tesSUCCESS`):**

1. A new `MPTokenIssuance` object is created and added to the owner directory of the creator account. `Issuer` is the account, `Sequence` is the sequence number or ticket of the transaction, and `OutstandingAmount` is 0. `Flags` is the transaction `Flags` without the universal flags. `AssetScale`, `TransferFee`, `MaximumAmount` and `MPTokenMetadata` are copied from the transaction, if present.
2. The newly created token is owned by the account (the creator account) which executed the transaction. The `OwnerCount` of the account increases by one. Under `Sponsor`, with a reserve sponsor, the entry has a `Sponsor` field and the owner and sponsor counters change ([XLS-68 §3.6.4.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes)).

#### 3.3.6. Metadata Fields

`MPTokenIssuanceID` is an identifier that allows user to specify a `MPTokenIssuance` in RPCs. Therefore, a synthetically parsed `mpt_issuance_id` field is added into API responses to avoid the need for client-side parsing of the `MPTokenIssuanceID`.

| Field Name      | Validated | Always Present? | Type   | Description                                                                                                                                                                                                          |
| --------------- | --------- | --------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| mpt_issuance_id | No        | Conditional     | string | Provided in JSON transaction metadata (not available for binary) for all successful `MPTokenIssuanceCreate` transactions. The following APIs are impacted: `tx`, `account_tx`, `subscribe`, `ledger` and `simulate`. |

Example of a `tx` response (`AffectedNodes` is empty to make the example shorter):

```json
{
  "result": {
    "Account": "rBT9cUqK6UvpvZhPFNQ2qpUTin8rDokBeL",
    "AssetScale": 2,
    "Fee": "10",
    "Flags": 64,
    "Sequence": 303,
    "SigningPubKey": "ED39955DEA2D083C6CBE459951A0A84DB337925389ACA057645EE6E6BA99D4B2AE",
    "TransactionType": "MPTokenIssuanceCreate",
    "TxnSignature": "80D7B7409980BE9854F7217BB8E836C8A2A191E766F24B5EF2EA7609E1420AABE6A1FDB3038468679081A45563B4D0B49C08F4F70F64E41B578F288A208E4206",
    "ctid": "C000013100000000",
    "date": 760643692,
    "hash": "E563D7942E3E4A79AD73EC12E9E4C44B7C9950DF7BF5FDB75FAD0F5CE0554DB3",
    "inLedger": 305,
    "ledger_index": 305,
    "meta": {
      "AffectedNodes": [],
      "TransactionIndex": 0,
      "TransactionResult": "tesSUCCESS",
      "mpt_issuance_id": "0000012F72A341F09A988CDAEA4FF5BE31F25B402C550ABE"
    },
    "status": "success",
    "validated": true
  }
}
```

#### 3.3.7. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "Flags": 66,
  "MPTokenMetadata": "464F4F",
  "Fee": "10"
}
```

In this example, `AssetScale` 2 divides one standard unit into 100 MPT units, `MaximumAmount` is 100,000,000 units, `Flags` 66 is `tfMPTCanLock` and `tfMPTCanClawback`, and `MPTokenMetadata` is `FOO` in hex.

This transaction assumes that the issuer of the token is the signer of the transaction.

### 3.4. Transaction: `MPTokenIssuanceDestroy`

The **`MPTokenIssuanceDestroy`** transaction is used to remove an **`MPTokenIssuance`** object from the directory node
in which it is being held, effectively removing the token issuance from the ledger (i.e., "destroying" it).

#### 3.4.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value            | Description                                                                                 |
| ----------------- | -------- | --------- | ------------- | ------------------------ | ------------------------------------------------------------------------------------------- |
| TransactionType   | Yes      | string    | UINT16        | `MPTokenIssuanceDestroy` | Indicates the new transaction type **`MPTokenIssuanceDestroy`**. The integer value is `55`. |
| MPTokenIssuanceID | Yes      | string    | UINT192       | N/A                      | Identifies the **`MPTokenIssuance`** object to be removed by the transaction.               |

#### 3.4.2. Transaction Fee

The fee for this transaction is the standard transaction fee.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

1. `MPTokensV1` is not enabled. (`temDISABLED`)
2. `Flags` has a bit set that is not a universal flag. (`temINVALID_FLAG`)

##### 3.4.3.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The account is not the `Issuer` of the `MPTokenIssuance`. (`tecNO_PERMISSION`)
3. The `OutstandingAmount` of the `MPTokenIssuance` is not 0. (`tecHAS_OBLIGATIONS`)
4. `TokenEscrow`: the `LockedAmount` of the `MPTokenIssuance` is not 0 ([XLS-33.1](./33.1-token-escrow/README.md)). (`tecHAS_OBLIGATIONS`)

#### 3.4.4. State Changes

**On Success (`tesSUCCESS`):**

1. The corresponding **`MPTokenIssuance`** is removed from the ledger and from the owner directory of the issuer.
2. The `OwnerCount` of the issuer decreases by one. Under `Sponsor`, the sponsor of the entry is released ([XLS-68 §3.6.4.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes) item 8).
3. Associated `MPToken` objects are not removed (see [Deletion](#326-deletion)).

#### 3.4.5. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceDestroy",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E"
}
```

### 3.5. Transaction: `MPTokenIssuanceSet`

The **`MPTokenIssuanceSet`** transaction locks or unlocks the balance of one holder, or all balances of an MPT.

#### 3.5.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value        | Description                                                                                                                            |
| ----------------- | -------- | --------- | ------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType   | Yes      | string    | UINT16        | `MPTokenIssuanceSet` | Indicates the new transaction type **`MPTokenIssuanceSet`**. The integer value is `56`.                                                |
| MPTokenIssuanceID | Yes      | string    | UINT192       | N/A                  | The `MPTokenIssuance` identifier.                                                                                                      |
| Holder            | No       | string    | ACCOUNT       | N/A                  | An optional XRPL Address of an individual token holder balance to lock/unlock. If omitted, this transaction applies to the entire MPT. |
| Flags             | No       | number    | UINT32        | `0`                  | Specifies the flags for this transaction. See [Flags](#352-flags).                                                                     |

Later amendments add these optional fields: `DomainID` under `PermissionedDomains` and `SingleAssetVault` ([XLS-33.4](./33.4-permissioned-domains/README.md)); `MPTokenMetadata`, `TransferFee` and `ImmutableFlags` under `DynamicMPT` ([XLS-33.5](./33.5-dynamic-mpt/README.md)); and `IssuerEncryptionKey` and `AuditorEncryptionKey` under `ConfidentialTransfer` ([XLS-33.6](./33.6-confidential-transfer/README.md)).

#### 3.5.2. Flags

Transactions of the `MPTokenIssuanceSet` type support additional values in the Flags field, as follows:

| Flag Name     | Flag Value | Description                                                                                        |
| ------------- | ---------- | -------------------------------------------------------------------------------------------------- |
| `tfMPTLock`   | `0x0001`   | If set, locks the balance of `Holder`, or all MPT balances for this asset if `Holder` is absent.   |
| `tfMPTUnlock` | `0x0002`   | If set, unlocks the balance of `Holder`, or all MPT balances for this asset if `Holder` is absent. |

`DynamicMPT` adds the flags `tfMPTSetCanLock` (`0x0004`) through `tfMPTSetCanClawback` (`0x0080`) ([XLS-33.5](./33.5-dynamic-mpt/README.md)). `ConfidentialTransfer` adds `tfMPTSetCanHoldConfidentialBalance` (`0x0100`), which also needs `DynamicMPT` ([XLS-33.6](./33.6-confidential-transfer/README.md)).

#### 3.5.3. Transaction Fee

The fee for this transaction is the standard transaction fee.

#### 3.5.4. Failure Conditions

##### 3.5.4.1. Data Verification

1. `MPTokensV1` is not enabled. (`temDISABLED`)
2. `Flags` has a bit set that is not a universal flag and is not defined for this transaction. (`temINVALID_FLAG`) The `tfMPTSet*` flags that later amendments add pass this check and fail with `temDISABLED` when their amendment is not enabled (`DynamicMPT`, and `ConfidentialTransfer` for `tfMPTSetCanHoldConfidentialBalance`).
3. Both `tfMPTLock` and `tfMPTUnlock` are set. (`temINVALID_FLAG`)
4. `Holder` is the same as `Account`. (`temMALFORMED`)
5. `SingleAssetVault`, `DynamicMPT` or `ConfidentialTransfer`: `Flags` is 0 (the raw value, so a universal flag such as `tfFullyCanonicalSig` makes the check pass) and none of `DomainID`, `IssuerEncryptionKey`, `AuditorEncryptionKey`, `MPTokenMetadata`, `TransferFee` and `ImmutableFlags` is present. Only the presence of a field counts, so `DomainID` with a value of 0 passes ([XLS-33.3](./33.3-single-asset-vault/README.md)). (`temMALFORMED`)

[XLS-33.4](./33.4-permissioned-domains/README.md), [XLS-33.5](./33.5-dynamic-mpt/README.md) and [XLS-33.6](./33.6-confidential-transfer/README.md) add the checks for the fields and flags they add.

##### 3.5.4.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The `MPTokenIssuance` does not have the `lsfMPTCanLock` flag set. (`tecNO_PERMISSION`) This check depends on the amendment:
   - `MPTokensV1`: the transaction fails for every change.
   - `SingleAssetVault` or `DynamicMPT`: the transaction fails only if `tfMPTLock` or `tfMPTUnlock` is set ([XLS-33.3](./33.3-single-asset-vault/README.md)).
3. The account is not the `Issuer` of the `MPTokenIssuance`. (`tecNO_PERMISSION`)
4. `Holder` is present and its account does not exist. (`tecNO_DST`)
5. `Holder` is present and does not own an `MPToken` for this MPT. (`tecOBJECT_NOT_FOUND`)

A delegate that holds only the granular permission `MPTokenIssuanceLock` (`tfMPTLock` only) or `MPTokenIssuanceUnlock` (`tfMPTUnlock` only) can send this transaction only with the `MPTokenIssuanceID` field and, optionally, the `Holder` field. Otherwise the transaction fails with `terNO_DELEGATE_PERMISSION` ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)).

#### 3.5.5. State Changes

**On Success (`tesSUCCESS`):**

1. With `Holder` and `tfMPTLock`, the balance of that holder is locked (`lsfMPTLocked` on the holder's `MPToken`). With `tfMPTUnlock`, it is unlocked.
2. Without `Holder`, `tfMPTLock` locks all balances of the MPT (`lsfMPTLocked` on the `MPTokenIssuance`), and `tfMPTUnlock` unlocks them.

A lock does not stop a holder from sending the MPT back to the issuer, or the issuer from sending it to a holder (see [Payment](#363-failure-conditions)).

#### 3.5.6. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Holder": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Flags": 1
}
```

### 3.6. Transaction: `Payment`

The existing `Payment` transaction will not have any new top-level fields or flags added. However, we will extend the existing `amount` field to accommodate MPT amounts.

#### 3.6.1. Fields

##### 3.6.1.1. `amount`

Currently, the `amount` field takes one of two forms. The below example indicates an amount of 1 drop of XRP:

```json
{
  "amount": "1"
}
```

The below example indicates an amount of 1 USD issued by the indicated account as an IOU:

```json
{
  "amount": {
    "issuer": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
    "currency": "USD",
    "value": "1"
  }
}
```

The below example indicates an amount of 1 USD issued by the indicated account as an MPT:

```json
{
  "amount": {
    "mpt_issuance_id": "0000012FFD9EE5DA93AC614B4DB94D7E0FCE415CA51BED47",
    "value": "1"
  }
}
```

Note: The `MPTokenIssuanceID` will be used to uniquely identify the MPT during a Payment transaction.

For the binary encoding of an MPT amount, see [Appendix B.2](#b2-stamount-serialization).

#### 3.6.2. Transaction Fee

The fee for this transaction does not change.

#### 3.6.3. Failure Conditions

These conditions apply to a `Payment` whose `Amount` or `SendMax` is an MPT. Under `MPTokensV1`, such a payment is direct: the sender and the destination hold the same MPT, and there are no paths. `MPTokensV2` changes these conditions ([XLS-33.9](./33.9-mptokens-v2/README.md)). A `Payment` that has a `DomainID` also fails under the domain checks of [XLS-81 §3.4.3.2](../XLS-0081-permissioned-dex/README.md#3432-protocol-level-failures), also when `Paths` is absent. The `DomainID` of the issuance ([XLS-33.4](./33.4-permissioned-domains/README.md)) is a separate check.

##### 3.6.3.1. Data Verification

1. `Flags` has a bit set other than a universal flag and `tfPartialPayment`. (`temINVALID_FLAG`)
2. `Amount` is an MPT and `MPTokensV1` is not enabled. (`temDISABLED`)
3. `Paths` is present. (`temMALFORMED`)
4. `SendMax` is present and is not an amount of the same MPT as `Amount`, or `Amount` is not an MPT and `SendMax` is an MPT. (`temMALFORMED`)
5. `Amount` or `SendMax` is not a valid amount. (`temBAD_AMOUNT`)
6. `SendMax` is present and is not greater than 0. (`temBAD_AMOUNT`)
7. `Amount` is not greater than 0. (`temBAD_AMOUNT`)
8. `Destination` is the same as `Account`. (`temREDUNDANT`)
9. `DeliverMin` is present and `tfPartialPayment` is not set. (`temBAD_AMOUNT`)
10. `DeliverMin` is not greater than 0, is not an amount of the same MPT as `Amount`, or is greater than `Amount`. (`temBAD_AMOUNT`)
11. `CredentialIDs` fails a data check of [XLS-70 §3.7.3.1](../XLS-0070-credentials/README.md#3731-data-verification). (`temDISABLED`, `temMALFORMED`) The `temDISABLED` check for the `Credentials` amendment runs before item 1.
12. `Destination` is the zero account. (`temDST_NEEDED`) This check runs after item 5.

##### 3.6.3.2. Protocol-Level Failures

1. The destination account does not exist. (`tecNO_DST`)
2. The destination has `lsfRequireDestTag` set and `DestinationTag` is absent. (`tecDST_TAG_NEEDED`)
3. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
4. The sender is not authorized to hold the MPT. (`tecNO_AUTH`) An account other than the issuer is authorized if it has an `MPToken` for the MPT and, if the `MPTokenIssuance` has `lsfMPTRequireAuth` set, the `MPToken` has `lsfMPTAuthorized` set. Later amendments add other ways to be authorized ([XLS-33.4](./33.4-permissioned-domains/README.md), [XLS-65 §3.8.3.2](../XLS-0065-single-asset-vault/README.md#3832-protocol-level-failures)).
5. The destination is not authorized to hold the MPT, by the same rule. (`tecNO_AUTH`)
6. The MPT does not have `lsfMPTCanTransfer` set, the sender is not the issuer, and the destination is not the issuer (see [MPTokenIssuance Flags](#313-flags)). For the shares of a Vault, the underlying asset must also be transferable, with `fixCleanup3_2_0` and `ReferenceHolding` ([XLS-65 §3.8.3.2](../XLS-0065-single-asset-vault/README.md#3832-protocol-level-failures) item 3.1). (`tecNO_AUTH`)
7. The destination has `lsfDepositAuth` set and has not preauthorized the sender, either directly or through `CredentialIDs`. (`tecNO_PERMISSION`)
8. Neither the sender nor the destination is the issuer, and either the MPT is locked or the `MPToken` of the sender or the destination is locked (see [MPToken Flags](#323-flags)). For the shares of a Vault, the check also fails if the underlying asset is frozen or locked for the sender or the destination ([XLS-65 §3.8.3.2](../XLS-0065-single-asset-vault/README.md#3832-protocol-level-failures) items 3.2 to 3.5 and 4). (`tecLOCKED`)
9. The amount the sender must pay, including the transfer fee, is greater than `SendMax` (or `Amount`, if `SendMax` is absent) and `tfPartialPayment` is not set. (`tecPATH_PARTIAL`) With `fixCleanup3_5_0`, a payment between two holders of an MPT that has a `TransferFee` therefore fails if it has neither `SendMax` nor `tfPartialPayment`. Before that amendment, the cost is rounded to the nearest whole value ([XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)), so such a payment can succeed when the rounded cost is not greater than `Amount`.
10. `DeliverMin` is present and the amount delivered is less than `DeliverMin`. (`tecPATH_PARTIAL`)
11. The sender does not hold enough of the MPT, or the issuer sends an amount that makes `OutstandingAmount` greater than `MaximumAmount`. (`tecPATH_PARTIAL`)
12. `CredentialIDs` fails a check of [XLS-70 §3.7.3.2](../XLS-0070-credentials/README.md#3732-protocol-level-failures). (`tecBAD_CREDENTIALS`, `tecEXPIRED`) The checks for the credentials that do not exist, have another subject or are not accepted run after items 1 and 2 and before item 3. The check for an expired credential runs after items 3 to 6 and before item 7, also when the destination does not have `lsfDepositAuth` set.

`fixCleanup3_5_0` adds a check that a partial payment delivers more than 0 ([XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md)).

A delegate that holds only the `PaymentMint` or `PaymentBurn` granular permission can send an MPT `Payment` only if the issuer is `Account` (`PaymentMint`) or `Destination` (`PaymentBurn`), `Flags` has only universal flags, and the transaction has only the fields `Destination`, `Amount`, `SendMax`, `InvoiceID`, `DestinationTag` and `CredentialIDs`, with `SendMax` in the same asset as `Amount`. Otherwise the transaction fails with `terNO_DELEGATE_PERMISSION` ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)).

#### 3.6.4. State Changes

**On Success (`tesSUCCESS`):**

1. When an issuer pays MPTs to a non-issuer account, the `OutstandingAmount` of the `MPTokenIssuance` increases, and the `MPTAmount` of the destination increases by the same amount.
2. When a non-issuer pays MPTs into the issuing account, the `OutstandingAmount` decreases, and the `MPTAmount` of the sender decreases by the same amount. The payment "redeems" the MPT and removes it from circulation.
3. When neither account is the issuer, the destination's `MPTAmount` increases by the delivered amount, and the sender's `MPTAmount` decreases by the delivered amount plus the transfer fee (see [`TransferFee`](#3126-transferfee)). The issuer redeems the fee, so `OutstandingAmount` decreases by the fee.
4. If `tfPartialPayment` is set and `SendMax` does not cover `Amount` plus the transfer fee, the delivered amount is the amount that `SendMax` pays for after the transfer fee. If `SendMax` is absent, `Amount` is the amount that the sender can pay, so the delivered amount is the amount that `Amount` pays for after the transfer fee. The rounding of this amount depends on the amendment, as described in [`TransferFee`](#3126-transferfee).
5. If the delivered amount is less than `Amount`, the transaction metadata records it in `DeliveredAmount` only under `fixMPTDeliveredAmount` ([XLS-33.2](./33.2-fix-mpt-delivered-amount/README.md)). Under `MPTokensV2`, it records it without that amendment ([XLS-33.9](./33.9-mptokens-v2/README.md)).

#### 3.6.5. Example JSON

```json
{
  "TransactionType": "Payment",
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "Destination": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Amount": {
    "mpt_issuance_id": "0000012FFD9EE5DA93AC614B4DB94D7E0FCE415CA51BED47",
    "value": "100"
  },
  "Fee": "10"
}
```

### 3.7. Transaction: `MPTokenAuthorize`

This transaction enables an account to hold an amount of a particular MPT issuance. If the issuer has set `lsfMPTRequireAuth` (allow-listing) on the `MPTokenIssuance`, then the issuer must submit a
`MPTokenAuthorize` transaction as well in order to give permission to the holder. See [Appendix B.3](#b3-allow-listing) for the flows with and without allow-listing.

#### 3.7.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value      | Description                                                                                                                                                     |
| ----------------- | -------- | --------- | ------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Account           | Yes      | string    | ACCOUNT       | N/A                | This address can indicate either an issuer or a potential holder of a MPT.                                                                                      |
| TransactionType   | Yes      | string    | UINT16        | `MPTokenAuthorize` | Indicates the new transaction type **`MPTokenAuthorize`**. The integer value is `57`.                                                                           |
| MPTokenIssuanceID | Yes      | string    | UINT192       | N/A                | Indicates the ID of the MPT involved.                                                                                                                           |
| Holder            | No       | string    | ACCOUNT       | N/A                | Specifies the holder's address that the issuer wants to authorize. Only used for authorization/allow-listing; should not be present if submitted by the holder. |
| Flags             | No       | number    | UINT32        | `0`                | Specifies the flags for this transaction. See [Flags](#372-flags).                                                                                              |

#### 3.7.2. Flags

Transactions of the `MPTokenAuthorize` type support additional values in the Flags field, as follows:

| Flag Name          | Flag Value | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------ | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `tfMPTUnauthorize` | `0x0001`   | If set and transaction is submitted by a holder, it indicates that the holder no longer wants to hold the `MPToken`, which will be deleted as a result. If the the holder's `MPToken` has non-zero balance while trying to set this flag, the transaction will fail. On the other hand, if set and transaction is submitted by an issuer, it would mean that the issuer wants to unauthorize the holder (only applicable for allow-listing), which would unset the `lsfMPTAuthorized` flag on the `MPToken`. |

#### 3.7.3. Transaction Fee

The fee for this transaction is the standard transaction fee.

#### 3.7.4. Failure Conditions

##### 3.7.4.1. Data Verification

1. `MPTokensV1` is not enabled. (`temDISABLED`)
2. `Flags` has a bit set that is not a universal flag and is not `tfMPTUnauthorize`. (`temINVALID_FLAG`)
3. `Holder` is the same as `Account`. (`temMALFORMED`)

##### 3.7.4.2. Protocol-Level Failures

Submitted by a holder (`Holder` is absent) with `tfMPTUnauthorize`:

1. The account does not own an `MPToken` for this MPT. (`tecOBJECT_NOT_FOUND`)
2. The `MPTAmount` of the `MPToken` is not 0. (`tecHAS_OBLIGATIONS`)
3. `TokenEscrow`: the `LockedAmount` of the `MPToken` is not 0 ([XLS-33.1](./33.1-token-escrow/README.md)). (`tecHAS_OBLIGATIONS`)
4. The `MPToken` is locked (`lsfMPTLocked`). (`tecNO_PERMISSION`) This check depends on the amendment:
   - `MPTokensV1`: not checked.
   - `SingleAssetVault`: checked ([XLS-33.3](./33.3-single-asset-vault/README.md)).
   - `fixCleanup3_4_0`: checked only if the `MPTokenIssuance` exists ([XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md)).
5. `ConfidentialTransfer`: the `MPToken` has `ConfidentialBalanceInbox` or `ConfidentialBalanceSpending`, also if the encrypted balance is 0, and the issuance has a non-zero `ConfidentialOutstandingAmount` ([XLS-33.6](./33.6-confidential-transfer/README.md)). (`tecHAS_OBLIGATIONS`)

The `MPTokenIssuance` does not need to exist for a holder to delete a zero-balance `MPToken`.

Submitted by a holder without `tfMPTUnauthorize`:

6. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
7. The account is the `Issuer` of the `MPTokenIssuance`. (`tecNO_PERMISSION`)
8. The account already owns an `MPToken` for this MPT. (`tecDUPLICATE`)
9. The effective owner count of the account is two or more and it cannot pay the reserve for one more ([§3.2.5](#325-reserves)). Under `Sponsor`, with a reserve sponsor, the sponsor cannot pay it, or a `Sponsorship` exists and has not enough `RemainingOwnerCount`, also if the effective owner count of the account is less than two, and the reserve of the account is not checked ([XLS-68 §3.6.3.3](../XLS-0068-sponsored-fees-and-reserves/README.md#3633-reserve-sponsorship-failures)). (`tecINSUFFICIENT_RESERVE`)
10. The owner directory of the account cannot take another entry. (`tecDIR_FULL`)

Submitted by the issuer (`Holder` is present):

11. The `Holder` account does not exist. (`tecNO_DST`)
12. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
13. The account is not the `Issuer` of the `MPTokenIssuance`. (`tecNO_PERMISSION`)
14. The `MPTokenIssuance` does not have `lsfMPTRequireAuth` set. (`tecNO_AUTH`)
15. The `Holder` does not own an `MPToken` for this MPT. (`tecOBJECT_NOT_FOUND`)
16. The `Holder` is a _pseudo-account_ ([XLS-64 §3.2.2](../XLS-0064-pseudo-account/README.md#322-failure-conditions)). A pseudo-account is always authorized. This check has an effect only after an amendment that creates pseudo-accounts that hold MPTs, such as `SingleAssetVault`. (`tecNO_PERMISSION`)

#### 3.7.5. State Changes

**On Success (`tesSUCCESS`):**

1. Submitted by a holder without `tfMPTUnauthorize`: a new `MPToken` object is created with an initial zero balance, owned by the holder account. It is added to the owner directory of the holder, and the `OwnerCount` of the holder increases by one. Under `Sponsor`, with a reserve sponsor, the entry has a `Sponsor` field and the owner and sponsor counters change ([XLS-68 §3.6.4.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes)).
2. Submitted by a holder with `tfMPTUnauthorize`: the holder's `MPToken` object, which has a zero balance, is deleted. It is removed from the owner directory of the holder, and the `OwnerCount` of the holder decreases by one. Under `Sponsor`, the sponsor of the entry is released ([XLS-68 §3.6.4.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes) item 8).
3. Submitted by the issuer with `Holder` and without `tfMPTUnauthorize`: the `lsfMPTAuthorized` flag is set on the holder's `MPToken`.
4. Submitted by the issuer with `Holder` and `tfMPTUnauthorize`: the `lsfMPTAuthorized` flag is unset on the holder's `MPToken`.

#### 3.7.6. Example JSON

```json
{
  "TransactionType": "MPTokenAuthorize",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Holder": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Fee": "10"
}
```

### 3.8. Transaction: `AccountDelete`

#### 3.8.1. Fields

This spec introduces no changes to the `AccountDelete` transaction in terms of structure.

#### 3.8.2. Transaction Fee

The fee for this transaction does not change.

#### 3.8.3. Failure Conditions

##### 3.8.3.1. Data Verification

This specification adds no data verification checks to `AccountDelete`.

##### 3.8.3.2. Protocol-Level Failures

1. The account has one or more `MPTokenIssuance`s. These accounts will need to destroy each of their `MPTokenIssuances` using `MPTokenIssuanceDestroy` first before being able to delete their account. (`tecHAS_OBLIGATIONS`)
2. The account owns one or more `MPToken`s. The account must delete each `MPToken` with `MPTokenAuthorize` first. (`tecHAS_OBLIGATIONS`)

#### 3.8.4. State Changes

The state changes of this transaction do not change.

#### 3.8.5. Example JSON

The JSON format of this transaction does not change.

### 3.9. Transaction: `Clawback`

The existing `Clawback` transaction will extend the existing `amount` field to accommodate MPT amounts. In addition, the
`Clawback` transaction will introduce a new optional field, `Holder`, to allow the issuer to clawback `MPTokens`
from holders if and only if `lsfMPTCanClawback` is set on the `MPTokenIssuance`.

#### 3.9.1. Fields

| Field Name | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                                           |
| ---------- | ----------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Amount     | Yes         | object    | AMOUNT        | N/A           | The amount to claw back. For an MPT, the `mpt_issuance_id` identifies the MPT.                                                        |
| Holder     | Conditional | string    | ACCOUNT       | N/A           | Required if `Amount` is an MPT, and not allowed otherwise. Specifies the MPT holder's address that the issuer wants to clawback from. |

#### 3.9.2. Transaction Fee

The fee for this transaction does not change.

#### 3.9.3. Failure Conditions

##### 3.9.3.1. Data Verification

1. `Flags` has a bit set that is not a universal flag. (`temINVALID_FLAG`)
2. `Amount` is an MPT and `MPTokensV1` is not enabled. (`temDISABLED`)
3. `Amount` is not an MPT and `Holder` is present. (`temMALFORMED`)
4. `Amount` is an MPT and `Holder` is absent. (`temMALFORMED`)
5. `Holder` is the same as `Account`. (`temMALFORMED`)
6. `Amount` is an MPT and is not greater than 0 or is greater than `0x7FFF'FFFF'FFFF'FFFF`. (`temBAD_AMOUNT`)

##### 3.9.3.2. Protocol-Level Failures

1. The `Account` or the `Holder` account does not exist. (`terNO_ACCOUNT`)
2. `SingleAssetVault`: the `Holder` is a _pseudo-account_ ([XLS-33.3](./33.3-single-asset-vault/README.md)). (`tecPSEUDO_ACCOUNT`)
3. The `Holder` is an AMM account. (`tecAMM_ACCOUNT`)
4. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
5. The `MPTokenIssuance` does not have `lsfMPTCanClawback` set. (`tecNO_PERMISSION`)
6. The account is not the `Issuer` of the `MPTokenIssuance`. (`tecNO_PERMISSION`)
7. The MPT holder does not own an `MPToken` object. (`tecOBJECT_NOT_FOUND`)
8. The holder's `MPToken` object does not have a non-zero balance. (`tecINSUFFICIENT_FUNDS`)

#### 3.9.4. State Changes

**On Success (`tesSUCCESS`):**

1. The clawed-back amount is the lesser of `Amount` and the holder's `MPTAmount`. A lock on the MPT or the holder, and the authorization of the holder, do not change this amount.
2. The holder's `MPTAmount` decreases by the clawed-back amount.
3. The `OutstandingAmount` of the `MPTokenIssuance` decreases by the clawed-back amount.

#### 3.9.5. Example JSON

```json
{
  "TransactionType": "Clawback",
  "Account": "rQ3pJx3B4e6UqHF9pJNKgFgSaKwsJRYwTn",
  "Amount": {
    "value": "10",
    "mpt_issuance_id": "0000012FFD9EE5DA93AC614B4DB94D7E0FCE415CA51BED47"
  },
  "Holder": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "Fee": "10"
}
```

### 3.10. RPC: `ledger_entry`

`ledger_entry` API is updated to query `MPTokenIssuance` and `MPToken` objects. A `MPTokenIssuance` object can be queried by specifying the the `mpt_issuance` field. A `MPToken` object can be queried by specifying the `mptoken` field.

#### 3.10.1. Request Fields

| Field Name              | Required    | JSON Type        | Description                                                                                                                                                                     |
| ----------------------- | ----------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| mpt_issuance            | No          | string           | The 192-bit `MPTokenIssuanceID` that's associated with the `MPTokenIssuance`.                                                                                                   |
| mptoken                 | No          | object or string | If string, interpret as ledger entry ID of the `MPToken` to retrieve. If an object, requires the sub-fields `account` and `mpt_issuance_id` to uniquely identify the `MPToken`. |
| mptoken.mpt_issuance_id | Conditional | string           | (Required if `mptoken` is specified as an object) The 192-bit `MPTokenIssuanceID` that's associated with the `MPTokenIssuance`.                                                 |
| mptoken.account         | Conditional | string           | (Required if `mptoken` is specified as an object) The account that owns the `MPToken`.                                                                                          |

Send exactly one lookup selector. A request that has `mpt_issuance` or `mptoken` together with another selector, such as `index`, fails in rippled.

#### 3.10.2. Response Fields

The response has the standard `ledger_entry` fields: `index` (the ledger entry ID), `ledger_hash` and `ledger_index` for a closed ledger, or `ledger_current_index` for the open ledger, `validated`, and `node` (the `MPTokenIssuance` or `MPToken` entry in JSON). If the request sets `binary` to `true`, the response has `node_binary` (the entry in hex) instead of `node`. A JSON `MPTokenIssuance` also has the `mpt_issuance_id` field (see [RPC Name](#319-rpc-name)).

#### 3.10.3. Failure Conditions

1. `mpt_issuance` is not a 192-bit hex string. (`malformedMPTokenIssuance`)
2. `mptoken` is not an object and is not a 256-bit hex string. (`malformedRequest`)
3. `mptoken` is an object and `mpt_issuance_id` is absent. (`malformedRequest`)
4. `mptoken.mpt_issuance_id` is not a 192-bit hex string. (`malformedMPTIssuanceID`)
5. `mptoken` is an object and `account` is absent. (`malformedRequest`)
6. `mptoken.account` is not a valid account. (`malformedAccount`)
7. The ledger entry does not exist. (`entryNotFound`)
8. The ledger entry exists, but it is not of the requested type, for example if `mptoken` is the ID of another type of entry. (`unexpectedLedgerType`)
9. The request has more than one lookup selector. (`invalidParams`, rippled only)

#### 3.10.4. Example Request

```json
{
  "command": "ledger_entry",
  "mptoken": {
    "mpt_issuance_id": "0000012F72A341F09A988CDAEA4FF5BE31F25B402C550ABE",
    "account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG"
  },
  "ledger_index": "validated"
}
```

#### 3.10.5. Example Response

The `ledger_hash` value is an example.

```json
{
  "result": {
    "index": "2F82ECDB8E4A3DC5B0B55208B2FCF44210A56B8A383021D9B6C530D4E58991D1",
    "ledger_hash": "3FBE38D8CBD88A9F25133390172BFB882FAAEA30EB68C1E940870A7A847B01CA",
    "ledger_index": 310,
    "node": {
      "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
      "Flags": 0,
      "LedgerEntryType": "MPToken",
      "MPTAmount": "100",
      "MPTokenIssuanceID": "0000012F72A341F09A988CDAEA4FF5BE31F25B402C550ABE",
      "OwnerNode": "0",
      "PreviousTxnID": "BDC5ECA6B115C74BF4DA83E36325A2F55DF9E2C968A5CC15EB4D009D87D5C7CA",
      "PreviousTxnLgrSeq": 308,
      "index": "2F82ECDB8E4A3DC5B0B55208B2FCF44210A56B8A383021D9B6C530D4E58991D1"
    },
    "status": "success",
    "validated": true
  }
}
```

### 3.11. RPC: `mpt_holders` (Clio-only)

For a given `MPTokenIssuanceID`, `mpt_holders` will return all holders of an MPT and their balance. This RPC might return very large data sets, so users should handle result paging using the `marker` field.

Clio, not rippled, implements this RPC.

#### 3.11.1. Request Fields

| Field Name      | Required | JSON Type                               | Description                                                                                                                                                                                                         |
| --------------- | -------- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| command         | Yes      | string                                  | Must be `"mpt_holders"`.                                                                                                                                                                                            |
| mpt_issuance_id | Yes      | string                                  | Indicates the MPTokenIssuance we wish to query.                                                                                                                                                                     |
| ledger_index    | No       | `string` or `number` (positive integer) | The ledger index of the ledger to use, or `"validated"`. If both `ledger_index` and `ledger_hash` are absent, the most recent ledger that Clio has is used.                                                         |
| ledger_hash     | No       | string                                  | A 32-byte hex string for the ledger to use. If present, `ledger_index` is ignored.                                                                                                                                  |
| marker          | No       | string                                  | Used to continue querying where we left off when paginating. The marker does not identify a ledger: send the `ledger_index` of the first response (or the same `ledger_hash`) with every request that has a marker. |
| limit           | No       | `number` (positive integer)             | The maximum number of holders to return. The default is 50. A value greater than 100 is changed to 100.                                                                                                             |

#### 3.11.2. Response Fields

| Field Name      | Always Present? | JSON Type | Description                                                                                                          |
| --------------- | --------------- | --------- | -------------------------------------------------------------------------------------------------------------------- |
| mpt_issuance_id | Yes             | string    | Indicates the `MPTokenIssuance` we queried.                                                                          |
| mptokens        | Yes             | array     | An array of `mptoken`s. Includes all relevant fields in the underlying `MPToken` object. Can be empty.               |
| marker          | No              | string    | Used to continue querying where we left off when paginating. Omitted if there are no more entries after this result. |
| limit           | Yes             | number    | The limit that was used: the request value after the change to the range 1 to 100, or 50 if the request has none.    |
| ledger_index    | Yes             | number    | The index of the ledger used.                                                                                        |
| validated       | Yes             | boolean   | Always `true`.                                                                                                       |

A `mptoken` object has the following parameters:

| Field Name    | Always Present? | JSON Type | Description                                                                   |
| ------------- | --------------- | --------- | ----------------------------------------------------------------------------- |
| account       | Yes             | string    | The account address of the holder who owns the `MPToken`.                     |
| flags         | Yes             | number    | The flags of the `MPToken` object.                                            |
| mpt_amount    | Yes             | string    | The holder's balance, as a base-10 string.                                    |
| locked_amount | No              | string    | The locked balance, as a base-10 string. Omitted if `LockedAmount` is absent. |
| mptoken_index | Yes             | string    | Key of the `MPToken` object.                                                  |

Under `ConfidentialTransfer`, an `mptoken` also has `confidential_balance_inbox`, `confidential_balance_spending`, `confidential_balance_version`, `issuer_encrypted_balance`, `auditor_encrypted_balance` and `holder_encryption_key` when the `MPToken` has the matching field ([XLS-96 §3.5.2](../XLS-0096-confidential-mpt/README.md#352-fields)).

#### 3.11.3. Failure Conditions

1. `mpt_issuance_id` is absent. (`invalidParams`)
2. `mpt_issuance_id` is not a string. (`invalidParams`, `mpt_issuance_idNotString`)
3. `mpt_issuance_id` is not a 192-bit hex value. (`invalidParams`, `mpt_issuance_idMalformed`)
4. `ledger_hash` is not a string, or is not a 256-bit hex value. (`invalidParams`)
5. `ledger_index` is not an integer, `"validated"`, or a string that holds a 32-bit unsigned integer. (`invalidParams`, `ledgerIndexMalformed`)
6. `limit` is not a positive integer. (`invalidParams`)
7. `marker` is not a string, or is not a 160-bit hex value. (`invalidParams`)
8. Clio does not have the ledger that `ledger_hash` or `ledger_index` selects, or `ledger_index` is greater than the most recent ledger that Clio has. (`lgrNotFound`)
9. The `MPTokenIssuance` does not exist in that ledger. (`objectNotFound`)

Send a `ledger_index` from 0 to 4294967295. Clio does not range-check a JSON integer: a larger or negative value wraps modulo 2^32, and Clio looks up the wrapped value. The lookup fails with `lgrNotFound` if Clio does not have that ledger (item 8).

Clio accepts a `ledger_index` string that starts with a 32-bit unsigned integer and has trailing characters, such as `"123x"`. It does not use the value: without `ledger_hash`, the request uses the most recent ledger.

#### 3.11.4. Example Request

```json
{
  "command": "mpt_holders",
  "mpt_issuance_id": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "ledger_index": "validated"
}
```

#### 3.11.5. Example Response

```json
{
  "mpt_issuance_id": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "limit": 50,
  "ledger_index": 2,
  "mptokens": [
    {
      "account": "rEiNkzogdHEzUxPfsri5XSMqtXUixf2Yx",
      "flags": 0,
      "mpt_amount": "20",
      "locked_amount": "1",
      "mptoken_index": "36D91DEE5EFE4A93119A8B84C944A528F2B444329F3846E49FE921040DE17E65"
    },
    {
      "account": "rrnAZCqMahreZrKMcZU3t2DZ6yUndT4ubN",
      "flags": 0,
      "mpt_amount": "1",
      "mptoken_index": "D137F2E5A5767A06CB7A8F060ADE442A30CFF95028E1AF4B8767E3A56877205A"
    }
  ],
  "validated": true
}
```

## 4. Rationale

### 4.1. Assumptions

This proposal makes a variety of assumptions, based upon observations of existing trust line usage in order to produce the most compact representations of data. These assumptions include:

1. **Only Unidirectional**. This proposal does not support bidirectional trust line constructions, on the assumption that _most_ token issuers leave their trust line limit set to the default value of 0 (i.e., issuers don't allow debt relationships with token holders, by default). Thus, MPTs do not have the same "balance netting" functionality found in trust lines because MPTs have only a single balance as opposed to the two balances used by trust lines.
2. **Few Issuances per Issuer**. The issuance of fungible tokens often involves regulatory constraints, limiting the number of issuances per-issuer in many cases. Additionally, [XRP Ledger guidance](https://xrpl.org/freezes.html#global-freeze) recommends using separate addresses for each token issuance to facilitate global freeze and to enhance security. Given these factors, this specification does not limit the number of MPT issuances a single account can create
3. **No Trust Limits**. Unlike current Trustline functionality where trust amount limits can be set by either party, this proposal eliminates this feature under the assumption that token holders will not acquire a MPT without first making an off-ledger trust decision. For example, a common use-case for a MPT is a fiat-backed stablecoin, where a token holder wouldn't purchase more stablecoin than they would feel comfortable holding.
4. **No Rippling**. Unlike some existing capabilities of the ledger, MPTs are not eligible for [rippling](https://xrpl.org/rippling.html#rippling), and thus do not have any configurability settings related to that functionality.

### 4.2. Instead of MPTs, why not just make Trustlines smaller/better?

While it's true there are some proposals to make Trustlines more efficient (
e.g., [optimize Trustline storage](https://github.com/XRPLF/rippled/issues/3866) and
even [eliminate Custom Math](https://github.com/XRPLF/rippled/issues/4120) from Trustlines), both of these are
reasonably large changes that would change important aspects of the RippleState implementation. Any time we make changes
like this, the risk is that these changes impact existing functionality in potentially unforeseen ways. The choice to
build and implement MPT is ultimately a choice that balances this risk/reward tradeoff towards introducing something new
to avoid breaking any existing functionality.

### 4.3. An early draft of this MPT proposal stored `MPToken` objects in a paging structure similar to that used by NFTs. Why was that design abandoned?

The original design was optimized for on-ledger space savings, but it came with a tradeoff of increased complexity, both in terms of this specification and the implementation. Another consideration is the datapoint that many NFT developers struggled with the mechanism used to identify NFTs, some of which is a result of the NFT paging structure.

After analyzing on-ledger space requirements for (a) Trustlines, (b) `MPTokenPages`, (c) and simply storing `MPToken` objects in an Owner Directory, we determined that for a typical user (i.e., one holding ~10 different MPTs), the overall space required by the simpler design strikes a nice balance between the more complicated design and Trustlines. The paged design was never implemented, so its size cannot be measured. Estimates made during the design phase put the simpler design at roughly three times the bytes of the paged design. However, the simpler design requires about 46% fewer bytes on-ledger than Trustlines: 1,555 bytes as compared to 2,895 bytes for an account holding 10 tokens (see [Appendix B.1.3](#b13-size-comparison)).

### 4.4. Why is `MPTokenIssuanceID` constructed using `sequence` + `issuer`?

There are three important motivations for this design choice.

First, we wanted to guard against an issuer accidentally (or maliciously) deleting an MPT issuance and then recreating
it later with the same MPT identifier, most importantly to guard against any potential confusion on the part of previous
token holders, or otherwise. Thus, it’s important that our design prevents deleted MPT issuances from being recreated at
a later point in time by the same issuer. Using the `sequence` + `issuer` accomplished that goal.

A second motivation is that we didn’t want the externally facing `MPTokenIssuanceID` to be the actual identifier used to
lookup an `MPTIssuance` in the ShaMap. This is because, in general, rippled should never allow external callers to
specify a direct location in the ShaMap – instead, this value should always be computed, and combined with a transaction
type or contextual data to inform the lookup.

Last, but certainly not least, this design approach reduces the footprint of a serialized MPT `STAmount` to 264
bits by reducing the space required by an `MPTokenIssuanceID` to 192 bits (when compared to original
`MPTokenIssuanceID`, which required 256-bits). Because `MPTokenIssuanceID` is a field in each `MPToken`, this will yield
a space reduction of 64 bits per `MPToken`.

### 4.5. Why isn’t `MPTokenIssuanceID` constructed from the hash of an issuer address and currency code?

Primarily because we did not want MPT meta-data to be part of an MPTs unique identifier. This mirrors the design of other tokenization primitives on other blockchain networks that have gained massive adoption, offering strong “prior art” (e.g., ERC-20 and ERC-721 tokens). For a more detailed discussion, see [here](https://github.com/XRPLF/XRPL-Standards/discussions/128).

### 4.6. Why does `MPTokenIssuance` include an `AssetScale` instead of letting this exist solely in `MPTokenMetadata`?

`AssetScale` is a normative field within MPTs to ensure consistent interpretation across applications, both for display
and computation. For instance, in the case of a USD stablecoin MPT with a scale of `2`, applications would display a
payment of 100 units as `$1.00`. Likewise, applications performing calculations on MPT amounts should have a consistent
method to convert them into different denominations. For example, an application that utilizes dollars as its base unit
should treat the above as a payment of one dollar and not a payment of 100 dollars.

While not currently required by today's transactors, `AssetScale` also prepares for future on-ledger functionality that might require it.

### 4.7. Why was `LockedAmount` removed from the spec?

The original design of this specification envisioned tracking locked MPT balances at both the issuance level (i.e., the
total amount of a single issuance's locked tokens) and also envisioned tracking locked amounts inside each `MPToken` (
i.e., to support partially locking a single user's MPT balance). However, these designs were not part of `MPTokensV1`. The `TokenEscrow` amendment later added `LockedAmount` to both entries to account for escrowed MPTs, and escrowed units stay in `OutstandingAmount` ([XLS-33.1](./33.1-token-escrow/README.md)). The rest of this section describes the `MPTokensV1` design.

For the former idea, tracking locked balances at the `MPTokenIssuance` level is unnecessary because this specification
assumes that any MPT transferred to an escrow (or any other object) was considered to be a transfer of ownership.
Therefore, treating those funds as "locked" is inaccurate.

For the latter concern, _partially_ locking an individual user's MPT balance was abandoned as being more complex than
necessary. Instead, MPT Global and user-level balance locking is likely sufficient.

## 5. Security Considerations

Accounts that have `MPTokenIssuance`s may not be deleted (see [Deletion](#316-deletion)). Without this restriction (or a similar one), issuers could render MPT balances useless/unstable for any holders.

`MPTokenIssuanceID` is constructed so that an issuer cannot delete an MPT issuance and recreate it later with the same identifier (see [Rationale](#44-why-is-mptokenissuanceid-constructed-using-sequence--issuer)).

The issuer has these powers over holders, and each one is visible on the `MPTokenIssuance` before an account holds the MPT. Under `DynamicMPT`, the issuer can set these flags later, unless `ImmutableFlags` prevents it ([XLS-33.5](./33.5-dynamic-mpt/README.md)):

- With `lsfMPTCanLock`, the issuer can lock one balance or all balances. A locked holder can still send the MPT back to the issuer.
- With `lsfMPTCanClawback`, the issuer can take back a holder's balance, also when the balance is locked.
- With `lsfMPTRequireAuth`, the issuer can unauthorize a holder, which stops the holder from sending or receiving the MPT. If the issuance has a `DomainID`, a holder with a valid credential for the domain stays authorized ([XLS-33.4](./33.4-permissioned-domains/README.md)).

`MaximumAmount` is enforced on every issue of new MPTs, and the invariants check that the change in `OutstandingAmount` is equal to the sum of the changes in the holder balances ([§3.1.8](#318-invariants)). Under `TokenEscrow`, the holder balances include `LockedAmount`. For the confidential MPT transaction types, the rules in [XLS-96 §3.4.9](../XLS-0096-confidential-mpt/README.md#349-invariants) apply instead. Under `fixCleanup3_4_0`, a violation fails the transaction ([XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md)).

# Appendix

## Appendix A: FAQ

### A.1. Are MPTs different from Trustlines?

Yes, MPTs are different from Trustlines. Read more in [section 4.1](#41-assumptions).

That said, there is some overlap in functionality between the two. For example, both MPTs and Trustlines can be used to issue a stablecoin. However, the original intent behind MPTs and Trustlines is subtly different, which impacts the on-ledger design of each. For clarity, Trustlines were invented primarily to service the idea of "community credit" and also to enhance liquidity on the ledger by making the same types of currency fungible amongst differing issuers (see [rippling](https://xrpl.org/rippling.html#rippling) for an example of each). MPTs, on the other hand, have three primary design motivations that are subtly different from Trustlines: (1) to enable tokenization using as little space (in bytes) on ledger as possible; (2) to eliminate floating point numbers and floating point math from the tokenization primitive; and (3) to make payment implementation simpler by, for example, removing [rippling](https://xrpl.org/rippling.html#rippling) and allowing MPT usage in places like [escrows](https://xrpl.org/escrow.html#escrow) or [payment channels](https://xrpl.org/payment-channels.html) in more natural ways.

### A.2. Are MPTs meant to replace Trustlines?

No, replacing Trustlines is not the intent behind MPTs. Instead, it's likely that MPTs and Trustline can and will coexist because they enable subtly different use-cases (see [FAQ A.1.](#a1-are-mpts-different-from-trustlines), in particular the part about rippling).

### A.3. Are MPTs targeted for Mainnet or a Sidechain?

MPTs are part of the XRP Ledger protocol. The `MPTokensV1` amendment enables them. They are not on a sidechain.

### A.4. Will MPTs be encoded into an STAmount, or is a new C++ object type required?

MPTs will be able to be encoded in an `STAmount`. See the appendix called [STAmount Serialization](#b2-stamount-serialization) for more details.

### A.5. Is there a limit to the number of `MPTokenIssuance` or `MPToken` objects that a single account can hold?

Practically speaking, no. The number of MPToken objects or MPTokenIssuance object that any account can hold is limited by the number of objects that can be stored in an owner directory, which is a very large number.

### A.6. Why is there no `MPTokenRedeem` Transaction?

This is because holders of a MPT can use a normal payment transaction to send MPT back to the issuer, thus "redeeming"
it and removing it from circulation. Note that one consequence of this design choice is that MPT issuer accounts may not
also hold `MPToken` objects because, if the issuer could do such a thing, it would be ambiguous where incoming MPT
payments should go (i.e., should that payment be a redemption and reduce the total amount of outstanding issuance, or
should that payment go into an issuer's `MPToken` amount, and still be considered as "in circulation." For simplicity,
we chose the former design, restricting MPT issuers from having `MPToken` objects at all).

### A.7. Why can't MPToken Issuers also hold their own balances of MPT in a MPToken object?

See the question above. This design also helps enforce a security best practice where an issuing account should not also be used as an issuer's transactional account. Instead, any issuer should use a different XRPL account for non-issuance activity of their MPTs.

### A.8. Why not use the `DepositPreauth` transaction for Authorized MPT Functionality?

For MPTokenIssuances that have the `lsfMPTRequireAuth` flag set, it is envisioned that a [DepositPreauth](https://xrpl.org/depositpreauth.html) transaction could be used with minor adaptations to distinguish between pre-authorized trust lines and pre-authorized MPTs. Alternatively, we might consider `deposit_preauth` objects might apply to both, under the assumption that a single issuer restricting trust lines will want to make the same restrictions around MPTs emanating from the same issuer account.

If this change is introduced, it will be done via a future amendment.

### A.9. Why was the name Compact Fungible Token renamed to Multi-Purpose Token?

The initial name, "Compact Fungible Token", did not effectively convey the flexibility and versatility of this token standard. Therefore, we introduced a new name, "Multi-Purpose Token", to better reflect its capacity to accommodate user customization, catering towards fungible, semi-fungible, and potentially even non-fungible token use cases. This renaming aims to highlight the extensive capabilities available via MPTs.

For example, MPTs might be better suited than NFTs for certain semi-fungible use-cases (especially ones where each token might have a quantity greater than 1). In addition, some NFT issuers today issue multiple copies of the same NFT in order to make them semi-fungible. This technically violates the intent of the NFT spec, and may not work well in all NFT use-cases.

That said, we'll need to consider any future requirements and tradeoffs here before choosing between NFT or MPT for any particular use-case. For example, NFTs have the ability to link to off-ledger meta-data via the `URI` field, and likely require fewer storage bytes on-ledger than an MPT (though this deserves future research).

### A.10. What numeric range do MPT amounts support?

In general, `amount` fields in MPT-related ledger objects are represented using unsigned 64-bit integers that can support values
between `0` and`2^64 -1` (inclusive). An exception to this rule occurs when MPT amounts are represented in a payment or
any other transaction that requires an `STAmount`. In these instances, the MPT amount values are limited to values
between `0` and `2^63 -1` (inclusive), because this is the range supported by `STAmount`.

Because of this limitation, the maximum amounts allowed by any balance tracking field in `MPTokenIssuance` and `MPToken`
are also limited to values between `0` and `2^63 -1` (inclusive), although these values may be increased in the future
to enable more tokens to exist.

For context, MPT amounts in `STAmount` objects are limited to the above range so that MPT amounts will eventually work
correctly with the `Number` class, which is used internally in rippled for certain mathematical operations such as
inside the DEX, AMM, or otherwise. At present, the `Number` class is unable to represent numeric values larger than
`2^63 - 307` without loss of precision or overflow (depending on how the `Number` class's overflow behavior is
configured for any particular runtime operation). While refactoring the `Number` class to support larger internal types
was considered, it would have resulted in performance penalties for all `Number` usages, so we elected to simply limit
the size of MPT amounts inside of `STAmount` instead.

### A.11. What is MPT metadata, and how do we envision it being defined?

MPT metadata provides supplementary information about an MPT that doesn't require formal definition within this spec. This data can vary widely between different asset types and issuances, encompassing details like asset codes, common names, symbols, or even visual representations.

To accommodate this diversity, this specification defines the `MPTokenMetadata` blob field, which allows issuers to define their own metadata standards, tailored to their specific requirements. For instance, issuers could adopt a JSON schema, similar to those used in Ethereum's [ERC-1155](https://eips.ethereum.org/EIPS/eip-1155#erc-1155-metadata-uri-json-schema) standard, to encode structured metadata. This encoded data could enable applications to decode and utilize it for various purposes.

The key idea here is that metadata does not need to be consistent across all issuances. Instead, it's up to each issuer to choose the meaning of this data, though it's possible that a majority of issuers of similar assets might choose similar or even identical metadata standards.

### A.12. What impact will MPTs have on the rippled codebase when it comes to representing issuers, currency types, or token amounts?

The following changes have been made to the rippled codebase to accommodate this spec:

- The `Asset` class is added, replacing `Issue` in many contexts. `Issue` stays as-is; it supports only XRP and IOU.
  `Asset` supports XRP, IOU, and MPT. When one needs to represent a token type, `Asset` should be used.
- `STAmount` will support MPT tokens (in addition to XRP and IOU) by holding an `Asset` instead of an `Issue`.
- `STIssue` will support MPT tokens (in addition to XRP and IOU) by holding an `Asset` instead of an `Issue`.
- `STNumber` is added, which supports MPT, XRP, and IOU by being a `Number`. `STNumber` is effectively an STAmount
  without the `Asset`, which means it is smaller when serialized.
- There will be an `MPTIssue`, but no `XRPIssue` or `IOUIssue`. Instead, they are both represented by `Issue`.
- Implicit conversions will be added from `MPTAmount`, `XRPAmount`, and `IOUAmount` to `Number` / `STNumber` and
  explicit conversions in the opposite direction.
- There are implicit conversions from `MPTIssue` and `Issue` to `Asset`, and explicit conversions in the opposite
  direction.

## Appendix B: Supplemental Information

### B.1. On-Ledger Storage Requirements

This section catalogs the serialized size, in bytes, of a trust line (a `RippleState` entry) and of an `MPToken` entry, as implemented in xrpld 3.5.0. Each table was produced by serializing a sample entry with a binary codec and checking the result against the field definitions in the xrpld source.

In the binary format, every field is written as a field ID followed by its value:

- The field ID takes 1 byte when the type code and the field code are both below 16, 3 bytes when both are 16 or above, and 2 bytes otherwise.
- `ACCOUNT`, `VL` and `VECTOR256` values are preceded by a length prefix. The prefix is 1 byte for values of up to 192 bytes and 2 bytes for values of up to 12,480 bytes.

The sizes below are the sizes of the serialized entries. They do not include the state tree that every ledger entry is a part of. [B.1.3](#b13-size-comparison) accounts for that separately.

#### B.1.1. `RippleState` Object (Size in Bytes)

A trust line always has the following fields. `LowNode` and `HighNode` are optional in the ledger format, but xrpld sets both whenever it creates a trust line, even when the value is `0`.

|        FIELD NAME | FIELD ID (BYTES) | VALUE (BYTES) | TOTAL (BYTES) | NOTE                                                                             |
| ----------------: | :--------------: | :-----------: | :-----------: | :------------------------------------------------------------------------------- |
|   LedgerEntryType |        1         |       2       |       3       |                                                                                  |
|             Flags |        1         |       4       |       5       |                                                                                  |
| PreviousTxnLgrSeq |        1         |       4       |       5       |                                                                                  |
|           LowNode |        1         |       8       |       9       | Often has value `0`.                                                             |
|          HighNode |        1         |       8       |       9       | Often has value `0`.                                                             |
|     PreviousTxnID |        1         |      32       |      33       |                                                                                  |
|           Balance |        1         |      48       |      49       | 8 bytes of value, 20 bytes of currency code and 20 bytes of issuer.              |
|          LowLimit |        1         |      48       |      49       | Same layout as `Balance`.                                                        |
|         HighLimit |        1         |      48       |      49       | Same layout as `Balance`.                                                        |
|               --- |       ---        |      ---      |      ---      |                                                                                  |
|             TOTAL |        9         |      202      |      211      | A trust line with no quality settings.                                           |
|               --- |       ---        |      ---      |      ---      |                                                                                  |
|      LowQualityIn |        2         |       4       |       6       | Optional. Present only when the low account sets a non-default inbound quality.  |
|     LowQualityOut |        2         |       4       |       6       | Optional. Present only when the low account sets a non-default outbound quality. |
|     HighQualityIn |        2         |       4       |       6       | Optional. As `LowQualityIn`, for the high account.                               |
|    HighQualityOut |        2         |       4       |       6       | Optional. As `LowQualityOut`, for the high account.                              |
|               --- |       ---        |      ---      |      ---      |                                                                                  |
|         SUB-TOTAL |        8         |      16       |      24       |                                                                                  |
|               --- |       ---        |      ---      |      ---      |                                                                                  |
|      WITH QUALITY |        17        |      218      |      235      | A trust line with all four quality fields.                                       |

Fields that later amendments add make the entry larger when they are present. `LowSponsor` and `HighSponsor` add 23 bytes each.

The comparison in [B.1.3](#b13-size-comparison) uses the 211-byte figure, which is the smallest a trust line can be.

#### B.1.2. `MPToken` Object (Size in Bytes)

The following table sizes an `MPToken` that holds a non-zero balance and has only the fields that this specification defines (see [Fields](#322-fields)).

|        FIELD NAME | FIELD ID (BYTES) | VALUE (BYTES) | TOTAL (BYTES) | NOTE                                                                      |
| ----------------: | :--------------: | :-----------: | :-----------: | :------------------------------------------------------------------------ |
|   LedgerEntryType |        1         |       2       |       3       |                                                                           |
|             Flags |        1         |       4       |       5       |                                                                           |
| PreviousTxnLgrSeq |        1         |       4       |       5       |                                                                           |
|         OwnerNode |        1         |       8       |       9       | Often has value `0`.                                                      |
|         MPTAmount |        2         |       8       |      10       | Omitted while the balance is `0`, which makes the entry 103 bytes.        |
|     PreviousTxnID |        1         |      32       |      33       |                                                                           |
|           Account |        1         |      21       |      22       | A 1-byte length prefix and the 20-byte account ID.                        |
| MPTokenIssuanceID |        2         |      24       |      26       |                                                                           |
|               --- |       ---        |      ---      |      ---      |                                                                           |
|             TOTAL |        10        |      103      |      113      | An `MPToken` with a non-zero balance and no fields from later amendments. |

Fields that later amendments add make the entry larger when they are present. `LockedAmount` adds 10 bytes and `Sponsor` adds 23 bytes. The confidential balance fields add at least 243 bytes (three 66-byte ciphertexts and a 33-byte key), which makes an `MPToken` with a confidential balance larger than a trust line.

#### B.1.3. Size Comparison

Every held token is also referenced from an owner directory. Each reference is a 32-byte entry in the `Indexes` field of a `DirectoryNode`, and a `DirectoryNode` page holds up to 32 entries. An `MPToken` is referenced from one owner directory (the holder's). A trust line is referenced from two (the holder's and the issuer's).

The following table shows the bytes needed for one account to hold a number of tokens. It was computed as follows:

- Each `MPToken` is 113 bytes and each trust line is 211 bytes.
- The holder's owner directory is counted in full, on the assumption that it contains nothing but these tokens. A single-page directory takes 104 bytes plus 32 bytes for each entry (one byte more once it has more than 6 entries). In a two-page directory, the first page takes another 18 bytes for its `IndexNext` and `IndexPrevious` fields.
- For a trust line, the issuer's owner directory is shared with the issuer's other trust lines. Each trust line is therefore charged 36 bytes for it: a 32-byte entry plus a 1/32 share of the other 123 bytes of a full page.

|                 Description | # Directory Pages (Holder) | Total Bytes (MPT) | Total Bytes (Trustline) | Trustlines are X-times Larger |
| --------------------------: | :------------------------: | :---------------: | :---------------------: | :---------------------------: |
|   Bytes for holding 1 Token |             1              |        249        |           383           |             1.5x              |
| Bytes for holding 10 Tokens |             1              |       1,555       |          2,895          |             1.9x              |
| Bytes for holding 32 Tokens |             1              |       4,745       |          9,033          |             1.9x              |
| Bytes for holding 64 Tokens |             2              |       9,508       |         18,084          |             1.9x              |

As the table shows, Trustlines take up approximately 1.5-1.9x as much space on ledger, in bytes, as MPTs. Each additional token costs 145 bytes as an MPT (113 bytes plus one directory entry) and about 279 bytes as a Trustline (211 bytes plus two directory entries and the issuer's page overhead).

These figures count serialized entries only. Every ledger entry is also a leaf of the ledger's state tree, which adds 68 bytes for each entry: a 4-byte prefix and the entry's 32-byte key in the leaf, and the leaf's 32-byte hash in its parent node. Nodes further up the tree add a smaller amount, which is not counted here. This cost is the same for an `MPToken`, a trust line and a directory page, so it narrows the ratio. With it, each additional token costs about 215 bytes as an MPT and about 351 bytes as a Trustline, which makes a Trustline roughly 1.6x the size of an MPT. Either way, an MPT saves about 135 bytes for each token held.

### B.2. `STAmount` serialization

Referenced from https://gist.github.com/sappenin/2c923bb249d4e9dd153e2e5f32f96d92 with some modifications:

#### Binary Encoding

To support this idea, we first need a way to leverage the
current [STAmount](https://xrpl.org/serialization.html#amount-fields) binary encoding. To accomplish this, we notice
that for XRP amounts, the maximum amount of XRP (10^17 drops) only requires 57 bits. However, in the current `XRP`
STAmount encoding, there are 62 bits available. So we can repurpose one of these bits to indicate if an amount is
indeed a MPT or not (and still have 4 bits left over for future use, if needed).

This enables MPT amounts to be represented in the current `STAmount` binary encoding. The rules for reading the binary
amount fields would be backward compatible, as follows:

1. Parse off the Field ID with a type_code (`STI_AMOUNT`). This indicates the following bytes are an `STAmount`.
2. Inspect the next bit. If its value is `0`, then continue to the next step. If its value is `1`, then this `STAmount`
   does **not** represent an MPT nor XRP (instead this is a regular IOU token amount, and can be parsed according to
   existing rules for those amounts).
3. Ignore (for now) the 2nd bit (this is the sign-bit, and is always 1 for both XRP and MPT).
4. Inspect the 3rd bit. If `0`, then parse as an XRP value per usual. However, if `1`, then parse the remaining
   `STAmount` bytes as an MPT.

#### Encoding for XRP Values (backward compatible)

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ┌──────────────────┐ ┌──────────────────────┐ ┌──────────────────┐ ┌──────────────────┐ ┌───────────────────────────────────────────┐ │
│ |        0         | |          1           | |        0         | |                  | |                                           | │
│ |                  | |                      | |                  | |     Reserved     | |                XRP Amount                 | │
│ |  "Not XRP" bit   | | Sign bit (always 1;  | |   "IsMPT" bit    | |     (4 bits)     | |                 (57 bits)                 | │
│ | 0=XRP/MPT; 1=IOU | |      positive)       | |   0=XRP; 1=MPT   | |                  | |                                           | │
│ └──────────────────┘ └──────────────────────┘ └──────────────────┘ └──────────────────┘ └───────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

#### Encoding for MPT Values (backward compatible)

This encoding focuses on the first 3 bits of a MPT:

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ┌─────────────────┐┌────────────────────────┐┌────────────┐┌─────────────────────────────────────────────┐ │
│ │        0        ││           1            ││     1      ││                                             │ │
│ │                 ││                        ││            ││             Remaining MPT Bytes             │ │
│ │  "Not XRP" bit  ││  Sign bit (always 1;   ││"IsMPT" bit ││                 (261 bits)                  │ │
│ │0=XRP/MPT; 1=IOU ││       positive)        ││0=XRP; 1=MPT││                                             │ │
│ └─────────────────┘└────────────────────────┘└────────────┘└─────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

This encoding focuses on the rest of the bytes of a MPT (264 bits):

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ┌─────────────────┐┌──────────────────┐┌──────────────────────┐┌──────────────────────────┐┌──────────────────────────┐│
│ │    [0][1][1]    ││                  ││                      ││                          ││                          ││
│ │                 ││     Reserved     ││   MPT Amount Value   ││      Sequence            ││     Issuer AccountID     ││
│ │   IsMPT=true    ││     (5 bits)     ││      (64 bits)       ││      (32 bits)           ││        (160 bits)        ││
│ │                 ││                  ││                      ││                          ││                          ││
│ └─────────────────┘└──────────────────┘└──────────────────────┘└──────────────────────────┘└──────────────────────────┘│
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Note: MPT introduces an extra leading byte in front of the MPT value. However, despite the MPT value being 64-bit, only 63 bits can be used. This limitation arises because internally, rippled needs to convert the value to `int64`, which has a smaller positive range compared to `uint64`.

### B.3. Allow-Listing

In certain use cases, issuers may want the option to only allow specific accounts to hold their MPT, similar to how authorization works for TrustLines.

#### B.3.1. Without Allow-Listing

Let's first explore how the flow looks like without allow-listing:

1. Alice holds a MPT with asset-code `USD`.
2. Bob wants to hold it, and therefore submits a `MPTokenAuthorize` transaction specifying the `MPTokenIssuanceID`, and does not specify any flag. This will create a `MPToken` object with zero balance, and potentially taking up extra reserve.
3. Bob can now receive and send payments from/to anyone using `USD`.
4. Bob no longer wants to use the MPT, meaning that he needs to return his entire amount of `USD` back to the issuer through a `Payment` transaction. Resulting in a zero-balance `MPToken` object again.
5. Bob then submits a `MPTokenAuthorize` transaction that has set the `tfMPTUnauthorize` flag, which will successfully delete `MPToken` object.

#### B.3.2. With Allow-Listing

The issuer needs to enable allow-listing for the MPT by setting the `lsfMPTRequireAuth` on the `MPTokenIssuance`.

With allow-listing, there needs to be a bidirectional trust between the holder and the issuer. Let's explore the flow and compare the difference with above:

1. Alice has a MPT of currency `USD` (same as above)
2. Bob wants to hold it, and therefore submits a `MPTokenAuthorize` transaction specifying the `MPTokenIssuanceID`, and does not specify any flag. This will create a `MPToken` object with zero balance, and potentially taking up extra reserve. (same as above)
   **However at this point, Bob still does not have the permission to use `USD`!**
3. Alice needs to send a `MPTokenAuthorize` transaction specifying Bob's address in the `Holder` field, and if successful, it will set the `lsfMPTAuthorized` flag on Bob's `MPToken` object. This will now finally enable Bob to use `USD`.
4. Same as step 4 above
5. Same as step 5 above

**It is important to note that the holder always must first submit the `MPTokenAuthorize` transaction before the issuer.** This means that in the example above, steps 2 and 3 cannot be reversed where Alice submits the `MPTokenAuthorize` before Bob.

Issuer also has the ability to de-authorize a holder. In that case, if the holder still has outstanding funds, then it's the issuer's responsibility to clawback these funds.

## Appendix C: `MPTokenIssuance` Directory Lookup

### C.1. Searching for a **`MPTokenIssuance`** object

MPTokenIssuance objects are uniquely identified by a combination of a type-specific prefix, the issuer address and a transaction sequence number. To locate a specific **`MPTokenIssuance`**, the first step is to locate the owner directory for the issuer. Then, find the directory that holds `MPTokenIssuance` ledger objects and iterate through each entry to find the instance with the desired key. If that entry does not exist then the **`MPTokenIssuance`** does not exist for the given account.

### C.2. Adding a **`MPTokenIssuance`** object

A **`MPTokenIssuance`** object can be added by using the same approach to find the **`MPTokenIssuance`**, and adding it to that directory.

### C.3. Removing a **`MPTokenIssuance`** object

An **`MPTokenIssuance`** can be removed by locating the issuance using the approach in [Searching for an MPTokenIssuance](#c1-searching-for-a-mptokenissuance-object). If found, the object can be deleted, but only if the **`OutstandingAmount`** is equal to 0.

## Appendix D: Changelog

- [XLS-33.1](./33.1-token-escrow/README.md): `TokenEscrow` changes to MPTs ([XLS-85](../XLS-0085-token-escrow/README.md)).
- [XLS-33.2](./33.2-fix-mpt-delivered-amount/README.md): `fixMPTDeliveredAmount`. `DeliveredAmount` for a direct MPT payment that delivers less than `Amount`.
- [XLS-33.3](./33.3-single-asset-vault/README.md): `SingleAssetVault` changes that apply to every MPT ([XLS-65](../XLS-0065-single-asset-vault/README.md)).
- [XLS-33.4](./33.4-permissioned-domains/README.md): `PermissionedDomains` and `SingleAssetVault` `DomainID` changes ([XLS-90](../XLS-0090-multi-purpose-token-domain/README.md)).
- [XLS-33.5](./33.5-dynamic-mpt/README.md): `DynamicMPT` changes ([XLS-94](../XLS-0094-dynamic-MPT/README.md)).
- [XLS-33.6](./33.6-confidential-transfer/README.md): `ConfidentialTransfer` changes ([XLS-96](../XLS-0096-confidential-mpt/README.md)).
- [XLS-33.7](./33.7-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Locked `MPToken` deletion check, and enforcing MPT balance and transfer invariants.
- [XLS-33.8](./33.8-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. Exact MPT transfer fee arithmetic, and invariants for issuance flags and `MPToken` deletion.
- [XLS-33.9](./33.9-mptokens-v2/README.md): `MPTokensV2` (Draft). MPTs on the DEX and the AMM ([XLS-82](../XLS-0082-mpt-dex/README.md)).
- [XLS-33.10](./33.10-confidential-mpt-key-rotation/README.md): `ConfidentialMPTKeyRotation` (Draft). Confidential MPT key rotation ([XLS-99](../XLS-0099-confidential-mpt-key-rotation/README.md)).
