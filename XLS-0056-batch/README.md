<pre>
  xls: 56
  title: Atomic/Batch Transactions
  description: A design to allow multiple transactions to be packaged together and executed as a single atomic unit
  implementation: https://github.com/XRPLF/rippled/pull/6446
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/162
  created: 2023-12-13
  updated: 2026-12-07
</pre>

# Atomic/Batch Transactions

## 1. Abstract

The XRP Ledger has a robust set of built-in features, enabling fast and efficient transactions without the need for complex smart contracts on every step. However, a key limitation exists: multiple transactions cannot be executed atomically. This means that if a complex operation requires several transactions, a failure in one can leave the system in an incomplete or unexpected state. Imagine building a house: you wouldn't want to lay the foundation and build the walls, and then discover you can't afford the roof, leaving you with an unfinished and unusable structure.

This document proposes a design to allow multiple transactions to be packaged together and executed as a single unit. It's like laying the foundation, building the walls, and raising the roof all in one single secure step, leveraging the existing strengths of the XRP Ledger. If you're unable to afford the roof, you won't even bother laying the foundation.

This eliminates the risk of partial completion and unexpected outcomes, fostering a more reliable and predictable user experience for complex operations. By introducing these batch transactions, developers gain the ability to design innovative features and applications that were previously hindered by the lack of native smart contracts for conditional workflows. This empowers them to harness the full potential of the XRP Ledger's built-in features while ensuring robust execution of complex processes.

Some use-cases that may be enabled by batch transactions include (but are certainly not limited to):

- All or nothing: Mint an NFT and create an offer for it in one transaction. If the offer creation fails, the NFT mint is reverted as well.
- Trying out a few offers: Submit multiple offers with different amounts of slippage, but only one will succeed.
- Platform fees: Package platform fees within the transaction itself, simplifying the process.
- Trustless swaps (multi-account): Trustless token/NFT swaps between multiple accounts.
- Flash loans: Borrowing funds, using them, and returning them all in the same transaction.
- Withdrawing accounts (multi-account): Attempt a withdrawal from your checking account, and if that fails, withdraw from your savings account instead.

### 1.1. Amendments

- `BatchV1_1` (`featureBatchV1_1`, [rippled #6446](https://github.com/XRPLF/rippled/pull/6446)): the amendment that enables this specification.
- `Sponsor`, as described in [XLS-56.1](./56.1-sponsor/README.md):
  - lets an inner transaction name a `Sponsor`, whose authorization comes from `BatchSigners`, and disallows reserve sponsorship on the outer transaction and fee sponsorship on inner transactions. The full specification is [XLS-68 §3.11](../XLS-0068-sponsored-fees-and-reserves/README.md#311-transaction-batch).
- `fixBatchV1_2`, as described in [XLS-56.2](./56.2-fix-batch-v1_2/README.md):
  - rejects a `Batch` whose `RawTransactions` array contains an object other than `RawTransaction`.
- `fixCleanup3_5_0`, as described in [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md):
  - rejects weak Ed25519 keys and empty `SigningPubKey` fields in multi-signing `BatchSigners` entries, rejects array elements of the wrong type, and rejects an `ALLORNOTHING` `Batch` in the open ledger if an inner transaction uses a consumed `Sequence` or `Ticket`.
- `LendingProtocolV1_2` (`Supported::No`, not enabled on any network), as described in [XLS-56.4](./56.4-lending-protocol-v1_2/README.md) (Draft):
  - removes the disallowed inner transaction types in §2.2.4.1 item 10.3. The full specification is [XLS-66.7.3 §3.1.1](../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md#311-failure-conditions).
- `Cosign` (`Supported::No`, not enabled on any network), as described in [XLS-56.5](./56.5-cosign/README.md) (Draft):
  - skips the signature checks in §2.2.4.1 items 11 to 13 when `TransactionProposalCreate` checks a proposed `Batch`. The full specification is [XLS-103 §3.3.3.1](../XLS-0103-onchain-cosigner/README.md#3331-data-verification).

Other amendments change checks that this specification describes. They are not part of this specification:

- `PermissionDelegationV1_1` ([XLS-75 §3.3.3.1](../XLS-0075-permission-delegation/README.md#3331-data-verification)): the `Delegate` checks in §2.2.4.1 item 2.
- `fixCleanup3_2_0`: the amount check in §2.2.4.1 item 6. It applies to every transaction type.
- `LendingProtocol` and `fixCleanup3_3_0`: each of them, as well as `BatchV1_1`, enables the pseudo-account check in §2.2.4.2 item 1.

## 2. Specification

This spec adds one new transaction: `Batch`. It also adds an addition to the common fields of all transactions. It will not require any new ledger objects, nor modifications to existing ledger objects. It will require an amendment.

The rough idea of this design is that users can include "sub-transactions" inside `Batch`, and these transactions are processed atomically. The design also supports transactions from different accounts in the same `Batch` wrapper transaction.

**Terminology:**

- **Inner transaction**: the sub-transactions included in the `Batch` transaction, that are executed atomically.
- **Outer transaction**: the wrapper `Batch` transaction itself.
- **Batch mode** or **mode**: the "mode" of batch processing that the transaction uses. See section 2.2.2 for more details.

### 2.1. Transaction: Common Fields

#### 2.1.1. Fields

This standard adds no common fields. It adds one common flag (see section 2.1.2), and the `ParentBatchID` metadata field (see section 2.2.6.2).

#### 2.1.2. Flags

This standard adds another global transaction flag:

| Flag Name         | Value        |
| ----------------- | ------------ |
| `tfInnerBatchTxn` | `0x40000000` |

A transaction uses this flag only if it is an inner transaction in a `Batch` transaction. The flag shows that the transaction is not signed. A transaction that is not in a `Batch` and has this flag is rejected. The outer `Batch` transaction must not include this flag.

#### 2.1.3. Transaction Fee

Any transaction with `tfInnerBatchTxn` should have a `Fee` of `0` (the fee will be paid as a part of the outer `Batch` transaction).

#### 2.1.4. Failure Conditions

##### 2.1.4.1. Data Verification

A transaction with `tfInnerBatchTxn` fails if:

1. It is a pseudo-transaction (`temINVALID_FLAG`).
2. The `BatchV1_1` amendment is not enabled (`temINVALID_FLAG`).
3. It is not in a `Batch` transaction (`temINVALID_INNER_BATCH`).
4. It has a non-zero or non-XRP `Fee` (`temBAD_FEE`).
5. It has a `TxnSignature` field included (`temBAD_SIGNATURE`).
6. It has a non-empty `SigningPubKey` (`temBAD_REGKEY`).
7. It has a `Signers` field included (`temBAD_SIGNER`).
8. It has `TicketSequence` set and a non-zero `Sequence`, or has no `TicketSequence` and a `Sequence` of 0 (`temSEQ_AND_TICKET`).

Items 4 to 8 are checked by the outer `Batch` first (see section 2.2.4.1 item 10), with the result codes given there.

A standalone (non-batch) transaction that sets `tfInnerBatchTxn` is rejected. This prevents an attacker from submitting an unsigned inner transaction directly. A transaction applied via the batch path that does not set `tfInnerBatchTxn` is also rejected (this should not occur in practice; it indicates a programming error).

A server does not relay, queue, or publish a transaction with `tfInnerBatchTxn`, and it never considers such a transaction validly signed on its own. The `submit` RPC rejects it with `invalidTransaction`, and the `simulate` RPC rejects it with `invalidParams`.

In addition, each inner transaction must pass its own local checks as part of the outer `Batch`'s local checks at submit and relay time. A `Batch` whose inner transaction fails them is rejected before it reaches the transaction engine, so no result code is returned.

#### 2.1.5. State Changes

A transaction without `tfInnerBatchTxn` has no changes. The state changes of an inner transaction are those of its transaction type, applied as part of the outer `Batch` (see section 2.2.5).

#### 2.1.6. Example JSON

See the inner transactions in section 2.2.7.

### 2.2. Transaction: `Batch`

#### 2.2.1. Fields

The `TransactionType` value of `Batch` is `71`.

| Field Name      | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                                        |
| --------------- | ----------- | --------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Flags           | Yes         | number    | UINT32        | N/A           | A bit-map of boolean flags enabled for this transaction. These flags represent the batch mode of the transaction.                  |
| RawTransactions | Yes         | array     | ARRAY         | N/A           | The list of inner transactions that will be applied. (Minimum 2, Maximum 8)                                                        |
| BatchSigners    | Conditional | array     | ARRAY         | N/A           | An array of objects that represent signatures for a multi-account Batch transaction, signifying authorization of this transaction. |

##### 2.2.1.1. `RawTransactions`

`RawTransactions` contains the list of transactions that will be applied. There can be up to 8 transactions included. There must be at least 2 transactions. These transactions can come from one account or multiple accounts.

Each inner transaction:

- **Must** contain the `tfInnerBatchTxn` flag (see section 2.1 for details).
- **Must not** have a fee. It must use a fee value of `"0"`.
- **Must not** be signed (the global transaction is already signed by all relevant parties). They must instead have an empty string (`""`) in the `SigningPubKey` field, and the `TxnSignature` field must be omitted.

_Note: the 8 transaction limit can be relaxed in the future._

##### 2.2.1.2. `BatchSigners`

This field operates similarly to [multi-signing](https://xrpl.org/docs/concepts/accounts/multi-signing/) on the XRPL. It is only needed if multiple accounts' transactions are included in the `Batch` transaction; otherwise, the normal transaction signature provides the same security guarantees.

This field must be provided if any account other than the account signing the outer transaction is required to authorize an inner transaction. In that case, this field must contain a signature from every such account, excluding the account signing the outer transaction (if applicable). The set of required signers is exactly the set of accounts that would ordinarily have to sign the inner transactions (see [section 2.2.1.2.1](#22121-account)), and the `BatchSigners` array must match that set exactly — no missing entries, and no extra entries.

The entries in `BatchSigners` **must be sorted in strictly ascending order by `Account`**. Duplicate entries are not permitted.

Each object in this array contains the following fields:

| Field Name    | Required    | JSON Type | Internal Type |
| ------------- | ----------- | --------- | ------------- |
| Account       | Yes         | string    | ACCOUNT       |
| SigningPubKey | Conditional | string    | BLOB          |
| TxnSignature  | Conditional | string    | BLOB          |
| Signers       | Conditional | array     | ARRAY         |

Either the `SigningPubKey` and `TxnSignature` fields must be included, or the `Signers` field. An entry with a non-empty `SigningPubKey` is checked as single-signing. An entry with an empty or absent `SigningPubKey` is checked as multi-signing.

The `BatchSigners` field is not part of the data that the outer transaction's signature signs, but it is part of the transaction ID. Thus the outer signer can sign before or after the `BatchSigners` entries are added.

###### 2.2.1.2.1. `Account`

This is an account that would ordinarily have to sign at least one of the inner transactions. For each inner transaction, the required signers are:

- the `Delegate` of the inner transaction if that field is present (the delegate, not the account holder, is the required signer), otherwise its `Account`;
- the `Counterparty` of the inner transaction, if that field is present;
- the `Sponsor` of the inner transaction, if it also has a `SponsorSignature` field (see [XLS-56.1](./56.1-sponsor/README.md)).

The account that signs the outer transaction is never a required signer. The required set is the union of these accounts over all inner transactions, without duplicates.

Since a single inner transaction can require more than one signer, the number of entries in `BatchSigners` is not bounded by the number of inner transactions.

###### 2.2.1.2.2. Signing Payload

The data signed by a `BatchSigner` (whether single-sign or multi-sign) is the serialization of:

1. The batch hash prefix (the 4-byte `BCH\0` value)
2. The outer transaction's `Account` (the 160-bit AccountID)
3. The outer transaction's sequence value (`Sequence`, or `TicketSequence` if `Sequence` is 0), as a `UInt32`
4. The outer transaction's `Flags`, as a `UInt32`
5. The number of inner transactions in `RawTransactions`, as a `UInt32`
6. The transaction ID (hash) of each inner transaction in `RawTransactions`, in order

Followed by the signer-specific suffix:

- **Single-sign** (`SigningPubKey` + `TxnSignature`): the `BatchSigner`'s `Account` is appended to the payload above before signing.
- **Multi-sign** (`Signers`): the `BatchSigner`'s `Account` is appended, and then for each individual signer within the `Signers` array, that signer's `Account` is appended (the standard multi-signing suffix) before signing.

Binding the outer `Account` and outer sequence into the signed payload prevents a signed `BatchSigners` entry from being replayed against a different outer transaction.

###### 2.2.1.2.3. `SigningPubKey` and `TxnSignature`

These fields are included if the account is signing with a single signature (as opposed to multi-sign).

An account that does not exist yet (for example, an account that an earlier inner transaction creates) can sign only with its master key, and only as a single signer.

###### 2.2.1.2.4. `Signers`

This field is included if the account is signing with multi-sign (as opposed to a single signature). A `BatchSigner` entry with an empty or absent `SigningPubKey` is checked as multi-signing. It operates equivalently to the [`Signers` field](https://xrpl.org/docs/references/protocol/transactions/common-fields/#signers-field) used in standard transaction multi-sign.

#### 2.2.2. Flags

The `Flags` field represents the **batch mode** of the transaction. Exactly one must be specified in a `Batch` transaction. The outer `Batch` transaction must not set `tfInnerBatchTxn`, or any other flag except `tfFullyCanonicalSig`.

This spec supports four modes:

- `ALLORNOTHING` or `tfAllOrNothing` (with a value of `0x00010000`)
- `ONLYONE` or `tfOnlyOne` (with a value of `0x00020000`)
- `UNTILFAILURE` or `tfUntilFailure` (with a value of `0x00040000`)
- `INDEPENDENT` or `tfIndependent` (with a value of `0x00080000`)

A transaction will be considered a failure if it receives any result that is not `tesSUCCESS`.

An inner transaction that fails with a `tec` result is still committed to the ledger, and it consumes its `Sequence` or `Ticket`, unless the mode is `ALLORNOTHING`. In `ALLORNOTHING` mode, no inner transaction is committed if one fails. An inner transaction that fails with any other result is not committed.

##### 2.2.2.1. `ALLORNOTHING`

All or nothing. All transactions must succeed for any of them to succeed.

##### 2.2.2.2. `ONLYONE`

The first transaction to succeed will be the only one to succeed; all other transactions either failed or were never tried.

While this can sort of be done by submitting multiple transactions with the same sequence number, there is no guarantee that the transactions are processed in the same order they are sent.

##### 2.2.2.3. `UNTILFAILURE`

All transactions will be applied until the first failure, and all transactions after the first failure will not be applied.

##### 2.2.2.4. `INDEPENDENT`

All transactions will be applied, regardless of failure.

#### 2.2.3. Transaction Fee

The fee for the outer transaction is:

$$(n+2)*base\textunderscore fee + \sum_{innerTxns} Txn.BaseFee$$

Where:

- `n` is the number of additional signatures: the entries in the outer transaction's `Signers` array and in the `Signers` array of its `SponsorSignature`, plus one for each single-signing `BatchSigners` entry, plus the number of entries in the `Signers` array of each multi-signing `BatchSigners` entry.
- `Txn.BaseFee` is the minimum fee of the inner transaction if it were submitted alone. It is not the inner transaction's `Fee` field, which is `0`.

In other words, the fee is twice the base fee (a total of 20 drops when there is no fee escalation), plus the sum of the base fees of all the inner transactions (which incorporates factors like higher fees for `AMMCreate` or `EscrowFinish`), plus an additional base fee amount for each additional signature in the transaction (e.g. from `BatchSigners`). The total is scaled for load, as for any other transaction.

The fees for the individual inner transactions are paid here instead of in the inner transaction itself, to ensure that fee escalation is calculated on the total cost of the transaction instead of just the overhead.

For open ledger fee escalation, a successful `Batch` in the open ledger counts as one transaction plus one for each entry in `RawTransactions`. When the server computes fee levels from a validated ledger, each inner transaction in that ledger gets the fee level of its outer `Batch`.

#### 2.2.4. Failure Conditions

The standard transaction failure conditions still apply here.

##### 2.2.4.1. Data Verification

The checks run in this order. A check that names an amendment applies only when that amendment is enabled.

1. The `BatchV1_1` amendment is not enabled (`temDISABLED`).
2. The outer transaction has a `Delegate` field. `Batch` cannot be delegated:
   1. The `PermissionDelegationV1_1` amendment is not enabled (`temDISABLED`).
   2. The `Delegate` is the same as the `Account` (`temBAD_SIGNER`).
   3. Otherwise (`temINVALID`).
3. The `Flags` field includes `tfInnerBatchTxn` or an undefined flag (`temINVALID_FLAG`).
4. A standard common field check fails, for example on the `Account`, `Fee`, `SigningPubKey`, or `Sponsor` fields. These checks are the same as for any other transaction. Two of them affect `Batch` directly:
   1. Before the `Sponsor` amendment, the outer transaction has a `Sponsor`, `SponsorFlags`, or `SponsorSignature` field (`temDISABLED`).
   2. `Sponsor`: The outer transaction has `SponsorFlags` with `spfSponsorReserve` set (`temINVALID_FLAG`). `Batch` is not one of the transaction types that allow reserve sponsorship. See [XLS-56.1](./56.1-sponsor/README.md).
5. `fixCleanup3_5_0`: An array field of the outer transaction, at any depth, contains an element of the wrong type (`temMALFORMED`). This includes a `RawTransactions` entry that is not a `RawTransaction` object, a `BatchSigners` entry that is not a `BatchSigner` object, and an array field of an inner transaction. See [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md).
6. `fixCleanup3_2_0`: An amount field of the outer transaction, at any depth, is not a valid amount: an XRP amount larger than 10<sup>17</sup> drops, or an MPT amount that is negative, not an integer, or larger than 2<sup>63</sup>-1 (`temBAD_AMOUNT`). This includes the amount fields of the inner transactions.
7. The `Flags` field is not set to exactly one of the supported batch modes (`temINVALID_FLAG`).
8. `RawTransactions`
   1. There are fewer than 2 transactions in the `RawTransactions` field (`temARRAY_EMPTY`).
   2. There are more than 8 transactions in the `RawTransactions` field. The `Batch` fails to deserialize, so it is rejected as malformed before any transaction check runs, and no result code is returned.
   3. One of the inner transactions has `TransactionType` of `Batch`. As above, the `Batch` fails to deserialize and is rejected as malformed before any transaction check runs.
   4. The `RawTransactions` field contains a transaction that is not a valid transaction. As above, the `Batch` fails to deserialize.
9. The length of `BatchSigners` is greater than 24 (`temARRAY_TOO_LARGE`). This is three times the maximum number of inner transactions, since a single inner transaction can require up to three distinct signers.
10. For each inner transaction, in order:
    1. `fixBatchV1_2`: It is not in a `RawTransaction` object (`temMALFORMED`). See [XLS-56.2](./56.2-fix-batch-v1_2/README.md).
    2. It is a duplicate of an earlier inner transaction (`temREDUNDANT`).
    3. Its `TransactionType` is one of these disallowed types (`temINVALID_INNER_BATCH`): `VaultCreate`, `VaultSet`, `VaultDelete`, `VaultDeposit`, `VaultWithdraw`, `VaultClawback`, `LoanBrokerSet`, `LoanBrokerDelete`, `LoanBrokerCoverDeposit`, `LoanBrokerCoverWithdraw`, `LoanBrokerCoverClawback`, `LoanSet`, `LoanDelete`, `LoanManage`, `LoanPay`.
    4. It does not have the `tfInnerBatchTxn` flag set (`temINVALID_FLAG`).
    5. It has a `TxnSignature` field included (`temBAD_SIGNATURE`).
    6. It has a `Signers` field included (`temBAD_SIGNER`).
    7. It has a non-empty `SigningPubKey` (`temBAD_REGKEY`).
    8. It has a `CounterpartySignature` field that includes `TxnSignature` (`temBAD_SIGNATURE`).
    9. It has a `CounterpartySignature` field that includes `Signers` (`temBAD_SIGNER`).
    10. It has a `CounterpartySignature` field with a non-empty `SigningPubKey` (`temBAD_REGKEY`).
    11. `Sponsor`: It has a `SponsorSignature` field that includes `TxnSignature` (`temBAD_SIGNATURE`), includes `Signers` (`temBAD_SIGNER`), or has a non-empty `SigningPubKey` (`temBAD_REGKEY`). See [XLS-56.1](./56.1-sponsor/README.md).
    12. It has a `Fee` that is not XRP or is greater than 0 (`temBAD_FEE`).
    13. `Sponsor`: It has a `Sponsor` field and `SponsorFlags` with `spfSponsorFee` set (`temINVALID_FLAG`). See [XLS-56.1](./56.1-sponsor/README.md).
    14. It fails its own Data Verification checks (i.e. is invalid, irrespective of ledger state) (`temINVALID_INNER_BATCH`). This includes a pseudo-transaction, because a pseudo-transaction cannot have the `tfInnerBatchTxn` flag.
    15. It has `TicketSequence` set and a non-zero `Sequence` (`temSEQ_AND_TICKET`).
    16. It has no `TicketSequence` and a `Sequence` of 0 (`temSEQ_AND_TICKET`). In other words, exactly one of the two must be used: a ticketed inner transaction sets `TicketSequence` and `Sequence: 0`, and a sequence-based inner transaction sets a non-zero `Sequence` and omits `TicketSequence`.
    17. The mode is `ALLORNOTHING` or `UNTILFAILURE`, and it has the same `Account` and the same `Sequence` or `TicketSequence` value as an earlier inner transaction (`temREDUNDANT`). A `Sequence` and a `TicketSequence` with the same value count as the same value.
11. The signature of the outer transaction or of a `BatchSigners` entry is not valid (`temINVALID`). Batch signer signatures are verified as part of standard transaction signature checking, alongside the outer transaction's own signature, so a bad batch signature surfaces the same way any bad signature does. This check also fails if a multi-signing `BatchSigners` entry has fewer than 1 or more than 32 entries in its `Signers` array, if the `Signers` array is not in strictly ascending order by `Account`, or if an entry in it has the `Account` of the `BatchSigners` entry.
12. For each `BatchSigners` entry, in order:
    1. Its `Account` is the account signing the outer transaction (`temBAD_SIGNER`).
    2. Its `Account` is the same as the previous entry (`temBAD_SIGNER`).
    3. Its `Account` is lower than the previous entry, so the array is not in strictly ascending order by `Account` (`temBAD_SIGNER`).
    4. `fixCleanup3_5_0`: It has both a `Signers` field and an empty `SigningPubKey` field (`temBAD_SIGNATURE`). See [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md).
    5. Its `SigningPubKey`, or the `SigningPubKey` of an entry in its `Signers` array, is not a valid public key type (`temBAD_SIGNATURE`).
    6. `fixCleanup3_5_0`: Its `SigningPubKey`, or the `SigningPubKey` of an entry in its `Signers` array, is a weak Ed25519 key (`temBAD_SIGNATURE`). See [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md).
    7. Its `Account` is not a required signer of any inner transaction (`temBAD_SIGNER`).
13. The `BatchSigners` field is missing a signature from an account that is a required signer of an inner transaction (`temBAD_SIGNER`). This includes the case where the `BatchSigners` field is required but is not present at all.

##### 2.2.4.2. Protocol-Level Failures

The outer transaction's own sequence, prior transaction, sponsor, signature, and fee checks are the same as for any other transaction, and run in that order. There is one addition to the sequence check:

- `BatchV1_1`: No added sequence check.
- `fixCleanup3_5_0`: In the open ledger, an `ALLORNOTHING` `Batch` fails if an inner transaction uses a `Sequence` or `Ticket` that is already consumed (`tefPAST_SEQ` or `tefNO_TICKET`). See [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md).

After the outer signature check, and before the fee check, each `BatchSigners` entry is checked in order:

1. The `Account` of the entry is a [pseudo-account](https://xrpl.org/docs/concepts/accounts/pseudo-accounts) (`tefBAD_AUTH`). Pseudo-accounts cannot sign batch entries.
2. The batch signer is multi-signing (the entry has a `Signers` field):
   1. The account does not have a signer list (`tefNOT_MULTI_SIGNING`).
   2. The signing account is not a signer on the signer list (`tefBAD_SIGNATURE`).
   3. The `SigningPubKey` field in a `Signer` entry is not a valid public key (`tefBAD_SIGNATURE`).
   4. The signing account exists and signs with its master key, but the master key is disabled (`tefMASTER_DISABLED`).
   5. The signing account signs with a key that is not its master key, and the signing account does not exist (`tefBAD_SIGNATURE`).
   6. The signing account signs with a key that is not its master key, and the account has no regular key or the key is not its regular key (`tefBAD_SIGNATURE`).
   7. There is not enough signing weight to meet the `SignerQuorum` (`tefBAD_QUORUM`).
3. The batch signer is single-signing:
   1. The `SigningPubKey` is not a valid public key (`tefBAD_AUTH`). The Data Verification checks reject this case first, so this check is a backup.
   2. The account does not exist, and the key is not its master key (`tefBAD_AUTH`).
   3. The account exists and signs with its master key, but the master key is disabled (`tefMASTER_DISABLED`).
   4. The account exists, and the key is neither its regular key nor its master key (`tefBAD_AUTH`).

After the signature checks:

4. The fee cannot be computed, because the base fee of an inner transaction cannot be computed or the total overflows (`tecINSUFF_FEE`).

#### 2.2.5. State Changes

The state changes for the outer transaction are the same as for a normal transaction: it consumes its `Sequence` or `Ticket` and pays its fee. The outer transaction makes no other changes.

If the outer transaction succeeds with `tesSUCCESS`, the inner transactions are applied in order, according to the batch mode (see section 2.2.2). The state changes for each committed inner transaction are the same as if it were submitted as a normal transaction, except that it pays no fee. The inner transactions are applied only when the server builds a closed ledger. In the open ledger, only the outer transaction is applied. If no inner transaction is committed, the ledger contains only the outer transaction.

Inside a `Batch`, two `Payment` failures that give a `tel` result outside a `Batch` give a `tef` result instead, because inner transactions are applied to a closed ledger view:

- A partial payment cannot create an account (`tefNO_DST_PARTIAL` instead of `telNO_DST_PARTIAL`).
- The payment has too many paths or path steps (`tefBAD_PATH_COUNT` instead of `telBAD_PATH_COUNT`).

#### 2.2.6. Metadata

The inner transactions will be committed separately to the ledger and will therefore have separate metadata. This is to ensure better backwards compatibility for legacy systems, so they can support `Batch` transactions without needing any changes to their systems.

For example, a ledger that only has one `Batch` transaction containing 2 inner transactions would look like this:

```
[
  OuterTransaction,
  InnerTransaction1,
  InnerTransaction2
]
```

##### 2.2.6.1. Outer Transactions

Each outer transaction will only contain the metadata for its sequence and fee processing, not for the inner transaction processing. The error code will also only be based on the outer transaction processing (e.g. sequence and fee), and it will return a `tesSUCCESS` error even if the inner transaction processing fails.

##### 2.2.6.2. Inner Transactions

Each inner transaction will contain the metadata for its own processing. Only the inner transactions that were actually committed to the ledger will be included. This makes it easier for legacy systems to still be able to process `Batch` transactions as if they were normal.

The metadata of each inner transaction also has a `ParentBatchID` field (`UINT256`). Its value is the transaction ID (hash) of the outer `Batch` transaction.

#### 2.2.7. Example JSON

The accounts, keys, and signatures in these examples are sample values. The signatures are valid for the transactions shown. The `hash` values in the Sample Ledger sections are the transaction IDs. `Flags` `65536` is `tfAllOrNothing` and `1073741824` is `tfInnerBatchTxn`.

##### 2.2.7.1. One Account

In this example, the user is creating an offer while trading on a DEX UI, and the second transaction is a platform fee. The fee is 40 drops: 2 base fees for the `Batch` and 1 for each of the 2 inner transactions.

###### 2.2.7.1.1. Sample Transaction

<details open>
<summary>

The inner transactions are not signed, and the `BatchSigners` field is not needed on the outer transaction, since there is only one account involved.

</summary>

```json
{
  "TransactionType": "Batch",
  "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
  "Flags": 65536,
  "RawTransactions": [
    {
      "RawTransaction": {
        "TransactionType": "OfferCreate",
        "Flags": 1073741824,
        "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
        "TakerGets": "6000000",
        "TakerPays": {
          "currency": "GKO",
          "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
          "value": "2"
        },
        "Sequence": 4,
        "Fee": "0",
        "SigningPubKey": ""
      }
    },
    {
      "RawTransaction": {
        "TransactionType": "Payment",
        "Flags": 1073741824,
        "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
        "Destination": "rsRBQx8hf327yhCvfEHE8ieV6CsYjLmMzc",
        "Amount": "1000",
        "Sequence": 5,
        "Fee": "0",
        "SigningPubKey": ""
      }
    }
  ],
  "Sequence": 3,
  "Fee": "40",
  "SigningPubKey": "023233DFB8920D51915C8ABCADF86B91FB8411CBDACA31F0FB17E426FF84DE7F14",
  "TxnSignature": "3045022100E3AAE6236125621EFDCA4FA9D290957E048FB8187C6E54FD6CA779EC71107335022032FF067C86D7810E890D3695927C05C2C279EA999E957A1941AB4C2A37FB42E1"
}
```

</details>

###### 2.2.7.1.2. Sample Ledger

<details open>
<summary>
This example shows what the ledger will look like after the transaction is confirmed.

Note that the inner transactions are committed as normal transactions.

</summary>

```json
[
  {
    "TransactionType": "Batch",
    "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "Flags": 65536,
    "RawTransactions": [
      {
        "RawTransaction": {
          "TransactionType": "OfferCreate",
          "Flags": 1073741824,
          "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
          "TakerGets": "6000000",
          "TakerPays": {
            "currency": "GKO",
            "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
            "value": "2"
          },
          "Sequence": 4,
          "Fee": "0",
          "SigningPubKey": ""
        }
      },
      {
        "RawTransaction": {
          "TransactionType": "Payment",
          "Flags": 1073741824,
          "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
          "Destination": "rsRBQx8hf327yhCvfEHE8ieV6CsYjLmMzc",
          "Amount": "1000",
          "Sequence": 5,
          "Fee": "0",
          "SigningPubKey": ""
        }
      }
    ],
    "Sequence": 3,
    "Fee": "40",
    "SigningPubKey": "023233DFB8920D51915C8ABCADF86B91FB8411CBDACA31F0FB17E426FF84DE7F14",
    "TxnSignature": "3045022100E3AAE6236125621EFDCA4FA9D290957E048FB8187C6E54FD6CA779EC71107335022032FF067C86D7810E890D3695927C05C2C279EA999E957A1941AB4C2A37FB42E1",
    "hash": "B5E38B28E7442C9505373F151DBC2BEB406A4E1B8D99B74975F233568E98FBB8"
  },
  {
    "TransactionType": "OfferCreate",
    "Flags": 1073741824,
    "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "TakerGets": "6000000",
    "TakerPays": {
      "currency": "GKO",
      "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
      "value": "2"
    },
    "Sequence": 4,
    "Fee": "0",
    "SigningPubKey": "",
    "hash": "37C678FC868720005AC108F7B16A9DF60A330F9D4DBA684C74B59E7B4DFD4D8B"
  },
  {
    "TransactionType": "Payment",
    "Flags": 1073741824,
    "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "Destination": "rsRBQx8hf327yhCvfEHE8ieV6CsYjLmMzc",
    "Amount": "1000",
    "Sequence": 5,
    "Fee": "0",
    "SigningPubKey": "",
    "hash": "5D27E2FCB2276742511EB9D889F3DE860D1DA3490A38B3613FBDC56C05E1DE50"
  }
]
```

</details>

##### 2.2.7.2. Multiple Accounts

In this example, two users are atomically swapping their tokens, XRP for GKO. The fee is 50 drops: 2 base fees for the `Batch`, 1 for each of the 2 inner `Payment` transactions, and 1 for the single-signing `BatchSigners` entry.

###### 2.2.7.2.1. Sample Transaction

<details open>
<summary>

The inner transactions are still not signed, but the `BatchSigners` field is needed on the outer transaction, since there are two accounts' inner transactions in this `Batch` transaction.

</summary>

```json
{
  "TransactionType": "Batch",
  "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
  "Flags": 65536,
  "RawTransactions": [
    {
      "RawTransaction": {
        "TransactionType": "Payment",
        "Flags": 1073741824,
        "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
        "Destination": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
        "Amount": "6000000",
        "Sequence": 5,
        "Fee": "0",
        "SigningPubKey": ""
      }
    },
    {
      "RawTransaction": {
        "TransactionType": "Payment",
        "Flags": 1073741824,
        "Account": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
        "Destination": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
        "Amount": {
          "currency": "GKO",
          "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
          "value": "2"
        },
        "Sequence": 20,
        "Fee": "0",
        "SigningPubKey": ""
      }
    }
  ],
  "Sequence": 4,
  "Fee": "50",
  "BatchSigners": [
    {
      "BatchSigner": {
        "Account": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
        "SigningPubKey": "02090F9B1D41C879AD6A27D7A2D7ED9591A7640C3057CE2E37C2E298E777D391B5",
        "TxnSignature": "3045022100C46CE41491F9B87B6E750B47178D6DB7B6A4F21537660FA3E8EE18149FE1ED0502207D12D8217D6234C61DADC53CFA7F9A3D0FA64AB3EEB47CCB95F3943E58C6B2DA"
      }
    }
  ],
  "SigningPubKey": "023233DFB8920D51915C8ABCADF86B91FB8411CBDACA31F0FB17E426FF84DE7F14",
  "TxnSignature": "304402200DD63A0D52B9FB12FFE426AA12FD122A0015AE6D5D319B5DDD0258E7514D408E02205FA91FF2DEFECB7D3DEE2C36F72B5C7ED2DAA9F063ED0B11F5156994412169A8"
}
```

</details>

###### 2.2.7.2.2. Sample Ledger

<details open>
<summary>
This example shows what the ledger will look like after the transaction is confirmed.

Note that the inner transactions are committed as normal transactions.

</summary>

```json
[
  {
    "TransactionType": "Batch",
    "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "Flags": 65536,
    "RawTransactions": [
      {
        "RawTransaction": {
          "TransactionType": "Payment",
          "Flags": 1073741824,
          "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
          "Destination": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
          "Amount": "6000000",
          "Sequence": 5,
          "Fee": "0",
          "SigningPubKey": ""
        }
      },
      {
        "RawTransaction": {
          "TransactionType": "Payment",
          "Flags": 1073741824,
          "Account": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
          "Destination": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
          "Amount": {
            "currency": "GKO",
            "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
            "value": "2"
          },
          "Sequence": 20,
          "Fee": "0",
          "SigningPubKey": ""
        }
      }
    ],
    "Sequence": 4,
    "Fee": "50",
    "BatchSigners": [
      {
        "BatchSigner": {
          "Account": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
          "SigningPubKey": "02090F9B1D41C879AD6A27D7A2D7ED9591A7640C3057CE2E37C2E298E777D391B5",
          "TxnSignature": "3045022100C46CE41491F9B87B6E750B47178D6DB7B6A4F21537660FA3E8EE18149FE1ED0502207D12D8217D6234C61DADC53CFA7F9A3D0FA64AB3EEB47CCB95F3943E58C6B2DA"
        }
      }
    ],
    "SigningPubKey": "023233DFB8920D51915C8ABCADF86B91FB8411CBDACA31F0FB17E426FF84DE7F14",
    "TxnSignature": "304402200DD63A0D52B9FB12FFE426AA12FD122A0015AE6D5D319B5DDD0258E7514D408E02205FA91FF2DEFECB7D3DEE2C36F72B5C7ED2DAA9F063ED0B11F5156994412169A8",
    "hash": "790B551344C19B53F2670C76112B819D473B654611E52B7FD6DB59C8EE1A6A38"
  },
  {
    "TransactionType": "Payment",
    "Flags": 1073741824,
    "Account": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "Destination": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
    "Amount": "6000000",
    "Sequence": 5,
    "Fee": "0",
    "SigningPubKey": "",
    "hash": "9B00221EFDF3D02E74FE72629DA0F75976E88E658DDD8D5523C5012F67A1A23E"
  },
  {
    "TransactionType": "Payment",
    "Flags": 1073741824,
    "Account": "r4yQcTYYQSNheovApHxxZ8VTNq9TyjSX5i",
    "Destination": "rEodDskHzShiHuVcm4rqLTmAPsKvj4veTX",
    "Amount": {
      "currency": "GKO",
      "issuer": "rMc1js1ZNPWSNWspNzngR9GcddzufNtaVj",
      "value": "2"
    },
    "Sequence": 20,
    "Fee": "0",
    "SigningPubKey": "",
    "hash": "83F6ABCEBECC77394F53558A2A65170EFCDBAEBAB8D39F3D4EF932FCC6F54B6E"
  }
]
```

</details>

## 3. Rationale

The design of batch transactions prioritizes flexibility, security, and backward compatibility with the existing XRP Ledger infrastructure.

### 3.1. Multiple Batch Modes

Four distinct batch modes (`ALLORNOTHING`, `ONLYONE`, `UNTILFAILURE`, `INDEPENDENT`) were chosen to accommodate a wide range of use cases:

- **`ALLORNOTHING`** is essential for trustless swaps and any scenario where partial completion would leave the system in an undesirable state.
- **`ONLYONE`** enables try-multiple-options patterns, such as submitting offers with different slippage tolerances.
- **`UNTILFAILURE`** provides a middle ground for sequential operations that can partially succeed.
- **`INDEPENDENT`** allows for transaction bundling without strict interdependency.

Alternatives considered included a simpler single-mode design, but this would have forced users to work around limitations for their specific use cases.

### 3.2. Separate Metadata for Inner Transactions

Inner transactions are committed separately to the ledger with their own metadata rather than being embedded within the outer transaction's metadata. This design choice ensures backward compatibility with legacy systems that can continue processing transactions without understanding or adding special support for the `Batch` transaction type. A more compact design with nested metadata was considered but rejected due to the extensive changes it would require for existing infrastructure.

### 3.3. Transaction Limits

The current limit of 8 inner transactions and a minimum of 2 was chosen to balance utility against potential abuse vectors and performance concerns. This limit can be relaxed in future amendments as the community gains experience with how batch transactions are used in practice.

### 3.4. Inner Transaction Safety

Requiring the `tfInnerBatchTxn` flag, prohibiting signatures, and mandating zero fees on inner transactions creates a clear separation between inner and outer transactions. This prevents inner transactions from being extracted and submitted independently, which would bypass the atomicity guarantees and potentially enable theft in multi-account scenarios.

## 4. Integration Considerations

- An outer `Batch` transaction will return `tesSUCCESS` if the outer transaction succeeds, even if the inner transactions fail. The inner transaction metadata and result codes must be used to determine the actual outcome of each inner transaction.
  - The inner transactions, if validated, **will** be in the same ledger. If it is not in the same ledger, then it is likely a fraud attempt.
- An inner `Batch` transaction will not be validated on its own.
- Systems that don't specifically handle `Batch` transactions should be able to support them without any changes, since each inner transaction will be a valid transaction on its own.
  - All inner transactions that have a `tes` (success) or `tec` result code will be accessible via standard transaction-fetching mechanisms (such as `tx` and `account_tx`).
- In a multi-account `Batch` transaction, the `BatchSigners` entries sign the outer `Account`, the outer sequence value, the batch mode flags, and the inner transaction IDs (see section 2.2.1.2.2). The relayer (submitter of the outer transaction) can adjust the fee of the outer transaction without needing to coordinate with the other parties, but it cannot change the outer `Account` or the outer `Sequence` or `TicketSequence` value.

### 4.1. Client Libraries

- `Batch` transactions have a special fee calculation that includes the sum of the inner transaction fees. Client libraries should provide a helper method to calculate the fee for a `Batch` transaction.
- Multi-account `Batch` transactions require a special signing flow where one party signs the outer transaction and the other parties sign the inner transactions. Client libraries should provide a helper method to construct a multi-account `Batch` transaction.
- When auto-filling a `Batch` transaction, the inner transactions must have their `Fee` set to 0 and the `SigningPubKey` and `TxnSignature` fields must be empty. Client libraries should provide a helper method to auto-fill a `Batch` transaction.

### 4.2. Wallets

Wallets should:

- Clearly display all inner transactions to users before requesting a signature, so users understand the full scope of what they are approving.
- For multi-account `Batch` transactions, provide a workflow for users to review and sign their portion of the batch, then export it for other parties to sign.
- Warn users if they are signing a `Batch` transaction that includes inner transactions from other accounts, as they are approving the entire batch.
- Display the batch mode (`ALLORNOTHING`, `ONLYONE`, `UNTILFAILURE`, `INDEPENDENT`) and explain its implications.
- Not auto-increment sequence numbers after successes/failures, since it depends on what/how many transactions are validated.

### 4.3. Explorers and Indexers

Explorers and indexers should:

- Display the relationship between outer `Batch` transactions and their inner transactions using the `ParentBatchID` field.
- Show inner transactions in context with their parent `Batch` transaction, rather than as standalone transactions.
- Consider grouping inner transactions with their outer transaction in transaction lists for clarity.

## 5. Security Considerations

### 5.1. Trust Assumptions

Regardless of how many accounts' transactions are included in a `Batch` transaction, all accounts need to sign the collection of transactions.

#### 5.1.1. Single Account

In the single account case, this is obvious; the single account must approve all of the transactions it is submitting. No other accounts are involved, so this is a pretty straightforward case.

#### 5.1.2. Multi Account

The multi-account case is a bit more complicated and is best illustrated with an example. Let's say Alice and Bob are conducting a trustless swap via a multi-account `Batch`, with Alice providing 1000 XRP and Bob providing 1000 USD. Bob is going to submit the `Batch` transaction, so Alice must provide her part of the swap to him.

If Alice provides a fully autofilled and signed transaction to Bob, Bob could submit Alice's transaction on the ledger without submitting his and receive the 1000 XRP without losing his 1000 USD. Therefore, the inner transactions must be unsigned.

If Alice just signs her part of the `Batch` transaction, Bob could modify his transaction to only provide 1 USD instead, thereby getting his 1000 XRP at a much cheaper rate. Therefore, the entire `Batch` transaction (and all its inner transactions) must be signed by all parties.

### 5.2. Inner Transaction Safety

An inner batch transaction is a very special case. It doesn't include a signature or a fee (since those are both included in the outer transaction). Therefore, they must be handled very carefully to ensure that someone can't somehow directly submit an inner `Batch` transaction without it being included in an outer transaction.

Namely:

- Inner transactions may not be broadcast (and won't be accepted if they happen to be broadcast, e.g. from a malicious node). A server drops a relayed transaction with `tfInnerBatchTxn` and charges the peer that sent it. Inner transactions must be generated from the `Batch` outer transaction instead.
- Inner transactions may not be directly submitted via the `submit` RPC. A transaction with `tfInnerBatchTxn` is never considered validly signed on its own.
- A server does not relay inner transactions, and does not publish them to the proposed transactions stream.
- The outer `Batch` transaction is never held in the transaction queue (`telCAN_NOT_QUEUE`), because its inner transactions can change the sequence numbers of more than one account. It must apply to the open ledger directly, or not at all.

# Appendix

## Appendix A: FAQ

### A.1: What if I want a more complex tree of transactions that are AND/XORed together? Can I nest `Batch` transactions?

The original version of this spec supported nesting `Batch` transactions. However, upon further analysis, that was deemed a bit too complicated for an initial version of `Batch`, as most of the benefit from this new feature does not require nested transactions. Based on user and community need, this could be added as part of a V2.

### A.2: What if all of the transactions fail? Will a fee still be claimed?

Yes, just as they would if they were individually submitted.

### A.3: Would this feature enable greater frontrunning abilities?

That is definitely a concern. Ways to mitigate this are still being investigated. Some potential answers:

- Charge for more extensive path usage
- Have higher fees for `Batch` transactions
- Submit the `Batch` transactions at the end of the ledger

### A.4: What error is returned if the inner transactions fail (e.g. in `tfALLORNOTHING` or `tfONLYONE`)?

The only way to directly tell that this fails is because unless there is a `tec` error, no inner transaction would be validated. Some debug tools will be provided (such as parsing the rippled debug logs), and ideas to improve this in the future (such as a separate database to store `Batch` outputs) are being discussed.

### A.5: Can another account sign/pay for the outer transaction if they don't have any of the inner transactions?

If there are multiple parties in the inner transactions, yes. Otherwise, no. This is because in a single party `Batch` transaction, the inner transaction's "signature" (which signals approval of the transactions by the accounts submitting them) is provided by the normal transaction signing fields (`SigningPubKey` and `TxnSignature`).

### A.6: How is the `UNTILFAILURE` mode any different than existing behavior with sequence numbers?

Right now, if you submit a series of transactions with consecutive sequence numbers without the use of tickets or `Batch`, then if one fails in the middle, all subsequent transactions will also fail due to incorrect sequence numbers (since the one that failed would have the next sequence numbers).

The difference between the `UNTILFAILURE` mode and this existing behavior is that right now, the subsequent transactions will only fail with a non-`tec` error code. If the failed transaction receives an error code starting with `tec`, then a fee is claimed and a sequence number is consumed, and the subsequent transactions will still be processed as usual.

### A.7: How is the `INDEPENDENT` mode any different than existing behavior with [tickets](https://xrpl.org/docs/concepts/accounts/tickets)?

Tickets require temporarily having a reserve for all the tickets you want to create, but an `INDEPENDENT` mode `Batch` transaction doesn't, for the low cost of 10 extra drops.

On the flip side, tickets are still needed for other use-cases, such as needing to coordinate multiple signers or needing out-of-order transactions.

### A.8: Is it possible for inner transactions to end up in a different ledger than the outer transaction?

No, because the inner transactions skip the transaction queue. They are already effectively processed by the queue via the outer transaction. Inner transactions will also be excluded from consensus for the same reason.

### A.9: How does this work in conjunction with [XLS-75](../XLS-0075-permission-delegation/README.md)? If I give an account powers over the `Batch` transaction, can it effectively run all transaction types?

No, `Batch` cannot be delegated ([XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions)), so the outer `Batch` transaction cannot have a `Delegate` field. Instead, the inner transactions must include the `Delegate` field. The delegate of an inner transaction is then a required signer in `BatchSigners`.

### A.10: What if I want some error code types to be allowed to proceed, just as `tesSUCCESS` would, in e.g. an `ALLORNOTHING` case?

This was deemed unnecessary. If you have a need for this, please provide example use-cases.

### A.11: Why do the inner transactions need to include sequence numbers?

The primary use of sequence numbers is to prevent hash collisions - two otherwise-identical transactions must have different sequence numbers (or different `TicketSequence` values).

In addition, some objects, such as [offers](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/offer/#offer-id-format) and [escrows](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/escrow/#escrow-id-format), use the sequence number of the creation transaction as a part of their ledger entry ID generation, to ensure uniqueness of the IDs.

For this reason, inner transactions must include sequence numbers.

### A.12: What if I want the inner transaction accounts to handle their own fees?

That is not supported. This also allows fee escalation to be calculated on the total cost of the transaction, instead of just on the overhead, and ensures that even if all of the transactions fail, the transaction fees are still charged.

### A.13: Can I create an account and send transactions from it in the same `Batch`?

Yes, as long as you use the master key of that account. Setting a regular key/signer list in the middle of the `Batch` won't work, since that key isn't valid at the time of processing the outer transaction (when the signatures are checked).

### A.14: How will [transaction simulation](https://github.com/XRPLF/XRPL-Standards/tree/master/XLS-0069-simulate) work with Batch?

The `simulate` RPC does not support `Batch` ([XLS-69 §2.1.3](../XLS-0069-simulate/README.md#213-failure-conditions)). It returns a `notImpl` error for a `Batch` transaction, and an `invalidParams` error for a transaction with `tfInnerBatchTxn`.

## Appendix B: rippled Implementation Notes

- The inner transaction local checks in §2.1.4 are `passesLocalChecks`.
- The batch hash prefix in §2.2.1.2.2 is `HashPrefix::Batch`, and the multi-signing suffix is `finishMultiSigningData`.
- In §2.2.4.1, "before any transaction check runs" (items 8.2 to 8.4) means before `preflight`, and an inner transaction's own Data Verification checks (item 10.14) are its `preflight` checks. Item 1 is `invokePreflight`, items 2 to 5 are `preflight1`, item 6 is `preflightUniversal`, items 7 to 10 are `Batch::preflight`, item 11 is `preflight2`, and items 12 and 13 are `preflightSigValidated`.
- The Protocol-Level Failures in §2.2.4.2 are `Batch::checkSeqProxy`, `Batch::checkSign`, and `Batch::preclaim` errors. Item 3.1 is a backup to the `preflight` checks.
- §2.2.3 is `Batch::calculateBaseFee`. §2.2.5 is `applyBatchTransactions` in `apply.cpp`. The open ledger count is `OpenView::addInnerTxCount`.
- No invariant checker tests `Batch` itself: `Batch::visitInvariantEntry` and `Batch::finalizeInvariants` are empty. Each inner transaction runs the standard invariant checks for its own type. The transactor checks in §2.2.4 enforce the `Batch` rules.

## Appendix C: Changelog

- [XLS-56.1](./56.1-sponsor/README.md): `Sponsor`. Sponsorship of inner transactions. The full specification is [XLS-68 §3.11](../XLS-0068-sponsored-fees-and-reserves/README.md#311-transaction-batch).
- [XLS-56.2](./56.2-fix-batch-v1_2/README.md): `fixBatchV1_2`. Rejects `RawTransactions` entries that are not `RawTransaction` objects.
- [XLS-56.3](./56.3-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. `BatchSigners` key checks, array element checks, and the open-ledger check for consumed inner `Sequence` and `Ticket` values in `ALLORNOTHING` mode.
- [XLS-56.4](./56.4-lending-protocol-v1_2/README.md): `LendingProtocolV1_2` (Draft). Allows the Vault and Lending Protocol transactions as inner transactions.
- [XLS-56.5](./56.5-cosign/README.md): `Cosign` (Draft). Signature checks of a proposed `Batch`.
