<pre>
  xls: 97
  title: Formats, Fields and Flags
  description: Adding ledger entry and transaction flags and formats to the server_definitions RPC response.
  implementation: https://github.com/XRPLF/rippled/pull/6321
  author: Chenna Keshava B S (@ckeshava), Mayukha Vadari (@mvadari)
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/418
  created: 2025-11-25
  updated: 2026-12-07
</pre>

# System XLS: Add Formats and Flags to `server_definitions`

## 1. Abstract

The [server_definitions RPC command](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/server-info-methods/server_definitions) is an existing API endpoint that provides client applications with essential protocol information needed to properly interact with the XRPL network. Currently, it returns all the details necessary to serialize and deserialize data encoded in the custom XRPL binary format. This document proposes new additions to the `server_definitions` RPC response. Specifically, it advocates adding transaction formats, ledger object formats, transaction flags and ledger specific flags in the `server_definitions` response.

## 2. Motivation

This information helps client libraries understand how to serialize/deserialize XRPL data structures, construct valid transactions, and parse valid ledger entries. Essentially, the basics of an XRPL library in any programming language could be constructed just from the details of the `server_definitions` output with the additions.

Some of the envisioned benefits of this proposal:

- Import: Enables clients to import all supported transactions as well as the inputs/outputs.
- Validation: Enables client-side validation before submitting to the network. Clients do not need to resort to blind-signing the transactions i.e. clients can infer the correct structure of the transactions using the response of the `server_definitions` RPC.
- Better Error Messages: Applications can provide specific feedback about missing required fields. These error messages can be tailored to be more informative instead of the terse rippled error messages.
- Protocol Compliance: Ensures applications stay in sync with protocol changes. This can be accomplished by periodically fetching the `server_definitions` RPC response

## 3. Specification

### 3.1. RPC: `server_definitions`

The `server_definitions` RPC [already exists](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/server-info-methods/server_definitions). A sample output is available [here](https://xrpl.org/resources/dev-tools/websocket-api-tool?server=wss%3A%2F%2Fs1.ripple.com%2F&req=%7B%20%20%22command%22%3A%20%22server_definitions%22%0A%7D). This spec proposes some additions.

Any client can call this RPC (role `USER`). The response comes from the protocol definitions that are compiled into the server: it lists every transaction type, ledger entry type, field, and flag that the build knows, whether or not its amendment is enabled or supported. No amendment changes the response.

The `xrpld --definitions` command-line option prints the same object to standard output and exits. It does not start the server.

#### 3.1.1. Request Fields

There are no changes to the request fields. The current request fields are shown below:

| Field Name | Required? | JSON Type | Description                                                                                                               |
| :--------- | :-------- | :-------- | :------------------------------------------------------------------------------------------------------------------------ |
| `command`  | Yes       | `string`  | Must be "`server_definitions`" to access this RPC                                                                         |
| `hash`     | No        | `string`  | A hash of the `server_definitions` data. If this matches the hash the rippled server has, only the hash will be returned. |

#### 3.1.2. Response Fields

Current response fields:

| Field Name            | Always Present?                                           | JSON Type | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| :-------------------- | :-------------------------------------------------------- | :-------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TYPES`               | No, not included if `hash` matches the server's data hash | `object`  | Map of data types to their ["type code"](https://xrpl.org/docs/references/protocol/binary-format#type-codes) for constructing field IDs and sorting fields in canonical order. Codes below 1 should not appear in actual data; codes above 10000 represent special "high-level" object types such as "Transaction" that cannot be serialized inside other objects. See the Type List for details of how to serialize each type.                                                                                                                                                                                                                                                                                                            |
| `LEDGER_ENTRY_TYPES`  | No, not included if `hash` matches the server's data hash | `object`  | Map of ledger entry type names to their numeric type codes. Includes `Invalid` with the value `-1`. These types appear in ledger state data, and in the "affected nodes" section of processed transactions' metadata.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `FIELDS`              | No, not included if `hash` matches the server's data hash | `array`   | An array of tuples representing all fields that may appear in transactions, ledger objects, or other data. The first member of each tuple is the string name of the field and the second member is an object with that field's properties: `nth` (the field's number within its type), `isVLEncoded`, `isSerialized`, `isSigningField`, and `type` (a key of `TYPES`). The array starts with `Invalid`, `ObjectEndMarker`, `ArrayEndMarker`, `taker_gets_funded`, and `taker_pays_funded`. The other fields follow, sorted by field code (type code multiplied by 65536, plus `nth`). These include `Generic` (field code `0`, `nth` `0`, type `Unknown`), and `hash` and `index` (type `Hash256`, `nth` `257` and `258`, not serialized). |
| `TRANSACTION_RESULTS` | No, not included if `hash` matches the server's data hash | `object`  | Map of transaction result codes to their numeric values. Result types not included in ledgers have negative values; tesSUCCESS has numeric value 0; tec-class codes represent failures that are included in ledgers.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `TRANSACTION_TYPES`   | No, not included if `hash` matches the server's data hash | `object`  | Map of all transaction types to their numeric values. Includes `Invalid` with the value `-1`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `hash`                | Yes                                                       | `string`  | The hash of the `server_definitions` data that the rippled server has: the SHA-512Half of the compact JSON serialization of all the other fields, as 64 hexadecimal characters. If the request `hash` matches this value, the response contains only `hash`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |

Proposed additions:

| Field Name             | Always Present?                                           | JSON Type | Description                                                                                                                                         |
| :--------------------- | :-------------------------------------------------------- | :-------- | :-------------------------------------------------------------------------------------------------------------------------------------------------- |
| `LEDGER_ENTRY_FORMATS` | No, not included if `hash` matches the server's data hash | `object`  | Detailed format specifications for all ledger entry types (`AccountRoot`, `RippleState`, `Offer`, etc.) - namely, the fields and their optionality. |
| `TRANSACTION_FORMATS`  | No, not included if `hash` matches the server's data hash | `object`  | Detailed format specifications for all transaction types (`Payment`, `OfferCreate`, `TrustSet`, etc.) - namely, the fields and their optionality.   |
| `LEDGER_ENTRY_FLAGS`   | No, not included if `hash` matches the server's data hash | `object`  | Complete mapping of all ledger entry flags with their integer values.                                                                               |
| `TRANSACTION_FLAGS`    | No, not included if `hash` matches the server's data hash | `object`  | Complete mapping of all transaction flags with their integer values, including the universal flags.                                                 |
| `ACCOUNT_SET_FLAGS`    | No, not included if `hash` matches the server's data hash | `object`  | Complete mapping of all `AccountSet` flags (`asf` flags) with their integer values.                                                                 |

##### 3.1.2.1. LEDGER_ENTRY_FORMATS

The format of this field is an `object`. The keys of the `object` are the ledger entry type name (e.g. `Offer`), or `common` (for the common fields across all ledger entries). The array for a ledger entry type does not include the fields in `common`. The values of the `object` are an array of elements described as follows:

| Field Name    | Always Present? | JSON Type | Description                                                                                                                                               |
| :------------ | :-------------- | :-------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `name`        | Yes             | `string`  | The name of the field.                                                                                                                                    |
| `optionality` | Yes             | `number`  | The `SOEStyle` value of the field - one of the following values: [-1, 2] (both inclusive). [More details found here](#31211-optionality-number-text-map). |

Here is an excerpt of this field. The full field has one key for each ledger entry type:

```json
{
  "LEDGER_ENTRY_FORMATS": {
    "AMM": [
      {
        "name": "Account",
        "optionality": 0
      },
      {
        "name": "TradingFee",
        "optionality": 2
      },
      {
        "name": "VoteSlots",
        "optionality": 1
      },
      {
        "name": "AuctionSlot",
        "optionality": 1
      },
      {
        "name": "LPTokenBalance",
        "optionality": 0
      },
      {
        "name": "Asset",
        "optionality": 0
      },
      {
        "name": "Asset2",
        "optionality": 0
      },
      {
        "name": "OwnerNode",
        "optionality": 0
      },
      {
        "name": "PreviousTxnID",
        "optionality": 1
      },
      {
        "name": "PreviousTxnLgrSeq",
        "optionality": 1
      }
    ]
  }
}
```

###### 3.1.2.1.1. `optionality` number-text map

The `optionality` values are mapped to the following text <-> number combination. For the purpose of improved readability, this mapping is borrowed from the `SOEStyle` enum definition in `include/xrpl/protocol/SOTemplate.h` in the rippled codebase.

| Number | Optionality   |
| :----- | :------------ |
| `-1`   | `SoeInvalid`  |
| `0`    | `SoeRequired` |
| `1`    | `SoeOptional` |
| `2`    | `SoeDefault`  |

##### 3.1.2.2. TRANSACTION_FORMATS

The format of this field is an `object`. The keys of the `object` are the transaction type name (e.g. `OfferCreate`), or `common` (for the common fields across all transactions). The array for a transaction type does not include the fields in `common`. The values of the `object` are an array of elements described as follows:

| Field Name    | Always Present? | JSON Type | Description                                                                                                                                               |
| :------------ | :-------------- | :-------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `name`        | Yes             | `string`  | The name of the field.                                                                                                                                    |
| `optionality` | Yes             | `number`  | The `SOEStyle` value of the field - one of the following values: [-1, 2] (both inclusive). [More details found here](#31211-optionality-number-text-map). |

Here is an excerpt of this field. The full field has one key for each transaction type:

```json
{
  "TRANSACTION_FORMATS": {
    "AMMBid": [
      {
        "name": "Asset",
        "optionality": 0
      },
      {
        "name": "Asset2",
        "optionality": 0
      },
      {
        "name": "BidMin",
        "optionality": 1
      },
      {
        "name": "BidMax",
        "optionality": 1
      },
      {
        "name": "AuthAccounts",
        "optionality": 1
      }
    ]
  }
}
```

##### 3.1.2.3. LEDGER_ENTRY_FLAGS

The format of this field is an `object`, with the keys being the ledger entry type name (e.g. `Offer`) and the values being another `object`. This nested `object`'s keys are the `lsf` name (e.g. `lsfSell`), and its values are the corresponding integer values (e.g. `131072`).

Only ledger entry types that have flags are included in this. Most keys are the ledger entry type names. The exception is `DirNode`, which holds the flags of the `DirectoryNode` ledger entry type. `lsfMPTLocked` is in both `MPTokenIssuance` and `MPToken`. Flags of other fields, such as the `ImmutableFlags` (`lsif`) values of `MPTokenIssuance`, are not included.

Here is an excerpt of this field. The full field has one key for each ledger entry type that has flags:

```json
{
  "LEDGER_ENTRY_FLAGS": {
    "AccountRoot": {
      "lsfAllowTrustLineClawback": 2147483648,
      "lsfAllowTrustLineLocking": 1073741824,
      "lsfDefaultRipple": 8388608,
      "lsfDepositAuth": 16777216,
      "lsfDisableMaster": 1048576,
      "lsfDisallowIncomingCheck": 134217728,
      "lsfDisallowIncomingNFTokenOffer": 67108864,
      "lsfDisallowIncomingPayChan": 268435456,
      "lsfDisallowIncomingTrustline": 536870912,
      "lsfDisallowXRP": 524288,
      "lsfGlobalFreeze": 4194304,
      "lsfNoFreeze": 2097152,
      "lsfPasswordSpent": 65536,
      "lsfRequireAuth": 262144,
      "lsfRequireDestTag": 131072
    }
  }
}
```

##### 3.1.2.4. TRANSACTION_FLAGS

The format of this field is an `object`, with the keys being the transaction type name (e.g. `OfferCreate`) and the values being another `object`. This nested `object`'s keys are the `tf` name (e.g. `tfPassive`), and its values are the corresponding integer values (e.g. `65536`).

Only transaction types that have flags are included in this. The key `universal` holds the flags in the universal flag mask (`tfFullyCanonicalSig` and `tfInnerBatchTxn`). The flag mask of a transaction type can still reject one of them: `Batch` rejects `tfInnerBatchTxn`. Values that are not transaction flags, such as `SponsorFlags` (`spf`) values, and the deprecated `NFTokenMint` flag `tfTrustLine` (`0x00000004`) are not included.

Here is an excerpt of this field. The full field has one key for each transaction type that has flags:

```json
{
  "TRANSACTION_FLAGS": {
    "AMMClawback": {
      "tfClawTwoAssets": 1
    },
    "AMMDeposit": {
      "tfLPToken": 65536,
      "tfLimitLPToken": 4194304,
      "tfOneAssetLPToken": 2097152,
      "tfSingleAsset": 524288,
      "tfTwoAsset": 1048576,
      "tfTwoAssetIfEmpty": 8388608
    }
  }
}
```

##### 3.1.2.5. ACCOUNT_SET_FLAGS

The format of this field is an `object`, with the keys being the `asf` name (e.g. `asfDefaultRipple`) and the values being the corresponding integer values (e.g. `8`).

Here is the example response for this section:

```json
{
  "ACCOUNT_SET_FLAGS": {
    "asfAccountTxnID": 5,
    "asfAllowTrustLineClawback": 16,
    "asfAllowTrustLineLocking": 17,
    "asfAuthorizedNFTokenMinter": 10,
    "asfDefaultRipple": 8,
    "asfDepositAuth": 9,
    "asfDisableMaster": 4,
    "asfDisallowIncomingCheck": 13,
    "asfDisallowIncomingNFTokenOffer": 12,
    "asfDisallowIncomingPayChan": 14,
    "asfDisallowIncomingTrustline": 15,
    "asfDisallowXRP": 3,
    "asfGlobalFreeze": 7,
    "asfNoFreeze": 6,
    "asfRequireAuth": 2,
    "asfRequireDest": 1
  }
}
```

#### 3.1.3. Failure Conditions

The RPC returns the `invalidParams` error (error code `31`, message `Invalid field 'hash'.`) if the request contains a `hash` field that is not a string, or is not a 256-bit hexadecimal value (64 hexadecimal characters). The string `"0"` is valid and does not match any server hash, so the server returns the full response. The server accepts upper-case and lower-case hexadecimal digits. The `hash` in a response has upper-case digits.

There are no changes to the failure conditions of the `server_definitions` RPC. There are no new reasons for the RPC to return failure codes.

#### 3.1.4. Example Request

```json
{
  "command": "server_definitions"
}
```

#### 3.1.5. Example Response

An example response is available [here](./sample-response.json). It is for illustration only. It came from a rippled server in February 2026, before 3.5.0, so its transaction types, ledger entry types, fields, flags, result codes, and hash do not match a 3.5.0 server. Use `server_definitions` or `xrpld --definitions` on the target server to get the current values.

## 4. Rationale

Currently, clients must manually hardcode or scrape this structural information from the `rippled` source, which is brittle and creates high maintenance overhead. Centralizing these definitions on the server offers:

- **Reduced Client Maintenance:** Clients fetch definitions directly, eliminating the need to update internal data with every protocol change.
- **Better Tooling:** Enables dynamic, self-validating client applications (e.g., wallet forms) that ensure transaction correctness.
- **Consistency:** Guarantees all client libraries use the single, authoritative view of the protocol.

### 4.1. Alternate Designs Rejected

- **Separate RPCs:** Rejected for requiring multiple network calls; consolidation is more efficient. In addition, this is essentially the purpose of the `server_definitions` RPC.

## 5. Backwards Compatibility

New additions to the RPC responses do not affect backwards compatibility. None of the existing systems are affected if they choose to not make use of the proposed changes.

The response is the same for all API versions.

## 6. Test Plan

This feature needs to be accompanied with suitable unit tests in the rippled code repository. The number of transactions, ledger objects, ledger-specific flags, and transaction flags are suitably determined at compile-time. The tests can validate the content of the RPC responses for specific transactions and ledger-objects. This is not as exhaustive as validating every transaction and ledger object. However, it is easier to maintain the test cases.

## 7. Reference Implementation

A reference implementation can be found [here](https://github.com/XRPLF/rippled/pull/6321).

## 8. Security Considerations

The information returned by the `server_definitions` RPC is already available in various configuration files across rippled. No private or confidential information is revealed by this proposal.

This RPC also does not modify or access any ledger state.

The server caches the `server_definitions` response, since it does not change while the server is running. This severely mitigates DoS risks.
