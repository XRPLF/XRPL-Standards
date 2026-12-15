<pre>
  xls: 37
  title: Concise Transaction Identifier (CTID)
  description: A way to locate validated transactions using ledger sequence number, transaction index, and network ID rather than transaction hash
  author: Richard Holland (@RichardAH), Ryan Molley (@interc0der)
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/91
  implementation: https://github.com/XRPLF/rippled/pull/4418
  created: 2023-02-12
  updated: 2026-12-07
</pre>

# Concise Transaction Identifier (CTID)

> This proposal replaces the original proposal for Concise Transaction Identifiers, [XLS-15](../XLS-0015-concise-tx-id/README.md).

## 1. Abstract

This standard provides a way to locate a _validated_ transaction on any XRP Ledger Protocol Chain using its ledger sequence number, transaction index, and network ID rather than its transaction hash.

This identifier is only applicable for validated transactions. Non-validated or unsubmitted transactions cannot be identified using a CTID.

## 2. Motivation

### 2.1. Background

#### 2.1.1. Existing Transaction Identifiers

The XRP Ledger historically identifies ledgers and transactions (and other objects) using a namespace-biased 'SHA-512Half' hashing function, which results in a 64 hex nibble unique identifier.[[1]](https://xrpl.org/basic-data-types.html#hashes)

Since these hashes are derived from the contents of the data, each identifier is completely independent of consensus.

Example Transaction Hash (ID):

> C4E284010276F8457C4BF96D0C534B7383087680C159F9B8C18D5EE876F7EFE7

#### 2.1.2. An Alternative: Indexing

Ledgers and transactions can be identified by their sequenced position.

As new ledgers are validated on XRP Ledger Protocol Chains, they are assigned a sequence number, which is always the previous ledger sequence plus one. The first ledger sequence is the genesis ledger with a value of one.

Ledgers can therefore be uniquely identified by a `ledger_index` (sequence). [[2]](https://xrpl.org/basic-data-types.html#ledger-index) [[3]](https://xrpl.org/ledger-header.html) The only limitation is that the ledger needs to be closed before a sequence number can be used for identification.

Example Ledger Hash:

> F8A87917637D476E871D22A1376D7C129DAC9E25D45AD4B67D1E75EA4418654C

Example Ledger Index:

> 62084722

During consensus, all nodes on an XRP Ledger Chain will agree on the order of transactions within a given ledger. This unique sequence of transactions is referred to as the canonical order. [[4]](https://xrpl.org/consensus.html) This means that transactions, like ledgers, can also be identified by their index. This index is present in the transaction metadata as `TransactionIndex`.[[5]](https://xrpl.org/transaction-metadata.html)

Example (part of a `tx` response, API version 1, for a Mainnet transaction; other fields are not shown):

```json
{
  "hash": "53726E6D021522A97602004841A2A7477D1900BD348ADA4D4DF812B466E56454",
  "ledger_index": 62084722,
  "date": 668593690,
  "meta": {
    "TransactionIndex": 7,
    "TransactionResult": "tesSUCCESS"
  },
  "validated": true
}
```

### 2.2. Motivation

The XRP Ledger can support an ecosystem of cooperatively interconnected XRPL Protocol Chains. Users of these chains need to efficiently locate specific transactions on specific chains.

The CTID is a network-aware transaction identifier which improves the user experience for sidechains. It provides a way to efficiently locate a specific transaction without relying on transaction hashes, which can be difficult to find in a multi-chain environment.

CTIDs allow users to quickly and easily identify their transactions on a particular chain using the ledger sequence number, transaction index, and network ID. Users can thus identify their transactions and confirm their successful completion. Additionally, CTIDs require less storage space than transaction hashes, which can be beneficial for databases containing millions of transactions.

## 3. Specification

### 3.1. Format

CTIDs are composed of 16 hex nibbles, and always begin with a `C`. An encoder outputs uppercase hex. A decoder accepts uppercase, lowercase, and mixed-case hex.
The identifier is divided into three fields and a single _lead-in_ nibble:

```
C [ XXXXXXX ] [ YYYY ] [ ZZZZ ]
```

### 3.2. Fields

| Character Offset | Field   | Size (bits) | Description                    |
| ---------------- | ------- | ----------- | ------------------------------ |
| 0                | C       | 4           | Lead-in                        |
| 1-7              | XXXXXXX | 28          | Ledger Index / Sequence Number |
| 8-11             | YYYY    | 16          | Transaction Index              |
| 12-15            | ZZZZ    | 16          | Network ID                     |

The 64-bit value of a CTID is `((0xC0000000 + LedgerIndex) << 32) | (TransactionIndex << 16) | NetworkID`. `TransactionIndex` is the `TransactionIndex` field of the transaction metadata.

Example: the Mainnet transaction in §2.1.2 has ledger index 62084722, transaction index 7, and network ID 0. Its CTID is `C3B3567200070000`.

### 3.3. Encoding Limits

A CTID exists only if all of these are true:

1. The ledger index is at most `0x0FFFFFFF` (268,435,455).
2. The transaction index is at most `0xFFFF` (65,535).
3. The network ID is at most `0xFFFF` (65,535).

If one of these values is out of range, the transaction has no CTID. An encoder does not truncate the value.

### 3.4. Decoding

A decoder rejects a CTID if one of these is true:

1. The string is not exactly 16 characters long.
2. The string contains a character that is not a hex digit (`0-9`, `a-f`, `A-F`).
3. The first nibble is not `C`.

Otherwise, the decoder returns bits 32-59 as the ledger index, bits 16-31 as the transaction index, and bits 0-15 as the network ID.

### 3.5. Network ID

When a server makes a CTID for a transaction that contains a `NetworkID` field, it uses the value of that field. Otherwise, it uses the network ID of the server. The top-level `ctid` of a `tx` response is an exception: it always uses the network ID of the server (§3.6.2).

For a transaction that the network applied, the two sources give the same value. On a network with a network ID above 1024, a transaction must contain a `NetworkID` field equal to the network ID of the server (else `telREQUIRES_NETWORK_ID` or `telWRONG_NETWORK`). On a network with a network ID of 1024 or less, a transaction must not contain a `NetworkID` field (else `telNETWORK_ID_MAKES_TX_NON_CANONICAL`).

### 3.6. rippled API

#### 3.6.1. `tx` Request

The `tx` method accepts a `ctid` field (string) as an alternative to `transaction` (the transaction hash). On the command line, `tx` treats a 16-character first parameter as a CTID.

The server returns these errors, in this order:

| Condition                                                                                      | Error               |
| ---------------------------------------------------------------------------------------------- | ------------------- |
| The server does not keep transaction tables.                                                   | `notEnabled`        |
| The request contains both `transaction` and `ctid`.                                            | `invalidParams`     |
| The `transaction` value is not a valid 64-character hex hash.                                  | `notImpl`           |
| The request contains neither `transaction` nor `ctid`.                                         | `invalidParams`     |
| The `ctid` value does not decode (§3.4).                                                       | `invalidParams`     |
| The network ID in the CTID is not the network ID of the server.                                | `wrongNetwork`      |
| The request contains `min_ledger` and `max_ledger`, and the server cannot convert one of them. | `invalidLgrRange`   |
| `max_ledger` is less than `min_ledger`.                                                        | `invalidLgrRange`   |
| `max_ledger` minus `min_ledger` is more than 1000.                                             | `excessiveLgrRange` |
| The server has no validated ledgers, or the ledger index is after the last validated ledger.   | `txnNotFound`       |
| The ledger is not available, or it has no transaction with that transaction index.             | `txnNotFound`       |

The server converts `min_ledger` and `max_ledger` to unsigned 32-bit integers. The conversion accepts a non-negative integer, a string of decimal digits, a boolean, `null` (value 0), and a real number from 0 to 2^32-1 (the server drops the fraction). The conversion fails for a negative number, a string that is not an unsigned integer, a real number out of range, an array, and an object. For example, `min_ledger` of `1.5` and `max_ledger` of `2` give the range 1 to 2.

A server whose network ID is more than `0xFFFF` returns `wrongNetwork` for every `ctid` request, because the network ID in a CTID has 16 bits.

The `wrongNetwork` error has the message `Wrong network. You should submit this request to a node running on NetworkID: <id>`, where `<id>` is the network ID in the CTID.

#### 3.6.2. Responses

When a CTID exists for a transaction (§3.3) and the metadata contains `TransactionIndex`, these responses contain a `ctid` field (string):

| Method                                           | API version 1                          | API version 2                                                                                  |
| ------------------------------------------------ | -------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `tx`                                             | Top level of the result                | Top level of the result. In `tx_json` only if the server uses a cached transaction (see below) |
| `account_tx` (`binary: false`)                   | In the `tx` object of each transaction | In the `tx_json` object of each transaction                                                    |
| `account_tx` (`binary: true`)                    | Not included                           | Not included                                                                                   |
| `ledger` (`transactions` and `expand` or `full`) | In each transaction object             | In each transaction object, next to `hash`                                                     |
| `ledger` (`expand: false` and `full: false`)     | Not included (transactions are hashes) | Not included (transactions are hashes)                                                         |
| `subscribe` messages for validated transactions  | Top level of each message              | Top level of each message                                                                      |
| `subscribe` messages for proposed transactions   | Not included                           | Not included                                                                                   |
| `transaction_entry`                              | Not included                           | Not included                                                                                   |
| `tx_history`                                     | Not included                           | Not included                                                                                   |

The `ledger` method adds `ctid` with `binary: true` too, next to `tx_blob`. A `ledger` response for the open ledger has no `ctid`, because transactions in the open ledger have no metadata. For the same reason, messages for proposed transactions (from the open ledger) on the `transactions_proposed` and `accounts_proposed` streams have no `ctid`. Messages on the `account_history_tx_stream` stream use the format of validated transaction messages.

The `tx` method adds a top-level `ctid` that uses the network ID of the server. It does not add this field if the network ID is `0xFFFF` or more, or if the ledger index is `0x0FFFFFFF` or more. A transaction that the server loads from the transaction tables has no transaction index, so the transaction JSON (the result itself in API version 1, `tx_json` in API version 2) has no nested `ctid`. If the server uses a cached transaction instead, and the cached transaction has a transaction index, the transaction JSON has a nested `ctid` (the field is conditional, and a response with `binary: true` has none). The nested `ctid` follows §3.3 and §3.5: its limits include `0x0FFFFFFF` (ledger index) and `0xFFFF` (network ID). Thus a response can have a nested `ctid` and no top-level `ctid`, for example at network ID `0xFFFF`. A client must read the top-level `ctid` and must not require the nested `ctid`. A nested `ctid` that another method adds (`account_tx`) follows §3.3 and §3.5.

## 4. Rationale

### 4.1. Considerations

#### 4.1.1. Bit Allocations

To future-proof CTID identifiers, the parameters and their sizes and lifespans are considered:

| Field             | Size (bits) | Limit (decimal) | Lifespan                                                     | Explanation                                                                                                                                                                                                  |
| ----------------- | ----------- | --------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Ledger Index      | 28          | 268,435,455     | 34 years from genesis                                        | This field would otherwise be 32 bits but for the C lead-in nibble. We feel the easily identified C is more useful than an extremely long lifespan.                                                          |
| Transaction Index | 16          | 65,535          | ∞ / until there are more than 65,535 transactions per ledger | It is very unlikely there will be more than 65535 transactions per ledger in any XRPL Protocol Chain for a long time. If there are then those above this limit still exist but cannot be identified as CTID. |
| Network ID        | 16          | 65,535          | ∞ / until there are more than 65535 ports allowed in TCP     | In XRPL Protocol Chains the Network ID should match the chosen peer port. Thus the natural limitation on Network ID is that of the TCP port (65536).                                                         |

#### 4.1.2. Extensible

A leading `C` provides easy human identification of the format, but also room for growth. If the number of closed ledgers on a particular chain exceeds 268,435,455, the leading `C` may be incremented to `D`, `E` and `F` in a later standard, allowing for an additional 100 years of use. It is not expected this will be necessary as another standard will likely replace it by this time. As of 2023, all CTIDs always start with a `C` and this will almost certainly be the case for at least the next 20 years. A decoder that follows this standard rejects any other lead-in nibble (§3.4).

#### 4.1.3. Space Reduction and Savings

Improved Concise Transaction Identifiers use a quarter of the space when compared to transaction hashes. This can save considerable space in databases containing references to millions of transactions.

## 5. Reference Implementation

### 5.1. Implementations

The rippled implementation is [XRPLF/rippled#4418](https://github.com/XRPLF/rippled/pull/4418).

Diverse implementations (in multiple languages) with test cases and explanations are available at [the CTID repo](https://github.com/XRPLF/CTID).

Two different implementations for the Improved Concise Transaction Identifier (CTID) are presented in this XLS.

- Simple
- Advanced

The first is a simplified method which is intended for easier self-implementation and adoption. The second is a more robust version with type checking and error handling.

#### 5.1.1. Simple

An example encoding and decoding routine in JavaScript follows. It does not check the limits in §3.3 or the decode rules in §3.4.

```js
const encodeCTID = (lgrIndex, txnIndex, networkId) => {
  return (
    ((BigInt(0xc0000000) + BigInt(lgrIndex)) << 32n) +
    (BigInt(txnIndex) << 16n) +
    BigInt(networkId)
  )
    .toString(16)
    .toUpperCase();
};

const decodeCTID = (ctid) => {
  if (typeof ctid == "string") ctid = BigInt("0x" + ctid);
  return {
    lgrIndex: (ctid >> 32n) & ~0xc0000000n,
    txnIndex: (ctid >> 16n) & 0xffffn,
    networkId: ctid & 0xffffn,
  };
};
```

#### 5.1.2. Advanced

See [here](https://github.com/standardconnect/xls-37d) for the source code.

Reference documentation is available [here](https://standardconnect.github.io/xls-37d/).

##### 5.1.2.1. Getting Started

In an existing project (with package.json), install xls-37d with:

```
npm install xls-37d
```

or with yarn:

```
yarn add xls-37d
```

##### 5.1.2.2. Encoding

An example encoding routine in typescript follows:

```tsx
import xls37d from "xls-37d";

const { ctid } = new xls37d.encode({
  networkId,
  lgrIndex,
  txnIndex,
});
```

##### 5.1.2.3. Decoding

An example decoding routine in typescript follows:

```tsx
import xls37d from "xls-37d";

const { networkId, lgrIndex, txnIndex } = new xls37d.decode(ctid);
```

### 5.2. Quickstart

If you are a developer and want to get started quickly with integrating CTID, please visit [the quickstart](./QUICKSTART.md).

## 6. Security Considerations

A CTID identifies a position in a ledger, not the content of a transaction. It is not a hash, and it does not prove which transaction is at that position.

- A CTID is only stable for a validated ledger. The `tx` method returns `txnNotFound` for a ledger index after the last validated ledger. A client must not make a CTID from a ledger that is not validated.
- The `ledger` method returns a `ctid` for each transaction in a closed ledger that is not validated yet. A client must check that the ledger is validated before it stores or shows the CTID.
- The network ID is not authenticated. Two chains that use the same network ID have CTIDs with the same value for different transactions. A client that must be sure of the transaction must also check the transaction hash in the response.
- A CTID does not identify a transaction whose ledger index, transaction index, or network ID is out of range (§3.3). A client that stores CTIDs must also be able to store transaction hashes.

# Appendix

## Appendix A: References

[1] [https://xrpl.org/basic-data-types.html#hashes](https://xrpl.org/basic-data-types.html#hashes)

[2] [https://xrpl.org/basic-data-types.html#ledger-index](https://xrpl.org/basic-data-types.html#ledger-index)

[3] [https://xrpl.org/ledger-header.html](https://xrpl.org/ledger-header.html)

[4] [https://xrpl.org/consensus.html](https://xrpl.org/consensus.html)

[5] [https://xrpl.org/transaction-metadata.html](https://xrpl.org/transaction-metadata.html)
