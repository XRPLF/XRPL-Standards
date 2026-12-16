<pre>
  xls: 38
  title: Cross-Chain Bridge
  description: Enabling transfer of value between sidechains through locking and issuing mechanisms
  implementation: https://github.com/XRPLF/rippled/pull/4292
  author: Mayukha Vadari <mvadari@ripple.com>, Scott Determan <scott.determan@ripple.com>
  category: Amendment
  status: Deprecated
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/92
  created: 2023-02-22
  updated: 2026-12-15
</pre>

# Cross-Chain Bridge

## 1. Abstract

A bridge connects two blockchains: a locking chain and an issuing chain (also called a mainchain and a sidechain). Both are independent ledgers, with their own validators and potentially their own custom transactions. Importantly, there is a way to move assets from the locking chain to the issuing chain and a way to return those assets from the issuing chain back to the locking chain: the bridge. This key operation is called a cross-chain transfer. In this proposal, a cross-chain transfer is not a single transaction. It happens on two chains, requires multiple transactions, and involves an additional server type called a "witness".

A bridge does not exchange assets between two ledgers. Instead, it locks assets on one ledger (the "locking chain") and represents those assets with wrapped assets on another chain (the "issuing chain"). A good model to keep in mind is a box with an infinite supply of wrapped assets. Putting an asset from the locking chain into the box will release a wrapped asset onto the issuing chain. Putting a wrapped asset from the issuing chain back into the box will release one of the existing locking chain assets back onto the locking chain. There is no other way to get assets into or out of the box. Note that there is no way for the box to "run out of" wrapped assets - it has an infinite supply.

```
                                            ┌─┐┌─┐┌─┐┌─┐┌─┐
                                            └─┘└─┘└─┘└─┘└─┘
                                               Witnesses
              ┌─────────────────────────┐                      ┌────────────────────────────┐
              │                         │                      │                            │
              │     Locking Chain       │                      │       Issuing Chain        │
              │                         │                      │                            │
              │             Lock XRP    |--------------------->│ Issue wXRP                 │
              │                         │                      │                            │
              │                         │                      │                            │
              │            Unlock XRP   |<---------------------| Return wXRP                │
              │                         │                      │                            │
              └─────────────────────────┘                      └────────────────────────────┘
```

## 2. Motivation

### 2.1. Terminology

- **Bridge**: A method of moving assets from one blockchain to another.
- **Locking chain**: The chain on which the assets originate. An asset is locked on this chain before it can be represented on the issuing chain, and will remain locked while the issuing chain uses the asset.
- **Issuing chain**: The chain on which the assets from the locking chain are wrapped. The issuing chain issues assets that represent assets that are locked on the locking chain.
- **Cross-chain transfer**: A protocol that moves assets from the locking chain to the issuing chain, or returns those assets from the issuing chain back to the locking chain. This generally means that the locking chain locks and unlocks a token, while the issuing chain mints and burns a wrapped version of that token. Usually (but not always), the mainchain will be locking and unlocking a token, and the sidechain will be minting and burning the wrapped version.
- **Source chain**: The chain that a cross-chain transfer begins from. The transfer is from the source chain and to the destination chain.
- **Destination chain**: The chain that a cross-chain transfer ends at. The transfer is from the source chain and to the destination chain.
- **Door account**: The account on the locking chain that is used to put assets into trust, or the account on the issuing chain used to issue wrapped assets. The name comes from the idea that a door is used to move from one room to another and a door account is used to move assets from one chain to another.
- **Attestation**: A message signed by a witness server attesting to a particular event that happened on the other chain. This is used because chains don't talk to each other directly.
- **Witness server**: A server that listens for transactions on one or both of the chains and signs attestations used to prove that certain events happened on a chain.
- **Cross-chain claim ID**: A ledger object used to prove ownership of the funds moved in a cross-chain transfer. This object represents a unique ID for each cross-chain transfer.

### 2.2. The Witness Server

A witness server is an independent server that helps provide proof that an event happened on either the locking chain or the issuing chain. It listens to transactions on one side of the bridge and submits attestations on the other side. This helps affirm that a transaction on the source chain occurred. The witness server is acting as an oracle, providing information to help prove that the assets were moved to the door account on the source chain (to be locked or burned). This then allows the recipient of those assets to claim the equivalent funds on the destination chain.

Since submitting a signature requires submitting a transaction and paying a fee, supporting rewards for signatures is an important requirement. The reward could be higher than the fee, providing an incentive for running a witness server.

### 2.3. Design Overview

This design proposes: 1 new server type, 3 new ledger objects, and 8 new transactions.

The new server type is:

- The witness server

The new ledger objects are:

- `Bridge`
- `XChainOwnedClaimID`
- `XChainOwnedCreateAccountClaimID`

The new transactions are:

- `XChainCreateBridge`
- `XChainModifyBridge`
- `XChainCreateClaimID`
- `XChainCommit`
- `XChainAddClaimAttestation`
- `XChainClaim`
- `XChainAccountCreateCommit`
- `XChainAddAccountCreateAttestation`

#### 2.3.1. A Cross-Chain Transfer

##### 2.3.1.1. Primitives

A cross-chain transfer moves assets from the locking chain to the issuing chain, or returns those assets from the issuing chain back to the locking chain. These transfers need some primitives:

1. Put assets into trust (lock assets) on the locking chain.

2. Issue or mint wrapped assets on the issuing chain.

3. Return or burn the wrapped assets on the issuing chain.

4. On the issuing chain, prove that assets were put into trust on the locking chain.

5. On the locking chain, prove that assets were returned or burned on the issuing chain.

6. A way to prevent the same assets from being wrapped multiple times (prevent transaction replay). The proofs that certain events happened on the different chains are public and can therefore theoretically be submitted multiple times. This must be valid only once to wrap or unlock assets.

##### 2.3.1.2. Process

In this scenario, a user is trying to transfer funds from their account on the source chain to their account on the destination chain.

1.  The user creates a cross-chain claim ID on the destination chain, via the **`XChainCreateClaimID`** transaction. This creates a **`XChainOwnedClaimID`** ledger object. The ledger object must specify the source account on the source chain.
2.  The user submits a **`XChainCommit`** transaction on the source chain, attaching the claimed cross-chain claim ID and including a reward amount (`SignatureReward`) for the witness servers. This locks or burns the asset on the source chain, depending on whether the source chain is a locking or issuing chain. This transaction must be submitted from the same account that was specified when creating the claim ID.
3.  The **witness server** signs an attestation saying that the funds were locked/burned on the source chain. This is then submitted as a **`XChainAddClaimAttestation`** transaction on the destination chain.
4.  When there is a quorum of witness attestations, the funds can be claimed on the destination chain. If a destination account is included in the initial transfer, then the funds automatically transfer when quorum is reached. Otherwise, the user can submit a **`XChainClaim`** transaction for the transferred value on the destination chain.
    - The rewards are then automatically distributed to the witness servers’ accounts on the destination chain.

**![Diagram of a cross-chain transfer](https://user-images.githubusercontent.com/8029314/220456650-fd888ef7-00e5-4a7a-a8bb-5a11865f5f72.png)**

#### 2.3.2. Setting Up a Cross-Chain Bridge

1.  The witness server(s) are spun up.
2.  The bridge is initialized on both of the chains via **`XChainCreateBridge`** transactions sent by the door accounts, which creates a **`Bridge`** ledger object on each chain. Each chain has a **door account** that controls that end of the bridge on-chain. On one chain, currency is locked and unlocked (the **locking chain**). On the other chain, currency is minted and burned, or issued and reclaimed (the **issuing chain**).
    - The `Bridge` ledger object can be modified via the **`XChainModifyBridge`** transaction.
3.  Both chains’ door accounts set up a signer list (via a `SignerListSet` transaction) using the witness servers’ signing keys, so that they control the funds that the bridge controls.
4.  Both chains’ door accounts disable the master key (via an `AccountSet` transaction), so that the witness servers as a collective have total control of the bridge.

#### 2.3.3. Account Creation

Account creation must happen via a different means. This is because the cross-chain transfer process requires an existing account on the destination chain, so if the user does not have an account on the destination chain, they have no way to transfer funds. With a sidechain, there are no user accounts when the chain is first created. Therefore, account creation requires a special mechanism and special transactions.

1. The user submits a **`XChainAccountCreateCommit`** transaction on the source chain. This locks or burns the asset on the source chain, depending on whether the source chain is a locking or issuing chain.
2. The witness servers each sign their attestations on the destination chain and submit them as **`XChainAddAccountCreateAttestation`** transactions. Since there is no `XChainOwnedClaimID` object on the destination chain to keep track of the attestations, the ledger instead creates a **`XChainOwnedCreateAccountClaimID`** object upon receiving the first attestation.
3. When there is a quorum of witness attestations, the funds are automatically transferred to the new account on the destination chain. The rewards are also automatically distributed to the witness servers’ accounts on the destination chain.

### 2.4. Amendments

- `XChainBridge` (`featureXChainBridge`, [rippled #4292](https://github.com/XRPLF/rippled/pull/4292)): the original amendment. It adds the `XChainBridge` type, the three ledger entries, and the eight transactions in this document. The rules in this document apply under `XChainBridge` unless they name a later amendment.
- `fixXChainRewardRounding`, as described in [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md):
  - rounds each witness's share of the `SignatureReward` down to a whole drop, so that the shares never add up to more than the reward.
- Later feature amendments that have their own XLS and change bridge behavior:
  - `Sponsor`, as described in [XLS-38.2](./38.2-sponsor/README.md): the bridge ledger entries cannot be reserve-sponsored ([XLS-68 §3.2.3.1](../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)), and the bridge transactions reject `spfSponsorReserve` ([XLS-68 §3.6.3.4](../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)).
- `fixCleanup3_5_0`, as described in [XLS-38.3](./38.3-fix-cleanup-3_5_0/README.md):
  - `XChainAddClaimAttestation` and `XChainAddAccountCreateAttestation` reject a weak Ed25519 `PublicKey` (`temMALFORMED`).

The general rules of other specifications apply to the eight transactions as to other transaction types. An account can delegate each of them as a whole transaction ([XLS-75 §3.3](../XLS-0075-permission-delegation/README.md#33-transaction-common-fields)). No granular permission applies to them. Each of them can be an inner transaction of a `Batch` ([XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)).

## 3. Specification

### 3.1. SType: `XChainBridge`

An `XChainBridge` identifies a bridge: the door accounts and the assets. It is used everywhere where a `XChainBridge` field exists. This is easier for users instead of expecting them to use the ledger object ID.

#### 3.1.1. SType Value

The type code of `XChainBridge` is `25`. The field `XChainBridge` has field code `1` of this type.

#### 3.1.2. JSON Representation

Represented as an object with the following fields. An object with any other field is invalid.

| Field Name          | Required | JSON Type | Internal Type | Description                                                 |
| ------------------- | -------- | --------- | ------------- | ----------------------------------------------------------- |
| `LockingChainDoor`  | Yes      | `string`  | `ACCOUNT`     | The door account on the locking chain.                      |
| `LockingChainIssue` | Yes      | `Issue`   | `ISSUE`       | The asset that is locked and unlocked on the locking chain. |
| `IssuingChainDoor`  | Yes      | `string`  | `ACCOUNT`     | The door account on the issuing chain.                      |
| `IssuingChainIssue` | Yes      | `Issue`   | `ISSUE`       | The asset that is minted and burned on the issuing chain.   |

##### 3.1.2.1. `IssuingChainDoor`

For a XRP-XRP bridge, this must be the genesis account (the account that is created when the network is first started, which contains all of the XRP).

##### 3.1.2.2. `IssuingChainIssue`

For an IOU-IOU bridge, the issuer of the asset must be the door account on the issuing chain, to avoid supply issues.

`LockingChainIssue` and `IssuingChainIssue` are both XRP or both IOUs. An MPT is not a valid `Issue` in an `XChainBridge`.

#### 3.1.3. Binary Encoding

The four values are serialized in this order, with no field headers and no end marker:

1. `LockingChainDoor`: a length byte (`0x14`) and the 20-byte `AccountID`.
2. `LockingChainIssue`: the 160-bit currency code, followed by the 160-bit issuer if the currency is not XRP.
3. `IssuingChainDoor`: a length byte (`0x14`) and the 20-byte `AccountID`.
4. `IssuingChainIssue`: in the same format as `LockingChainIssue`.

#### 3.1.4. Example JSON and Binary Encoding

**JSON Example:**

```json
{
  "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
  "LockingChainIssue": { "currency": "XRP" },
  "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "IssuingChainIssue": { "currency": "XRP" }
}
```

**Binary Encoding Example:**

The value, without the `XChainBridge` field header:

```
14 257630A351F174D4F4889481224643F77547ED38
0000000000000000000000000000000000000000
14 B5F762798A53D543A014CAF8B297CFF8F2F937E8
0000000000000000000000000000000000000000
```

Each `14` is the 20-byte length prefix of an `AccountID`. Each row of zeros is the XRP currency code.

### 3.2. Ledger Entry: `Bridge`

A **`Bridge`** is a new object that describes a single cross-chain bridge. The **`Bridge`** object represents one end of a cross-chain bridge and holds data associated with the cross-chain bridge. Bridges are created using the **`XChainCreateBridge`** transaction.

The ledger object defines the bridge parameters. It is modified with a `XChainModifyBridge` transaction (only the `MinAccountCreateAmount` and `SignatureReward` may be changed).

_Note:_ The signatures used to attest to chain events are on the `XChainOwnedClaimID` and `XChainOwnedCreateAccountClaimID` ledger objects, not on this ledger object.

The ledger entry type is `Bridge` (`0x0069`).

#### 3.2.1. Object Identifier

**Key Space:** `0x0048` (`'H'`)

**ID Calculation Algorithm:** The ledger index is the `SHA512-Half` of the key space, the door account for that side of the bridge, and the currency for that side of the bridge, in that order. For example, on the locking chain, the ledger index is a hash of the key space, `LockingChainDoor`, and the currency of `LockingChainIssue`. The issuer is not hashed. This intentionally constrains door accounts to at most one bridge per currency type.

#### 3.2.2. Fields

| Field Name                 | Constant | Required | Internal Type   | Default Value | Description                                                                                                                                                                    |
| -------------------------- | -------- | -------- | --------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `LedgerIndex`              | Yes      | Yes      | `HASH256`       | N/A           | The ID of this object. See [Object Identifier](#321-object-identifier).                                                                                                        |
| `LedgerEntryType`          | Yes      | Yes      | `UINT16`        | `0x0069`      | The value `0x0069`, mapped to the string `Bridge`, identifies this as a `Bridge` object.                                                                                       |
| `Flags`                    | No       | Yes      | `UINT32`        | `0`           | No flags are defined for this object.                                                                                                                                          |
| `Account`                  | Yes      | Yes      | `ACCOUNT`       | N/A           | The door account that owns this object. It is `LockingChainDoor` or `IssuingChainDoor` of `XChainBridge`.                                                                      |
| `XChainBridge`             | Yes      | Yes      | `XCHAIN_BRIDGE` | N/A           | The bridge that this object correlates to - namely, the door accounts and the currencies.                                                                                      |
| `SignatureReward`          | No       | Yes      | `AMOUNT`        | N/A           | The total amount, in XRP, to be rewarded for providing a signature for a cross-chain transfer or for signing for the cross-chain reward. This will be split among the signers. |
| `MinAccountCreateAmount`   | No       | No       | `AMOUNT`        | N/A           | The minimum amount, in XRP, required for a `XChainAccountCreateCommit` transaction.                                                                                            |
| `XChainAccountCreateCount` | No       | Yes      | `UINT64`        | `0`           | A counter used to order the execution of account create transactions.                                                                                                          |
| `XChainAccountClaimCount`  | No       | Yes      | `UINT64`        | `0`           | A counter used to order the execution of account create transactions.                                                                                                          |
| `XChainClaimID`            | No       | Yes      | `UINT64`        | `0`           | The value of the last `XChainClaimID` that was created on this bridge. The next `XChainCreateClaimID` uses this value plus one. The value is at most `0xFFFFFFFF`.             |
| `OwnerNode`                | Yes      | Yes      | `UINT64`        | N/A           | A hint that tells which page of the owner directory of `Account` links to this object.                                                                                         |
| `PreviousTxnID`            | No       | Yes      | `HASH256`       | N/A           | The identifying hash of the transaction that most recently modified this object.                                                                                               |
| `PreviousTxnLgrSeq`        | No       | Yes      | `UINT32`        | N/A           | The index of the ledger that contains the transaction that most recently modified this object.                                                                                 |

With the `Sponsor` amendment, the common `Sponsor` field is defined for this object, but the object never has it (see [XLS-38.2](./38.2-sponsor/README.md)).

##### 3.2.2.1. `XChainBridge`

This is the identity of the bridge and cannot be changed, as if it were to change, the object would be representing a different bridge.

##### 3.2.2.2. `MinAccountCreateAmount`

If this is not present, the `XChainAccountCreateCommit` transaction will fail. This field can only be present on XRP-XRP bridges.

##### 3.2.2.3. `XChainAccountCreateCount`

It is incremented every time a successful `XChainAccountCreateCommit` transaction is run for the source chain.

##### 3.2.2.4. `XChainAccountClaimCount`

It is the `XChainAccountCreateCount` of the last account create that was "claimed" on this chain. An account create with count `N` executes only when this field is `N - 1`. When it executes, this field is set to `N`. This orders the claims so that they run in the same order that the `XChainAccountCreateCommit` transactions ran on the source chain, to prevent transaction replay.

#### 3.2.3. Ownership

**Owner:** The door account (`Account`). A door account may own more than one `Bridge` object, but at most one for each currency (see [Object Identifier](#321-object-identifier)).

**Directory Registration:** The object is in the owner directory of `Account`.

#### 3.2.4. Reserves

The object counts as one item toward the owner reserve of `Account`.

#### 3.2.5. Deletion

**Deletion Transactions:** None. The `Bridge` object cannot be deleted.

**Account Deletion Blocker:** Yes. `AccountDelete` fails with `tecHAS_OBLIGATIONS` while the account owns a `Bridge` object.

#### 3.2.6. Invariants

No invariant checks are specific to this object.

#### 3.2.7. RPC Name

The `snake_case` name is `bridge`. Use it to filter `account_objects` and `ledger_data`. To get the object from `ledger_entry`, give `bridge_account` (the door account on this chain) and `bridge` (the `XChainBridge` object), or give the object ID in `index`. A string in `bridge` returns `malformedRequest`. If `bridge_account` is not `LockingChainDoor` or `IssuingChainDoor`, the request fails with `malformedRequest`. `account_objects` with `deletion_blockers_only` returns this object.

#### 3.2.8. Example JSON

```json
{
  "LedgerEntryType": "Bridge",
  "Flags": 0,
  "Account": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "SignatureReward": "200",
  "MinAccountCreateAmount": "2000000000",
  "XChainClaimID": "1",
  "XChainAccountCreateCount": "0",
  "XChainAccountClaimCount": "0",
  "OwnerNode": "0",
  "PreviousTxnID": "C5D8E5BFE245C2DFDE2ECD3E53FA6FF46E1AC82B91314EE997471A338462FCBC",
  "PreviousTxnLgrSeq": 102,
  "index": "8F76141898D9833672AE6AF620798DAF9D5887F0EE0D0C4E0B27261BD25A1E69"
}
```

### 3.3. Ledger Entry: `XChainOwnedClaimID`

A **`XChainOwnedClaimID`** is a new object that describes a single cross-chain claim ID. The `XChainOwnedClaimID` ledger object represents a unique ID for each cross-chain transfer. It must be acquired on the destination chain before submitting a `XChainCommit` on the source chain. Its purpose is to prevent transaction replay attacks and is also used as a place to collect attestations from witness servers.

A `XChainCreateClaimID` transaction is used to create a new `XChainOwnedClaimID`.

The ledger entry type is `XChainOwnedClaimID` (`0x0071`).

#### 3.3.1. Object Identifier

**Key Space:** `0x0051` (`'Q'`)

**ID Calculation Algorithm:** The ledger index is the `SHA512-Half` of the key space, `LockingChainDoor`, `LockingChainIssue`, `IssuingChainDoor`, and `IssuingChainIssue` of `XChainBridge`, and the `XChainClaimID` value, in that order. Each issue is hashed as its 20-byte currency followed by its 20-byte issuer account. Both are all zero for XRP.

#### 3.3.2. Fields

| Field Name                | Constant | Required | Internal Type   | Default Value | Description                                                                                    |
| ------------------------- | -------- | -------- | --------------- | ------------- | ---------------------------------------------------------------------------------------------- |
| `LedgerIndex`             | Yes      | Yes      | `HASH256`       | N/A           | The ID of this object. See [Object Identifier](#331-object-identifier).                        |
| `LedgerEntryType`         | Yes      | Yes      | `UINT16`        | `0x0071`      | The value `0x0071`, mapped to the string `XChainOwnedClaimID`, identifies this object.         |
| `Flags`                   | No       | Yes      | `UINT32`        | `0`           | No flags are defined for this object.                                                          |
| `Account`                 | Yes      | Yes      | `ACCOUNT`       | N/A           | The account that sent the `XChainCreateClaimID` transaction. It owns this object.              |
| `XChainBridge`            | Yes      | Yes      | `XCHAIN_BRIDGE` | N/A           | Which bridge the `XChainClaimID` correlates to.                                                |
| `OtherChainSource`        | Yes      | Yes      | `ACCOUNT`       | N/A           | The account that must send the corresponding `XChainCommit` on the source chain.               |
| `SignatureReward`         | Yes      | Yes      | `AMOUNT`        | N/A           | The total amount to pay the witness servers for their signatures.                              |
| `XChainClaimAttestations` | No       | Yes      | `ARRAY`         | Empty array   | Attestations collected from the witness servers.                                               |
| `XChainClaimID`           | Yes      | Yes      | `UINT64`        | N/A           | The unique sequence number for a cross-chain transfer.                                         |
| `OwnerNode`               | Yes      | Yes      | `UINT64`        | N/A           | A hint that tells which page of the owner directory of `Account` links to this object.         |
| `PreviousTxnID`           | No       | Yes      | `HASH256`       | N/A           | The identifying hash of the transaction that most recently modified this object.               |
| `PreviousTxnLgrSeq`       | No       | Yes      | `UINT32`        | N/A           | The index of the ledger that contains the transaction that most recently modified this object. |

With the `Sponsor` amendment, the common `Sponsor` field is defined for this object, but the object never has it (see [XLS-38.2](./38.2-sponsor/README.md)).

##### 3.3.2.1. `SignatureReward`

It is equal to the `SignatureReward` of the `Bridge` ledger object at the time the `XChainCreateClaimID` transaction ran. A later `XChainModifyBridge` does not change it.

##### 3.3.2.2. `XChainClaimAttestations`

This includes the parameters needed to recreate the message that was signed, including the amount, which chain (locking or issuing), optional destination, and reward account for that signature.

Each element is an `XChainClaimProofSig` inner object with these fields: `AttestationSignerAccount`, `PublicKey`, `Amount`, `AttestationRewardAccount`, `WasLockingChainSend`, and `Destination` (optional). The `Signature` is not stored. The array holds at most one element for each `AttestationSignerAccount`. A new attestation from the same signer replaces the old one.

See [Transaction: `XChainAddClaimAttestation`](#39-transaction-xchainaddclaimattestation) for more details on what this looks like.

#### 3.3.3. Ownership

**Owner:** `Account`.

**Directory Registration:** The object is in the owner directory of `Account`.

#### 3.3.4. Reserves

The object counts as one item toward the owner reserve of `Account`.

#### 3.3.5. Deletion

**Deletion Transactions:** `XChainClaim`, and `XChainAddClaimAttestation` when it completes the transfer.

**Deletion Conditions:**

1. The ledger object is destroyed when the funds are successfully claimed on the destination chain.

**Account Deletion Blocker:** Yes. `AccountDelete` fails with `tecHAS_OBLIGATIONS` while the account owns a `XChainOwnedClaimID` object.

#### 3.3.6. Invariants

No invariant checks are specific to this object.

#### 3.3.7. RPC Name

The `snake_case` name is `xchain_owned_claim_id`. Use it to filter `account_objects` and `ledger_data`. To get the object from `ledger_entry`, give `xchain_owned_claim_id` as an object with the four `XChainBridge` fields and an `xchain_owned_claim_id` number, or as the object ID. `account_objects` with `deletion_blockers_only` returns this object.

#### 3.3.8. Example JSON

```json
{
  "LedgerEntryType": "XChainOwnedClaimID",
  "Flags": 0,
  "Account": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "XChainClaimID": "1",
  "OtherChainSource": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "SignatureReward": "200",
  "XChainClaimAttestations": [
    {
      "XChainClaimProofSig": {
        "AttestationSignerAccount": "rNkka2taTHV3hqRoXe2uGS1Se1em51FKos",
        "PublicKey": "0333A28B110EF9C37C933F8E142ED8ECBC224B27ECB264012C95F6D62F49D3DB98",
        "Amount": "10000000",
        "AttestationRewardAccount": "rUTAmQgayKjbyx2yDWFdZNep5Z6YQM9drt",
        "WasLockingChainSend": 1
      }
    }
  ],
  "OwnerNode": "0",
  "PreviousTxnID": "C5D8E5BFE245C2DFDE2ECD3E53FA6FF46E1AC82B91314EE997471A338462FCBC",
  "PreviousTxnLgrSeq": 105,
  "index": "FEC6C61EEF14A89FA9B5ADA95E846C2C67894EBD98D12C118F4C5CD39C5E8AFF"
}
```

### 3.4. Ledger Entry: `XChainOwnedCreateAccountClaimID`

A **`XChainOwnedCreateAccountClaimID`** is a new object that describes an account to be created on the issuing chain. The `XChainOwnedCreateAccountClaimID` ledger object is used to collect attestations for creating an account via a cross-chain transfer. It is created when a `XChainAddAccountCreateAttestation` transaction adds a signature attesting to a `XChainAccountCreateCommit` transaction, the `XChainAccountCreateCount` is greater than the current `XChainAccountClaimCount` on the `Bridge` ledger object, and the attestation does not execute the account create at once.

The ledger entry type is `XChainOwnedCreateAccountClaimID` (`0x0074`).

#### 3.4.1. Object Identifier

**Key Space:** `0x004B` (`'K'`)

**ID Calculation Algorithm:** The ledger index is the `SHA512-Half` of the key space, `LockingChainDoor`, `LockingChainIssue`, `IssuingChainDoor`, and `IssuingChainIssue` of `XChainBridge`, and the `XChainAccountCreateCount` value, in that order. Each issue is hashed as its 20-byte currency followed by its 20-byte issuer account. Both are all zero for XRP.

#### 3.4.2. Fields

| Field Name                        | Constant | Required | Internal Type   | Default Value | Description                                                                                                 |
| --------------------------------- | -------- | -------- | --------------- | ------------- | ----------------------------------------------------------------------------------------------------------- |
| `LedgerIndex`                     | Yes      | Yes      | `HASH256`       | N/A           | The ID of this object. See [Object Identifier](#341-object-identifier).                                     |
| `LedgerEntryType`                 | Yes      | Yes      | `UINT16`        | `0x0074`      | The value `0x0074`, mapped to the string `XChainOwnedCreateAccountClaimID`, identifies this object.         |
| `Flags`                           | No       | Yes      | `UINT32`        | `0`           | No flags are defined for this object.                                                                       |
| `Account`                         | Yes      | Yes      | `ACCOUNT`       | N/A           | The door account of the `Bridge` on this chain. It owns this object.                                        |
| `XChainBridge`                    | Yes      | Yes      | `XCHAIN_BRIDGE` | N/A           | Door accounts and assets.                                                                                   |
| `XChainAccountCreateCount`        | Yes      | Yes      | `UINT64`        | N/A           | An integer that determines the order that accounts created through cross-chain transfers must be performed. |
| `XChainCreateAccountAttestations` | No       | Yes      | `ARRAY`         | N/A           | Attestations collected from the witness servers.                                                            |
| `OwnerNode`                       | Yes      | Yes      | `UINT64`        | N/A           | A hint that tells which page of the owner directory of `Account` links to this object.                      |
| `PreviousTxnID`                   | No       | Yes      | `HASH256`       | N/A           | The identifying hash of the transaction that most recently modified this object.                            |
| `PreviousTxnLgrSeq`               | No       | Yes      | `UINT32`        | N/A           | The index of the ledger that contains the transaction that most recently modified this object.              |

With the `Sponsor` amendment, the common `Sponsor` field is defined for this object, but the object never has it (see [XLS-38.2](./38.2-sponsor/README.md)).

##### 3.4.2.1. `XChainAccountCreateCount`

Smaller numbers must execute before larger numbers.

##### 3.4.2.2. `XChainCreateAccountAttestations`

This includes the parameters needed to recreate the message that was signed, including the amount, destination, signature reward amount, and reward account for that signature. With the exception of the reward account, all signatures must sign the message created with common parameters.

Each element is an `XChainCreateAccountProofSig` inner object with these fields: `AttestationSignerAccount`, `PublicKey`, `Amount`, `SignatureReward`, `AttestationRewardAccount`, `WasLockingChainSend`, and `Destination`. The `Signature` is not stored. The array holds at most one element for each `AttestationSignerAccount`. A new attestation from the same signer replaces the old one.

See [Transaction: `XChainAddAccountCreateAttestation`](#312-transaction-xchainaddaccountcreateattestation) for more details on what this looks like.

#### 3.4.3. Ownership

**Owner:** The door account of the `Bridge` on this chain (`Account`).

**Directory Registration:** The object is in the owner directory of `Account`.

#### 3.4.4. Reserves

The object counts as one item toward the owner reserve of the door account. The door account pays this reserve, not the account that sends the attestation.

#### 3.4.5. Deletion

**Deletion Transactions:** `XChainAddAccountCreateAttestation`.

**Deletion Conditions:**

1. It is destroyed when an attestation completes a quorum and the account create executes in order. It is destroyed even if the transfer to the new account fails.

**Account Deletion Blocker:** Yes. `AccountDelete` fails with `tecHAS_OBLIGATIONS` while the door account owns a `XChainOwnedCreateAccountClaimID` object.

#### 3.4.6. Invariants

No invariant checks are specific to this object.

#### 3.4.7. RPC Name

The `snake_case` name is `xchain_owned_create_account_claim_id`. Use it to filter `account_objects` and `ledger_data`. To get the object from `ledger_entry`, give `xchain_owned_create_account_claim_id` as an object with the four `XChainBridge` fields and an `xchain_owned_create_account_claim_id` number, or as the object ID. `account_objects` with `deletion_blockers_only` returns this object.

#### 3.4.8. Example JSON

```json
{
  "LedgerEntryType": "XChainOwnedCreateAccountClaimID",
  "Flags": 0,
  "Account": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "XChainAccountCreateCount": "1",
  "XChainCreateAccountAttestations": [
    {
      "XChainCreateAccountProofSig": {
        "AttestationSignerAccount": "rNkka2taTHV3hqRoXe2uGS1Se1em51FKos",
        "PublicKey": "0333A28B110EF9C37C933F8E142ED8ECBC224B27ECB264012C95F6D62F49D3DB98",
        "Amount": "2000000000",
        "SignatureReward": "200",
        "AttestationRewardAccount": "rUTAmQgayKjbyx2yDWFdZNep5Z6YQM9drt",
        "WasLockingChainSend": 1,
        "Destination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv"
      }
    }
  ],
  "OwnerNode": "0",
  "PreviousTxnID": "C5D8E5BFE245C2DFDE2ECD3E53FA6FF46E1AC82B91314EE997471A338462FCBC",
  "PreviousTxnLgrSeq": 106,
  "index": "F15C01BC6E1697DD5398637ACA5B07DA5C134D9B27893DDF466810B91144BC38"
}
```

### 3.5. Transaction: `XChainCreateBridge`

The **`XChainCreateBridge`** transaction creates a new `Bridge` ledger object. This tells one chain (whichever chain the transaction is submitted on) the details of the bridge.

The transaction must be submitted on both chains that form the bridge in order to be a valid bridge. A door account may own multiple bridge objects, subject to a few constraints.

The transaction creates the side of the bridge that belongs to the sender: the locking side if the sender is `LockingChainDoor`, and the issuing side otherwise.

#### 3.5.1. Fields

| Field Name               | Required | JSON Type         | Internal Type   | Default Value        | Description                                                                         |
| ------------------------ | -------- | ----------------- | --------------- | -------------------- | ----------------------------------------------------------------------------------- |
| `TransactionType`        | Yes      | `string`          | `UINT16`        | `XChainCreateBridge` | Identifies this as a `XChainCreateBridge` transaction.                              |
| `XChainBridge`           | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                  | Which bridge (door accounts and issues) to create.                                  |
| `SignatureReward`        | Yes      | `Currency Amount` | `AMOUNT`        | N/A                  | The signature reward split between the witnesses for submitting attestations.       |
| `MinAccountCreateAmount` | No       | `Currency Amount` | `AMOUNT`        | N/A                  | The minimum amount, in XRP, required for a `XChainAccountCreateCommit` transaction. |

##### 3.5.1.1. `MinAccountCreateAmount`

If this is not present, the `XChainAccountCreateCommit` transaction will fail.

#### 3.5.2. Transaction Fee

The standard transaction fee applies.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

1. `LockingChainDoor` and `IssuingChainDoor` are the same account (`temXCHAIN_EQUAL_DOOR_ACCOUNTS`).
2. The transaction is not submitted by the door account. A bridge object must be owned by either the locking door account or the issuing chain door account (`temXCHAIN_BRIDGE_NONDOOR_OWNER`).
3. One of `LockingChainIssue` and `IssuingChainIssue` is XRP and the other is not (`temXCHAIN_BRIDGE_BAD_ISSUES`).
4. `SignatureReward` is not XRP, or is negative (`temXCHAIN_BRIDGE_BAD_REWARD_AMOUNT`).
5. `MinAccountCreateAmount` is present and is not XRP, is not positive, or the bridge is not an XRP-XRP bridge. This field can only be present on XRP-XRP bridges (`temXCHAIN_BRIDGE_BAD_MIN_ACCOUNT_CREATE_AMOUNT`).
6. On an XRP-XRP bridge, `IssuingChainDoor` is not the genesis account (`temXCHAIN_BRIDGE_BAD_ISSUES`).
7. On an IOU-IOU bridge, `IssuingChainDoor` is not the issuer of `IssuingChainIssue` (`temXCHAIN_BRIDGE_BAD_ISSUES`).
8. `LockingChainDoor` is the issuer of `LockingChainIssue` (`temXCHAIN_BRIDGE_BAD_ISSUES`).

##### 3.5.3.2. Protocol-Level Failures

1. A `Bridge` object already exists on this chain for the locking side or the issuing side of this `XChainBridge`. This covers both an attempt to create both sides of the bridge on the same chain, and a door account that already owns a bridge for the same currency. A door can own at most one bridge per currency type (`tecDUPLICATE`).
2. The asset of the sender's side of the bridge is an IOU, and its issuer account does not exist (`tecNO_ISSUER`).
3. The asset of the sender's side of the bridge is an IOU, and its issuer has the `lsfAllowTrustLineClawback` flag set (`tecNO_PERMISSION`).
4. The XRP balance of the sender is less than the reserve for its `OwnerCount` plus one (`tecINSUFFICIENT_RESERVE`). With the `Sponsor` amendment, the reserve calculation of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation) applies; see [XLS-38.2](./38.2-sponsor/README.md).

For example, for a bridge with a locking door account of "Alice" and an issuing door account of "Bob" that locks "USD/gw" and issues "USD/bob", if Alice has already created this bridge, and Bob also tries to create this bridge _on the same chain as Alice_, then Bob's transaction will fail with a `tecDUPLICATE` error.

#### 3.5.4. State Changes

**On Success (`tesSUCCESS`):**

1. Creates a new `Bridge` ledger object, owned by the sender, with the `XChainBridge`, `SignatureReward`, and `MinAccountCreateAmount` (if present) of the transaction. `XChainClaimID`, `XChainAccountCreateCount`, and `XChainAccountClaimCount` are set to `0`.
2. Adds the `Bridge` object to the owner directory of the sender. If the owner directory of the sender cannot take another entry, the transaction fails (`tecDIR_FULL`).
3. Increments the `OwnerCount` of the sender by one.

#### 3.5.5. Example JSON

```json
{
  "TransactionType": "XChainCreateBridge",
  "Account": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "SignatureReward": "200",
  "MinAccountCreateAmount": "2000000000",
  "Fee": "10",
  "Sequence": 1
}
```

### 3.6. Transaction: `XChainModifyBridge`

The `XChainModifyBridge` transaction allows bridge managers to modify the parameters of the bridge. They can only change the `SignatureReward` and the `MinAccountCreateAmount`.

Note that this is a regular transaction that is sent by the door account and requires the entities that control the witness servers to coordinate and provide the signatures for this transaction. This coordination happens outside the ledger.

Note that the signer list for the bridge is not modified through this transaction. The signer list is on the door account itself and is changed in the same way signer lists are changed on accounts (via a `SignerListSet` transaction).

#### 3.6.1. Fields

| Field Name               | Required | JSON Type         | Internal Type   | Default Value        | Description                                                                         |
| ------------------------ | -------- | ----------------- | --------------- | -------------------- | ----------------------------------------------------------------------------------- |
| `TransactionType`        | Yes      | `string`          | `UINT16`        | `XChainModifyBridge` | Identifies this as a `XChainModifyBridge` transaction.                              |
| `XChainBridge`           | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                  | Which bridge (door accounts and issues) to modify.                                  |
| `SignatureReward`        | No       | `Currency Amount` | `AMOUNT`        | N/A                  | The signature reward split between the witnesses for submitting attestations.       |
| `MinAccountCreateAmount` | No       | `Currency Amount` | `AMOUNT`        | N/A                  | The minimum amount, in XRP, required for a `XChainAccountCreateCommit` transaction. |
| `Flags`                  | No       | `number`          | `UINT32`        | `0`                  | Specifies the flags for this transaction. See [Flags](#362-flags).                  |

##### 3.6.1.1. `MinAccountCreateAmount`

If this is not present, the `MinAccountCreateAmount` of the bridge does not change. To remove it, set `tfClearAccountCreateAmount`. A bridge with no `MinAccountCreateAmount` rejects `XChainAccountCreateCommit`.

#### 3.6.2. Flags

In addition to the universal transaction flags that are applicable to all transactions (e.g., `tfFullyCanonicalSig`), the following transaction-specific flags are defined:

| Flag Name                    | Flag Value   | Description                                        |
| ---------------------------- | ------------ | -------------------------------------------------- |
| `tfClearAccountCreateAmount` | `0x00010000` | Clears the `MinAccountCreateAmount` of the bridge. |

#### 3.6.3. Transaction Fee

The standard transaction fee applies.

#### 3.6.4. Failure Conditions

##### 3.6.4.1. Data Verification

1. `Flags` has a bit set other than `tfClearAccountCreateAmount` and the universal flags (`temINVALID_FLAG`).
2. The transaction has no `SignatureReward`, no `MinAccountCreateAmount`, and does not set `tfClearAccountCreateAmount` (`temMALFORMED`).
3. `MinAccountCreateAmount` is present and `tfClearAccountCreateAmount` is set (`temMALFORMED`).
4. The sender is not `LockingChainDoor` or `IssuingChainDoor` (`temXCHAIN_BRIDGE_NONDOOR_OWNER`).
5. `SignatureReward` is present and is not XRP, or is negative (`temXCHAIN_BRIDGE_BAD_REWARD_AMOUNT`).
6. `MinAccountCreateAmount` is present and is not XRP, is not positive, or the bridge is not an XRP-XRP bridge. This field can only be present on XRP-XRP bridges (`temXCHAIN_BRIDGE_BAD_MIN_ACCOUNT_CREATE_AMOUNT`).

##### 3.6.4.2. Protocol-Level Failures

1. No `Bridge` object has the ledger index that is calculated from the sender and the currency of the sender's side of `XChainBridge` (see [Object Identifier](#321-object-identifier)). The sender's side is the locking side if the sender is `LockingChainDoor`, and the issuing side otherwise (`tecNO_ENTRY`).

The transaction does not compare the other values of `XChainBridge` with the `XChainBridge` of the object. A different `XChainBridge` that has the same sender and the same currency on the sender's side finds the same object.

#### 3.6.5. State Changes

**On Success (`tesSUCCESS`):**

1. If `SignatureReward` is present, sets the `SignatureReward` of the `Bridge` ledger object to it. If it is absent, the `SignatureReward` does not change. Existing `XChainOwnedClaimID` objects keep their own `SignatureReward`.
2. If `MinAccountCreateAmount` is present, sets the `MinAccountCreateAmount` of the `Bridge` ledger object to it. If it is absent, the `MinAccountCreateAmount` does not change.
3. If `tfClearAccountCreateAmount` is set, clears the `MinAccountCreateAmount` of the bridge.

#### 3.6.6. Example JSON

```json
{
  "TransactionType": "XChainModifyBridge",
  "Account": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "SignatureReward": "300",
  "Flags": 0,
  "Fee": "10",
  "Sequence": 2
}
```

### 3.7. Transaction: `XChainCreateClaimID`

The `XChainCreateClaimID` transaction is the first step in a cross-chain transfer. The claim ID must be created on the destination chain before the `XChainCommit` transaction (which must reference this number) can be sent on the source chain. The account that will send the `XChainCommit` on the source chain must be specified in this transaction (see [`OtherChainSource`](#46-otherchainsource) in Rationale for justification). The actual claim ID must be retrieved from a validated ledger.

#### 3.7.1. Fields

| Field Name         | Required | JSON Type         | Internal Type   | Default Value         | Description                                                                            |
| ------------------ | -------- | ----------------- | --------------- | --------------------- | -------------------------------------------------------------------------------------- |
| `TransactionType`  | Yes      | `string`          | `UINT16`        | `XChainCreateClaimID` | Identifies this as a `XChainCreateClaimID` transaction.                                |
| `XChainBridge`     | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                   | Which bridge to create the `XChainOwnedClaimID` for.                                   |
| `SignatureReward`  | Yes      | `Currency Amount` | `AMOUNT`        | N/A                   | The amount, in XRP, to be used to reward the witness servers for providing signatures. |
| `OtherChainSource` | Yes      | `string`          | `ACCOUNT`       | N/A                   | The account that must send the `XChainCommit` transaction on the source chain.         |

#### 3.7.2. Transaction Fee

The standard transaction fee applies.

#### 3.7.3. Failure Conditions

##### 3.7.3.1. Data Verification

1. `SignatureReward` is not XRP, is negative, or is more than the maximum XRP amount (`temXCHAIN_BRIDGE_BAD_REWARD_AMOUNT`).

##### 3.7.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. `SignatureReward` does not match the amount on the `Bridge` ledger object (`tecXCHAIN_REWARD_MISMATCH`).
3. The XRP balance of the sender is less than the reserve for its `OwnerCount` plus one (`tecINSUFFICIENT_RESERVE`). With the `Sponsor` amendment, the reserve calculation of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation) applies; see [XLS-38.2](./38.2-sponsor/README.md).
4. The `XChainClaimID` of the `Bridge` object is `0xFFFFFFFF`, so the next claim ID does not fit in 32 bits (`tecINTERNAL`). The transaction creates no `XChainOwnedClaimID` and does not change the `XChainClaimID` of the `Bridge` object.

#### 3.7.4. State Changes

**On Success (`tesSUCCESS`):**

1. Increments the `XChainClaimID` of the `Bridge` ledger object by one. The new value is at most `0xFFFFFFFF` (see failure condition 4 of [§3.7.3.2](#3732-protocol-level-failures)).
2. Creates a new `XChainOwnedClaimID` ledger object, owned by the sender, with that new `XChainClaimID`, the `XChainBridge`, `OtherChainSource`, and `SignatureReward` of the transaction, and an empty `XChainClaimAttestations` array.
3. Adds the `XChainOwnedClaimID` object to the owner directory of the sender. If the owner directory of the sender cannot take another entry, the transaction fails (`tecDIR_FULL`).
4. Increments the `OwnerCount` of the sender by one.

#### 3.7.5. Example JSON

```json
{
  "TransactionType": "XChainCreateClaimID",
  "Account": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "SignatureReward": "200",
  "OtherChainSource": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "Fee": "10",
  "Sequence": 5
}
```

### 3.8. Transaction: `XChainCommit`

The `XChainCommit` transaction is the second step in a cross-chain transfer.

#### 3.8.1. Fields

| Field Name              | Required | JSON Type         | Internal Type   | Default Value  | Description                                       |
| ----------------------- | -------- | ----------------- | --------------- | -------------- | ------------------------------------------------- |
| `TransactionType`       | Yes      | `string`          | `UINT16`        | `XChainCommit` | Identifies this as a `XChainCommit` transaction.  |
| `XChainBridge`          | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A            | Which bridge to use to transfer funds.            |
| `XChainClaimID`         | Yes      | `string`          | `UINT64`        | N/A            | The unique integer ID for a cross-chain transfer. |
| `Amount`                | Yes      | `Currency Amount` | `AMOUNT`        | N/A            | The asset to commit, and the quantity.            |
| `OtherChainDestination` | No       | `string`          | `ACCOUNT`       | N/A            | The destination account on the destination chain. |

##### 3.8.1.1. `XChainClaimID`

This must be acquired on the destination chain (via a `XChainCreateClaimID` transaction) and checked from a validated ledger before submitting this transaction.

If an incorrect sequence number is specified, the funds will be lost.

##### 3.8.1.2. `OtherChainDestination`

If this is not specified, the account that submitted the `XChainCreateClaimID` transaction on the destination chain will need to submit a `XChainClaim` transaction to claim the funds.

#### 3.8.2. Transaction Fee

The standard transaction fee applies. The sender may use XRP in its reserve to pay the fee (see State Changes).

#### 3.8.3. Failure Conditions

##### 3.8.3.1. Data Verification

1. `Amount` is not positive, or is XRP and more than the maximum XRP amount (`temBAD_AMOUNT`).
2. The asset of `Amount` is not `LockingChainIssue` or `IssuingChainIssue` (`temBAD_ISSUER`).

##### 3.8.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. The sender is the door account of the `Bridge` on this chain (`tecXCHAIN_SELF_COMMIT`).
3. `Amount` does not match the door account's `LockingChainIssue` (if on the locking chain) or the door account's `IssuingChainIssue` (if on the issuing chain) (`tecXCHAIN_BAD_TRANSFER_ISSUE`).
4. The door account has `lsfRequireDestTag` set (`tecDST_TAG_NEEDED`). `XChainCommit` has no `DestinationTag` field, so it always fails in this case.
5. The door account requires authorization for deposits (`lsfDepositAuth`), and the sender is not preauthorized (`tecNO_PERMISSION`).
6. `Amount` is XRP, and the sender's XRP balance before the fee is less than `Amount` plus its reserve (`tecUNFUNDED_PAYMENT`).
7. `Amount` is an IOU and the payment to the door account fails. The transaction returns the result of the payment if it is a `tec` or `ter` code, and `tecXCHAIN_PAYMENT_FAILED` otherwise.

The `XChainClaimID` is not checked on this chain. The witness servers attest to it, and it is checked on the destination chain.

#### 3.8.4. State Changes

**On Success (`tesSUCCESS`):**

1. Puts assets into trust on the locking chain so that they may be wrapped on the issuing chain, or burns wrapped assets on the issuing chain so that they may be returned on the locking chain. This is a transfer of `Amount` from the sender to the door account. An IOU transfer uses the default path, does not allow partial payment, and the sender pays any transfer fee.
2. For an XRP `Amount`, the check against the reserve uses the sender's balance before the fee. This lets the fee use XRP in the reserve.

#### 3.8.5. Example JSON

```json
{
  "TransactionType": "XChainCommit",
  "Account": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "XChainClaimID": "1",
  "Amount": "10000000",
  "OtherChainDestination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "Fee": "10",
  "Sequence": 3
}
```

### 3.9. Transaction: `XChainAddClaimAttestation`

The `XChainAddClaimAttestation` transaction provides an attestation from a witness server attesting to a `XChainCommit` transaction on the other chain.

_Note:_ Any account can submit signatures. This is important to support witness servers that work on the "subscription" model (see [Appendix A: The Witness Server](#appendix-a-the-witness-server) for more details).

_Note:_ This transaction has no `SignatureReward` field. The reward is the `SignatureReward` of the `XChainOwnedClaimID`, so a witness server cannot change it in an attempt to collect a larger reward.

#### 3.9.1. Fields

| Field Name                 | Required | JSON Type         | Internal Type   | Default Value               | Description                                                                                                                             |
| -------------------------- | -------- | ----------------- | --------------- | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`          | Yes      | `string`          | `UINT16`        | `XChainAddClaimAttestation` | Identifies this as a `XChainAddClaimAttestation` transaction.                                                                           |
| `Amount`                   | Yes      | `Currency Amount` | `AMOUNT`        | N/A                         | The amount committed via the `XChainCommit` transaction on the source chain.                                                            |
| `AttestationRewardAccount` | Yes      | `string`          | `ACCOUNT`       | N/A                         | The account that should receive this signer's share of the `SignatureReward`.                                                           |
| `AttestationSignerAccount` | Yes      | `string`          | `ACCOUNT`       | N/A                         | The account on the door account's signer list that is signing the transaction.                                                          |
| `Destination`              | No       | `string`          | `ACCOUNT`       | N/A                         | The destination account for the funds on the destination chain (taken from the `XChainCommit` transaction).                             |
| `OtherChainSource`         | Yes      | `string`          | `ACCOUNT`       | N/A                         | The account on the source chain that submitted the `XChainCommit` transaction that triggered the event associated with the attestation. |
| `PublicKey`                | Yes      | `string`          | `BLOB`          | N/A                         | The public key used to verify the attestation signature.                                                                                |
| `Signature`                | Yes      | `string`          | `BLOB`          | N/A                         | The signature attesting to the event on the other chain.                                                                                |
| `WasLockingChainSend`      | Yes      | `number`          | `UINT8`         | N/A                         | A boolean representing the chain where the event occurred.                                                                              |
| `XChainBridge`             | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                         | The bridge associated with the attestations.                                                                                            |
| `XChainClaimID`            | Yes      | `string`          | `UINT64`        | N/A                         | The `XChainClaimID` associated with the transfer, which was included in the `XChainCommit` transaction.                                 |

##### 3.9.1.1. `AttestationSignerAccount`

Normally, the public key would be equivalent to the master key of the account. However, there is also the option of creating the account on the chain and setting a regular key, and using that key to sign attestations on behalf of the signer account.

##### 3.9.1.2. `Signature`

The signature is over the binary serialization of an object with these fields, in canonical field order: `XChainClaimID`, `Amount`, `Destination` (if present), `OtherChainSource`, `AttestationRewardAccount`, `WasLockingChainSend`, and `XChainBridge`. A nonzero `WasLockingChainSend` is signed as `1`.

#### 3.9.2. Transaction Fee

The standard transaction fee applies.

#### 3.9.3. Failure Conditions

##### 3.9.3.1. Data Verification

1. `PublicKey` is not a valid secp256k1 or Ed25519 public key (`temMALFORMED`).
2. `fixCleanup3_5_0`: `PublicKey` is a weak Ed25519 key (`temMALFORMED`). See [XLS-38.3](./38.3-fix-cleanup-3_5_0/README.md).
3. `Signature` does not verify against `PublicKey` and the signed message (`temXCHAIN_BAD_PROOF`).
4. `Amount` is XRP and more than the maximum XRP amount (`temXCHAIN_BAD_PROOF`).
5. `Amount` is not positive (`temXCHAIN_BAD_PROOF`).
6. The asset of `Amount` is not the asset of the source chain: `LockingChainIssue` if `WasLockingChainSend` is nonzero, and `IssuingChainIssue` otherwise (`temXCHAIN_BAD_PROOF`).

##### 3.9.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. The door account of the `Bridge` has no signer list (`tecXCHAIN_NO_SIGNERS_LIST`).
3. The signature is not from one of the keys on the door's signer list at the time the signature was provided: `AttestationSignerAccount` is not on the signer list of the door account (`tecNO_PERMISSION`).
4. `PublicKey` cannot sign for `AttestationSignerAccount` (`tecXCHAIN_BAD_PUBLIC_KEY_ACCOUNT_PAIR`). If `AttestationSignerAccount` exists on this chain, `PublicKey` must be its enabled master key or its regular key. If it does not exist, `PublicKey` must be its master key.
5. The `XChainOwnedClaimID` does not exist. To add an attestation to a `XChainOwnedClaimID`, that ledger object must already exist (`tecXCHAIN_NO_CLAIM_ID`).
6. `AttestationSignerAccount` is not on the signer list of the door account when the transaction is applied. (`tecXCHAIN_PROOF_UNKNOWN_KEY`)
7. The attestation is not for the `XChainCommit` sent by the `OtherChainSource` account specified on the `XChainOwnedClaimID`. Only the attestations from this transaction are accepted on the `XChainOwnedClaimID` (see [Transaction Replay Attacks](#62-transaction-replay-attacks)) (`tecXCHAIN_SENDING_ACCOUNT_MISMATCH`).
8. `WasLockingChainSend` names this chain as the source chain (`tecXCHAIN_WRONG_CHAIN`).

#### 3.9.4. State Changes

**On Success (`tesSUCCESS`):**

1. Adds the attestation to the `XChainClaimAttestations` of the `XChainOwnedClaimID`. If the array already has an attestation from the same `AttestationSignerAccount`, the new attestation replaces it.
2. If the signature list changes between the time the signature was submitted and the quorum is reached, the new signature set is used and some of the currently collected signatures may be removed. Each time an attestation is added, the array loses each attestation whose `AttestationSignerAccount` is no longer on the signer list, or whose `PublicKey` can no longer sign for that account.
3. The quorum is reached when the sum of the signer weights of the attestations that match the new attestation's `Amount`, `WasLockingChainSend`, and `Destination` is at least the `SignerQuorum` of the door account's signer list.
4. The reward is only sent to accounts that have keys on the current list. The reward accounts are the `AttestationRewardAccount` values of the attestations that count toward the quorum.
5. When there is a quorum of witness attestations and a destination account is included in the initial transfer, the funds automatically transfer, and the rewards are distributed to the witness servers’ accounts on the destination chain:
   1. The door account sends `Amount`, in the asset of this chain, to `Destination`. If `Destination` is the door account, no funds move, and the rules in the rest of this item do not apply. Otherwise, if `Destination` does not exist and `Amount` is XRP, the transfer creates it. If `Destination` does not exist and `Amount` is less than the base reserve, the transfer fails (`tecNO_DST_INSUF_XRP`). If `Destination` does not exist and `Amount` is an IOU, the transfer fails (`tecNO_DST`). No destination tag is sent, so the transfer fails (`tecDST_TAG_NEEDED`) if `Destination` has `lsfRequireDestTag` set. If `Destination` has `lsfDepositAuth` set, the door account must be preauthorized (`tecNO_PERMISSION`). If `Amount` is XRP and the XRP balance of the door account is less than `Amount` plus its reserve, the transfer fails (`tecUNFUNDED_PAYMENT`). This check runs before the transfer creates `Destination`. If `Amount` is an IOU and the payment from the door account fails, the transfer fails with the result of the payment if it is a `tec` or `ter` code, and with `tecXCHAIN_PAYMENT_FAILED` otherwise.
   2. The owner of the `XChainOwnedClaimID` pays the `SignatureReward` of that object to the reward accounts, in equal shares. A share whose reward account is the owner moves no funds. The shares are paid in the order of the attestations in the `XChainClaimAttestations` array, after the replacement and pruning of items 1 and 2. See [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md) for the rounding of each share.
   3. The `XChainOwnedClaimID` is deleted, removed from the owner directory of its owner, and the `OwnerCount` of its owner decreases by one.
6. If the signature reward cannot be delivered to the specified account, that portion of the signature reward is kept by the account that owns the `XChainOwnedClaimID`.
7. If the quorum is reached and the transfer to `Destination` fails, or the reward cannot be paid because the payer has too little XRP (for a reward account that has no `lsfRequireDestTag` set and has no `lsfDepositAuth` set unless the owner is preauthorized), no funds move and the `XChainOwnedClaimID` is kept. If the new attestation added or replaced an attestation in the `XChainClaimAttestations` array, the transaction succeeds and saves the new attestation. The owner can then use `XChainClaim`. Otherwise, the transaction fails with the result of the transfer or of the reward payment, and the attestation is not saved. The transaction also fails without saving the attestation if that result is `tecINTERNAL` or `tefBAD_LEDGER`. Without `fixXChainRewardRounding`, a reward distribution that pays more than the `SignatureReward` gives `tecINTERNAL` (see [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md)).
8. If the transfer creates `Destination`, the new account has `Sequence` equal to the current ledger sequence. This transaction creates at most one account.

#### 3.9.5. Example JSON

```json
{
  "TransactionType": "XChainAddClaimAttestation",
  "Account": "rGRvxo3gcnDaNJBN2ENXJBhTdwt7zQkN2n",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "AttestationSignerAccount": "rNkka2taTHV3hqRoXe2uGS1Se1em51FKos",
  "PublicKey": "0333A28B110EF9C37C933F8E142ED8ECBC224B27ECB264012C95F6D62F49D3DB98",
  "Signature": "3045022100AAFEBA6D67BCC113AC875FEE9D168003C07C62D3741CDEDA6717B085887E19F9022012CF53B8396241DDE562DF1DBE563B376E33311559CCF0AE8F7D1331E739A24B",
  "OtherChainSource": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "Amount": "10000000",
  "AttestationRewardAccount": "rUTAmQgayKjbyx2yDWFdZNep5Z6YQM9drt",
  "WasLockingChainSend": 1,
  "XChainClaimID": "1",
  "Destination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "Fee": "10",
  "Sequence": 1
}
```

`PublicKey` is the master key of `AttestationSignerAccount`. `Signature` is its secp256k1 signature over the message in [§3.9.1.2](#3912-signature).

### 3.10. Transaction: `XChainClaim`

The `XChainClaim` transaction allows the user to claim funds on the destination chain from a `XChainCommit` transaction.

This is normally not needed, but may be used to handle transaction failures or if the destination account was not specified in the `XChainCommit` transaction.

#### 3.10.1. Fields

| Field Name        | Required | JSON Type         | Internal Type   | Default Value | Description                                                                                                      |
| ----------------- | -------- | ----------------- | --------------- | ------------- | ---------------------------------------------------------------------------------------------------------------- |
| `TransactionType` | Yes      | `string`          | `UINT16`        | `XChainClaim` | Identifies this as a `XChainClaim` transaction.                                                                  |
| `XChainBridge`    | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A           | The bridge associated with this transfer.                                                                        |
| `XChainClaimID`   | Yes      | `string`          | `UINT64`        | N/A           | The unique integer ID for a cross-chain transfer that was referenced in the relevant `XChainCommit` transaction. |
| `Destination`     | Yes      | `string`          | `ACCOUNT`       | N/A           | The destination account on the destination chain.                                                                |
| `DestinationTag`  | No       | `int`             | `UINT32`        | N/A           | An integer destination tag.                                                                                      |
| `Amount`          | Yes      | `Currency Amount` | `AMOUNT`        | N/A           | The amount to claim on the destination chain.                                                                    |

#### 3.10.2. Transaction Fee

The standard transaction fee applies.

#### 3.10.3. Failure Conditions

##### 3.10.3.1. Data Verification

1. `Amount` is not positive, or its asset is not `LockingChainIssue` or `IssuingChainIssue` (`temBAD_AMOUNT`).

##### 3.10.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. The `Destination` account does not exist (`tecNO_DST`).
3. The asset of `Amount` is not the asset of this chain: `LockingChainIssue` on the locking chain, and `IssuingChainIssue` on the issuing chain (`tecXCHAIN_BAD_TRANSFER_ISSUE`).
4. The `XChainOwnedClaimID` for this `XChainBridge` and `XChainClaimID` does not exist (`tecXCHAIN_NO_CLAIM_ID`).
5. The account sending the transaction does not own the `XChainOwnedClaimID` ledger object referenced in the witness server's attestation (`tecXCHAIN_BAD_CLAIM_ID`).
6. The door account of the `Bridge` has no signer list (`tecXCHAIN_NO_SIGNERS_LIST`).
7. A quorum of signatures has not been sent from the witness servers. The transaction may only be used after a quorum of signatures have been sent. Only attestations that match `Amount` count. An attestation matches when its `Amount` has the same value as the claim `Amount` and the asset of the source chain (`LockingChainIssue` or `IssuingChainIssue`) in place of the asset of the claim `Amount`. Their `Destination` is not checked (`tecXCHAIN_CLAIM_NO_QUORUM`).
8. `Destination` is not the door account, `Destination` has `lsfRequireDestTag` set, and the transaction has no `DestinationTag` (`tecDST_TAG_NEEDED`).
9. `Destination` is not the door account, `Destination` has `lsfDepositAuth` set, `Destination` is not the sender, and the door account is not preauthorized (`tecNO_PERMISSION`).
10. `Amount` is XRP, `Destination` is not the door account, and the door account's XRP balance is less than `Amount` plus its reserve (`tecUNFUNDED_PAYMENT`).
11. `Amount` is an IOU and the payment from the door account fails. The transaction returns the result of the payment if it is a `tec` or `ter` code, and `tecXCHAIN_PAYMENT_FAILED` otherwise.
12. A reward account exists, is not the owner of the `XChainOwnedClaimID`, has no `lsfRequireDestTag` set, and has no `lsfDepositAuth` set unless the owner is preauthorized, and the owner does not have enough XRP above its reserve to pay its share of the reward (`tecUNFUNDED_PAYMENT`).

If the transaction fails, the `XChainOwnedClaimID` will not be destroyed and the transaction may be re-run with different parameters. If the transaction fails because the `Destination` does not exist, the sequence number and collected signatures will not be destroyed and the transaction may be rerun with a different destination address.

#### 3.10.4. State Changes

**On Success (`tesSUCCESS`):**

1. Moves the claimed funds to the `Destination` account. The door account sends `Amount`, in the asset of this chain, to `Destination`. If `Destination` is the door account, no funds move.
2. The rewards are automatically distributed to the witness servers’ accounts on the destination chain. The owner of the `XChainOwnedClaimID` pays its `SignatureReward` to the reward accounts of the attestations that count toward the quorum, in equal shares. A share whose reward account is the owner moves no funds. The shares are paid in the order of the attestations in the `XChainClaimAttestations` array, after the replacement and pruning of items 1 and 2 of §3.9.4. See [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md) for the rounding of each share.
3. The referenced `XChainOwnedClaimID` ledger object is destroyed. This prevents transaction replay. It is removed from the owner directory of its owner, and the `OwnerCount` of its owner decreases by one.
4. If the signature reward cannot be delivered to the specified account, that portion of the signature reward is kept by the account that owns the `XChainOwnedClaimID`. A reward account that does not exist on this chain is not created.
5. The quorum check does not count an attestation whose `AttestationSignerAccount` is no longer on the signer list, or whose `PublicKey` can no longer sign for that account.

#### 3.10.5. Example JSON

```json
{
  "TransactionType": "XChainClaim",
  "Account": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "XChainClaimID": "1",
  "Destination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "Amount": "10000000",
  "Fee": "10",
  "Sequence": 6
}
```

### 3.11. Transaction: `XChainAccountCreateCommit`

The `XChainAccountCreateCommit` transaction is a special transaction used for creating accounts through a cross-chain transfer.

A normal cross-chain transfer requires a `XChainClaimID` (which requires an existing account on the destination chain). One purpose of the `XChainClaimID` is to prevent transaction replay. For this transaction, we use a different mechanism: the accounts must be claimed on the destination chain in the same order that the `XChainAccountCreateCommit` transactions occurred on the source chain.

_Note:_ If this account already exists, the XRP is transferred to the existing account. However, note that unlike the `XChainCommit` transaction, there is no error handling mechanism. If the claim transaction fails, there is no mechanism for refunds (except manually, via the witness signing keys on the door accounts' signer list). The funds are essentially permanently lost. This transaction should therefore only be used for account creation.

#### 3.11.1. Fields

| Field Name        | Required | JSON Type         | Internal Type   | Default Value               | Description                                                                            |
| ----------------- | -------- | ----------------- | --------------- | --------------------------- | -------------------------------------------------------------------------------------- |
| `TransactionType` | Yes      | `string`          | `UINT16`        | `XChainAccountCreateCommit` | Identifies this as a `XChainAccountCreateCommit` transaction.                          |
| `XChainBridge`    | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                         | The bridge to use to transfer funds.                                                   |
| `SignatureReward` | Yes      | `Currency Amount` | `AMOUNT`        | N/A                         | The amount, in XRP, to be used to reward the witness servers for providing signatures. |
| `Destination`     | Yes      | `string`          | `ACCOUNT`       | N/A                         | The destination account on the destination chain.                                      |
| `Amount`          | Yes      | `Currency Amount` | `AMOUNT`        | N/A                         | The amount, in XRP, to use for account creation.                                       |

#### 3.11.2. Transaction Fee

The standard transaction fee applies. The sender may use XRP in its reserve to pay the fee (see State Changes).

#### 3.11.3. Failure Conditions

##### 3.11.3.1. Data Verification

1. `Amount` is not XRP, or is not positive (`temBAD_AMOUNT`).
2. `SignatureReward` is not XRP, or is negative (`temBAD_AMOUNT`).

##### 3.11.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. `SignatureReward` does not match the amount on the `Bridge` ledger object (`tecXCHAIN_REWARD_MISMATCH`).
3. The `Bridge` ledger object has no `MinAccountCreateAmount` (`tecXCHAIN_CREATE_ACCOUNT_DISABLED`).
4. `Amount` is less than the `MinAccountCreateAmount` specified in the `Bridge` ledger object (`tecXCHAIN_INSUFF_CREATE_AMOUNT`).
5. The sender is the door account of the `Bridge` on this chain (`tecXCHAIN_SELF_COMMIT`).
6. The asset of this chain is not XRP (`tecXCHAIN_BAD_TRANSFER_ISSUE`).
7. The bridge is not an XRP-XRP bridge. This transaction can only be used for XRP-XRP bridges (`tecXCHAIN_CREATE_ACCOUNT_NONXRP_ISSUE`).
8. The door account has `lsfRequireDestTag` set (`tecDST_TAG_NEEDED`).
9. The door account requires authorization for deposits (`lsfDepositAuth`), and the sender is not preauthorized (`tecNO_PERMISSION`).
10. The sender's XRP balance before the fee is less than `Amount` plus `SignatureReward` plus its reserve (`tecUNFUNDED_PAYMENT`).

A `Bridge` object can have a `MinAccountCreateAmount` only on an XRP-XRP bridge, so failure 3 also stops this transaction on an IOU-IOU bridge.

#### 3.11.4. State Changes

**On Success (`tesSUCCESS`):**

1. Locks or burns the asset on the source chain, depending on whether the source chain is a locking or issuing chain. The sender sends `Amount` plus `SignatureReward` to the door account. The door account later pays the reward on the destination chain from its own funds.
2. Increments the `XChainAccountCreateCount` of the `Bridge` ledger object.
3. The check against the reserve uses the sender's balance before the fee. This lets the fee use XRP in the reserve.

#### 3.11.5. Example JSON

```json
{
  "TransactionType": "XChainAccountCreateCommit",
  "Account": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "Destination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "Amount": "2000000000",
  "SignatureReward": "200",
  "Fee": "10",
  "Sequence": 4
}
```

### 3.12. Transaction: `XChainAddAccountCreateAttestation`

The `XChainAddAccountCreateAttestation` transaction provides an attestation from a witness server attesting to a `XChainAccountCreateCommit` transaction on the other chain.

_Note:_ Any account can submit signatures. This is important to support witness servers that work on the "subscription" model (see [Appendix A: The Witness Server](#appendix-a-the-witness-server) for more details).

_Note:_ A quorum of signers need to agree on the `SignatureReward`, the same way they need to agree on the other data. A single witness server cannot provide an incorrect value for this in an attempt to collect a larger reward.

#### 3.12.1. Fields

| Field Name                 | Required | JSON Type         | Internal Type   | Default Value                       | Description                                                                                                                                          |
| -------------------------- | -------- | ----------------- | --------------- | ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`          | Yes      | `string`          | `UINT16`        | `XChainAddAccountCreateAttestation` | Identifies this as a `XChainAddAccountCreateAttestation` transaction.                                                                                |
| `Amount`                   | Yes      | `Currency Amount` | `AMOUNT`        | N/A                                 | The amount committed via the `XChainAccountCreateCommit` transaction on the source chain.                                                            |
| `AttestationRewardAccount` | Yes      | `string`          | `ACCOUNT`       | N/A                                 | The account that should receive this signer's share of the `SignatureReward`.                                                                        |
| `AttestationSignerAccount` | Yes      | `string`          | `ACCOUNT`       | N/A                                 | The account on the door account's signer list that is signing the transaction.                                                                       |
| `Destination`              | Yes      | `string`          | `ACCOUNT`       | N/A                                 | The destination account for the funds on the destination chain.                                                                                      |
| `OtherChainSource`         | Yes      | `string`          | `ACCOUNT`       | N/A                                 | The account on the source chain that submitted the `XChainAccountCreateCommit` transaction that triggered the event associated with the attestation. |
| `PublicKey`                | Yes      | `string`          | `BLOB`          | N/A                                 | The public key used to verify the signature.                                                                                                         |
| `Signature`                | Yes      | `string`          | `BLOB`          | N/A                                 | The signature attesting to the event on the other chain.                                                                                             |
| `SignatureReward`          | Yes      | `Currency Amount` | `AMOUNT`        | N/A                                 | The signature reward paid in the `XChainAccountCreateCommit` transaction.                                                                            |
| `WasLockingChainSend`      | Yes      | `number`          | `UINT8`         | N/A                                 | A boolean representing the chain where the event occurred.                                                                                           |
| `XChainAccountCreateCount` | Yes      | `string`          | `UINT64`        | N/A                                 | The counter that represents the order that the claims must be processed in.                                                                          |
| `XChainBridge`             | Yes      | `XChainBridge`    | `XCHAIN_BRIDGE` | N/A                                 | The bridge associated with the attestation.                                                                                                          |

##### 3.12.1.1. `AttestationSignerAccount`

Normally, the public key would be equivalent to the master key of the account. However, there is also the option of creating the account on the chain and setting a regular key, and using that key to sign attestations on behalf of the signer account.

##### 3.12.1.2. `Signature`

The signature is over the binary serialization of an object with these fields, in canonical field order: `XChainAccountCreateCount`, `Amount`, `SignatureReward`, `Destination`, `OtherChainSource`, `AttestationRewardAccount`, `WasLockingChainSend`, and `XChainBridge`. A nonzero `WasLockingChainSend` is signed as `1`.

#### 3.12.2. Transaction Fee

The standard transaction fee applies.

#### 3.12.3. Failure Conditions

##### 3.12.3.1. Data Verification

1. `PublicKey` is not a valid secp256k1 or Ed25519 public key (`temMALFORMED`).
2. `fixCleanup3_5_0`: `PublicKey` is a weak Ed25519 key (`temMALFORMED`). See [XLS-38.3](./38.3-fix-cleanup-3_5_0/README.md).
3. `Signature` does not verify against `PublicKey` and the signed message (`temXCHAIN_BAD_PROOF`).
4. `Amount` or `SignatureReward` is XRP and more than the maximum XRP amount (`temXCHAIN_BAD_PROOF`).
5. `Amount` is not positive (`temXCHAIN_BAD_PROOF`).
6. The asset of `Amount` is not the asset of the source chain: `LockingChainIssue` if `WasLockingChainSend` is nonzero, and `IssuingChainIssue` otherwise (`temXCHAIN_BAD_PROOF`).

##### 3.12.3.2. Protocol-Level Failures

1. No `Bridge` object for this `XChainBridge` exists on this chain (`tecNO_ENTRY`).
2. The door account of the `Bridge` has no signer list (`tecXCHAIN_NO_SIGNERS_LIST`).
3. The signature is not from one of the keys on the door's signer list at the time the signature was provided: `AttestationSignerAccount` is not on the signer list of the door account (`tecNO_PERMISSION`).
4. `PublicKey` cannot sign for `AttestationSignerAccount` (`tecXCHAIN_BAD_PUBLIC_KEY_ACCOUNT_PAIR`). The rule is the same as for `XChainAddClaimAttestation`.
5. `XChainAccountCreateCount` is less than or equal to the `XChainAccountClaimCount` of the `Bridge` (`tecXCHAIN_ACCOUNT_CREATE_PAST`).
6. `XChainAccountCreateCount` is greater than or equal to the `XChainAccountClaimCount` of the `Bridge` plus 128 (`tecXCHAIN_ACCOUNT_CREATE_TOO_MANY`).
7. `WasLockingChainSend` names this chain as the source chain (`tecXCHAIN_WRONG_CHAIN`).
8. No `XChainOwnedCreateAccountClaimID` exists for this `XChainAccountCreateCount`, and the XRP balance of the door account is less than the reserve for its `OwnerCount` plus one (`tecINSUFFICIENT_RESERVE`). With the `Sponsor` amendment, the reserve calculation of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation) applies; see [XLS-38.2](./38.2-sponsor/README.md).
9. `AttestationSignerAccount` is not on the signer list of the door account when the transaction is applied (`tecXCHAIN_PROOF_UNKNOWN_KEY`). This check runs after check 8.
10. The attestation completes a quorum and the account create executes in order, but the door account does not have enough XRP above its reserve for the transfer (when `Amount` is XRP), or the transfer succeeds and the door account does not have enough XRP above its reserve for a share of the reward paid to an existing reward account other than the door account, where that reward account has no `lsfRequireDestTag` set and has no `lsfDepositAuth` set unless the door account is preauthorized (`tecUNFUNDED_PAYMENT`). If the transfer fails with a different code, a reward shortfall does not fail the transaction (see §3.12.4, item 6.3).

#### 3.12.4. State Changes

**On Success (`tesSUCCESS`):**

1. Creates a `XChainOwnedCreateAccountClaimID` upon receiving the first attestation, if the attestation does not execute the account create at once (item 6). The door account owns the object. It is added to the owner directory of the door account, and the `OwnerCount` of the door account increases by one. If the owner directory of the door account cannot take another entry, the transaction fails (`tecDIR_FULL`).
2. Adds the attestation to the `XChainCreateAccountAttestations` of the `XChainOwnedCreateAccountClaimID`. If the array already has an attestation from the same `AttestationSignerAccount`, the new attestation replaces it.
3. If the signature list changes between the time the signature was submitted and the quorum is reached, the new signature set is used and some of the currently collected signatures may be removed. Each time an attestation is added, the array loses each attestation whose `AttestationSignerAccount` is no longer on the signer list, or whose `PublicKey` can no longer sign for that account.
4. The quorum is reached when the sum of the signer weights of the attestations that match the new attestation's `Amount`, `SignatureReward`, `WasLockingChainSend`, and `Destination` is at least the `SignerQuorum` of the door account's signer list. `OtherChainSource` is signed but is not compared between attestations.
5. The reward is only sent to accounts that have keys on the current list. The reward accounts are the `AttestationRewardAccount` values of the attestations that count toward the quorum.
6. When there is a quorum of witness attestations and `XChainAccountCreateCount` is the `XChainAccountClaimCount` of the `Bridge` plus one, the funds are automatically transferred to the new account on the destination chain. The rewards are also automatically distributed to the witness servers’ accounts on the destination chain:
   1. The door account sends `Amount`, in the asset of this chain, to `Destination`. If `Destination` is the door account, no funds move, and the rules in the rest of this item do not apply. Otherwise, if `Destination` does not exist and `Amount` is XRP, the transfer creates it. If `Destination` does not exist and `Amount` is less than the base reserve, the transfer fails (`tecNO_DST_INSUF_XRP`). If `Destination` does not exist and `Amount` is an IOU, the transfer fails (`tecNO_DST`). No destination tag is sent, so the transfer fails (`tecDST_TAG_NEEDED`) if `Destination` has `lsfRequireDestTag` set. If `Destination` has `lsfDepositAuth` set, the door account must be preauthorized (`tecNO_PERMISSION`). If `Amount` is XRP and the XRP balance of the door account is less than `Amount` plus its reserve, the transfer fails (`tecUNFUNDED_PAYMENT`). This check runs before the transfer creates `Destination`. If `Amount` is an IOU and the payment from the door account fails, the transfer fails with the result of the payment if it is a `tec` or `ter` code, and with `tecXCHAIN_PAYMENT_FAILED` otherwise.
   2. The door account pays `SignatureReward` to the reward accounts, in equal shares. A share whose reward account is the door account moves no funds. The shares are paid in the order of the attestations in the `XChainCreateAccountAttestations` array, after the replacement and pruning of items 2 and 3. See [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md) for the rounding of each share.
   3. The `XChainOwnedCreateAccountClaimID`, if it exists, is deleted, removed from the owner directory of the door account, and the `OwnerCount` of the door account decreases by one. This happens even if the transfer to `Destination` fails. If that transfer fails with a code other than `tecUNFUNDED_PAYMENT`, `tecINTERNAL`, or a `tef` code, `Destination` gets nothing, but the rewards are still paid. If the door account then does not have enough XRP above its reserve for a share of the reward, the reward payments stop, and the shares already paid stay. The transaction still succeeds.
7. When a claim with a quorum of attestations is processed in order (item 6), sets the `XChainAccountClaimCount` of the `Bridge` ledger object to that claim's `XChainAccountCreateCount` (see [`XChainAccountClaimCount`](#3224-xchainaccountclaimcount)). This happens even if the funds cannot be delivered (for example, `tecDST_TAG_NEEDED`), so a failed claim does not block later claims. It does not happen if processing fails with `tecINTERNAL`, `tecUNFUNDED_PAYMENT`, or a `tef` code. An attestation that does not complete a quorum, or a claim that cannot execute yet because of ordering, leaves it unchanged.
8. If the transfer creates `Destination`, the new account has `Sequence` equal to the current ledger sequence, as for `XChainAddClaimAttestation` (§3.9.4, item 8).

Since `XChainOwnedCreateAccountClaimID` is ordered, it's possible for this object to collect a quorum of signatures but not be able to execute yet. As a result, the witness servers are designed to always deliver attestations in order. Therefore, in practice, this object should not be able to collect a quorum of attestations without being able to execute yet.
However, if this situation should occur (e.g. via a buggy witness server), then the object will not execute yet and another attestation will need to be sent to the object in order to execute it. In this case, it is okay to send an attestation that is already on the object.

#### 3.12.5. Example JSON

```json
{
  "TransactionType": "XChainAddAccountCreateAttestation",
  "Account": "rGRvxo3gcnDaNJBN2ENXJBhTdwt7zQkN2n",
  "XChainBridge": {
    "LockingChainDoor": "rhRnbnmzYJfRR3fEi6dzYNgA7PAe47bCiN",
    "LockingChainIssue": { "currency": "XRP" },
    "IssuingChainDoor": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
    "IssuingChainIssue": { "currency": "XRP" }
  },
  "AttestationSignerAccount": "rNkka2taTHV3hqRoXe2uGS1Se1em51FKos",
  "PublicKey": "0333A28B110EF9C37C933F8E142ED8ECBC224B27ECB264012C95F6D62F49D3DB98",
  "Signature": "3044022015B66A8CEA023F7EA45E9CB5263F0B3FB60E801F4396899D0F1B3CF802D7B48F022035497F8641E1BF15C5816140DA73D52B0E03D8DD25B1EAC5F828A0EF6B3FF0A3",
  "OtherChainSource": "rTHWkbUkzWJXtYycD71jbzvaizP8Re4eb",
  "Amount": "2000000000",
  "SignatureReward": "200",
  "AttestationRewardAccount": "rUTAmQgayKjbyx2yDWFdZNep5Z6YQM9drt",
  "WasLockingChainSend": 1,
  "XChainAccountCreateCount": "1",
  "Destination": "rsgH6b8ydu9drJ8e9WeviVhWJTMa45Evzv",
  "Fee": "10",
  "Sequence": 2
}
```

`PublicKey` is the master key of `AttestationSignerAccount`. `Signature` is its secp256k1 signature over the message in [§3.12.1.2](#31212-signature).

## 4. Rationale

### 4.1. Use of the Signer List

The public keys that the witness servers use must match the public keys on that door's signer's list. But this isn't the only way to implement this. A bridge ledger object could contain a signer list that's independent from the door account. The reasons for using the door account's signers list are:

1.  The bridge signers list can be used to move funds from the account. Putting this list on the door account emphasizes this trust model.
2.  It allows for emergency action. If something goes very, very wrong, funds could still be moved if the entities on the signer list sign a regular `Payment` transaction.
3.  It's a more natural way to modify bridge parameters.

### 4.2. One Bridge per Currency

A door can own at most one bridge per currency type. For example, a door account may own a bridge that locks USD/gw and a second bridge that issues EUR/door. However, a door account may not own a bridge that lock USD/gw and a second bridge that issues USD/door. The reason for this constraint is a trust line represents a net balance between two accounts. This can cause the invariant to be violated. Assume the door account that has locked 100USD/gw. Now consider what would happen if a cross chain transaction sent 100USD/door to the gw account. The trust line would have a balance of zero! This would cause future cross chain transactions to fail for lack of funds. To avoid this scenario, the door account may have at most one bridge per currency. This applies to be both the locking and issuing side. The `Bridge` key and the `tecDUPLICATE` check of `XChainCreateBridge` enforce this rule. No invariant checker tests it.

### 4.3. Clawback on IOU-IOU Bridges

For an IOU-IOU bridge, the issuer of the IOU cannot have the `lsfAllowTrustLineClawback` set. Wrapped funds must always be backed by locked funds and clawback would break that invariant. The `tecNO_PERMISSION` check of `XChainCreateBridge` enforces this rule when the bridge is created. No invariant checker tests it, and a later change to the issuer's flags is not checked.

### 4.4. Bridge Parameters

`XChainModifyBridge` can only change the `SignatureReward` and the `MinAccountCreateAmount`. This is because changing the door accounts or assets would essentially be creating a new bridge as opposed to modifying an existing one.

### 4.5. Required `SignatureReward`

The `SignatureReward` field of `XChainCreateClaimID` and `XChainAccountCreateCommit` could be optional, but it is required so the sender can be made positively aware that these funds will be deducted from their account.

### 4.6. `OtherChainSource`

Since the destination may be specified in the `XChainCommit` transaction, if the `OtherChainSource` wasn't specified, another account could try to specify a different destination and steal the funds.

This also allows us to limit the number of attestations that would be considered valid, since we know which account will send the `XChainCommit` transaction. This also allows tracking only a single set of signatures.

## 5. Reference Implementation

The implementation is in rippled: https://github.com/XRPLF/rippled/pull/4292

An in-development version of a witness server is available here: https://github.com/seelabs/xbridge_witness

## 6. Security Considerations

### 6.1. Trust Assumptions

The witness servers are trusted, and if a quorum of them collude they can steal funds from the door account. See [Use of the Signer List](#41-use-of-the-signer-list).

### 6.2. Transaction Replay Attacks

Normally, account sequence numbers prevent transaction replay on the XRP Ledger. However, this bridge design allows funds to move from an account via transactions not sent by that account (namely, the attestations submitted by the witness servers). All the information to replay these transactions are publicly available. This section describes how the different transactions prevent certain attacks - including transaction replay attacks.

To successfully run a `XChainClaim` transaction, the account sending the transaction must own the `XChainOwnedClaimID` ledger object referenced in the witness server's attestation. Since this ledger object is destroyed when the funds are successfully moved, the transaction cannot be replayed.

To create an account on the destination chain, the `XChainAccountCreateCount` of the attestations must be the `XChainAccountClaimCount` of the `Bridge` on that chain plus one. When the account create runs, `XChainAccountClaimCount` is set to that count. An attestation with the same count then fails with `tecXCHAIN_ACCOUNT_CREATE_PAST`, so the account create cannot be replayed.

Since the `XChainCommit` can contain an optional destination account on the destination chain, and the funds will move when the destination chain collects enough signatures, one attack would be for an account to watch for a `XChainCommit` to be sent and then send their own `XChainCommit` for a smaller amount. This attack doesn't steal funds, but it does result in the original sender losing their funds. To prevent this, when a `XChainOwnedClaimID` is created on the destination chain, the account that will send the `XChainCommit` on the source chain must be specified. Only the attestations from this transaction will be accepted on the `XChainOwnedClaimID`.

### 6.3. Error Handling

#### 6.3.1. Error Handling for Cross-Chain Transfers

Error handling for cross-chain transfers is straightforward. The `XChainOwnedClaimID` is only destroyed when a claim succeeds. If it fails for any reason (for example, if the destination account doesn't exist or has deposit auth set), then an explicit `XChainClaim` transaction may be submitted to redirect the funds.

#### 6.3.2. Error Handling for Cross-Chain Account Creates

If a cross-chain account create fails, the recovery of funds must happen outside the rules of the bridge system. The only way to recover them would be if the witness servers created a `Payment` transaction themselves. This is unlikely to happen and should not be relied upon. The `MinAccountCreateAmount` on the `Bridge` object is meant to prevent these transactions from failing due to having too little XRP.

#### 6.3.3. Error Handling for Signature Reward Delivery

Signature reward delivery failures are handled in the State Changes of [`XChainAddClaimAttestation`](#394-state-changes) and [`XChainClaim`](#3104-state-changes).

### 6.4. Blocking Bridge Creation

The `tecDUPLICATE` constraint on [`XChainCreateBridge`](#35-transaction-xchaincreatebridge) might appear to allow an account to try to block bridge creation by creating the other side of bridge accounts themselves. However, this would require them to either have the secret key for the door account or allow them to replay transactions (sidechains should have network ids that prevent transaction replay).

### 6.5. Blocking Account Creation

**IMPORTANT:** The `XChainAccountCreateCommit` transaction should only be enabled if the witness attestations will be reliably delivered to the destination chain. If the signatures are not delivered, then account creation will be blocked until the one waiting on attestations receives its attestations. This could be used maliciously. To disable this transaction on XRP-XRP bridges, the bridge's `MinAccountCreateAmount` should not be present.

# Appendix

## Appendix A: The Witness Server

A witness server helps provide proof that some event happened on either the locking chain or the issuing chain. It does not validate transactions and does not need to coordinate with other witness servers. Instead, it listens to transactions from the chains. When it detects an event of interest on the source chain, it creates an attestation (a signed message) and uses the `XChainAddClaimAttestation` or `XChainAddAccountCreateAttestation` transactions to submit their attestation for the event to the destination chain. When a quorum of signatures are collected on the destination chain, the funds are released.

Since submitting a signature requires submitting a transaction and paying a fee, supporting rewards for signatures is an important requirement. The reward could be higher than the fee, providing an incentive for running a witness server.

It is possible for a witness server to provide attestations for one chain only - and it is possible for the door account on the locking chain to have a different signer's list than the door account on the issuing chain. The initial implementation of the witness server assumes it is providing attestation for both chains, however it is desirable to allow witness servers that only know about one of the chains.

The current design envisions two models for how witness servers are used:

1.  The servers are completely private. They submit transactions to the chains themselves and collect the rewards themselves. Allowing the servers to be private has the advantage of greatly reducing the attack surface on these servers. They won't have to deal with adversarial input to their RPC commands, and since their ip address will be unknown, it will be hard to mount an DOS attack.

2.  The witness server monitors events on a chain, but does not submit their signatures themselves. Instead, another party will pay the witness server for their signature (for example, through a subscription fee), and the witness server allows that party to collect the signer's reward. The account that receives the signature reward is part of the message that the witness server signs.

_Note:_ since submitting a signature requires submitting a transaction and paying a fee, supporting rewards for signatures is an important requirement. Of course, the reward can be higher than the fee, providing an incentive to run a witness server.

### A.1. The Server Code

The witness server code is currently available [here](https://github.com/seelabs/xbridge_witness). However, the official repo will likely move to the XRPLF Github org if this proposal is accepted.

### A.2. Witness Configuration

The witness configuration is stored in a file called `witness.json`.

#### A.2.1. Fields

| Field Name       | Required? | JSON Type      |
| ---------------- | --------- | -------------- |
| `LockingChain`   | ✔️        | `object`       |
| `IssuingChain`   | ✔️        | `object`       |
| `RPCEndpoint`    | ✔️        | `object`       |
| `LogFile`        | ✔️        | `string`       |
| `LogLevel`       | ✔️        | `string`       |
| `DBDir`          | ✔️        | `string`       |
| `SigningKeySeed` | ✔️        | `string`       |
| `SigningKeyType` | ✔️        | `string`       |
| `XChainBridge`   | ✔️        | `XChainBridge` |

##### A.2.1.1. `LockingChain`

The parameters for interacting with the locking chain.

| Field Name      | Required? | JSON Type |
| --------------- | --------- | --------- |
| `Endpoint`      | ✔️        | `object`  |
| `TxnSubmit`     | ✔️        | `object`  |
| `RewardAccount` | ✔️        | `string`  |

###### A.2.1.1.1. `Endpoint`

The websocket endpoint of a `rippled` node synced with the locking chain.

The fields are as follows:

| Field Name | Required? | JSON Type |
| ---------- | --------- | --------- |
| `IP`       | ✔️        | `string`  |
| `Port`     | ✔️        | `string`  |

**`IP`**

The IP address of the `rippled` node.

_Note:_ This does not accept URLs right now.

**`Port`**

The port used for the websocket endpoint.

###### A.2.1.1.2. `TxnSubmit`

The parameters for transaction submission on the locking chain.

| Field Name          | Required? | JSON Type |
| ------------------- | --------- | --------- |
| `ShouldSubmit`      | ✔️        | `boolean` |
| `SigningKeySeed`    |           | `string`  |
| `SigningKeyType`    |           | `string`  |
| `SubmittingAccount` |           | `string`  |

**`ShouldSubmit`**

A boolean indicating whether or not the witness server should submit transactions on the locking chain.

For the subscription model, the witness server should not submit transactions.

**`SigningKeySeed`**

The seed that the witness server should use to sign its transactions on the locking chain. This is required if `ShouldSubmit` is `true`.

**`SigningKeyType`**

The algorithm used to encode the `SigningKeySeed`. The options are `secp256k1` and `ed25519`. This is required if `ShouldSubmit` is `true`.

**`SubmittingAccount`**

The account from which the `XChainAddClaimAttestation` and `XChainAddAccountCreateAttestation` transactions should be sent. This is required if `ShouldSubmit` is `true`.

###### A.2.1.1.3. `RewardAccount`

The account that should receive the witness's share of the `SignatureReward` on the locking chain.

##### A.2.1.2. `IssuingChain`

The parameters for interacting with the issuing chain. This is identical to the `LockingChain` section.

##### A.2.1.3. `RPCEndpoint`

The endpoint for RPC requests to the witness server.

| Field Name | Required? | JSON Type |
| ---------- | --------- | --------- |
| `IP`       | ✔️        | `string`  |
| `Port`     | ✔️        | `string`  |

###### A.2.1.3.1. `IP`

The IP address for the endpoint.

###### A.2.1.3.2. `Port`

The port for the endpoint.

##### A.2.1.4. `LogFile`

The location of the log file.

##### A.2.1.5. `LogLevel`

The level of logs to store in the log file. The options are `["All", "Trace", "Debug", "Info", "Warning", "Error", "Fatal", "Disabled","None"]`.

##### A.2.1.6. `DBDir`

The location of the directory where the databases are stored.

##### A.2.1.7. `SigningKeySeed`

The seed that the witness server should use to sign its attestations.

##### A.2.1.8. `SigningKeyType`

The algorithm used to encode the `SigningKeySeed`. The options are `secp256k1` and `ed25519`.

##### A.2.1.9. `XChainBridge`

The bridge that the witness server is monitoring. This is identical to the `XChainBridge` params in every transaction and ledger object.

### A.3. Running a Witness Server

After downloading and building the code, run:

```
./xbridge_witnessd --conf witness.json
```

Further details are available in the README of the [repo](https://github.com/seelabs/xbridge_witness).

#### A.3.1. Server Specs

The witness server is pretty lightweight, so it likely doesn't need very high specs. However, this has not been tested.

#### A.3.2. Best Practices

In a production environment, a witness server should use different keys for each of signing attestations, signing locking chain transactions, and signing issuing chain transactions. This adds security and helps avoid transaction replay attack issues.

## Appendix B: How to Build a Bridge

### B.1. Setting Up a New Sidechain (AKA Building a XRP-XRP Bridge)

Setting up a new issuing chain with a XRP-XRP bridge is somewhat complex, because there are no accounts on the issuing chain, even for witnesses. As a result, witnesses cannot directly submit `XChainAddClaimAttestation` or `XChainAddAccountCreateAttestation` transactions.

Once the new network is set up and active (in other words, the validators are running and are successfully closing ledgers):

1. Ensure that the witnesses' transaction submission accounts are funded on the locking chain (if applicable).
2. Submit a `XChainCreateBridge` transaction on the locking chain from the door account.
   - This should be done before the `SignerListSet` for ease of setup.
   - The `MinAccountCreateAmount` value should be at minimum the account reserve on the issuing chain.
3. Submit a `SignerListSet` transaction on the locking chain from the door account, with the witnesses' signing keys as the signers.
4. Disable the master key on the locking chain's door account with an `AccountSet` transaction.
5. Submit a `XChainCreateBridge` transaction on the issuing chain from the door account. This door account already exists, since it must be the genesis account.
6. Submit a `SignerListSet` transaction on the issuing chain from the door account, with the witnesses' signing keys as the signers. The attestations in step 8 fail with `tecXCHAIN_NO_SIGNERS_LIST` until the door account has a signer list.
7. Submit `XChainAccountCreateCommit` transactions from account(s) that have enough funds, to create each of the witnesses' submission accounts on the issuing chain.
8. Get the witnesses' attestations for the `XChainAccountCreateCommit` transactions in step 7, for example from witness servers set up to not submit transactions. Each attestation must be signed by a key on the signer list of the issuing chain's door account. A witness signing account does not have to exist on the issuing chain if the attestation uses its master key.
9. Submit a `XChainAddAccountCreateAttestation` transaction for each of the attestations from step 8 on the issuing chain, with the genesis account. Any account can submit an attestation.
10. Disable the master key on the issuing chain's door account with an `AccountSet` transaction.

The bridge is now set up and can be used normally.

### B.2. Building an IOU-IOU Bridge

Any two networks that have an IOU-IOU bridge between them should already have a XRP-XRP bridge between them, as a sidechain will need XRP for account reserves and transaction fees (while this _could_ be changed, in that case the `XChainBridge` amendment code could also be modified). This makes it simpler to set up an IOU-IOU bridge.

To set up an IOU-IOU bridge:

1. Ensure that the witnesses' transaction submission accounts are funded on the locking chain and issuing chain (if applicable).
2. Submit a `XChainCreateBridge` transaction on the locking chain from the door account.
   - This should be done before the `SignerListSet` for ease of setup.
   - The `MinAccountCreateAmount` value should not be included.
3. Submit a `SignerListSet` transaction on the locking chain from the door account, with the witnesses' signing keys as the signers.
4. Disable the master key on the locking chain's door account with an `AccountSet` transaction.
5. Submit a `XChainCreateBridge` transaction on the issuing chain from the door account.
6. Submit a `SignerListSet` transaction on the issuing chain from the door account, with the witnesses' signing keys as the signers.
7. Disable the master key on the issuing chain's door account with an `AccountSet` transaction.

The bridge is now set up and can be used normally.

## Appendix C: Changelog

- [XLS-38.1](./38.1-fix-xchain-reward-rounding/README.md): `fixXChainRewardRounding`. Rounds each witness's share of the signature reward down.
- [XLS-38.2](./38.2-sponsor/README.md): `Sponsor` ([XLS-68 §3.2.3.1](../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)). The bridge ledger entries cannot be reserve-sponsored.
- [XLS-38.3](./38.3-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. The attestation transactions reject a weak Ed25519 `PublicKey`.
