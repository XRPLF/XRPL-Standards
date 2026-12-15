<pre>
  xls: 74
  title: Account Permissions
  description: Formalization of different types of transaction-based account permissions for subset capabilities
  implementation: https://github.com/XRPLF/rippled/pull/5354
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/217
  created: 2024-08-21
  updated: 2026-12-07
</pre>

# Account Permissions

## 1. Abstract

This document formalizes different types of transaction-based account permissions. Permissions include all transactions, a single transaction, or a subset of a transaction's capabilities.

## 2. Motivation

Global signer lists and regular keys currently provide an all-or-nothing model of access control: any key or signer list that can sign for an account can submit all transaction types on its behalf. For many operational setups—for example, token issuers that want separate controls for minting, trustline management, and account configuration—this makes it hard to apply least-privilege practices and increases the blast radius of compromised keys.

This XLS defines a shared, transaction-oriented account-permission namespace that other features can build on, such as permission delegation in [XLS-75 §3.1.2.1](../XLS-0075-permission-delegation/README.md#3121-permissions) and multiple signer lists in [XLS-49 §3.1.2.1](../XLS-0049-multiple-signer-lists/README.md#3121-signerlistid). By standardizing how permissions are represented, implementations can provide more granular, interoperable authorization schemes while preserving compatibility with existing global signer lists.

### 2.1. Amendments

This XLS has no amendment of its own. It defines a namespace that other specifications use:

- `PermissionDelegationV1_1`, as described in [XLS-75 §3.1.2.1](../XLS-0075-permission-delegation/README.md#3121-permissions):
  - uses the transaction type permissions and the granular permissions of this XLS in the `PermissionValue` field.

## 3. Specification

### 3.1. Overview

This XLS introduces transaction-type-level permissions that can be used for multiple signer lists and other features which require fine-grained control over what transactions an account may authorize.

Currently, it's all or nothing - global signer lists and regular keys can do all transactions. Sometimes you want to provide an account permissions to a subset of features, like with `NFTokenMinter` - maybe a few transaction types (e.g. all AMM transaction), or a single transaction type (e.g. `NFTokenMint`), or even some portion of a transaction type (e.g. authorizing trustlines).

This standard formalizes those transaction-type permissions, and also adds more granular permission options.

#### 3.1.1. Background: Integer Types

An [integer](https://www.techtarget.com/whatis/definition/integer) is a whole number, a number with no decimals. It is usually shortened to `int` in programming languages.

Lower-level languages, such as C++ (the language that `rippled` is written in), have two main types of integers: unsigned and signed. An unsigned integer represents only nonnegative integers (positive integers and 0), while a signed integer represents both positive and negative integers (and 0, which is neither).

The XRPL supports many types of integers. Most of them are unsigned. The difference between the different types is the size: the number of bits used to represent the number. A bit is a value that can be either `0` or `1`, the lowest level of data that a computer supports; all other data types are implemented as bits at their lowest level. One bit can only have two values (`0` and `1`), but two bits can have four values (`00` or `0`, `01` or `1`, `10` or `2`, `11` or `3`). So $n$ bits can represent $2^n$ possible values ($0$ to $2^n-1$).

| Number of Bits | Number of Possible Values | Possible Values (in [Binary](https://www.lifewire.com/how-to-read-binary-4692830) and Decimal)                                             |
| -------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 1              | $2^1$ or 2                | `0` <br> `1`                                                                                                                               |
| 2              | $2^2$ or 4                | `00` or `0` <br> `01` or `1` <br> `10` or `2` <br> `11` or `3`                                                                             |
| 3              | $2^3$ or 8                | `000` or `0` <br> `001` or `1` <br> `010` or `2` <br> `011` or `3` <br> `100` or `4` <br> `101` or `5` <br> `110` or `6` <br> `111` or `7` |

And so on.

An integer type name includes information about what type of integer it is (signed vs. unsigned) and how many bits it uses. So a `UInt8` is an unsigned integer that uses 8 bits (the `U` stands for "unsigned"), and an `Int16` is a signed integer that uses 16 bits (if the `U` is omitted, it's a signed integer).

The integer types that the XRPL supports are as follows:

| Name      | Range                           | Example Field         |
| --------- | ------------------------------- | --------------------- |
| `UInt8`   | 0-255                           | `sfTransactionResult` |
| `UInt16`  | 0-65,535                        | `sfTransactionType`   |
| `UInt32`  | 0-4,294,967,295                 | `sfSequence`          |
| `UInt64`  | $0-2^{64}{\text -}1$            | `sfExchangeRate`      |
| `UInt96`  | $0-2^{96}{\text -}1$            | None right now        |
| `UInt128` | $0-2^{128}{\text -}1$           | `sfEmailHash`         |
| `UInt160` | $0-2^{160}{\text -}1$           | `sfTakerPaysCurrency` |
| `UInt192` | $0-2^{192}{\text -}1$           | `sfMPTokenIssuanceID` |
| `UInt256` | $0-2^{256}{\text -}1$           | `sfNFTokenID`         |
| `UInt384` | $0-2^{384}{\text -}1$           | None right now        |
| `UInt512` | $0-2^{512}{\text -}1$           | None right now        |
| `Int32`   | $-2^{31}$ to $2^{31}{\text -}1$ | `sfLoanScale`         |
| `Int64`   | $-2^{63}$ to $2^{63}{\text -}1$ | None right now        |

_The `sf` in the above table stands for "Serialized Field"._

`Int64`, `UInt96`, `UInt384` and `UInt512` are reserved type codes. rippled 3.5.0 cannot serialize or parse a field of these types: `STVar.cpp` has no case for them and `STParsedJSON.cpp` does not parse them.

### 3.2. Permissions

A permission is represented by a `UInt32`. In a transaction or ledger entry, a permission is stored in the `PermissionValue` field (`UInt32`).

In JSON, a `PermissionValue` is a string or a number:

- As input, a string is the name of a granular permission (see [Granular Permissions](#35-permission-granular-permissions)) or the name of a transaction type. A transaction type name gives the transaction type permission for that type. A number is the permission value. A string that is not one of these names, for example a number in a string (`"65537"`), is not accepted. The JSON parser returns an `invalidParams` error ("Field '...' has invalid data.").
- As output, a value that names a granular permission or an existing transaction type is shown as that name. Other values are shown as a number.

### 3.3. Permission: Global Permission

Every `SignerList` ledger entry has a `SignerListID` value of `0`, and that signer list can sign any transaction for the account. [XLS-49 §3.1.2.1](../XLS-0049-multiple-signer-lists/README.md#3121-signerlistid) (Draft) proposes to use `SignerListID` values from this namespace, with `0` as the global signer list.

**`0`: all permissions**

The value `0` does not name a transaction type or a granular permission. [XLS-75 §3.2.3.1](../XLS-0075-permission-delegation/README.md#3231-data-verification) does not accept it in a `PermissionValue`.

### 3.4. Permission: Transaction Type Permissions

A transaction type is represented by a `UInt16`.

In this scheme, each transaction type is assigned a corresponding permission value derived from its serialized transaction type identifier.

**`1` to `65536` ($2^{16}$): all transaction types** (1 + their serialized value, which is represented by a `UInt16`)

For example, `Payment` (transaction type `0`) has the permission value `1`, and `TrustSet` (transaction type `20`) has the permission value `21`. A value in this range names a transaction type permission only if a transaction type with the value minus 1 exists.

Each new transaction type gets a permission value in this range automatically. A feature that uses these permissions can still limit which transaction types it accepts. For example, [XLS-75](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions) lists the transaction types that cannot be delegated.

#### 3.4.1. `Batch` Transactions

The `Batch` transaction type ([XLS-56 §2.2](../XLS-0056-batch/README.md#22-transaction-batch)) has a permission value (`72`), but [XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions) does not accept it, since a `Batch` transaction on its own does not do anything. A `Batch` transaction cannot have a `Delegate` field ([XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)). Each inner transaction can have its own `Delegate` field, and that delegate needs a permission for the inner transaction.

### 3.5. Permission: Granular Permissions

These permissions would support control over some smaller portion of a transaction, rather than being able to do all of the functionality that the transaction allows.

We are able to include these permissions because of the gap between the size of the `UInt16` and the `UInt32` (the size of the `PermissionValue` and `SignerListID` fields).

Each granular permission applies to one transaction type. It allows only the flags and fields listed below. In addition, each granular permission allows the universal flags (`tfFullyCanonicalSig` and `tfInnerBatchTxn`) and all the common transaction fields: `TransactionType`, `Flags`, `SourceTag`, `Account`, `Sequence`, `PreviousTxnID`, `LastLedgerSequence`, `AccountTxnID`, `Fee`, `OperationLimit`, `Memos`, `SigningPubKey`, `TicketSequence`, `TxnSignature`, `Signers`, `NetworkID`, `Delegate`, `Sponsor`, `SponsorFlags`, and `SponsorSignature`. A transaction that uses granular permissions can include only these fields and the fields in the table. A field that is required for the transaction type is required here too.

Each granular permission value must be larger than 65536, the highest transaction type permission value. The values in use start at `65537`, so they do not overlap a transaction type permission. `rippled` rejects only values of 65535 or lower at startup, so a new value must be chosen with this rule in mind.

A feature can accept a granular permission for a transaction type even if it does not accept the transaction type permission for that type. For example, [XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions) does not accept `AccountSet`, but it accepts `AccountDomainSet`.

| Value   | Name                     | Transaction Type     | Allowed Flags   | Allowed Fields                                                                     | Description                                                                                                       |
| ------- | ------------------------ | -------------------- | --------------- | ---------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `65537` | `TrustlineAuthorize`     | `TrustSet`           | `tfSetfAuth`    | `LimitAmount`                                                                      | Authorize a trustline.                                                                                            |
| `65538` | `TrustlineFreeze`        | `TrustSet`           | `tfSetFreeze`   | `LimitAmount`                                                                      | Freeze a trustline.                                                                                               |
| `65539` | `TrustlineUnfreeze`      | `TrustSet`           | `tfClearFreeze` | `LimitAmount`                                                                      | Unfreeze a trustline.                                                                                             |
| `65540` | `AccountDomainSet`       | `AccountSet`         | None            | `Domain`                                                                           | Modify the domain of an account.                                                                                  |
| `65541` | `AccountEmailHashSet`    | `AccountSet`         | None            | `EmailHash`                                                                        | Modify the `EmailHash` of an account.                                                                             |
| `65542` | `AccountMessageKeySet`   | `AccountSet`         | None            | `MessageKey`                                                                       | Modify the `MessageKey` of an account.                                                                            |
| `65543` | `AccountTransferRateSet` | `AccountSet`         | None            | `TransferRate`                                                                     | Modify the transfer rate of an account.                                                                           |
| `65544` | `AccountTickSizeSet`     | `AccountSet`         | None            | `TickSize`                                                                         | Modify the tick size of an account.                                                                               |
| `65545` | `PaymentMint`            | `Payment`            | None            | `Destination`, `Amount`, `SendMax`, `InvoiceID`, `DestinationTag`, `CredentialIDs` | Send a payment for a currency where the sending account is the issuer.                                            |
| `65546` | `PaymentBurn`            | `Payment`            | None            | `Destination`, `Amount`, `SendMax`, `InvoiceID`, `DestinationTag`, `CredentialIDs` | Send a payment for a currency where the destination account is the issuer.                                        |
| `65547` | `MPTokenIssuanceLock`    | `MPTokenIssuanceSet` | `tfMPTLock`     | `MPTokenIssuanceID`, `Holder`                                                      | Use the `MPTokenIssuanceSet` transaction to lock (freeze) the issuance, or one holder if `Holder` is present.     |
| `65548` | `MPTokenIssuanceUnlock`  | `MPTokenIssuanceSet` | `tfMPTUnlock`   | `MPTokenIssuanceID`, `Holder`                                                      | Use the `MPTokenIssuanceSet` transaction to unlock (unfreeze) the issuance, or one holder if `Holder` is present. |

`PaymentMint` and `PaymentBurn` apply only to direct payments of a token. They do not apply to XRP payments or to cross-currency payments. [XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks) specifies how a delegated transaction is checked against the granular permissions that the delegate holds.

### 3.6. Adding Additional Granular Types

Many other granular permissions may be added. There is capacity for a total of 4,294,901,759 granular permissions, given the limits of the size of the `UInt32` vs. the size of the `UInt16` (for transaction types).

Some other potential examples include:

- `SponsorFee` - the ability to sponsor the fee of another account
- `SponsorReserve` - the ability to sponsor the reserve of another account or object

[XLS-68 §3.1.6](../XLS-0068-sponsored-fees-and-reserves/README.md#316-sponsorship-resolution-rules) does not define these permissions. No granular permission authorizes sponsorship.

#### 3.6.1. Limitations

The set of permissions must be hard-coded. No custom configurations are allowed. For example, we cannot add permissions based on specific currencies - the best you could theoretically do on that front is XRP vs. issued currency.

In addition, each permission needs to be implemented on its own in the source code, so adding a new permission requires an amendment.

## 4. Rationale

This XLS defines a shared `UInt32` namespace for account permissions so that multiple features (such as multiple signer lists, delegation, or other future mechanisms) can rely on a consistent set of values. Mapping the global permission to `0`, transaction-type permissions to `1 + TxType`, and granular permissions to higher values uses the gap between the `UInt16` transaction type space and the `UInt32` size of `SignerListID` efficiently while keeping the scheme easy to reason about.

Alternative approaches, such as defining separate permission spaces for each feature or using feature-specific bitmasks, were rejected because they would fragment the permission model and make interoperability between features more difficult.

## 5. Security Considerations

Giving permissions to other parties requires a high degree of trust, especially when the delegated account can potentially access funds (the `Payment` permission) or charge reserves (any transaction that can create objects). In addition, any account that has permissions for the entire `AccountSet`, `SetRegularKey`, or `SignerListSet` transactions can give themselves any permissions even if this was not originally part of the intention. The same is true for `DelegateSet`. For this reason, [XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions) does not allow delegation of these transaction types or of `AccountDelete`.

With granular permissions, however, users can give permissions to other accounts for only parts of transactions without giving them full control. This is especially helpful for managing complex transaction types like `AccountSet`.

# Appendix

## Appendix A: FAQ

### A.1: Could we add additional permission values for different groups of transactions, like all NFT transactions or all AMM transactions?

Theoretically, yes. However, that can also easily be handled with a group of transaction-level permissions. If you think there is a need for this that isn't already addressed by having a group of permissions, please explain in a comment below.
