<pre>
  xls: 69
  title: Simulating Transaction Execution
  description: A new API method for executing dry runs of transactions without submitting them to the network
  implementation: https://github.com/XRPLF/rippled/pull/5069
  author: Mayukha Vadari <mvadari@ripple.com>, Elliot Lee (@intelliot)
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/199
  created: 2024-03-22
  updated: 2026-12-07
</pre>

# Simulating Transaction Execution

## 1. Abstract

The XRPL protocol supports numerous different transaction types, with more being added over time. Many transactions are complex and can have numerous modes, flags, and parameters. Some combinations of these can lead to unpredictable results, especially since transactions frequently behave differently depending on the current state of the ledger. This is particularly paramount for high-value transactions, as it is crucial to understand the likely outcome of the transaction and ensure that its effects align with expectations.

This spec proposes a new API method named `simulate`, which executes a [dry run](<https://en.wikipedia.org/wiki/Dry_run_(testing)>) of a transaction submission. Unlike the existing `submit` function, `simulate` never submits the transaction to the network. This allows users to test transactions and preview their results (including metadata) without committing them to the XRP Ledger.

The `simulate` API method offers an efficient way to safely experiment with transactions on any ledger, such as the Mainnet ledger. Unlike using test networks, which can require faithfully replicating an entire scenario for experimentation, `simulate` allows users to "apply" transactions to a Mainnet (or other) ledger without actually submitting the transaction to be applied permanently. This allows developers and users to test and refine their transactions with confidence before committing them for real.

## 2. Specification

This spec proposes a new RPC method called `simulate`.

This method has no effect on consensus or transaction processing. Therefore, this feature will not require an [amendment](https://xrpl.org/docs/concepts/networks-and-servers/amendments/).

### 2.1. RPC: `simulate`

The `simulate` method applies a transaction (and returns the result and metadata for review), but will never send it to the network to be confirmed or included in future ledgers. It can be thought of as a dry-run of the `submit` method. This method can be used to preview the potential results and effects (via the metadata) of a potential transaction, without actually sending it to the wider network.

#### 2.1.1. Request Fields

| Field Name | Required    | JSON Type | Description                                                                                                                                                                                                                                        |
| ---------- | ----------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `command`  | Conditional | `string`  | Must be `"simulate"`. Required in a WebSocket request, unless the request has `method` instead. In a JSON-RPC request, the `method` field names the method and `command` is absent. If the request has both fields, they must have the same value. |
| `tx_blob`  | Conditional | `string`  | The transaction to simulate, in [binary format](https://xrpl.org/docs/references/protocol/binary-format/), as a hexadecimal string.                                                                                                                |
| `tx_json`  | Conditional | `object`  | The transaction to simulate, in JSON format.                                                                                                                                                                                                       |
| `binary`   | No          | `boolean` | If `true`, return transaction data and metadata as binary [serialized](https://xrpl.org/docs/references/protocol/binary-format/) to hexadecimal strings. If `false`, return transaction data and metadata as JSON. The default is `false`.         |

A valid request must have exactly one of `tx_blob` or `tx_json`. The transaction must have the `TransactionType` and `Account` fields. The request must not have a `secret`, `seed`, `seed_hex`, or `passphrase` field.

The transaction **must** be unsigned. Each `TxnSignature` field in the transaction must be absent or empty. This applies to the top-level `TxnSignature`, to the `TxnSignature` in each `Signers` entry, and to the same fields in `SponsorSignature`.

The server does not verify signatures. It does check the signing keys and the signing accounts that the transaction names. The signing account is the [`Delegate`](../XLS-0075-permission-delegation/README.md#3311-delegate) account if the transaction has a `Delegate` field. Otherwise, it is `Account`.

- If `SigningPubKey` is empty and `Signers` is absent, the server does not do the signature check. It also does not check `SponsorSignature`.
- If `SigningPubKey` is not empty and `Signers` is absent, the server checks that the key can sign for the signing account. For example, the result is `tefMASTER_DISABLED` if the key is the master key and the master key is disabled. If the signing account does not exist in the ledger, the result is `terNO_ACCOUNT`.
- If `Signers` is present, the server checks the signers against the signer list of the signing account. The result is `tefNOT_MULTI_SIGNING` if the account has no signer list, `tefBAD_SIGNATURE` if a signer is not in the list, and `tefBAD_QUORUM` if the weights of the signers are less than the quorum. A signer with an empty `SigningPubKey` is checked as if it used the master key of its `Account`. A signer with a key that cannot sign for its `Account` gives `tefBAD_SIGNATURE`, or `tefMASTER_DISABLED` if the key is a disabled master key.
- If `SigningPubKey` is not empty and `Signers` is present, the result is `temINVALID`.
- In the other cases, if [`SponsorSignature`](../XLS-0068-sponsored-fees-and-reserves/README.md#3612-sponsorsignature) is present, the server checks it against the `Sponsor` account before it checks the signing account. It uses the first three rules above. The `temINVALID` rule does not apply to `SponsorSignature`: if `SponsorSignature` has both `SigningPubKey` and `Signers`, the server checks only `Signers`.
- The server does not change a [`CounterpartySignature`](../XLS-0066-lending-protocol/README.md#3811-counterpartysignature) (`LoanSet`), and does not fill in its fields. It uses the same rules for it as for the top-level fields, including the `temINVALID` rule, and checks it against the counterparty account. A non-empty `TxnSignature` in `CounterpartySignature` gives `temINVALID`, not an RPC error. An empty `CounterpartySignature` object is accepted.
- When `fixCleanup3_5_0` is enabled, a `SponsorSignature` or `CounterpartySignature` that has `Signers` and an empty `SigningPubKey` gives `temBAD_SIGNATURE` ([XLS-68.2 §3.1.1](../XLS-0068-sponsored-fees-and-reserves/68.2-fix-cleanup-3_5_0/README.md#311-failure-conditions), [XLS-66.6 §3.3.1](../XLS-0066-lending-protocol/66.6-fix-cleanup-3_5_0/README.md#331-failure-conditions)). This rule applies only to these inner objects, not to the top-level fields, and not in a `Batch` inner transaction. A client must leave `SigningPubKey` out of a multi-signed `SponsorSignature` or `CounterpartySignature`.
- Before the signature check, the server checks the other accounts that the transaction names, in this order: the `Sponsor` account must exist (`terNO_ACCOUNT`), and the `Delegate` must have the permission for the transaction, which includes the permission object (`terNO_DELEGATE_PERMISSION`). Thus a missing `Sponsor` gives `terNO_ACCOUNT` before the signing keys are examined, and a `SponsorSignature` never gives `terNO_ACCOUNT`. A missing `Account` does not give `terNO_ACCOUNT`: it gives `telCAN_NOT_QUEUE` first (§2.1.1.2). A signing account that is a `Delegate` or the counterparty of a `LoanSet` can give `terNO_ACCOUNT` from the single-key check above. For a multi-signature, the missing account has no signer list (`tefNOT_MULTI_SIGNING`).
- If the signing account is a pseudo-account, the result is `tefBAD_AUTH`, also if `SigningPubKey` is empty, when one of the amendments in [XLS-64 §3.2.1](../XLS-0064-pseudo-account/README.md#321-signing) is enabled.

The server also does the usual key format checks, on the `SigningPubKey` of the transaction, of each `Signers` entry, and of `SponsorSignature` and `CounterpartySignature`. A `SigningPubKey` that is not empty and is not a valid public key gives `temBAD_SIGNATURE`. When `fixCleanup3_5_0` is enabled, a weak Ed25519 key (one of the known invalid point encodings) also gives `temBAD_SIGNATURE`.

The server returns these results in `engine_result`. They are not RPC errors.

##### 2.1.1.1. Auto-filled Fields

If one of these fields is absent from the transaction, the server fills it in. The response contains the filled-in values. The server fills in the fields in the order of this table.

| Field                            | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SigningPubKey`                  | An empty string.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `Signers[].Signer.SigningPubKey` | An empty string.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `Signers[].Signer.TxnSignature`  | An empty string.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `TxnSignature`                   | An empty string.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `SponsorSignature` fields        | The same as the four rows above, for the `SponsorSignature` object, with one difference: if `SponsorSignature` has `Signers`, the server does not fill in `SponsorSignature.SigningPubKey`, because an empty `SigningPubKey` next to `Signers` gives `temBAD_SIGNATURE` (§2.1.1).                                                                                                                                                                                                                                                                             |
| `Sequence`                       | `0` if the transaction has a `TicketSequence`. Otherwise, the next sequence number of `Account` that the server can queue. This value includes the transactions of that account in the server's transaction queue.                                                                                                                                                                                                                                                                                                                                            |
| `NetworkID`                      | The network ID of the server, if it is greater than 1024. Otherwise, the server does not add the field.                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `Fee`                            | The larger of two values: the base fee of the transaction, scaled by the server's load factor, and the open-ledger fee of a reference transaction (a transaction with a base fee of one reference fee). The base fee includes one reference fee for each `Signers` entry, including the entries in `SponsorSignature`, and the extra cost of the transaction type, if any. For admin and identified clients, the server uses the network load factor and not its local load factor, unless the local load factor is at least 4 times the network load factor. |

If the auto-filled `Fee` is more than 10 times the base fee of the transaction, the request fails with `highFee`. The `simulate` method does not accept `fee_mult_max` or `fee_div_max`, which `sign` and `submit` accept. If the open-ledger fee is high, the client must set `Fee` itself.

The auto-filled `Fee` can be too low to apply:

- The open-ledger part of the fee does not scale with the base fee of the transaction. If the open-ledger fee is high, the auto-filled `Fee` can be too low for a transaction with a base fee of more than one reference fee, for example a multi-signed transaction. The result is then `telCAN_NOT_QUEUE`.
- The server applies the transaction without the fee reduction for admin and identified clients. If that reduction lowered the auto-filled `Fee`, the result is `telINSUF_FEE_P`.

The server fills in `Sequence` and `Fee` from the current open ledger and the transaction queue. Thus a later `submit` of the same transaction can have a different result.

##### 2.1.1.2. Simulation

The server applies the transaction to a copy of the current open ledger, in dry-run mode. The server does not change the open ledger, does not add the transaction to the transaction queue, and does not relay the transaction to other servers.

The server runs the same checks as `submit` (preflight, preclaim, and the transactor), except for the signature rules in §2.1.1. The server also does not run the local checks that `submit` runs before preflight. For example, `submit` rejects a transaction with serialized `Memos` of more than 1024 bytes (`invalidTransaction`), but `simulate` does not. In `LoanSet` with a `CounterpartySignature`, preflight also does not check that `LoanBrokerID` is not zero. The server also runs the invariant checks, so the result can be `tecINVARIANT_FAILED` or `tefINVARIANT_FAILED`.

If preflight fails, the result is the preflight result. Otherwise, if the transaction cannot go directly into the open ledger, the result is `telCAN_NOT_QUEUE`. For example, this occurs if `Account` does not exist in the open ledger, if the transaction uses `Sequence` and `Sequence` is not the current `Sequence` of `Account` (a transaction with a `TicketSequence` does not have this condition), or if `Fee` is less than the fee that the open ledger requires.

Internal error: if the server cannot compute the base fee of the transaction, the result is `temUNKNOWN` (unknown transaction type) or `tefEXCEPTION` (the base fee calculation threw an exception). The server returns the result in `engine_result`. This cannot happen for a transaction type that the server supports.

The server does not simulate these transactions:

- A `Batch` transaction. The request fails with `notImpl`.
- A transaction with the [`tfInnerBatchTxn`](../XLS-0056-batch/README.md#212-flags) flag. The request fails with `invalidParams`.

The server has no special rules for a transaction with a `Delegate` field, or for a sponsored transaction (with `Sponsor` and `SponsorSignature`), other than the signature rules above. It simulates them with the same rules as other transactions.

A transaction with a `Bytecode` or `Gas` field can run WebAssembly code, and the server cannot charge for that work. Only admin clients can simulate such a transaction. The server checks only that the field is present, not its value.

The request must use the transaction field names. For example, a `Payment` must use `Amount`. `DeliverMax` is not a transaction field, so a request with `DeliverMax` fails with `invalidParams`.

#### 2.1.2. Response Fields

The shape of the return object is very similar to the [response of the `tx` method](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/transaction-methods/tx#response-format).

| Field Name              | Always Present?         | JSON Type | Description                                                                                                                                          |
| ----------------------- | ----------------------- | --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `applied`               | Yes                     | `boolean` | Always `false`, because the server never applies the transaction.                                                                                    |
| `engine_result`         | Yes                     | `string`  | The result code of the simulated transaction, for example `tesSUCCESS`.                                                                              |
| `engine_result_code`    | Yes                     | `number`  | The numeric value of `engine_result`.                                                                                                                |
| `engine_result_message` | Yes                     | `string`  | A description of `engine_result`. For `tesSUCCESS`, the value is `"The simulated transaction would have been applied."`.                             |
| `ledger_index`          | Yes                     | `number`  | The ledger index of the open ledger that the server used for the simulation.                                                                         |
| `tx_json`               | If `binary` was `false` | `object`  | The transaction that was simulated, including auto-filled values and the transaction `hash`.                                                         |
| `tx_blob`               | If `binary` was `true`  | `string`  | The serialized transaction that was simulated, including auto-filled values.                                                                         |
| `meta`                  | Conditional             | `object`  | Transaction metadata, which describes the results of the transaction. Included only if `binary` was `false` and the result is a `tes` or `tec` code. |
| `meta_blob`             | Conditional             | `string`  | Transaction metadata, serialized to a hexadecimal string. Included only if `binary` was `true` and the result is a `tes` or `tec` code.              |

In JSON mode, `meta` has the same synthetic fields as the `tx` method, where they apply: `delivered_amount`, `nftoken_id`, `nftoken_ids`, `offer_id`, and `mpt_issuance_id`.

The request and response fields of `simulate` are the same in all API versions. Only the errors for a server that is not synced are different (see [Failure Conditions](#213-failure-conditions)).

#### 2.1.3. Failure Conditions

A transaction result other than `tesSUCCESS` is not an RPC error. The server returns it in the response shape above.

The RPC returns an error, and not the response shape above, in these conditions. The server checks them in this order.

1. `binary` is present and is not a boolean. (`invalidParams`)
2. The request has a `secret`, `seed`, `seed_hex`, or `passphrase` field. (`invalidParams`)
3. The request has both `tx_blob` and `tx_json`. (`invalidParams`)
4. `tx_blob` is not a string, is empty, is not hexadecimal, or does not decode to an object. (`invalidParams`)
5. `tx_json` is not an object. (`invalidParams`)
6. The request has neither `tx_blob` nor `tx_json`. (`invalidParams`)
7. The transaction does not have a `TransactionType` field. (`invalidParams`)
8. The transaction does not have an `Account` field. (`invalidParams`)
9. `Signers` is present and is not an array. (`invalidParams`)
10. For each `Signers` entry, in order: the entry is not an object with a `Signer` object (`invalidParams`), or its `TxnSignature` is not empty (`transactionSigned`). The server checks both for one entry before it checks the next entry. A non-empty `TxnSignature` in an earlier entry gives `transactionSigned`, also if a later entry is malformed.
11. The top-level `TxnSignature` is not empty. (`transactionSigned`)
12. `SponsorSignature` is present and is not an object. (`invalidParams`)
13. `SponsorSignature.Signers` is present and is not an array. (`invalidParams`)
14. For each `SponsorSignature.Signers` entry, in order: the same two checks as in condition 10.
15. `SponsorSignature.TxnSignature` is not empty. (`transactionSigned`)
16. `Sequence` is absent and `Account` is not a string. (`invalidParams`)
17. `Sequence` is absent and `Account` is a string that is not a valid address. (`srcActMalformed`)
18. `Sequence` and `TicketSequence` are absent, and `Account` does not exist in the current open ledger. (`srcActNotFound`)
19. `Fee` is absent, and the auto-filled fee is more than 10 times the base fee of the transaction. (`highFee`)
20. A field of the transaction is unknown (for example, `DeliverMax`), has a value that is not correct for its type, or is not allowed in its inner object. (`invalidParams`)
21. The server cannot make a transaction from the fields, for example because a required field is missing. (`invalidTransaction`)
22. The transaction is a `Batch` transaction. (`notImpl`)
23. The transaction has the `tfInnerBatchTxn` flag. (`invalidParams`)
24. The transaction has a `Bytecode` or `Gas` field, and the client is not an admin. (`noPermission`)
25. The server has an internal error while it simulates the transaction. (`internalSimulate`)
26. An exception escapes the `simulate` handler before the simulation runs. (`internal`)

Before these checks, the transport rejects a request that has no usable method name. A WebSocket request with neither `command` nor `method`, with a value that is not a string, or with two different values gives `missingCommand`. An HTTP JSON-RPC request with a missing or non-string `method` gets an HTTP 400 reply. Then the server can return these errors, in this order:

1. The client is not an admin or identified client, and the server has more than 500 client jobs in its job queue. (`tooBusy`)
2. `simulate` is in `[disabled_public_rpcs]` and the client is not an admin. (`notSupported`)
3. The server is amendment blocked. (`amendmentBlocked`)
4. The validator list of the server has expired. (`unlBlocked`)
5. The server is not synced, or it has no current or closed ledger that it can use. (`notSynced`; in API version 1, `noNetwork`, `noCurrent`, or `noClosed`)

#### 2.1.4. Permissions

`simulate` is a public method. Any client that can connect to the server can call it. For rate limiting, the server charges each request as a medium-burden request.

A server operator can put `simulate` in the `[disabled_public_rpcs]` configuration section. Then the server returns `notSupported` to clients that are not admins. Admin clients can always call `simulate`.

#### 2.1.5. Example Request

```
{
  "id": 2,
  "command": "simulate",
  "tx_json" : {
      "TransactionType" : "Payment",
      "Account" : "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
      "Destination" : "ra5nK24KXen9AHvsdFTKHSANinZseWnPcX",
      "Amount" : {
         "currency" : "USD",
         "value" : "1",
         "issuer" : "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn"
      }
   }
}
```

#### 2.1.6. Example Response

This is an example. The ledger entries come from an earlier ledger, so the response cannot be generated again. The `hash` and the ledger entry IDs agree with the fields in the example.

```
{
  "id": 2,
  "result": {
    "applied": false,
    "engine_result": "tesSUCCESS",
    "engine_result_code": 0,
    "engine_result_message": "The simulated transaction would have been applied.",
    "ledger_index": 18555461,
    "meta": {
      "AffectedNodes": [
        {
          "ModifiedNode": {
            "FinalFields": {
              "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
              "AccountTxnID": "698B9A21851464AE1DEE272511C131C495DF1F09C5FC29069BBCDA37EF1F9247",
              "Balance": "75159663",
              "Flags": 9043968,
              "OwnerCount": 5,
              "Sequence": 361,
              "TransferRate": 1004999999
            },
            "LedgerEntryType": "AccountRoot",
            "LedgerIndex": "13F1A95D7AAB7108D5CE7EEAF504B2894B8C674E6D68499076441C4837282BF8",
            "PreviousFields": {
              "AccountTxnID": "2B44EBE00728D04658E597A85EC4F71D20503B31ABBF556764AD8F7A80BA72F6",
              "Balance": "75169663",
              "Sequence": 360
            },
            "PreviousTxnID": "2B44EBE00728D04658E597A85EC4F71D20503B31ABBF556764AD8F7A80BA72F6",
            "PreviousTxnLgrSeq": 18555460
          }
        },
        {
          "ModifiedNode": {
            "FinalFields": {
              "Balance": {
                "currency": "USD",
                "issuer": "rrrrrrrrrrrrrrrrrrrrBZbvji",
                "value": "12.0301"
              },
              "Flags": 65536,
              "HighLimit": {
                "currency": "USD",
                "issuer": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
                "value": "0"
              },
              "HighNode": "0",
              "LowLimit": {
                "currency": "USD",
                "issuer": "ra5nK24KXen9AHvsdFTKHSANinZseWnPcX",
                "value": "100"
              },
              "LowNode": "0"
            },
            "LedgerEntryType": "RippleState",
            "LedgerIndex": "96D2F43BA7AE7193EC59E5E7DDB26A9D786AB1F7C580E030E7D2FF5233DA01E9",
            "PreviousFields": {
              "Balance": {
                "currency": "USD",
                "issuer": "rrrrrrrrrrrrrrrrrrrrBZbvji",
                "value": "11.0301"
              }
            },
            "PreviousTxnID": "7FFE02667225DFE39594663DEDC823FAF188AC5F036A9C2CA3259FB5379C82B4",
            "PreviousTxnLgrSeq": 9787698
          }
        }
      ],
      "TransactionIndex": 0,
      "TransactionResult": "tesSUCCESS",
      "delivered_amount": {
        "currency": "USD",
        "issuer": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
        "value": "1"
      }
    },
    "tx_json": {
      "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
      "Amount": {
        "currency": "USD",
        "issuer": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
        "value": "1"
      },
      "Destination": "ra5nK24KXen9AHvsdFTKHSANinZseWnPcX",
      "Fee": "10",
      "Sequence": 360,
      "SigningPubKey": "",
      "TransactionType": "Payment",
      "TxnSignature": "",
      "hash": "698B9A21851464AE1DEE272511C131C495DF1F09C5FC29069BBCDA37EF1F9247"
    }
  },
  "status": "success",
  "type": "response"
}
```

## 3. Rationale

`simulate` is a separate method, not a `dry_run` parameter of `submit`, so that a client cannot submit a transaction by mistake. See [Appendix A.8](#a8-why-isnt-this-function-instead-called-insert-alternative-here) for the name.

The transaction must be unsigned so that the server cannot submit it, and so that a user can simulate a transaction for an account that the user does not control.

The server runs the transaction through the same transaction engine as `submit`, on a copy of the open ledger. Thus the result and the metadata are the same as a `submit` on the same ledger state, with four differences. The server does not verify signatures, and it skips the signature check if `SigningPubKey` is empty and `Signers` is absent (§2.1.1). The server does not run the local checks of `submit`, so a transaction with serialized `Memos` of more than 1024 bytes gets a simulation result, but `submit` rejects it with `invalidTransaction` (§2.1.1.2). The server never queues the transaction, so the result is `telCAN_NOT_QUEUE` where `submit` can queue it (§2.1.1.2). The transaction hash changes when the transaction is signed, so an `AccountTxnID` that the simulation sets is different from the one that a `submit` sets.

## 4. Security Considerations

The transaction will not actually be submitted. Users and tooling will have to be careful to be using the right RPC when they want to submit vs. not submit.

Since the simulated transaction must be unsigned, a malicious `rippled` node cannot submit a transaction that a user only wanted to simulate, not submit.

However, a malicious `rippled` node could still lie about what your transaction does, or front-run your transaction.

A client can call `simulate` many times, and a complex transaction can touch many ledger entries. To limit this load, the server charges each request as a medium-burden request against the client's rate limit. A transaction with a `Bytecode` or `Gas` field can run WebAssembly code that the server cannot charge for, so only admin clients can simulate it. A server operator can also disable `simulate` for clients that are not admins with the `[disabled_public_rpcs]` configuration section.

# Appendix

## Appendix A: FAQ

### A.1: Will calling this method incur any fees?

No, because the transaction is not actually submitted to the consensus ledger and isn’t shared (broadcast) with other nodes.

### A.2: Is the `simulate` API call guaranteed to be the same as when I actually submit the transaction?

No, because the ledger state, which affects how a transaction is processed, may change between the two API calls.

### A.3: Can anyone run this function on any `rippled` node?

If the node is configured to provide public API access, yes. `simulate` is a public method, subject to [rate limits](https://xrpl.org/docs/references/http-websocket-apis/api-conventions/rate-limiting/). Two exceptions: the operator can disable it for clients that are not admins with `[disabled_public_rpcs]`, and only admin clients can simulate a transaction with a `Bytecode` or `Gas` field.

### A.4: What types of transactions can be simulated?

All transaction types can be simulated, except `Batch` transactions and transactions with the `tfInnerBatchTxn` flag. You can use it to ensure that your transaction is correctly formatted and has the right settings, or to determine the outcome of large or complex transactions, or something else entirely.

### A.5: Can I use this method for debugging transactions?

Absolutely! The simulate function is a valuable tool for debugging and troubleshooting transactions before they are submitted to the network. You can test different scenarios and identify potential issues before committing the actual transaction.

### A.6: Can I use this method to test transactions sent by accounts that I don’t control (such as a customer’s account)?

Yes, since the simulated transaction does not need to be signed.

### A.7: Why is this API useful if I can just replicate the scenario in a testnet?

If you're trying to run a complex transaction, or just a DEX transaction, it can be difficult to replicate the entire system in a testnet. There may also be factors and edgecases that your transaction will run into that you simply don't think about replicating in your testnet recreation.

### A.8: Why isn’t this function instead called [insert alternative here]?

Several other names were considered during the ideation process, such as `submit_dry_run`, `dry_run`, or `preview`, or even just including a `dry_run: true` parameter in the submit method. We decided against having the word `“submit”` anywhere in the name of the method to avoid confusion from people thinking that the method actually submits a transaction, and the name `"simulate"` has some precedent in being used by other systems and APIs.

### A.9: Will `NetworkID` also be autofilled?

Yes, if the server's network ID is greater than 1024. Networks with an ID of 1024 or less do not use the `NetworkID` field.

## Appendix B: Example Use Cases

This is not intended to be an exhaustive list.

- Test high-value transactions to ensure they’ll execute as expected before actually submitting them.
- Run tests or experiments on Mainnet data without needing to recreate it all in a test network environment or needing to sync a node to spin up a new testnet environment with the data.
- Debug and troubleshoot transactions when they don’t execute as expected.
- Experiment with different features of the XRPL with real-world data without needing to spend any money.
- In user interfaces, provide users with a preview of what a transaction (e.g. `Payment`, `OfferCreate`, ...) can be expected to do.
- Get the current price of an AMM ([related issue](https://github.com/XRPLF/rippled/issues/5007)).

## Appendix C: Implementation

The implementation is in rippled [#5069](https://github.com/XRPLF/rippled/pull/5069), released in rippled 2.4.0.
