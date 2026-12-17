<pre>
  xls: 47
  title: Price Oracles on XRP Ledger
  description: On-chain PriceOracle object to bridge blockchain and external world data for decentralized applications
  implementation: https://github.com/XRPLF/rippled/pull/4789
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/129
  created: 2023-08-18
  updated: 2026-12-15
</pre>

# Price Oracles on XRP Ledger

## 1. Abstract

This proposal adds an on-chain `PriceOracle` object to the XRP Ledger. This document outlines a new protocol for price oracles on the XRP Ledger, and provides guidelines for developers and system architects to implement and utilize this solution effectively. This proposal introduces a new on-ledger `PriceOracle` object and the transactions to create, delete, and update the `PriceOracle`. It also adds the `get_aggregate_price` API, to retrieve an `aggregate mean`, `trimmed mean`, and `median` for the provided price oracles. This feature requires an amendment.

## 2. Motivation

A blockchain oracle is a system or service that acts as a bridge between a blockchain network and the external world, providing off-chain data or information to decentralized applications (dApps) on the blockchain. Oracles are used to bring real-world data, for instance market prices, exchange rates, interest rates, or weather conditions onto the blockchain, enabling dApps to access and utilize information that resides outside the blockchain.

### 2.1. Amendments

- `PriceOracle` (`featurePriceOracle`): the original amendment. It adds the `CURRENCY` type, the `PriceOracle` ledger entry (`Oracle` in rippled), the `OracleSet` and `OracleDelete` transactions, and the `get_aggregate_price` RPC. The rules in this document apply under `PriceOracle` unless they name a later amendment.
- `fixPriceOracleOrder`, as described in [XLS-47.1](./47.1-fix-price-oracle-order/README.md):
  - `OracleSet` stores the `PriceDataSeries` of a new `PriceOracle` sorted by token pair, the same order that an update uses
- `fixIncludeKeyletFields`, as described in [XLS-47.2](./47.2-fix-include-keylet-fields/README.md):
  - `OracleSet` stores `OracleDocumentID` on the `PriceOracle` object when it creates or updates the object
- `Sponsor` ([XLS-68](../XLS-0068-sponsored-fees-and-reserves/README.md)), as described in [XLS-47.3](./47.3-sponsor/README.md):
  - a sponsor can pay the fee of `OracleSet` and `OracleDelete`, but cannot carry the reserve of a `PriceOracle` object; fee sponsorship is not for an inner transaction of a `Batch`

Other amendments change these transactions through rules that apply to many transaction types. Their specifications hold the rules:

- `PermissionDelegationV1_1`: `OracleSet` and `OracleDelete` can be delegated as whole transactions ([XLS-75 §3.3](../XLS-0075-permission-delegation/README.md#33-transaction-common-fields)). There are no granular permissions for them.
- `BatchV1_1`: `OracleSet` and `OracleDelete` can be inner transactions of a `Batch` ([XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)).

## 3. Specification

This proposal introduces several new transactions to allow for the creation, update, and deletion of the `PriceOracle` object.

**Terminology:**

- **Oracle Provider**: A service or technology that enables the integration of external data and real-world events into a blockchain network.
- **dApp (Decentralized Application)**: An application that is built on a blockchain network and operates using smart contracts or other mechanisms or protocols for their functionality.
- **Token pair**: A (`BaseAsset`, `QuoteAsset`) pair. A token pair identifies one `PriceData` object in a `PriceDataSeries`.

### 3.1. SType: `CURRENCY`

A new type, `STI_CURRENCY`, is introduced to support `BaseAsset` and `QuoteAsset` fields' type `CURRENCY`.

#### 3.1.1. SType Value

`26` (`STI_CURRENCY`). The `BaseAsset` field has field code `1` and the `QuoteAsset` field has field code `2`.

#### 3.1.2. JSON Representation

This type can represent a standard currency code, XRP, or an arbitrary asset as a 160-bit (40 character) hexadecimal string. This type is generally conformant to the XRPL [Currency Codes](https://xrpl.org/currency-formats.html#currency-codes).

The JSON output is a string:

- `"XRP"` for the all-zero value.
- A 3-character code (for example `"USD"`) for a standard currency code whose 3 characters are in the set `A`-`Z`, `a`-`z`, `0`-`9`, and `<>(){}[]|?!@#$%^&*`, other than `XRP`.
- `"1"` for the value `0000000000000000000000000000000000000001`. `OracleSet` does not reject this value in binary input.
- A 40-character uppercase hexadecimal string for all other values.

A JSON input must be a string. These inputs are accepted:

- `""`, `"0"`, or `"XRP"`: the all-zero value.
- 3 characters from the set above: a standard currency code.
- 40 hexadecimal characters, in uppercase or lowercase: that 160-bit value.

All other inputs are not valid. An input that gives the value `0000000000000000000000000000000000000001` or `0000000000000000000000005852500000000000` (the standard-code layout of `XRP`) is also not valid.

#### 3.1.3. Binary Encoding

The value is 160 bits (20 bytes), with no length prefix. It uses the same layout as the currency code in an `AMOUNT` or `ISSUE`. A standard currency code has 12 zero bytes, the 3 ASCII characters, and 5 zero bytes.

#### 3.1.4. Example JSON and Binary Encoding

Below is a JSON example with the `BaseAsset` representing a CUSIP code `912810RR9` as a 160-bit hexadecimal string (the ASCII bytes of `912810RR9`, then 11 zero bytes) and a `QuoteAsset` representing a standard `USD` currency code:

    {
      "PriceData" : {
        "BaseAsset" : "3931323831305252390000000000000000000000",
        "QuoteAsset" : "USD",
        "Scale" : 1,
        "AssetPrice" : "2e4"
      }
    }

**Binary Encoding Example:** `"BaseAsset": "XRP"` encodes as the field ID `011A` and the value `0000000000000000000000000000000000000000`. `"QuoteAsset": "USD"` encodes as the field ID `021A` and the value `0000000000000000000000005553440000000000`.

### 3.2. Ledger Entry: `PriceOracle`

The `PriceOracle` ledger entry represents the `PriceOracle` object on XRP Ledger. In rippled and in the JSON `LedgerEntryType` field, the name of this entry is `Oracle`.

#### 3.2.1. Object Identifier

**Key Space:** `0x52`

**ID Calculation Algorithm:** We compute the `PriceOracle` object ID as the SHA-512Half of the following values, concatenated in order:

- The Oracle space key, `0x0052` (the character `R`), as a 16-bit big-endian value.
- The Owner Account ID, `Owner` (20 bytes).
- The Oracle Document ID, `OracleDocumentID`, as a 32-bit big-endian value. This field describes a unique Price Oracle instance for the given account. The Oracle Document ID is maintained by the Oracle Provider.

The `Owner` and `OracleDocumentID` uniquely identify the `PriceOracle` object and must be passed to the Oracle transactions.

#### 3.2.2. Fields

| Field Name        | Constant | Required    | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                  |
| ----------------- | -------- | ----------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes         | UINT16        | `0x0080`      | Identifies the type of ledger object. The value is `0x0080` (`Oracle`).                                                                                                                                                                                                      |
| Flags             | Yes      | Yes         | UINT32        | `0`           | No flags are defined for this object. The value is always `0`.                                                                                                                                                                                                               |
| Owner             | Yes      | Yes         | ACCOUNT       | N/A           | The account that owns this object and has the update and delete privileges. It is recommended that this account has an associated [`signer list`](https://xrpl.org/set-up-multi-signing.html).                                                                               |
| OracleDocumentID  | Yes      | Conditional | UINT32        | N/A           | The Oracle Document ID of this object. Required if `OracleSet` created or updated the object with `fixIncludeKeyletFields` enabled; see [XLS-47.2](./47.2-fix-include-keylet-fields/README.md). An object that no `OracleSet` changed after that amendment does not have it. |
| Provider          | Yes      | Yes         | BLOB          | N/A           | Identifies an Oracle Provider. It can be URI or any data, for instance `chainlink`. It is 1 to 256 bytes.                                                                                                                                                                    |
| PriceDataSeries   | No       | Yes         | ARRAY         | N/A           | An array of 1 to 10 `PriceData` objects, sorted by token pair after an update, and on create with `fixPriceOracleOrder`. See [`PriceDataSeries`](#3221-pricedataseries) and [XLS-47.1](./47.1-fix-price-oracle-order/README.md).                                             |
| LastUpdateTime    | No       | Yes         | UINT32        | N/A           | The specific point in time when the data was last updated. The `LastUpdateTime` is represented as Unix Time - the number of seconds since January 1, 1970 (00:00 UTC).                                                                                                       |
| URI               | No       | No          | BLOB          | N/A           | An optional [URI](https://datatracker.ietf.org/doc/html/rfc3986) field to reference price data off-chain. It is 1 to 256 bytes.                                                                                                                                              |
| AssetClass        | Yes      | Yes         | BLOB          | N/A           | Describes a type of the assets, for instance "currency", "commodity", "index". It is 1 to 16 bytes.                                                                                                                                                                          |
| OwnerNode         | Yes      | Yes         | UINT64        | N/A           | The page of the owner directory that holds this object.                                                                                                                                                                                                                      |
| PreviousTxnID     | No       | Yes         | HASH256       | N/A           | The hash of the previous transaction to modify this entry (same as on other objects with this field).                                                                                                                                                                        |
| PreviousTxnLgrSeq | No       | Yes         | UINT32        | N/A           | The ledger index of the ledger when this object was most recently updated/created (same as other objects with this field).                                                                                                                                                   |

**Field Details:**

##### 3.2.2.1. `PriceDataSeries`

`PriceDataSeries` is an array of 1 to 10 `PriceData` objects, where `PriceData` represents the price information for a token pair. Each token pair is in the array one time only. After an `OracleSet` update, or on create with `fixPriceOracleOrder` ([XLS-47.1](./47.1-fix-price-oracle-order/README.md)), the array is sorted in ascending order of the 160-bit `BaseAsset` value, then of the 160-bit `QuoteAsset` value. Without `fixPriceOracleOrder`, a new `PriceOracle` keeps the order of the transaction until its first update. `PriceData` includes the following fields:

| Field Name | Required | JSON Type | Internal Type | Description                                                                         |
| ---------- | -------- | --------- | ------------- | ----------------------------------------------------------------------------------- |
| BaseAsset  | Yes      | string    | CURRENCY      | The primary asset within a trading pair.                                            |
| QuoteAsset | Yes      | string    | CURRENCY      | The secondary or quote asset in a trading pair.                                     |
| AssetPrice | No       | string    | UINT64        | The scaled asset price, which is the price value after applying the scaling factor. |
| Scale      | No       | number    | UINT8         | The price's scaling factor.                                                         |

- `BaseAsset` refers to the primary asset within a trading pair. It is the asset against which the price of the quote asset is quoted. The base asset is usually considered the 'primary' asset and forms the basis for trading. Any valid `CURRENCY` value, such as a stock symbol, bond CUSIP, or currency code, is allowed and is stored as a `CURRENCY` value. The `get_aggregate_price` RPC matches it by text form (see [§3.6.1.2](#3612-data-selection)). For example, in the pair BTC/USD, BTC is the base asset; in 912810RR9/BTC, 912810RR9 is the base asset. A new type, `STI_CURRENCY`, is introduced to support the `CURRENCY` field (see [SType: `CURRENCY`](#31-stype-currency)).
- `QuoteAsset` represents the secondary or quote asset in a trading pair. It denotes the price of one unit of the base asset. The quote asset's value is expressed in terms of the base asset. Any valid `CURRENCY` value, such as a currency or a crypto-currency code, is allowed and is stored as a `CURRENCY` value. The `get_aggregate_price` RPC matches it by text form (see [§3.6.1.2](#3612-data-selection)). For example, in the pair BTC/USD, USD is the quote asset; in 912810RR9/BTC, BTC is the quote asset. A new enum value STI_CURRENCY is introduced to support the `CURRENCY` field (see [SType: `CURRENCY`](#31-stype-currency)). The `BaseAsset` and `QuoteAsset` together form a trading pair, and their relationship determines the price at which one asset can be exchanged for another. `BaseAsset` and `QuoteAsset` must not be equal.
- `AssetPrice` is the scaled asset price, which is the price value after applying the scaling factor. This is an optional field. It is not included if the last update transaction didn't include the `BaseAsset`/`QuoteAsset` pair. In JSON output, `AssetPrice` is a hexadecimal string, as for other `UINT64` fields. A JSON input can be a hexadecimal string or a non-negative integer up to 4294967295. Use a hexadecimal string for a larger value.
- `Scale` is the price's scaling factor. It represents the price's precision level. For instance, if `Scale` is `6` and the original price is `0.155` then the scaled price is `155000`. Formally, $scaledPrice = originalPrice*{10}^{scale}$. Valid `Scale` range is {0-20}. An omitted `Scale` field implies a value of 0, and a `Scale` field with the value 0 is not allowed. This is an optional field. It is not included if the last update transaction didn't include the `BaseAsset`/`QuoteAsset` pair.

#### 3.2.3. Ownership

**Owner:** `Owner`. `Owner` is the account that owns this object and has the update and delete privileges.

**Directory Registration:** The object is in the owner directory of `Owner`. `OwnerNode` holds the page of that directory.

#### 3.2.4. Reserves

**Reserve Requirement:** Custom

A `PriceOracle` with 1 to 5 `PriceData` objects adds 1 to the owner's `OwnerCount`. A `PriceOracle` with 6 to 10 `PriceData` objects adds 2. An `OracleSet` that changes the size of the array across this limit changes the `OwnerCount` by the difference.

#### 3.2.5. Deletion

**Deletion Transactions:** `OracleDelete`, `AccountDelete`

**Deletion Conditions:**

1. Only the `Owner` has the delete privileges.

**Account Deletion Blocker:** No. `AccountDelete` deletes each `PriceOracle` that the account owns, removes it from the owner directory, and releases its reserve (one or two `OwnerCount`, see [Reserves](#324-reserves)). See [XLS-7 §3.1.5](../XLS-0007-deletable-accounts/README.md#315-deletion).

#### 3.2.6. Invariants

No invariant is specific to `PriceOracle`, `OracleSet`, or `OracleDelete`. A `PriceOracle` is never sponsored, so no sponsorship count applies to it.

#### 3.2.7. RPC Name

**RPC Type Name:** `oracle`

The `type` filter of `account_objects` and `ledger_data` accepts `oracle`, or `Oracle` in any letter case. `account_objects` with `deletion_blockers_only` does not return `PriceOracle` objects, because they do not block account deletion.

#### 3.2.8. Example JSON

`Provider` is the hexadecimal form of the ASCII text `provider`, and `AssetClass` is the hexadecimal form of `currency`. `AssetPrice` `4a` is 74, so with `Scale` 2 the price is 0.74.

    {
        "LedgerEntryType": "Oracle",
        "Flags": 0,
        "Owner": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34,
        "Provider": "70726F7669646572",
        "AssetClass": "63757272656E6379",
        "PriceDataSeries": [
          {
            "PriceData": {
              "BaseAsset": "XRP",
              "QuoteAsset": "USD",
              "AssetPrice": "4a",
              "Scale": 2
            }
          }
        ],
        "LastUpdateTime": 1743609414,
        "OwnerNode": "0",
        "PreviousTxnID": "C53ECF838647FA5A4C780377025FEC7999AB4182590510CA461444B207AB74A9",
        "PreviousTxnLgrSeq": 56865244
    }

### 3.3. Transaction: `OracleSet`

We define a new transaction **OracleSet** for creating or updating a `PriceOracle` instance. See [Appendix A](#appendix-a-oracle-provider-setup) for the steps the Oracle Provider takes before it submits the transaction to create a new `PriceOracle` instance.

#### 3.3.1. Fields

| Field Name       | Required    | JSON Type        | Internal Type | Default Value | Description                                                                                                                                                                                                     |
| ---------------- | ----------- | ---------------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType  | Yes         | string           | UINT16        | `OracleSet`   | Indicates a new transaction type `OracleSet`. The type code is `51`.                                                                                                                                            |
| Account          | Yes         | string           | ACCOUNT       | N/A           | The XRPL account that has update and delete privileges on the Oracle being set. This field corresponds to the `Owner` field on the `PriceOracle` ledger object.                                                 |
| OracleDocumentID | Yes         | number or string | UINT32        | N/A           | A unique identifier of the Price Oracle for the given Account.                                                                                                                                                  |
| Provider         | Conditional | string           | BLOB          | N/A           | Identifies an Oracle Provider. `Provider` must be included when creating a new instance of `PriceOracle`. It can be optionally included on update, in which case it has to match the current `Provider` value.  |
| URI              | No          | string           | BLOB          | N/A           | An optional field to reference the price data off-chain.                                                                                                                                                        |
| AssetClass       | Conditional | string           | BLOB          | N/A           | Describes the asset's type. `AssetClass` must be included when creating a new instance of `PriceOracle`. It can be optionally included on update, in which case it has to match the current `AssetClass` value. |
| LastUpdateTime   | Yes         | number           | UINT32        | N/A           | The specific point in time when the data was last updated. `LastUpdateTime` is represented in Unix Time.                                                                                                        |
| PriceDataSeries  | Yes         | array            | ARRAY         | N/A           | An array of 1 to 10 `PriceData` objects. See [`PriceDataSeries`](#3311-pricedataseries).                                                                                                                        |

**Field Details:**

##### 3.3.1.1. `PriceDataSeries`

`PriceDataSeries` is an array of 1 to 10 `PriceData` objects, where `PriceData` represents the price information for a token pair. A `PriceData` object can have only the following fields:

- `BaseAsset` is the asset to be priced.
- `QuoteAsset` is the denomination in which the prices are expressed.
- `AssetPrice` is the scaled asset price, which is the price value after applying the scaling factor. On update, a `PriceData` object without `AssetPrice` deletes that token pair from the object. On create, every `PriceData` object must have `AssetPrice`. A JSON input can be a hexadecimal string or a non-negative integer up to 4294967295. Use a hexadecimal string for a larger value.
- `Scale` is the price's scaling factor, with a valid range of values {1-20}. The `Scale` field must be omitted when the `Scale` value is 0. An omitted `Scale` field implies a value of 0.

A `PriceData` object that does not have `BaseAsset` or `QuoteAsset`, that has another field, or that has `Scale` set to 0 does not match the `PriceData` format. Such a transaction is rejected as malformed before the checks in [Failure Conditions](#333-failure-conditions) run.

#### 3.3.2. Transaction Fee

The standard transaction fee applies, except that an inner transaction of a `Batch` has a `Fee` of `"0"` (see [XLS-56 §2.2.1.1](../XLS-0056-batch/README.md#2211-rawtransactions)). With `Sponsor`, each signer in `SponsorSignature.Signers` adds one base fee to the minimum `Fee` ([XLS-68 §3.6.2](../XLS-0068-sponsored-fees-and-reserves/README.md#362-transaction-fee)).

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. The `PriceOracle` amendment is not enabled. (`temDISABLED`)
2. The common transaction checks fail, for example `Flags` has a flag other than the universal flags (`temINVALID_FLAG`), `Fee` is malformed (`temBAD_FEE`), or `Account` is the zero account (`temBAD_SRC_ACCOUNT`).
3. `PriceDataSeries` is empty. (`temARRAY_EMPTY`)
4. `PriceDataSeries` has more than 10 objects. (`temARRAY_TOO_LARGE`)
5. `Provider` is present and is empty or longer than 256 bytes. (`temMALFORMED`)
6. `URI` is present and is empty or longer than 256 bytes. (`temMALFORMED`)
7. `AssetClass` is present and is empty or longer than 16 bytes. (`temMALFORMED`)

Checks 1 and 2 are the common checks of every transaction, in that order. Checks 3 to 7 are specific to `OracleSet`. The signature check of the common checks runs after check 7.

##### 3.3.3.2. Protocol-Level Failures

The common checks of every transaction run first, in this order: sequence number or ticket, `LastLedgerSequence` and `AccountTxnID`, sponsor, delegate permission, signature and authorization, fee. A failure in these checks is the result of the transaction. For example, an `OracleSet` with a past `Sequence` and a `LastUpdateTime` outside the window returns `tefPAST_SEQ`, not `tecINVALID_UPDATE_TIME`.

The checks below are in this order. Some of them return a `tem` code, but they are done with the ledger state, after the `LastUpdateTime` checks.

1. The `Account` account does not exist. (`terNO_ACCOUNT`)
2. `LastUpdateTime` is less than 946,684,800 (the start of the XRPL epoch, 2000-01-01 00:00 UTC, in Unix time). (`tecINVALID_UPDATE_TIME`)
3. `LastUpdateTime` minus 946,684,800 is not in the range of the close time minus 300 seconds to the close time plus 300 seconds, inclusive. (`tecINVALID_UPDATE_TIME`) The close time is the `closeTime` of the ledger view that the transaction applies to, in seconds since the XRPL epoch. In the open ledger, this is the close time of the parent ledger. When the server builds the next ledger, it is the close time of the parent ledger plus the close time resolution.
4. A `PriceData` object has `BaseAsset` equal to `QuoteAsset`. (`temMALFORMED`)
5. `PriceDataSeries` has the same token pair more than one time. (`temMALFORMED`)
6. A `PriceData` object has `Scale` greater than 20. (`temMALFORMED`)
7. The object does not exist and a `PriceData` object does not have `AssetPrice`. (`temMALFORMED`)

   Checks 4 to 7 run on each `PriceData` object in array order. The first object that fails a check gives the result.

8. The object exists and `LastUpdateTime` is not greater than the `LastUpdateTime` of the object. (`tecINVALID_UPDATE_TIME`)
9. The object exists and `Provider` or `AssetClass` is present and is not equal to the value in the object. (`temMALFORMED`)
10. The object exists and a `PriceData` object without `AssetPrice` names a token pair that is not in the object. (`tecTOKEN_PAIR_NOT_FOUND`)
11. The object does not exist and `Provider` or `AssetClass` is not present. (`temMALFORMED`)
12. After the update, the object has no token pairs. (`tecARRAY_EMPTY`)
13. After the update, the object has more than 10 token pairs. (`tecARRAY_TOO_LARGE`)
14. The account balance, before the fee is charged, is less than the reserve for its `OwnerCount` plus the reserve change of this transaction (see [Reserves](#324-reserves)). (`tecINSUFFICIENT_RESERVE`) With `Sponsor`, the reserve uses the account reserve calculation of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation); see [XLS-47.3](./47.3-sponsor/README.md).
15. The object does not exist, and the owner directory of `Account` cannot take another entry. (`tecDIR_FULL`)

Because the object ID includes `Account`, the `Account` is always the `Owner` of an object that the transaction finds. Outside a `Batch`, the transaction is signed by the `Account` account, its signers, or an authorized `Delegate` account (see [XLS-75](../XLS-0075-permission-delegation/README.md)), in the same manner as other transactions. An inner transaction of a `Batch` is unsigned; the `Batch` authorizes it.

#### 3.3.4. State Changes

An `OracleSet` transaction uniquely identifies a `PriceOracle object` with its `Account` and `OracleDocumentID` fields.

1. If such an object does not yet exist in the ledger, it is created and added to the owner directory of `Account`. Otherwise, the existing object is updated.
2. On create, `Owner` is set to `Account`, and `Provider`, `AssetClass`, and `URI` (if present) are copied from the transaction. On update, `URI` is copied from the transaction if present. `Provider` and `AssetClass` do not change.
3. `LastUpdateTime` is copied from the transaction.
4. On create, the `PriceDataSeries` of the transaction is copied to the object in the transaction order. `fixPriceOracleOrder` sorts it by token pair; see [XLS-47.1](./47.1-fix-price-oracle-order/README.md).
5. On update, the `PriceDataSeries` of the object is changed like so:
   1. `PriceData` objects for (`BaseAsset`, `QuoteAsset`) token pairs that appear in the transaction but not the object are copied to the object.
   2. `PriceData` objects for token pairs that appear in both the transaction and the object, and have `AssetPrice` in the transaction, have `AssetPrice` overwritten in the object. `Scale` is overwritten if the transaction has `Scale`, and is omitted otherwise.
   3. `PriceData` objects for token pairs that appear in both the transaction and the object and have `AssetPrice` missing in the transaction are deleted from the object.
   4. `PriceData` objects for token pairs that appear only in the object have `AssetPrice` and `Scale` removed. These fields are omitted from the object to signify that the price is outdated.
   5. The resulting array is sorted by token pair (see [`PriceDataSeries`](#3221-pricedataseries)).

   The order of token pairs in the transaction is not important because the token pair uniquely identifies the location of the `PriceData` object in the `PriceDataSeries` array of the `PriceOracle` object.

6. `fixIncludeKeyletFields`: `OracleDocumentID` is set on the object if it is not present. See [XLS-47.2](./47.2-fix-include-keylet-fields/README.md).
7. `PreviousTxnID`, and `PreviousTxnLgrSeq` are set in the same manner as for an `AccountSet` transaction.
8. The `OwnerCount` of the account changes by the difference in the reserve count before and after the transaction: 0 for no object, 1 for 1 - 5 objects, 2 for 6 - 10 objects.

#### 3.3.5. Example JSON

This transaction creates a `PriceOracle` object for `Account` and document ID 34 if the object does not exist, or updates it. [§3.5.5](#355-example-response) shows the object after the transaction creates it. `AssetPrice` `2e4` is 740, so with `Scale` 3 the price is 0.74.

    {
        "TransactionType": "OracleSet",
        "Account": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34,
        "Fee": "10",
        "Sequence": 12,
        "Provider": "70726F7669646572",
        "LastUpdateTime": 1743609014,
        "AssetClass": "63757272656E6379",
        "PriceDataSeries": [
          {
            "PriceData": {
              "BaseAsset": "XRP",
              "QuoteAsset": "USD",
              "AssetPrice": "2e4",
              "Scale": 3
            }
          }
        ]
    }

### 3.4. Transaction: `OracleDelete`

We define a new transaction **OracleDelete** for deleting an Oracle instance.

#### 3.4.1. Fields

| Field Name       | Required | JSON Type        | Internal Type | Default Value  | Description                                                                                                                                   |
| ---------------- | -------- | ---------------- | ------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType  | Yes      | string           | UINT16        | `OracleDelete` | Indicates a new transaction type `OracleDelete`. The type code is `52`.                                                                       |
| Account          | Yes      | string           | ACCOUNT       | N/A            | The account that has the Oracle update and delete privileges. This field corresponds to the `Owner` field on the `PriceOracle` ledger object. |
| OracleDocumentID | Yes      | number or string | UINT32        | N/A            | A unique identifier of the Price Oracle for the given Account.                                                                                |

#### 3.4.2. Transaction Fee

The standard transaction fee applies, except that an inner transaction of a `Batch` has a `Fee` of `"0"` (see [XLS-56 §2.2.1.1](../XLS-0056-batch/README.md#2211-rawtransactions)). With `Sponsor`, each signer in `SponsorSignature.Signers` adds one base fee to the minimum `Fee` ([XLS-68 §3.6.2](../XLS-0068-sponsored-fees-and-reserves/README.md#362-transaction-fee)).

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

1. The `PriceOracle` amendment is not enabled. (`temDISABLED`)
2. The common transaction checks fail, for example `Flags` has a flag other than the universal flags (`temINVALID_FLAG`), `Fee` is malformed (`temBAD_FEE`), or `Account` is the zero account (`temBAD_SRC_ACCOUNT`).

`OracleDelete` has no other checks before it reads the ledger.

##### 3.4.3.2. Protocol-Level Failures

The common checks of every transaction run first, in this order: sequence number or ticket, `LastLedgerSequence` and `AccountTxnID`, sponsor, delegate permission, signature and authorization, fee. A failure in these checks is the result of the transaction.

1. The `Account` account doesn't exist. (`terNO_ACCOUNT`)
2. Object with the Oracle Object ID doesn't exist. (`tecNO_ENTRY`)

Because the object ID includes `Account`, the `Account` is always the `Owner` of an object that the transaction finds. Outside a `Batch`, the transaction is signed by the `Account` account, its signers, or an authorized `Delegate` account (see [XLS-75](../XLS-0075-permission-delegation/README.md)), in the same manner as other transactions. An inner transaction of a `Batch` is unsigned; the `Batch` authorizes it.

#### 3.4.4. State Changes

1. **OracleDelete** transaction deletes the `PriceOracle` object from the ledger and removes it from the owner directory of `Account`.
2. On success the owner's `OwnerCount` is reduced by one or two depending on the `PriceDataSeries` array size (see [Reserves](#324-reserves)).

#### 3.4.5. Example JSON

    {
        "TransactionType": "OracleDelete",
        "Account": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34,
        "Fee": "10",
        "Sequence": 13
    }

### 3.5. RPC: `ledger_entry`

An Oracle object can be retrieved with the `ledger_entry` API call by specifying the `account` and `oracle_document_id`.

#### 3.5.1. Request Fields

| Field Name                | Required    | JSON Type        | Description                                                                                                                                                                                          |
| ------------------------- | ----------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| oracle                    | Yes         | object or string | Identifies the Oracle object by `account` and `oracle_document_id`, or by its object ID as a 64-character hexadecimal string. The string `"0"` is accepted as a zero ID and returns `entryNotFound`. |
| oracle.account            | Conditional | string           | The Oracle's account. Required if `oracle` is an object.                                                                                                                                             |
| oracle.oracle_document_id | Conditional | number or string | A unique identifier of the Price Oracle for the given Account. Required if `oracle` is an object.                                                                                                    |

#### 3.5.2. Response Fields

The common `ledger_entry` response fields apply. `index` is the object ID, and `node` is the `PriceOracle` object (or `node_binary` if `binary` is `true`).

#### 3.5.3. Failure Conditions

The common `ledger_entry` checks run first: the request has more than one ledger entry selector (`invalidParams`), or the ledger is not found (the common ledger lookup errors). Then:

1. `oracle` is not an object, and is not a 256-bit hexadecimal string. The string `"0"` is accepted as a zero ID (see check 6). (`malformedRequest`)
2. `oracle.account` is missing or `null`. (`malformedRequest`)
3. `oracle.account` is not `null` and is not a valid, nonzero account address. (`malformedAccount`)
4. `oracle.oracle_document_id` is missing or `null`. (`malformedRequest`)
5. `oracle.oracle_document_id` is not `null` and is not an unsigned 32-bit integer or a string that holds one. (`malformedDocumentID`)
6. The object does not exist, or the object ID is zero (for example, `oracle` is `"0"`). (`entryNotFound`)
7. The object at the given ID is not a `PriceOracle`. (`unexpectedLedgerType`)

#### 3.5.4. Example Request

    {
         "method": "ledger_entry",
         "params" : [
            {
              "oracle" : {
                "account": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
                "oracle_document_id":  34
              },
              "ledger_index": "validated"
            }
         ]
    }

#### 3.5.5. Example Response

This is a response to the request in [§3.5.4](#354-example-request) after the transaction in [§3.3.5](#335-example-json) created the object. `index` is the object ID of `rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW` and document ID 34. `ledger_hash` and `PreviousTxnID` are example values.

    {
       "index" : "767113B6B76399E02AC3BBFABEFB9679B148495D1C644A2B7D70A303D145C6FD",
       "ledger_hash" : "4BC50C9B0D8515D3EAAE1E74B29A95804346C491EE1A95BF25E4AAB854A6A652",
       "ledger_index" : 56865245,
       "node" : {
          "Flags" : 0,
          "LastUpdateTime" : 1743609014,
          "LedgerEntryType" : "Oracle",
          "Owner" : "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
          "OracleDocumentID" : 34,
          "AssetClass" : "63757272656E6379",
          "Provider": "70726F7669646572",
          "OwnerNode" : "0",
          "PreviousTxnID" : "6F120537D0D212FEA6E11A0DCC5410AFCA95BD98D451D046832E6C4C4398164D",
          "PreviousTxnLgrSeq" : 56865244,
          "PriceDataSeries": [
            {
              "PriceData": {
                "BaseAsset" : "XRP",
                "QuoteAsset" : "USD",
                "Scale" : 3,
                "AssetPrice" : "2e4"
              }
            }
          ],
          "index" : "767113B6B76399E02AC3BBFABEFB9679B148495D1C644A2B7D70A303D145C6FD"
       },
       "status" : "success",
       "validated" : true
    }

### 3.6. RPC: `get_aggregate_price`

`get_aggregate_price` RPC calculates the aggregate price of the specified `PriceOracle` objects, and returns three types of price statistics - mean, median, and trimmed mean if `trim` parameter is included in the request. The `PriceOracle` objects are identified by the Owner Account (`account`) and Oracle Document ID (`oracle_document_id`) fields.

#### 3.6.1. Request Fields

| Field Name     | Required | JSON Type                               | Description                                                                                                                                                         |
| -------------- | -------- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ledger_index   | No       | `string` or `number` (positive integer) | The ledger index of the max ledger to use, or a shortcut string to choose a ledger automatically.                                                                   |
| ledger_hash    | No       | string                                  | A 32-byte hex string for the max ledger version to use.                                                                                                             |
| base_asset     | Yes      | string                                  | The asset to be priced. It uses the JSON format of the `CURRENCY` type.                                                                                             |
| quote_asset    | Yes      | string                                  | The denomination in which the prices are expressed. It uses the JSON format of the `CURRENCY` type.                                                                 |
| oracles        | Yes      | array                                   | An array of 1 to 200 `oracle` objects to aggregate over. See [`oracles`](#3611-oracles).                                                                            |
| trim           | No       | number or string                        | The percentage of outliers to trim. Valid trim range is 1-25. If this parameter is included then the API returns statistics for the trimmed data.                   |
| time_threshold | No       | number or string                        | Used to define a time range in seconds for filtering out older price data. It's an optional parameter and is 0 by default; i.e. there is no filtering in this case. |

`trim`, `time_threshold`, and `oracle_document_id` accept a non-negative integer, or a string that holds an unsigned 32-bit integer.

**Field Details:**

##### 3.6.1.1. `oracles`

`oracles` is an array of `oracle` objects to aggregate over. `oracle` object has two fields:

| Field Name         | Required | JSON Type        | Description                                                    |
| ------------------ | -------- | ---------------- | -------------------------------------------------------------- |
| account            | Yes      | string           | The Oracle's account.                                          |
| oracle_document_id | Yes      | number or string | A unique identifier of the Price Oracle for the given Account. |

If the same `account` and `oracle_document_id` pair is in the array more than one time, only the first one is used.

##### 3.6.1.2. Data Selection

The price data to aggregate is selected based on specific criteria:

1. For each oracle in `oracles`, the `PriceOracle` object is read from the requested ledger. An oracle that does not exist adds no data.
2. If the object has a `PriceData` with the `base_asset`/`quote_asset` pair and an `AssetPrice`, that price and the object's `LastUpdateTime` are added to the data set.
3. If not, the server reads the metadata of up to three transactions in the `PreviousTxnID` chain of the object, starting with the transaction in the object's `PreviousTxnID`. For each transaction, it examines the object fields after that transaction (`FinalFields`, or `NewFields` for the transaction that created the object). The first version that has the pair with an `AssetPrice` adds its price and `LastUpdateTime`. The search stops after the version that created the object, or if a transaction or ledger is not available on the server. If the object's `PreviousTxnID` transaction created the object, there is no earlier version to examine.
   A `PriceData` matches if the text form of its `BaseAsset` and `QuoteAsset` is equal to `base_asset` and `quote_asset`. The text form is the JSON output of the `CURRENCY` type ([§3.1.2](#312-json-representation)): `XRP`, a 3-character code, `1`, or 40 uppercase hexadecimal characters. Thus a request value that is valid but is not in the text form matches no `PriceData`, for example `"0"`, a lowercase hexadecimal value, or the 40-character hexadecimal form of a standard code.
4. Each oracle adds at most one price to the data set. Each price is `AssetPrice` × 10<sup>-`Scale`</sup> (an omitted `Scale` is 0). The server holds the price as an IOU amount with a 16-digit mantissa, so an `AssetPrice` with more than 16 significant digits loses precision. The server first reads an `AssetPrice` of 2<sup>63</sup> or more as a signed 64-bit integer (`AssetPrice` − 2<sup>64</sup>), then applies `Scale`. For example, the largest `AssetPrice`, 2<sup>64</sup> − 1, gives a price of −1 × 10<sup>-`Scale`</sup>. The 16-digit rounding applies to the signed value.
5. If `time_threshold` is greater than 0, let _latest_ be the most recent `LastUpdateTime` in the data set. Prices with a `LastUpdateTime` less than _latest_ - `time_threshold` are removed. If `time_threshold` is not less than _latest_, no prices are removed.

##### 3.6.1.3. Statistics

- `mean` is the sum of the prices divided by the number of prices.
- `standard_deviation` is the sample standard deviation (divided by size - 1). It is `0` if the data set has one price.
- `median` is the middle price of the sorted data set, or the mean of the two middle prices if the size is even.
- For `trimmed_set`, the number of prices to trim from each end of the sorted data set is floor(size × `trim` / 100). `mean`, `size`, and `standard_deviation` are then calculated over the prices that remain.

#### 3.6.2. Response Fields

On success, the response data contains the following fields:

| Field Name                     | Always Present? | JSON Type | Description                                                                                                                                      |
| ------------------------------ | --------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| entire_set                     | Yes             | object    | An object of the following fields: `size`, `mean`, `standard_deviation`.                                                                         |
| entire_set.size                | Yes             | number    | The size of the data set used to calculate the statistics.                                                                                       |
| entire_set.mean                | Yes             | string    | The simple mean.                                                                                                                                 |
| entire_set.standard_deviation  | Yes             | string    | The standard deviation.                                                                                                                          |
| trimmed_set                    | Conditional     | object    | An object, which is included in the response if `trim` fields is set. The object has the following fields: `size`, `mean`, `standard_deviation`. |
| trimmed_set.size               | Conditional     | number    | The size of the data set used to calculate the statistics.                                                                                       |
| trimmed_set.mean               | Conditional     | string    | The simple mean.                                                                                                                                 |
| trimmed_set.standard_deviation | Conditional     | string    | The standard deviation.                                                                                                                          |
| median                         | Yes             | string    | The median.                                                                                                                                      |
| time                           | Yes             | number    | The most recent timestamp out of all `LastUpdateTime` values.                                                                                    |

For a closed or validated ledger, the response also has `ledger_hash`, `ledger_index`, and `validated`. For the open ledger, it has `ledger_current_index` and `validated`, and no `ledger_hash`.

#### 3.6.3. Failure Conditions

The `get_aggregate_price` fails if (in this order):

1. `oracles` is missing. (`invalidParams`)
2. `oracles` is not an array, or the array size is 0, or the array size is greater than 200. (`oracleMalformed`)
3. `base_asset` is missing. (`invalidParams`)
4. `quote_asset` is missing. (`invalidParams`)
5. `trim` is not a non-negative integer or a string that holds an unsigned 32-bit integer. (`invalidParams`)
6. `trim` is 0 or greater than 25. (`invalidParams`)
7. `time_threshold` is not a non-negative integer or a string that holds an unsigned 32-bit integer. (`invalidParams`)
8. `base_asset` is empty, or is not a valid `CURRENCY` JSON input ([§3.1.2](#312-json-representation)). (`invalidParams`)
9. `quote_asset` is empty, or is not a valid `CURRENCY` JSON input. (`invalidParams`)
10. Both `ledger_index` and `ledger_hash` are present, even if each is valid. (`invalidParams`) Otherwise, the ledger is not found, or `ledger_index` or `ledger_hash` is not valid. (the common ledger lookup errors)
11. An object in `oracles` doesn't include `account` or `oracle_document_id`. (`oracleMalformed`)
12. An object in `oracles` has an `account` that is not a valid, nonzero account address, or an `oracle_document_id` that is not valid. (`invalidParams`)

    Checks 11 and 12 run on each object in array order. The first object that fails a check gives the result.

13. The resulting data set is empty. (`objectNotFound`)

#### 3.6.4. Example Request

The 10 oracles each have an XRP/USD `PriceData` with `Scale` 1. Their `AssetPrice` values are 740 to 749 (prices 74.0 to 74.9).

    {
    "method": "get_aggregate_price",
    "params": [
        {
            "ledger_index": "current",
            "base_asset": "XRP",
            "quote_asset": "USD",
            "trim": 20,
            "oracles": [
              {
                "account": "rauERLuC3Ak6YxwneCqG9rw42xjtmtQq36",
                "oracle_document_id": 34
              },
              {
                "account": "rL6dKH3BDeWrTLc9VHpd7WbEs3udV5nABb",
                "oracle_document_id": 56
              },
              {
                "account": "rHkPinyy3m6tMiWDVuhwJdT6SebMa4AZ2J",
                "oracle_document_id": 2
              },
              {
                "account": "rNnmrBVehBYRKzBTKVQbAEMrEyEXoE1gip",
                "oracle_document_id": 7
              },
              {
                "account": "rGGgQv4CDUHHs8bjzWwUoUYvM38PQCzt75",
                "oracle_document_id": 109
              },
              {
                "account": "rs8Pj6QiyySSctQKjpgxct6UxVh26DKxva",
                "oracle_document_id": 1
              },
              {
                "account": "r9ViPhh3UHeMkoZkSAk6EPcJHJyAR3JFj",
                "oracle_document_id": 3
              },
              {
                "account": "rUY8Vqtado2zwTeSZoKcAfKzU9JT6kDPUK",
                "oracle_document_id": 4
              },
              {
                "account": "rsh1LRVgqYw3QqCvxnEZW1Y4YAJF3umkY8",
                "oracle_document_id": 5
              },
              {
                "account": "rL12V7NCufYLJqfRoKoHAJjENxC6QtiPSY",
                "oracle_document_id": 6
              }
            ]
        }
    ]
    }

#### 3.6.5. Example Response

`ledger_current_index` and `time` are example values. With `trim` 20, floor(10 × 20 / 100) = 2 prices are trimmed from each end.

    {
      "entire_set" : {
         "mean" : "74.45",
         "size" : 10,
         "standard_deviation" : "0.3027650354097491666"
      },
      "ledger_current_index" : 25,
      "median" : "74.45",
      "status" : "success",
      "trimmed_set" : {
        "mean" : "74.45",
        "size" : 6,
        "standard_deviation" : "0.1870828693386970693"
      },
      "validated" : false,
      "time" : 1743609014
    }

## 4. Rationale

- **One object for many token pairs.** A provider usually publishes prices for many token pairs at the same time. One `PriceOracle` holds up to 10 token pairs, so one `OracleSet` updates all of them. The reserve is 1 `OwnerCount` for 1 to 5 token pairs and 2 for 6 to 10, so a large object costs more than a small one, but less than one object for each pair.
- **Owner and document ID in the object ID.** The object ID is calculated from `Owner` and `OracleDocumentID`. Thus a client can find an oracle without a search, and only the `Owner` can create, update, or delete it.
- **`CURRENCY` type.** `BaseAsset` and `QuoteAsset` must hold XRP, standard currency codes, and other identifiers such as a CUSIP code. The 160-bit currency code layout of `AMOUNT` and `ISSUE` can hold all of these, so the new type uses the same layout and JSON form. A `PriceData` object does not identify an issuer, because a price applies to an asset, not to one issued token.
- **Integer price and scale.** `AssetPrice` is an unsigned 64-bit integer and `Scale` is a power of 10. Thus the stored price has no rounding, and the price that the provider sends is the price that is stored.
- **Outdated prices.** An update removes `AssetPrice` and `Scale` from each token pair that the transaction does not include. The token pair stays in the object, but a reader can see that the object has no current price for it. `get_aggregate_price` then uses the most recent price from the earlier versions of the object, if it can find one.
- **Bounded `LastUpdateTime`.** `LastUpdateTime` must be within 300 seconds of the ledger close time, and each update must have a greater `LastUpdateTime` than the object. Thus the time in the object is close to the ledger time of the update and never decreases. The ledger does not check when the provider observed the price.
- **Aggregation in an RPC.** The aggregate statistics are calculated by `get_aggregate_price`, not on the ledger. Different applications need different statistics, trim values, and time thresholds, and an RPC does not add transaction cost or ledger state. A client that needs a different method can read the objects with `ledger_entry`.

## 5. Security Considerations

- **Trust in the provider.** The ledger does not verify that a price is correct. It verifies only that the `Owner` (or someone the owner has given access to) authorized the `OracleSet`. A dApp must decide which providers it trusts, and can use more than one oracle with `get_aggregate_price`. A provider should protect the `Owner` account and any delegate account, for example with a [signer list](https://xrpl.org/set-up-multi-signing.html), because a compromised key can publish false prices.
- **Outliers.** One wrong or manipulated price can move the mean. The `median` and the `trim` parameter (up to 25% from each end) decrease the effect of outliers. The `time_threshold` parameter removes prices that are much older than the most recent price.
- **Old data.** An object can keep a price that its provider has not updated for a long time. `get_aggregate_price` returns `time`, the newest `LastUpdateTime` in the data set, and does not check it against the current time. Without a positive `time_threshold`, older prices stay in the data set, so `time` does not show the age of the other prices. To require all prices to be recent, send a positive `time_threshold` and check `time` against the current time. A client must not use prices that are too old for its use.
- **Ledger validation.** The result of `get_aggregate_price` is from the ledger that the request selects. A result with `validated` set to `false` can change. A client that acts on a price should use a validated ledger.
- **Text-form match.** `get_aggregate_price` matches `base_asset` and `quote_asset` by text form (see [§3.6.1.2](#3612-data-selection)). A client that sends a valid value in another form gets `objectNotFound`, not a wrong price.
- **Resource use.** Each `PriceOracle` needs an owner reserve, which limits the number of objects that one account can create. `get_aggregate_price` accepts at most 200 oracles and reads at most 3 earlier transactions for each oracle, which limits the work of one request.

# Appendix

## Appendix A: Oracle Provider Setup

Before the transaction can be submitted to create a new `PriceOracle` instance, the Oracle Provider has to do the following:

- Create or own the `Owner` on the XRPL with sufficient XRP balance to meet the XRP reserve and the transaction fee requirements.
- The Oracle Provider has to publish the `Owner` account public key so that it can be used for verification by dApp’s.
- The Oracle Provider has to publish a registry of available Price Oracles with their unique `OracleDocumentID`. The hash of the `Owner` and the `OracleDocumentID` uniquely identifies the Price Oracle on-ledger object.

## Appendix B: Changelog

- [XLS-47.1](./47.1-fix-price-oracle-order/README.md): `fixPriceOracleOrder` (rippled 3.0.0). A new `PriceOracle` stores its `PriceDataSeries` sorted by token pair.
- [XLS-47.2](./47.2-fix-include-keylet-fields/README.md): `fixIncludeKeyletFields` (rippled 3.0.0). `PriceOracle` stores `OracleDocumentID`.
- [XLS-47.3](./47.3-sponsor/README.md): `Sponsor` (rippled 3.3.0). Fee sponsorship for the Oracle transactions; no reserve sponsorship. Not for inner `Batch` transactions.
