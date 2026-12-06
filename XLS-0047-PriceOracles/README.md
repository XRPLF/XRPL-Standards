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
  updated: 2026-12-06
</pre>

# Price Oracles on XRP Ledger

## 1. Abstract

This proposal adds an on-chain `PriceOracle` object to the XRP Ledger. This document outlines a new protocol for price oracles on the XRP Ledger, and provides guidelines for developers and system architects to implement and utilize this solution effectively. This proposal introduces a new on-ledger `PriceOracle` object and the transactions to create, delete, and update the `PriceOracle`. It also adds the `get_aggregate_price` API, to retrieve an `aggregate mean`, `trimmed mean`, and `median` for the provided price oracles. This feature requires an amendment.

## 2. Motivation

A blockchain oracle is a system or service that acts as a bridge between a blockchain network and the external world, providing off-chain data or information to decentralized applications (dApps) on the blockchain. Oracles are used to bring real-world data, for instance market prices, exchange rates, interest rates, or weather conditions onto the blockchain, enabling dApps to access and utilize information that resides outside the blockchain.

### 2.1. Amendments

- `PriceOracle` (`featurePriceOracle`): the original amendment. It adds the `CURRENCY` type, the `PriceOracle` ledger entry (`Oracle` in rippled), the `OracleSet` and `OracleDelete` transactions, and the `get_aggregate_price` RPC. The rules in this document apply under `PriceOracle` unless they name a later amendment.
- `fixDirectoryLimit`, as described in [XLS-47.1](./47.1-fix-directory-limit/README.md):
  - removes the 262,144-page owner-directory limit that can make `OracleSet` fail with `tecDIR_FULL`
- `fixPriceOracleOrder`, as described in [XLS-47.2](./47.2-fix-price-oracle-order/README.md):
  - `OracleSet` stores the `PriceDataSeries` of a new `PriceOracle` sorted by token pair, the same order that an update uses
- `fixIncludeKeyletFields`, as described in [XLS-47.3](./47.3-fix-include-keylet-fields/README.md):
  - `OracleSet` stores `OracleDocumentID` on the `PriceOracle` object when it creates or updates the object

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

The JSON value is a string:

- `"XRP"` for the all-zero value.
- A 3-character code (for example `"USD"`) for a standard currency code.
- A 40-character hexadecimal string for all other values.

A JSON input is not valid if it is not a string, or if it does not convert to a currency code.

#### 3.1.3. Binary Encoding

The value is 160 bits (20 bytes), with no length prefix. It uses the same layout as the currency code in an `AMOUNT` or `ISSUE`. A standard currency code has 12 zero bytes, the 3 ASCII characters, and 5 zero bytes.

#### 3.1.4. Example JSON and Binary Encoding

Below is a JSON example with the `BaseAsset` representing a CUSIP code `912810RR9` as a 160-bit hexadecimal string and a `QuoteAsset` representing a standard `USD` currency code:

    {
      "PriceData" : {
        # "912810RR9"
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

- The Oracle space key (0x52)
- The Owner Account ID, `Owner`.
- The Oracle Document ID, `OracleDocumentID`. This field describes a unique Price Oracle instance for the given account. The Oracle Document ID is maintained by the Oracle Provider.

The `Owner` and `OracleDocumentID` uniquely identify the `PriceOracle` object and must be passed to the Oracle transactions.

#### 3.2.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                                                                                                                                 |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `0x0080`      | Identifies the type of ledger object. The value is `0x0080` (`Oracle`).                                                                                                                                                                     |
| Owner             | Yes      | Yes      | ACCOUNT       | N/A           | The account that owns this object and has the update and delete privileges. It is recommended that this account has an associated [`signer list`](https://xrpl.org/set-up-multi-signing.html).                                              |
| OracleDocumentID  | Yes      | No       | UINT32        | N/A           | The Oracle Document ID of this object. With `fixIncludeKeyletFields`, `OracleSet` sets this field; see [XLS-47.3](./47.3-fix-include-keylet-fields/README.md). An object that no `OracleSet` changed after that amendment does not have it. |
| Provider          | Yes      | Yes      | BLOB          | N/A           | Identifies an Oracle Provider. It can be URI or any data, for instance `chainlink`. It is 1 to 256 bytes.                                                                                                                                   |
| PriceDataSeries   | No       | Yes      | ARRAY         | N/A           | An array of 1 to 10 `PriceData` objects, sorted by token pair. See [`PriceDataSeries`](#3221-pricedataseries).                                                                                                                              |
| LastUpdateTime    | No       | Yes      | UINT32        | N/A           | The specific point in time when the data was last updated. The `LastUpdateTime` is represented as Unix Time - the number of seconds since January 1, 1970 (00:00 UTC).                                                                      |
| URI               | No       | No       | BLOB          | N/A           | An optional [URI](https://datatracker.ietf.org/doc/html/rfc3986) field to reference price data off-chain. It is 1 to 256 bytes.                                                                                                             |
| AssetClass        | Yes      | Yes      | BLOB          | N/A           | Describes a type of the assets, for instance "currency", "commodity", "index". It is 1 to 16 bytes.                                                                                                                                         |
| OwnerNode         | Yes      | Yes      | UINT64        | N/A           | The page of the owner directory that holds this object.                                                                                                                                                                                     |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | The hash of the previous transaction to modify this entry (same as on other objects with this field).                                                                                                                                       |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | The ledger index of the ledger when this object was most recently updated/created (same as other objects with this field).                                                                                                                  |

**Field Details:**

##### 3.2.2.1. `PriceDataSeries`

`PriceDataSeries` is an array of 1 to 10 `PriceData` objects, where `PriceData` represents the price information for a token pair. Each token pair is in the array one time only. The array is sorted in ascending order of the 160-bit `BaseAsset` value, then of the 160-bit `QuoteAsset` value. `PriceData` includes the following fields:

| Field Name | Required | JSON Type | Internal Type | Description                                                                         |
| ---------- | -------- | --------- | ------------- | ----------------------------------------------------------------------------------- |
| BaseAsset  | Yes      | string    | CURRENCY      | The primary asset within a trading pair.                                            |
| QuoteAsset | Yes      | string    | CURRENCY      | The secondary or quote asset in a trading pair.                                     |
| AssetPrice | No       | string    | UINT64        | The scaled asset price, which is the price value after applying the scaling factor. |
| Scale      | No       | number    | UINT8         | The price's scaling factor.                                                         |

- `BaseAsset` refers to the primary asset within a trading pair. It is the asset against which the price of the quote asset is quoted. The base asset is usually considered the 'primary' asset and forms the basis for trading. Any valid identifier, such as a stock symbol, bond CUSIP, or currency code, should be allowed and interpreted exactly like other asset identifiers in the ledger. For example, in the pair BTC/USD, BTC is the base asset; in 912810RR9/BTC, 912810RR9 is the base asset. A new type, `STI_CURRENCY`, is introduced to support the `CURRENCY` field (see [SType: `CURRENCY`](#31-stype-currency)).
- `QuoteAsset` represents the secondary or quote asset in a trading pair. It denotes the price of one unit of the base asset. The quote asset's value is expressed in terms of the base asset. Any valid identifier such as a currency or a crypto-currency code, should be allowed and interpreted exactly like other asset identifiers in the ledger. For example, in the pair BTC/USD, USD is the quote asset; in 912810RR9/BTC, BTC is the quote asset. A new enum value STI_CURRENCY is introduced to support the `CURRENCY` field (see [SType: `CURRENCY`](#31-stype-currency)). The `BaseAsset` and `QuoteAsset` together form a trading pair, and their relationship determines the price at which one asset can be exchanged for another. `BaseAsset` and `QuoteAsset` must not be equal.
- `AssetPrice` is the scaled asset price, which is the price value after applying the scaling factor. This is an optional field. It is not included if the last update transaction didn't include the `BaseAsset`/`QuoteAsset` pair. In JSON, `AssetPrice` is a hexadecimal string, as for other `UINT64` fields.
- `Scale` is the price's scaling factor. It represents the price's precision level. For instance, if `Scale` is `6` and the original price is `0.155` then the scaled price is `155000`. Formally, $scaledPrice = originalPrice*{10}^{scale}$. Valid `Scale` range is {0-20}. An omitted `Scale` field implies a value of 0, and a `Scale` field with the value 0 is not allowed. This is an optional field. It is not included if the last update transaction didn't include the `BaseAsset`/`QuoteAsset` pair.

#### 3.2.3. Ownership

**Owner:** `Owner`. `Owner` is the account that owns this object and has the update and delete privileges.

**Directory Registration:** The object is in the owner directory of `Owner`. `OwnerNode` holds the page of that directory.

#### 3.2.4. Reserves

**Reserve Requirement:** Custom

A `PriceOracle` with 1 to 5 `PriceData` objects adds 1 to the owner's `OwnerCount`. A `PriceOracle` with 6 to 10 `PriceData` objects adds 2. An `OracleSet` that changes the size of the array across this limit changes the `OwnerCount` by the difference.

#### 3.2.5. Deletion

**Deletion Transactions:** `OracleDelete`

**Deletion Conditions:**

1. Only the `Owner` has the delete privileges.

**Account Deletion Blocker:** No. `AccountDelete` deletes each `PriceOracle` that the account owns, and releases its reserve.

#### 3.2.6. Invariants

No invariant is specific to `PriceOracle`. The general invariants apply.

#### 3.2.7. RPC Name

**RPC Type Name:** `oracle`

#### 3.2.8. Example JSON

    {
        "LedgerEntryType": "Oracle",
        "Owner": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34,
        # "provider"
        "Provider": "70726F7669646572",
        # "currency"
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

| Field Name       | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                     |
| ---------------- | ----------- | --------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType  | Yes         | string    | UINT16        | `OracleSet`   | Indicates a new transaction type `OracleSet`. The type code is `51`.                                                                                                                                            |
| Account          | Yes         | string    | ACCOUNT       | N/A           | The XRPL account that has update and delete privileges on the Oracle being set. This field corresponds to the `Owner` field on the `PriceOracle` ledger object.                                                 |
| OracleDocumentID | Yes         | number    | UINT32        | N/A           | A unique identifier of the Price Oracle for the given Account.                                                                                                                                                  |
| Provider         | Conditional | string    | BLOB          | N/A           | Identifies an Oracle Provider. `Provider` must be included when creating a new instance of `PriceOracle`. It can be optionally included on update, in which case it has to match the current `Provider` value.  |
| URI              | No          | string    | BLOB          | N/A           | An optional field to reference the price data off-chain.                                                                                                                                                        |
| AssetClass       | Conditional | string    | BLOB          | N/A           | Describes the asset's type. `AssetClass` must be included when creating a new instance of `PriceOracle`. It can be optionally included on update, in which case it has to match the current `AssetClass` value. |
| LastUpdateTime   | Yes         | number    | UINT32        | N/A           | The specific point in time when the data was last updated. `LastUpdateTime` is represented in Unix Time.                                                                                                        |
| PriceDataSeries  | Yes         | array     | ARRAY         | N/A           | An array of up to ten `PriceData` objects. See [`PriceDataSeries`](#3311-pricedataseries).                                                                                                                      |

**Field Details:**

##### 3.3.1.1. `PriceDataSeries`

`PriceDataSeries` is an array of up to ten `PriceData` objects, where `PriceData` represents the price information for a token pair. `PriceData` includes the following fields:

- `BaseAsset` is the asset to be priced.
- `QuoteAsset` is the denomination in which the prices are expressed.
- `AssetPrice` is the scaled asset price, which is the price value after applying the scaling factor. On update, a `PriceData` object without `AssetPrice` deletes that token pair from the object. On create, every `PriceData` object must have `AssetPrice`.
- `Scale` is the price's scaling factor, with a valid range of values {1-20}. The `Scale` field must be omitted when the `Scale` value is 0. An omitted `Scale` field implies a value of 0.

#### 3.3.2. Transaction Fee

The standard transaction fee applies.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. A required field is missing, or a field is not valid for its type. (the common transaction checks)
2. `PriceDataSeries` is empty. (`temARRAY_EMPTY`)
3. `PriceDataSeries` has more than 10 objects. (`temARRAY_TOO_LARGE`)
4. `Provider` is present and is empty or longer than 256 bytes. (`temMALFORMED`)
5. `URI` is present and is empty or longer than 256 bytes. (`temMALFORMED`)
6. `AssetClass` is present and is empty or longer than 16 bytes. (`temMALFORMED`)

##### 3.3.3.2. Protocol-Level Failures

These checks are in this order. Some of them return a `tem` code, but they are done with the ledger state, after the `LastUpdateTime` checks.

1. The `Account` account does not exist. (`terNO_ACCOUNT`)
2. `LastUpdateTime` is less than 946,684,800 (the start of the XRPL epoch, 2000-01-01 00:00 UTC, in Unix time). (`tecINVALID_UPDATE_TIME`)
3. `LastUpdateTime` is not in the range of the parent ledger close time minus 300 seconds to the parent ledger close time plus 300 seconds, inclusive. (`tecINVALID_UPDATE_TIME`)
4. A `PriceData` object has `BaseAsset` equal to `QuoteAsset`. (`temMALFORMED`)
5. `PriceDataSeries` has the same token pair more than one time. (`temMALFORMED`)
6. A `PriceData` object has `Scale` greater than 20. (`temMALFORMED`)
7. The object does not exist and a `PriceData` object does not have `AssetPrice`. (`temMALFORMED`)
8. The object exists and `LastUpdateTime` is not greater than the `LastUpdateTime` of the object. (`tecINVALID_UPDATE_TIME`)
9. The object exists and `Provider` or `AssetClass` is present and is not equal to the value in the object. (`temMALFORMED`)
10. The object exists and a `PriceData` object without `AssetPrice` names a token pair that is not in the object. (`tecTOKEN_PAIR_NOT_FOUND`)
11. The object does not exist and `Provider` or `AssetClass` is not present. (`temMALFORMED`)
12. After the update, the object has no token pairs. (`tecARRAY_EMPTY`)
13. After the update, the object has more than 10 token pairs. (`tecARRAY_TOO_LARGE`)
14. The account balance is less than the reserve for its `OwnerCount` plus the reserve change of this transaction (see [Reserves](#324-reserves)). (`tecINSUFFICIENT_RESERVE`)
15. The object does not exist, and it cannot be added to the owner directory of `Account`. (`tecDIR_FULL`) `fixDirectoryLimit` removes the page limit; see [XLS-47.1](./47.1-fix-directory-limit/README.md).

Because the object ID includes `Account`, the `Account` is always the `Owner` of an object that the transaction finds. The transaction is signed by the `Account` account or its signers in the same manner as other transactions.

#### 3.3.4. State Changes

An `OracleSet` transaction uniquely identifies a `PriceOracle object` with its `Account` and `OracleDocumentID` fields.

1. If such an object does not yet exist in the ledger, it is created and added to the owner directory of `Account`. Otherwise, the existing object is updated.
2. On create, `Owner` is set to `Account`, and `Provider`, `AssetClass`, and `URI` (if present) are copied from the transaction. On update, `URI` is copied from the transaction if present. `Provider` and `AssetClass` do not change.
3. `LastUpdateTime` is copied from the transaction.
4. On create, the `PriceDataSeries` of the transaction is copied to the object in the transaction order. `fixPriceOracleOrder` sorts it by token pair; see [XLS-47.2](./47.2-fix-price-oracle-order/README.md).
5. On update, the `PriceDataSeries` of the object is changed like so:
   1. `PriceData` objects for (`BaseAsset`, `QuoteAsset`) token pairs that appear in the transaction but not the object are copied to the object.
   2. `PriceData` objects for token pairs that appear in both the transaction and the object have `AssetPrice` overwritten in the object. `Scale` is overwritten if the transaction has `Scale`, and is omitted otherwise.
   3. `PriceData` objects for token pairs that appear in both the transaction and the object and have `AssetPrice` missing in the transaction are deleted from the object.
   4. `PriceData` objects for token pairs that appear only in the object have `AssetPrice` and `Scale` removed. These fields are omitted from the object to signify that the price is outdated.
   5. The resulting array is sorted by token pair (see [`PriceDataSeries`](#3221-pricedataseries)).

   The order of token pairs in the transaction is not important because the token pair uniquely identifies the location of the `PriceData` object in the `PriceDataSeries` array of the `PriceOracle` object.

6. `fixIncludeKeyletFields`: `OracleDocumentID` is set on the object if it is not present. See [XLS-47.3](./47.3-fix-include-keylet-fields/README.md).
7. `PreviousTxnID`, and `PreviousTxnLgrSeq` are set in the same manner as for an `AccountSet` transaction.
8. The `OwnerCount` of the account changes by the difference in the reserve count before and after the transaction: 0 for no object, 1 for 1 - 5 objects, 2 for 6 - 10 objects.

#### 3.3.5. Example JSON

    {
        "TransactionType": "OracleSet",
        "Account": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34,
        # "provider"
        "Provider": "70726F7669646572",
        "LastUpdateTime": 1743609014,
        # "currency"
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

| Field Name       | Required | JSON Type | Internal Type | Default Value  | Description                                                                                                                                   |
| ---------------- | -------- | --------- | ------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType  | Yes      | string    | UINT16        | `OracleDelete` | Indicates a new transaction type `OracleDelete`. The type code is `52`.                                                                       |
| Account          | Yes      | string    | ACCOUNT       | N/A            | The account that has the Oracle update and delete privileges. This field corresponds to the `Owner` field on the `PriceOracle` ledger object. |
| OracleDocumentID | Yes      | number    | UINT32        | N/A            | A unique identifier of the Price Oracle for the given Account.                                                                                |

#### 3.4.2. Transaction Fee

The standard transaction fee applies.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

No checks other than the common transaction checks.

##### 3.4.3.2. Protocol-Level Failures

1. The `Account` account doesn't exist. (`terNO_ACCOUNT`)
2. Object with the Oracle Object ID doesn't exist. (`tecNO_ENTRY`)

Because the object ID includes `Account`, the `Account` is always the `Owner` of an object that the transaction finds. The transaction is signed by the `Account` account or its signers in the same manner as other transactions.

#### 3.4.4. State Changes

1. **OracleDelete** transaction deletes the `Oracle` object from the ledger and removes it from the owner directory.
2. On success the owner's `OwnerCount` is reduced by one or two depending on the `PriceDataSeries` array size (see [Reserves](#324-reserves)).

#### 3.4.5. Example JSON

    {
        "TransactionType": "OracleDelete",
        "Account": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
        "OracleDocumentID": 34
    }

### 3.5. RPC: `ledger_entry`

An Oracle object can be retrieved with the `ledger_entry` API call by specifying the `account` and `oracle_document_id`.

#### 3.5.1. Request Fields

| Field Name                | Required    | JSON Type        | Description                                                                                                                   |
| ------------------------- | ----------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| oracle                    | Yes         | object or string | Identifies the Oracle object by `account` and `oracle_document_id`, or by its object ID as a 64-character hexadecimal string. |
| oracle.account            | Conditional | string           | The Oracle's account. Required if `oracle` is an object.                                                                      |
| oracle.oracle_document_id | Conditional | number or string | A unique identifier of the Price Oracle for the given Account. Required if `oracle` is an object.                             |

#### 3.5.2. Response Fields

The common `ledger_entry` response fields apply. `index` is the object ID, and `node` is the `PriceOracle` object (or `node_binary` if `binary` is `true`).

#### 3.5.3. Failure Conditions

1. `oracle` is not an object, and is not a 256-bit hexadecimal string. (`malformedRequest`)
2. `oracle.account` is missing. (`malformedRequest`)
3. `oracle.account` is not a valid, nonzero account address. (`malformedAccount`)
4. `oracle.oracle_document_id` is missing. (`malformedRequest`)
5. `oracle.oracle_document_id` is not an unsigned 32-bit integer or a string that holds one. (`malformedDocumentID`)
6. The object does not exist. (`entryNotFound`)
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

    {
       "index" : "CF2C20122022DE908C4F521A96DC2C1E5EFFD1EFD47AA244E9EE9A442451162E",
       "ledger_current_index" : 23,
       "node" : {
          "Flags" : 0,
          "LastUpdateTime" : 1743609014,
          "LedgerEntryType" : "Oracle",
          "Owner" : "rp847ow9WcPmnNpVHMQV5A4BF6vaL9Abm6",
          "OracleDocumentID" : 34,
          # "currency"
          "AssetClass" : "63757272656E6379",
          # "provider"
          "Provider": "70726F7669646572",
          "OwnerNode" : "0",
          "PreviousTxnID" : "6F120537D0D212FEA6E11A0DCC5410AFCA95BD98D451D046832E6C4C4398164D",
          "PreviousTxnLgrSeq" : 22,
          "PriceDataSeries": [
            {
              "PriceData": {
                "BaseAsset" : "XRP",
                "QuoteAsset" : "USD",
                "Scale" : 1,
                "AssetPrice" : "2e4"
              }
            }
          ],
          "index" : "CF2C20122022DE908C4F521A96DC2C1E5EFFD1EFD47AA244E9EE9A442451162E"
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
   A `PriceData` matches if the text form of its `BaseAsset` and `QuoteAsset` is equal to `base_asset` and `quote_asset`. The text form is `XRP`, a 3-character code, or 40 uppercase hexadecimal characters.
4. Each price is `AssetPrice` × 10<sup>-`Scale`</sup>.
5. If `time_threshold` is greater than 0, the most recent `LastUpdateTime` in the data set is the upper time threshold. Prices with a `LastUpdateTime` less than (upper threshold - `time_threshold`) are removed. If `time_threshold` is not less than the upper threshold, no prices are removed.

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

The common ledger fields (`ledger_index` or `ledger_current_index`, `ledger_hash`, and `validated`) are also in the response.

#### 3.6.3. Failure Conditions

The `get_aggregate_price` fails if (in this order):

1. `oracles` is missing. (`invalidParams`)
2. `oracles` is not an array, or the array size is 0, or the array size is greater than 200. (`oracleMalformed`)
3. `base_asset` is missing. (`invalidParams`)
4. `quote_asset` is missing. (`invalidParams`)
5. `trim` is not a non-negative integer or a string that holds an unsigned 32-bit integer. (`invalidParams`)
6. `trim` is 0 or greater than 25. (`invalidParams`)
7. `time_threshold` is not a non-negative integer or a string that holds an unsigned 32-bit integer. (`invalidParams`)
8. `base_asset` is empty or is not a valid currency code. (`invalidParams`)
9. `quote_asset` is empty or is not a valid currency code. (`invalidParams`)
10. The ledger is not found, or `ledger_index` or `ledger_hash` is not valid. (the common ledger lookup errors)
11. An object in `oracles` doesn't include `account` or `oracle_document_id`. (`oracleMalformed`)
12. An object in `oracles` has an `account` that is not a valid, nonzero account address, or an `oracle_document_id` that is not valid. (`invalidParams`)
13. The resulting data set is empty. (`objectNotFound`)

#### 3.6.4. Example Request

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
                "account": "rp047ow9WcPmnNpVHMQV5A4BF6vaL9Abm6",
                "oracle_document_id": 34
              },
              {
                "account": "rp147ow9WcPmnNpVHMQV5A4BF6vaL9Abm7",
                "oracle_document_id": 56
              },
              {
                "account": "rp247ow9WcPmnNpVHMQV5A4BF6vaL9Abm8",
                "oracle_document_id": 2
              },
              {
                "account": "rp347ow9WcPmnNpVHMQV5A4BF6vaL9Abm9",
                "oracle_document_id": 7
              },
              {
                "account": "rp447ow9WcPmnNpVHMQV5A4BF6vaL9Abm0",
                "oracle_document_id": 109
              }
            ]
        }
    ]
    }

#### 3.6.5. Example Response

    {
      "entire_set" : {
         "mean" : "74.75",
         "size" : 10,
         "standard_deviation" : "0.1290994448735806"
      },
      "ledger_current_index" : 25,
      "median" : "74.75",
      "status" : "success",
      "trimmed_set" : {
        "mean" : "74.75",
        "size" : 6,
        "standard_deviation" : "0.1290994448735806"
      },
      "validated" : false,
      "time" : 78937648
    }

## 4. Rationale

TODO: content pass.

## 5. Security Considerations

TODO: content pass.

# Appendix

## Appendix A: Oracle Provider Setup

Before the transaction can be submitted to create a new `PriceOracle` instance, the Oracle Provider has to do the following:

- Create or own the `Owner` on the XRPL with sufficient XRP balance to meet the XRP reserve and the transaction fee requirements.
- The Oracle Provider has to publish the `Owner` account public key so that it can be used for verification by dApp’s.
- The Oracle Provider has to publish a registry of available Price Oracles with their unique `OracleDocumentID`. The hash of the `Owner` and the `OracleDocumentID` uniquely identifies the Price Oracle on-ledger object.

## Appendix B: Changelog

- [XLS-47.1](./47.1-fix-directory-limit/README.md): `fixDirectoryLimit`. Removes the owner-directory page limit.
- [XLS-47.2](./47.2-fix-price-oracle-order/README.md): `fixPriceOracleOrder`. A new `PriceOracle` stores its `PriceDataSeries` sorted by token pair.
- [XLS-47.3](./47.3-fix-include-keylet-fields/README.md): `fixIncludeKeyletFields`. `PriceOracle` stores `OracleDocumentID`.
