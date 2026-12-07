<pre>
  xls: 56.3
  title: Batch Signer Key and Sequence Checks
  description: Tightens BatchSigners key checks and array element checks, and rejects an all-or-nothing Batch that uses a consumed Sequence or Ticket
  implementation: https://github.com/XRPLF/rippled/commit/9f1535de1e497728d2f13b37a26e673079a4cbe8; https://github.com/XRPLF/rippled/commit/ae2c8c62c4dcd0a781e46c31b44c975ec658d28a; https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e; https://github.com/XRPLF/rippled/commit/c2b95e777c6ac8450d5d47bdbd34d2e0e523ec2c
  author: Mayukha Vadari <mvadari@ripple.com>, mrtcnk (@mrtcnk), Denis Angell (@dangell7)
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 56.3 Batch Signer Key and Sequence Checks

## 1. Abstract

The `fixCleanup3_5_0` amendment makes four changes to `Batch`:

- **Array element type.** An array field of the transaction must contain only elements of the type that the array declares.
- **Empty SigningPubKey.** A `BatchSigners` entry that has a `Signers` field must not also have an empty `SigningPubKey` field.
- **Weak Ed25519 keys.** A `BatchSigners` entry must not use a weak Ed25519 key, in its own `SigningPubKey` or in its `Signers` array.
- **Consumed Sequence or Ticket.** In the open ledger, an `ALLORNOTHING` `Batch` fails if an inner transaction uses a `Sequence` or `Ticket` that is already consumed.

This patch changes the parent [XLS-56](../README.md) `Batch` transaction only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

A multi-signing `BatchSigners` entry needs no `SigningPubKey`. An empty `SigningPubKey` next to a `Signers` array has no meaning, and the check makes the form of the entry unique.

Some Ed25519 public key encodings are known to be weak. A signature check against such a key does not prove that the account holder signed.

Changes 1 to 3 also apply to other transactions. This patch describes only their effect on `Batch`.

In `ALLORNOTHING` mode, one failed inner transaction makes the whole batch fail after the outer fee is charged. An inner transaction with a consumed `Sequence` or `Ticket` can never succeed, because no earlier inner transaction can make it valid. Without the check, such a `Batch` always charges the fee and applies nothing.

## 3. Specification

### 3.1. Transaction: `Batch`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Add to parent [§2.2.4.1](../README.md#2241-data-verification), as item 5:

- `BatchV1_1`: The check does not apply.
- `fixCleanup3_5_0`: An array field of the outer transaction, at any depth, contains an element of the wrong type (`temMALFORMED`). Examples are a `RawTransactions` entry that is not a `RawTransaction` object, and a `BatchSigners` entry that is not a `BatchSigner` object.

The check goes into each object and array of the transaction, so it also checks the array fields of every inner transaction. An inner transaction with an array element of the wrong type makes the `Batch` fail with `temMALFORMED` at this item, before the inner transaction checks in parent item 9 run.

Add to parent [§2.2.4.1](../README.md#2241-data-verification), for each `BatchSigners` entry, as items 11.4 and 11.6:

- `BatchV1_1`: The checks do not apply.
- `fixCleanup3_5_0`:
  - 11.4. The entry has a `Signers` field and a `SigningPubKey` field that is empty (`temBAD_SIGNATURE`). A multi-signing entry must omit `SigningPubKey`.
  - 11.6. The `SigningPubKey` of the entry, or the `SigningPubKey` of an entry in its `Signers` array, is a weak Ed25519 key (`temBAD_SIGNATURE`).

##### 3.1.1.2. Protocol-Level Failures

Add to parent [§2.2.4.2](../README.md#2242-protocol-level-failures), after the outer transaction's own sequence check:

- `BatchV1_1`: No added check.
- `fixCleanup3_5_0`: The ledger is open, the mode is `ALLORNOTHING`, and an inner transaction uses a consumed `Sequence` or `Ticket`. For each inner transaction, in order:
  1. If its `Account` is the outer `Account` and its `Sequence` or `TicketSequence` value is the same as the outer transaction's sequence value, the `Batch` fails with `tefPAST_SEQ` (for a `Sequence`) or `tefNO_TICKET` (for a `TicketSequence`). The outer transaction consumes that value first.
  2. Otherwise, the inner transaction's sequence check runs. If it gives `tefPAST_SEQ` or `tefNO_TICKET`, the `Batch` fails with that result.

A `ter` result from an inner sequence check (for example a future `Sequence` or `Ticket`, or an account that does not exist yet) does not fail the `Batch`, because an earlier inner transaction can make it valid.

The check does not apply in other modes, because the batch can still apply the other inner transactions. It does not apply when the ledger is closed, because the inner transactions do not run in the open ledger, and a `Batch` that loses to another transaction with the same `Sequence` or `Ticket` must still pay its fee.

## 4. Rationale

A `tef` result in the open ledger stops the `Batch` before it charges a fee, and the server does not relay it. Only `tef` results are final, so the check uses only those.

## 5. Security Considerations

The key checks remove keys that do not prove authorization. The sequence check only rejects transactions in the open ledger. It does not change how a closed ledger applies a `Batch`, so all servers reach the same result for a validated ledger.
