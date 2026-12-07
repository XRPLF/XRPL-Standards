<pre>
  xls: 94
  title: Dynamic Multi-Purpose Tokens
  description: This amendment enables selected fields and flags of MPTokenIssuance to be updated after creation.
  implementation: https://github.com/XRPLF/rippled/commit/033dca2f0e709360cc305b0e7a18615d642d114a; https://github.com/XRPLF/rippled/pull/7439; https://github.com/XRPLF/rippled/pull/5705
  author: Yinyi Qian <yqian@ripple.com>, Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/289
  created: 2025-06-09
  updated: 2026-12-07
</pre>

# Dynamic Multi-Purpose Tokens

## 1. Abstract

This proposal introduces a new amendment `DynamicMPT` as an extension to [XLS-33 Multi-Purpose Tokens](https://github.com/XRPLF/XRPL-Standards/blob/master/XLS-0033-multi-purpose-tokens/README.md). Dynamic Multi-Purpose Tokens (Dynamic MPTs) allow specific fields and MPT issuance flags within an `MPTokenIssuance` to be modified after creation via the `MPTokenIssuanceSet` transaction. By default, `MPTokenMetadata`, `TransferFee`, and a defined set of MPT issuance flags remain mutable for the life of the issuance. Issuers may instead choose to permanently make any of these fields or flags immutable — at creation, or at any later point — by setting the corresponding bit in a new `ImmutableFlags` field. Once a bit is set in `ImmutableFlags`, the corresponding field or flag can never be modified again. This accommodates evolving token use cases and compliance demands while giving issuers a way to make firm, permanent commitments about their issuance's behavior.

## 2. Motivation

Token use cases and compliance demands change after an issuer creates a Multi-Purpose Token. This is true especially for tokenized real-world assets (RWAs) that financial institutions issue. Their metadata must show:

- valuations that change, for example for an illiquid fund whose assets have no on-ledger price discovery;
- status and lifecycle changes, for example "Pending Audit" to "Certified", a new credit rating, or "Fully Funded" to "Matured";
- changes of custodian, trustee, fund manager, or compliance status.

Without this amendment, the `MPTokenMetadata`, the `TransferFee`, and the capability flags of an `MPTokenIssuance` cannot change after creation. An issuer must then issue a new token, or keep the current data off-chain, which adds trust in a central endpoint. Mutable metadata also gives MPTs parity with NFTs, which [XLS-46](../XLS-0046-dynamic-non-fungible-tokens/README.md#2-motivation) makes dynamic. When wallets, explorers, and indexers know that metadata can change, they can refresh it from the ledger.

Holders, integrations, and compliance workflows also need to know which parts of an issuance can change. Dynamic MPTs meet both needs. The fields and flags stay mutable by default, so an issuer can adapt the issuance as its use case evolves. The issuer can also make any of them permanently immutable, at creation or later. This gives holders a firm commitment, recorded on the ledger, about the behavior of the issuance.

### 2.1. Amendments

- `DynamicMPT`: the original amendment of this specification. It adds `ImmutableFlags`, and lets the issuer change `MPTokenMetadata` and `TransferFee` and set the capability flags with `MPTokenIssuanceSet`. [XLS-33.6](../XLS-0033-multi-purpose-tokens/33.6-dynamic-mpt/README.md) lists the parts of XLS-33 that it changes.
- `fixCleanup3_5_0`, as described in [XLS-94.1](./94.1-fix-cleanup-3_5_0/README.md):
  - adds an invariant that no transaction clears a flag of an existing `MPTokenIssuance` other than `lsfMPTLocked`

## 3. Specification

This proposal introduces:

- Transaction update for `MPTokenIssuanceCreate`:
  - A new optional field:
    - `ImmutableFlags` - permanently makes specific fields or flags immutable.

- Ledger object update in `MPTokenIssuance`:
  - A new optional field:
    - `ImmutableFlags` - records which fields or flags are immutable.

- Transaction update for `MPTokenIssuanceSet`:
  - New optional fields:
    - `MPTokenMetadata` - updates the metadata.
    - `TransferFee` - updates the transfer fee.
    - `ImmutableFlags` - permanently makes specific fields or flags immutable.
  - A set of new values under `Flags` to set MPT issuance flags.

- The target flags or fields to be set or updated for the ledger object `MPTokenIssuance`:
  - Field: `MPTokenMetadata`
  - Field: `TransferFee`
  - Bits of `Flags`:
    - `lsfMPTCanLock`
    - `lsfMPTRequireAuth`
    - `lsfMPTCanEscrow`
    - `lsfMPTCanTrade`
    - `lsfMPTCanTransfer`
    - `lsfMPTCanClawback`
    - `lsfMPTCanHoldConfidentialBalance` (from [XLS-96 §3.4.3](../XLS-0096-confidential-mpt/README.md#343-flags))

This feature will require an amendment, `DynamicMPT`.
Setting `lsfMPTCanHoldConfidentialBalance`, or making it immutable, also requires the `ConfidentialTransfer` amendment.

### 3.1. Ledger Entry: `MPTokenIssuance`

This proposal adds a new optional field, `ImmutableFlags` to the `MPTokenIssuance` ledger object. The other fields remain the same (see [MPTokenIssuance fields](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/mptokenissuance#mptokenissuance-fields)).

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

| Field Name       | Required? | JSON Type | Internal Type | Description                                  |
| ---------------- | :-------: | :-------: | :-----------: | :------------------------------------------- |
| `ImmutableFlags` |           | `number`  |   `UINT32`    | Defines which fields or flags are immutable. |

The field has a default value of 0. When its value is 0, the field is absent from the ledger entry. When it is present, it is not 0.

##### 3.1.2.1. ImmutableFlags

On-ledger bits are prefixed `lsif`, and share the same numeric values as the corresponding `tif` bits. (See [Section 2.2.1.1.](#3211-immutableflags) for the transaction bits.) The value starts at `0x00000002` and `0x00000001` is reserved for consistency purposes.

| Flag Name                           |  Hex Value   | Decimal Value | Description                                                                                                                     |
| ----------------------------------- | :----------: | :-----------: | ------------------------------------------------------------------------------------------------------------------------------- |
| `lsifMPTCanLock`                    | `0x00000002` |       2       | Indicate flag `lsfMPTCanLock` immutable.                                                                                        |
| `lsifMPTRequireAuth`                | `0x00000004` |       4       | Indicate flag `lsfMPTRequireAuth` immutable.                                                                                    |
| `lsifMPTCanEscrow`                  | `0x00000008` |       8       | Indicate flag `lsfMPTCanEscrow` immutable.                                                                                      |
| `lsifMPTCanTrade`                   | `0x00000010` |      16       | Indicate flag `lsfMPTCanTrade` immutable.                                                                                       |
| `lsifMPTCanTransfer`                | `0x00000020` |      32       | Indicate flag `lsfMPTCanTransfer` immutable.                                                                                    |
| `lsifMPTCanClawback`                | `0x00000040` |      64       | Indicate flag `lsfMPTCanClawback` immutable.                                                                                    |
| `lsifMPTCanHoldConfidentialBalance` | `0x00000080` |      128      | Indicate flag `lsfMPTCanHoldConfidentialBalance` immutable. ([XLS-96 §3.4.3](../XLS-0096-confidential-mpt/README.md#343-flags)) |
| `lsifMPTMetadata`                   | `0x00010000` |     65536     | Indicate field `MPTokenMetadata` immutable.                                                                                     |
| `lsifMPTTransferFee`                | `0x00020000` |    131072     | Indicate field `TransferFee` immutable.                                                                                         |

#### 3.1.3. Ownership

The ownership of this ledger entry does not change.

#### 3.1.4. Reserves

The reserves of this ledger entry do not change.

#### 3.1.5. Deletion

The deletion rules of this ledger entry do not change.

#### 3.1.6. Invariants

1. `DynamicMPT`: no transaction clears a bit of `ImmutableFlags`. Only `MPTokenIssuanceCreate` and `MPTokenIssuanceSet` write the field, and `MPTokenIssuanceSet` only adds bits (see [State Changes](#336-state-changes)). The transactor checks enforce this. No invariant checker tests it.
2. `DynamicMPT`: a field or MPT issuance flag whose bit is set in `ImmutableFlags` is not changed by `MPTokenIssuanceSet`. The checks in [Failure Conditions](#334-failure-conditions) enforce this. No invariant checker tests it.
3. `fixCleanup3_5_0`: if an `MPTokenIssuance` exists before and after a transaction, every flag set before the transaction, other than `lsfMPTLocked`, is also set after it ([XLS-94.1 §3.1.2](./94.1-fix-cleanup-3_5_0/README.md#312-invariants)). This invariant is checked for every transaction, also a failed one. Before `fixCleanup3_5_0`, no invariant checker tests this.

No invariant checker reads `ImmutableFlags`, `MPTokenMetadata` or `TransferFee`. The `MPTokenIssuance` and `MPToken` invariants of XLS-33 ([§3.1.8](../XLS-0033-multi-purpose-tokens/README.md#318-invariants) and [§3.2.7](../XLS-0033-multi-purpose-tokens/README.md#327-invariants)) also apply. For example, a successful `MPTokenIssuanceSet` creates and deletes no `MPTokenIssuance` and no `MPToken`.

#### 3.1.7. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.8. Example JSON

```json
{
  "LedgerEntryType": "MPTokenIssuance",
  "Flags": 40,
  "Issuer": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Sequence": 1220,
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "OutstandingAmount": "5000000",
  "TransferFee": 200,
  "MPTokenMetadata": "575C5C",
  "ImmutableFlags": 131072,
  "OwnerNode": "0",
  "PreviousTxnID": "BDC5ECA6B115C74BF4DA83E36325A2F55DF9E2C968A5CC15EB4D009D87D5C7CA",
  "PreviousTxnLgrSeq": 308
}
```

`Flags` 40 is `lsfMPTCanEscrow` and `lsfMPTCanTransfer`. `ImmutableFlags` 131072 is `lsifMPTTransferFee`. The `MPTokenIssuanceID` of this entry is `000004C463C52827307480341125DA0577DEFC38405B0E3E`.

### 3.2. Transaction: `MPTokenIssuanceCreate`

By default without declaring `ImmutableFlags`:

- `MPTokenMetadata` and `TransferFee` can be changed with `MPTokenIssuanceSet` (see [Section 2.3.5.](#335-transferfee-modification-rules) for the `TransferFee` rules).
- Each MPT issuance flag in [Section 2.3.2.](#332-flags) can be enabled (one-way) with `MPTokenIssuanceSet` after issuance.

Declaring immutability via `ImmutableFlags`:

- Flags set in `ImmutableFlags` indicate the corresponding field/flag is immutable. The issuer cannot modify the field/flag via `MPTokenIssuanceSet` after issuance.

#### 3.2.1. Fields

| Field Name       | Required? | JSON Type | Internal Type | Description                                                        |
| ---------------- | :-------: | :-------: | :-----------: | ------------------------------------------------------------------ |
| `ImmutableFlags` |           | `number`  |   `UINT32`    | Indicates specific fields or flags that are permanently immutable. |

This is a new field added to MPTokenIssuanceCreate transaction, the other fields remain the same (see [MPTokenIssuanceCreate fields](https://xrpl.org/docs/references/protocol/transactions/types/mptokenissuancecreate#mptokenissuancecreate-fields)).

##### 3.2.1.1. `ImmutableFlags`

Transaction-level bits are prefixed `tif` (`Transaction Immutable Flag`). The corresponding on-ledger bits (prefixed `lsif` for `Ledger-Specific Immutable Flag`) share the same numeric values. (See [Section 2.1.2.1.](#3121-immutableflags) for the on-ledger bits.) The value starts at `0x00000002` and `0x00000001` is reserved for consistency purposes.

| Flag Name                          |  Hex Value   | Decimal Value | Description                                                                                                                                                                    |
| ---------------------------------- | :----------: | :-----------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `tifMPTCanLock`                    | `0x00000002` |       2       | Make flag `lsfMPTCanLock` immutable.                                                                                                                                           |
| `tifMPTRequireAuth`                | `0x00000004` |       4       | Make flag `lsfMPTRequireAuth` immutable.                                                                                                                                       |
| `tifMPTCanEscrow`                  | `0x00000008` |       8       | Make flag `lsfMPTCanEscrow` immutable.                                                                                                                                         |
| `tifMPTCanTrade`                   | `0x00000010` |      16       | Make flag `lsfMPTCanTrade` immutable.                                                                                                                                          |
| `tifMPTCanTransfer`                | `0x00000020` |      32       | Make flag `lsfMPTCanTransfer` immutable.                                                                                                                                       |
| `tifMPTCanClawback`                | `0x00000040` |      64       | Make flag `lsfMPTCanClawback` immutable.                                                                                                                                       |
| `tifMPTCanHoldConfidentialBalance` | `0x00000080` |      128      | Make flag `lsfMPTCanHoldConfidentialBalance` immutable. Requires `ConfidentialTransfer` ([XLS-96 §3.4.4.1](../XLS-0096-confidential-mpt/README.md#3441-mutability--defaults)). |
| `tifMPTMetadata`                   | `0x00010000` |     65536     | Make field `MPTokenMetadata` immutable.                                                                                                                                        |
| `tifMPTTransferFee`                | `0x00020000` |    131072     | Make field `TransferFee` immutable.                                                                                                                                            |

#### 3.2.2. Transaction Fee

**Fee Structure:** Standard

The base transaction fee for this transaction follows the standard XRP Ledger fee model (reference base fee of 10 drops, subject to standard load scaling). No additional fee multipliers or special fee structures apply.

#### 3.2.3. Failure Conditions

These conditions are added to the `MPTokenIssuanceCreate` failure conditions of [XLS-33](../XLS-0033-multi-purpose-tokens/README.md#3341-data-verification). Conditions 1 and 2 are checked after XLS-33 §3.3.4.1 condition 1 and before XLS-33 condition 2. Condition 3 is checked before XLS-33 condition 3. For `MPTokenIssuanceSet`, see [Section 2.3.4.](#334-failure-conditions)

##### 3.2.3.1. Data Verification

1. `ImmutableFlags` is present and the `DynamicMPT` amendment is not enabled. (`temDISABLED`)
2. `ImmutableFlags` contains `tifMPTCanHoldConfidentialBalance` and the `ConfidentialTransfer` amendment is not enabled. (`temDISABLED`)
3. `ImmutableFlags` is `0`, or contains a bit not defined above. (`temINVALID_FLAG`)

#### 3.2.4. State Changes

1. If the transaction succeeds, the created `MPTokenIssuance` object's `ImmutableFlags` field is set to the value provided in the transaction. The corresponding flags or fields are now immutable.
2. If `ImmutableFlags` is omitted and the object's `ImmutableFlags` field is absent, then MPT issuance flags default to being able to be enabled once (and never disabled), and the metadata and transfer fee fields are mutable.

#### 3.2.5. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "ImmutableFlags": 4
}
```

`ImmutableFlags` 4 is `tifMPTRequireAuth`.

### 3.3. Transaction: `MPTokenIssuanceSet`

This proposal extends the functionality of the `MPTokenIssuanceSet` transaction, allowing the issuer to modify `MPTokenMetadata` and `TransferFee`, enable MPT issuance flags, and permanently make any of these immutable via `ImmutableFlags`. The `ImmutableFlags` provided in this transaction are added to (bitwise ORed into) the current ledger object's `ImmutableFlags`; it is not a complete replacement.

For details on the original `MPTokenIssuanceSet` transaction see: [**The MPTokenIssuanceSet Transaction**](https://github.com/XRPLF/XRPL-Standards/blob/master/XLS-0033-multi-purpose-tokens/README.md#35-transaction-mptokenissuanceset)

#### 3.3.1. Fields

The following are the new fields added to `MPTokenIssuanceSet` transaction. The original fields remain the same (see
[MPTokenIssuanceSet fields](https://xrpl.org/docs/references/protocol/transactions/types/mptokenissuanceset#mptokenissuanceset-fields)).

| Field Name        | Required? | JSON Type | Internal Type | Description                                                                                                                                                                               |
| ----------------- | :-------: | :-------: | :-----------: | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `MPTokenMetadata` |           | `string`  |    `BLOB`     | New metadata to replace the existing value. The transaction will be rejected if `lsifMPTMetadata` has been set in `ImmutableFlags`. Setting an empty `MPTokenMetadata` removes the field. |
| `TransferFee`     |           | `number`  |   `UINT16`    | New transfer fee value. The transaction will be rejected if `lsifMPTTransferFee` has been set in `ImmutableFlags`. Setting `TransferFee` to zero removes the field.                       |
| `ImmutableFlags`  |           | `number`  |   `UINT32`    | Bits to add to the `ImmutableFlags` of the `MPTokenIssuance`.                                                                                                                             |

The bit layout of `ImmutableFlags` is the same as in `MPTokenIssuanceCreate` ([Section 2.2.1.1.](#3211-immutableflags)). Once a bit is set, the corresponding field or flag can never be set or changed again, whether `MPTokenIssuanceCreate` or `MPTokenIssuanceSet` set the bit. A bit that is already set can be submitted again. It has no additional effect.

#### 3.3.2. Flags

These flags are added to the `Flags` field of `MPTokenIssuanceSet` (see the original values in [MPTokenIssuanceSet Flags](https://xrpl.org/docs/references/protocol/transactions/types/mptokenissuanceset#mptokenissuanceset-flags)). This proposal adds the following new `Flags` values to set MPT issuance flags. These flags are one-way: once set, they cannot be unset by `MPTokenIssuanceSet`.

| Flag Name                            |  Hex Value   | Decimal Value | Description                                                                                                                                                                                                      |
| ------------------------------------ | :----------: | :-----------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tfMPTSetCanLock`                    | `0x00000004` |       4       | Sets the `lsfMPTCanLock` flag. Enables the token to be locked both individually and globally.                                                                                                                    |
| `tfMPTSetRequireAuth`                | `0x00000008` |       8       | Sets the `lsfMPTRequireAuth` flag. Requires individual holders to be authorized.                                                                                                                                 |
| `tfMPTSetCanEscrow`                  | `0x00000010` |      16       | Sets the `lsfMPTCanEscrow` flag. Allows holders to place balances into escrow.                                                                                                                                   |
| `tfMPTSetCanTrade`                   | `0x00000020` |      32       | Sets the `lsfMPTCanTrade` flag. Allows holders to trade balances on the XRPL DEX.                                                                                                                                |
| `tfMPTSetCanTransfer`                | `0x00000040` |      64       | Sets the `lsfMPTCanTransfer` flag. Allows tokens to be transferred to non-issuer accounts.                                                                                                                       |
| `tfMPTSetCanClawback`                | `0x00000080` |      128      | Sets the `lsfMPTCanClawback` flag. Enables the issuer to claw back tokens, for example with `Clawback`.                                                                                                          |
| `tfMPTSetCanHoldConfidentialBalance` | `0x00000100` |      256      | Sets the `lsfMPTCanHoldConfidentialBalance` flag. Enables the token to be held in a confidential balance. Requires `ConfidentialTransfer` ([XLS-96 §3.11.3](../XLS-0096-confidential-mpt/README.md#3113-flags)). |

**Terminology**:
We will call those flags `tfMPTSet*` as **capability-setting flags**.

**Note**:

- An MPT issuance flag can only be enabled by `MPTokenIssuanceSet` if the corresponding `lsif` bit is **not** set in the `MPTokenIssuance` object's `ImmutableFlags`.
- If an MPT issuance flag is already enabled, re-enabling it is valid and has no additional effect.
- A single `MPTokenIssuanceSet` transaction may enable multiple MPT issuance flags, as long as none of them have been made immutable via `ImmutableFlags`.

#### 3.3.3. Transaction Fee

**Fee Structure:** Standard

The base transaction fee for this transaction follows the standard XRP Ledger fee model (reference base fee of 10 drops, subject to standard load scaling). No additional fee multipliers or special fee structures apply.

#### 3.3.4. Failure Conditions

These conditions are added to the `MPTokenIssuanceSet` failure conditions of [XLS-33](../XLS-0033-multi-purpose-tokens/README.md#354-failure-conditions). [XLS-96 §3.11.5](../XLS-0096-confidential-mpt/README.md#3115-failure-conditions) adds the checks for `IssuerEncryptionKey`, `AuditorEncryptionKey` and `ConfidentialOutstandingAmount`. [XLS-90 §3.3.3](../XLS-0090-multi-purpose-token-domain/README.md#333-failure-conditions) adds the checks for `DomainID`.

Conditions 1 and 2 are checked after [XLS-33 §3.5.4.1](../XLS-0033-multi-purpose-tokens/README.md#3541-data-verification) conditions 1 and 2, and before XLS-33 condition 3. Condition 3 is XLS-33 §3.5.4.1 condition 5. Conditions 10 to 12 are [XLS-33 §3.5.4.2](../XLS-0033-multi-purpose-tokens/README.md#3542-protocol-level-failures) conditions 1 to 3. The XLS-33 `Holder` checks (§3.5.4.2 conditions 4 and 5) and the [XLS-90 §3.3.3](../XLS-0090-multi-purpose-token-domain/README.md#333-failure-conditions) `DomainID` checks come after condition 12. The XLS-33 `Holder` checks do not apply to a transaction that changes a field or flag of this specification, because condition 4 rejects `Holder` in such a transaction. The [XLS-96 §3.11.5](../XLS-0096-confidential-mpt/README.md#3115-failure-conditions) encryption key checks come between conditions 17 and 18, and its other checks come after condition 18.

##### 3.3.4.1. Data Verification

1. A capability-setting flag, `MPTokenMetadata`, `TransferFee`, or `ImmutableFlags` is present, and the `DynamicMPT` amendment is not enabled. (`temDISABLED`)
2. `tfMPTSetCanHoldConfidentialBalance` is set, or `ImmutableFlags` contains `tifMPTCanHoldConfidentialBalance`, and the `ConfidentialTransfer` amendment is not enabled. (`temDISABLED`)
3. `Flags` is `0` and the transaction has no other field that makes a change. (`temMALFORMED`) The `SingleAssetVault` and `ConfidentialTransfer` amendments also turn on this check ([XLS-33 §3.5.4.1](../XLS-0033-multi-purpose-tokens/README.md#3541-data-verification) condition 5, [XLS-33.4 §3.1.1](../XLS-0033-multi-purpose-tokens/33.4-single-asset-vault/README.md#311-failure-conditions)).
4. `Holder` is present together with a capability-setting flag, `MPTokenMetadata`, `TransferFee`, or `ImmutableFlags`. (`temMALFORMED`)
5. `tfMPTLock` or `tfMPTUnlock` is set together with a capability-setting flag, `MPTokenMetadata`, `TransferFee`, or `ImmutableFlags`. (`temMALFORMED`)
6. `TransferFee` is greater than 50000. (`temBAD_TRANSFER_FEE`)
7. `TransferFee` is not `0` and `tfMPTSetCanHoldConfidentialBalance` is set. (`temBAD_TRANSFER_FEE`)
8. `MPTokenMetadata` is longer than 1024 bytes. (`temMALFORMED`)
9. `ImmutableFlags` is `0`, or contains a bit not defined. (`temINVALID_FLAG`)

##### 3.3.4.2. Protocol-Level Failures

10. `MPTokenIssuance` object doesn't exist for the provided `MPTokenIssuanceID`. (`tecOBJECT_NOT_FOUND`)
11. The `MPTokenIssuance` does not have `lsfMPTCanLock`, and `tfMPTLock` or `tfMPTUnlock` is set. (`tecNO_PERMISSION`) Under `MPTokensV1` alone, the transaction fails for every change to such an issuance. With `DynamicMPT` (or `SingleAssetVault`), it fails only for a lock or unlock, so the issuer can set `lsfMPTCanLock` with `tfMPTSetCanLock` ([XLS-33 §3.5.4.2](../XLS-0033-multi-purpose-tokens/README.md#3542-protocol-level-failures) condition 2, [XLS-33.4 §3.1.1](../XLS-0033-multi-purpose-tokens/33.4-single-asset-vault/README.md#311-failure-conditions)).
12. `MPTokenIssuance`'s issuer is not `Account`. (`tecNO_PERMISSION`)
13. A capability-setting flag is set, but the corresponding `lsif` bit is already set in `ImmutableFlags`. (`tecNO_PERMISSION`)
14. `MPTokenMetadata` is present, but `lsifMPTMetadata` is set in `ImmutableFlags`. (`tecNO_PERMISSION`)
15. A non-zero `TransferFee` is included, `lsfMPTCanTransfer` is not already set on the ledger, and this same transaction does not also enable it via `tfMPTSetCanTransfer`. (`tecNO_PERMISSION`)
16. A non-zero `TransferFee` is included, and the `MPTokenIssuance` has `lsfMPTCanHoldConfidentialBalance`. (`tecNO_PERMISSION`)
17. `TransferFee` is present, but `lsifMPTTransferFee` is set in `ImmutableFlags`. (`tecNO_PERMISSION`)
18. `tfMPTSetCanHoldConfidentialBalance` is set, and the `MPTokenIssuance` has a non-zero `TransferFee`. (`tecNO_PERMISSION`)

**Note**:

- Setting a capability-setting flag and its corresponding `tif` bit in `ImmutableFlags` in the same transaction is allowed and atomic. Only the existing ledger object's `ImmutableFlags` is checked when determining whether the capability is immutable. For example, submitting `tfMPTSetCanLock` together with `tifMPTCanLock` is allowed because `lsifMPTCanLock` is not yet set on the ledger. After the transaction, the ledger object has both `lsfMPTCanLock` and `lsifMPTCanLock` set.
- The same rule applies to `MPTokenMetadata` and `TransferFee`. Conditions 14 and 17 are also evaluated against the existing ledger object's `ImmutableFlags`, so a single transaction may update the field **and** make it immutable.

#### 3.3.5. `TransferFee` Modification Rules

The ability to modify `TransferFee` depends on two conditions:

- `lsfMPTCanTransfer`: must already be set on the ledger, **or** be enabled by this same transaction via `tfMPTSetCanTransfer`, in order to set a non-zero `TransferFee`.
- `lsifMPTTransferFee`: must **not** be set in `ImmutableFlags`, in order to modify `TransferFee` at all (zero or non-zero).

The rules break down as follows:

**Case 1**: `lsfMPTCanTransfer` not set, and not being enabled by this transaction:

- Setting `TransferFee` to zero: allowed (removes the field, if present), unless `lsifMPTTransferFee` has been set (making `TransferFee` immutable).
- Setting `TransferFee` to a non-zero value: always invalid, returns `tecNO_PERMISSION`.

**Case 2**: `lsfMPTCanTransfer` already set on the ledger, **or** being enabled by this same transaction via `tfMPTSetCanTransfer`:

- Setting `TransferFee` to any value (zero or non-zero): allowed, unless `lsifMPTTransferFee` has been set (making `TransferFee` immutable).
- An exception is from XLS-96 Confidential MPT: if `lsfMPTCanHoldConfidentialBalance` is set on the ledger, a non-zero `TransferFee` fails with `tecNO_PERMISSION`. If the same transaction sets `tfMPTSetCanHoldConfidentialBalance`, a non-zero `TransferFee` fails with `temBAD_TRANSFER_FEE`. (See [3.4.5. Transfer Fee Compatibility](https://github.com/XRPLF/XRPL-Standards/blob/master/XLS-0096-confidential-mpt/README.md#345-transfer-fee-compatibility))

**Note**:

- enabling `lsfMPTCanTransfer` and setting a non-zero `TransferFee` **in the same transaction** is supported — there is no requirement to submit two separate transactions.

#### 3.3.6. State Changes

If the transaction succeeds:

1. Each MPT issuance flag set via `Flags` is enabled on the `MPTokenIssuance` object. A flag that is already enabled stays enabled.
2. Each bit set via `ImmutableFlags` is added to the `MPTokenIssuance` object's existing `ImmutableFlags` value; existing bits are never cleared.
3. `TransferFee` is replaced with the provided value, or removed if zero is provided.
4. `MPTokenMetadata` is replaced with the provided value, or removed if an empty value is provided.

[Failure Conditions](#334-failure-conditions) 13, 14 and 17 reject a change to a field or flag whose `ImmutableFlags` bit is already set, so a successful transaction never changes it.

#### 3.3.7. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Flags": 64,
  "TransferFee": 200
}
```

`Flags` 64 is `tfMPTSetCanTransfer`.

### 3.4. Examples

#### 3.4.1. Example 1: Metadata mutable by default, then made immutable

##### 3.4.1.1. `MPTokenIssuanceCreate` Transaction

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "MPTokenMetadata": "464F4F"
}
```

- No `ImmutableFlags` is set, so `MPTokenMetadata` remains mutable by default.

##### 3.4.1.2. `MPTokenIssuanceSet` Transaction

**Sample 1** (successful):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "MPTokenMetadata": "575C5C"
}
```

- `MPTokenMetadata` was never made immutable, so this updates the metadata from `464F4F` to `575C5C`.

**Sample 2** (successful): Alice now decides to make the metadata immutable at its current value.

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "ImmutableFlags": 65536
}
```

`ImmutableFlags` 65536 is `tifMPTMetadata`.

- `MPTokenMetadata` (currently `575C5C`) is now permanently immutable.

**Sample 3** (rejected):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "MPTokenMetadata": "AABBCC"
}
```

- Rejected with `tecNO_PERMISSION`, because `lsifMPTMetadata` is now set in `ImmutableFlags`.

#### 3.4.2. Example 2: Making a capability immutable at creation

##### 3.4.2.1. `MPTokenIssuanceCreate` Transaction

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "ImmutableFlags": 4
}
```

`ImmutableFlags` 4 is `tifMPTRequireAuth`.

- `tifMPTRequireAuth` is set, permanently preventing `lsfMPTRequireAuth` from ever being set. All other MPT issuance flags remain mutable by default.

##### 3.4.2.2. `MPTokenIssuanceSet` Transaction

**Sample 1** (successful):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Flags": 48
}
```

`Flags` 48 is `tfMPTSetCanEscrow` and `tfMPTSetCanTrade`.

- `lsfMPTCanEscrow` and `lsfMPTCanTrade` were never made immutable, so both are set by this transaction.

**Sample 2** (rejected):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Flags": 8
}
```

`Flags` 8 is `tfMPTSetRequireAuth`.

- Rejected with `tecNO_PERMISSION`, because `tifMPTRequireAuth` was set at creation, permanently preventing `lsfMPTRequireAuth` from being set.

#### 3.4.3. Example 3: `TransferFee` and `lsfMPTCanTransfer`

##### 3.4.3.1. `MPTokenIssuanceCreate` Transaction

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "AssetScale": 2,
  "MaximumAmount": "100000000",
  "Flags": 2
}
```

`Flags` 2 is `tfMPTCanLock`.

- `tfMPTCanTransfer` is not set, so a non-zero `TransferFee` **MUST NOT** be present.
- No `ImmutableFlags` is set, so `TransferFee` and all MPT issuance flags remain mutable by default.

##### 3.4.3.2. `MPTokenIssuanceSet` Transactions

**Sample 1** (rejected):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "TransferFee": 200
}
```

- Rejected with `tecNO_PERMISSION`: a non-zero `TransferFee` cannot be set unless `lsfMPTCanTransfer` is already set, or is being enabled by this same transaction.

**Sample 2** (successful): enabling `lsfMPTCanTransfer` and setting a non-zero `TransferFee` together.

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "Flags": 64,
  "TransferFee": 200
}
```

`Flags` 64 is `tfMPTSetCanTransfer`.

- Both effects apply atomically: `lsfMPTCanTransfer` is enabled, and `TransferFee` is set to 200 in the same transaction.

**Sample 3** (successful): Alice now permanently makes the transfer fee immutable at its current value.

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "ImmutableFlags": 131072
}
```

`ImmutableFlags` 131072 is `tifMPTTransferFee`.

- `TransferFee` (currently 200) can no longer be changed.

**Sample 4** (rejected):

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rwaYngyMnjWrWcLw3A9kzmLLQnjNAkAzvk",
  "Fee": "10",
  "MPTokenIssuanceID": "000004C463C52827307480341125DA0577DEFC38405B0E3E",
  "TransferFee": 0
}
```

- Rejected with `tecNO_PERMISSION`: `lsifMPTTransferFee` is now set in `ImmutableFlags`, so `TransferFee` can no longer be modified, even to remove it.

## 4. Rationale

Dynamic MPT gives issuers control over which parts of their token issuance can evolve after creation, while defaulting to maximum flexibility: `MPTokenMetadata`, `TransferFee`, and MPT issuance flags are mutable unless the issuer takes explicit action to make them immutable. This "mutable by default, immutable on demand" design lets issuers respond to changing business needs — adjusting metadata, tuning a transfer fee, or enabling a capability that wasn't needed at launch — without requiring every possible future need to be anticipated and pre-declared at issuance time.

Making fields or flags immutable via `ImmutableFlags` is available both at creation and at any later point via `MPTokenIssuanceSet`, letting issuers progressively make firmer commitments as their token's design stabilizes — for example, making metadata immutable once its final content is set, while leaving other fields open for longer.

MPT issuance flag mutability remains intentionally one-way: once enabled via `MPTokenIssuanceSet`, a flag cannot be disabled. This preserves the issuer's ability to opt into additional issuance behavior without ever retracting behavior that holders, integrations, or compliance workflows may have relied on. For example, if an issuer could clear a flag, tokens already held in an AMM or a Vault could suddenly become ineligible for transfer. Making a flag immutable via `ImmutableFlags` (whether before or after it is enabled) makes that one-way guarantee permanent and auditable on-ledger.

## 5. Security Considerations

Only the issuer of the `MPTokenIssuance` can use `MPTokenIssuanceSet` to modify `MPTokenMetadata` or `TransferFee`, enable MPT issuance flags, or set `ImmutableFlags`. The `MPTokenIssuanceLock` and `MPTokenIssuanceUnlock` granular permissions do not allow these fields or flags. A delegate can submit such a transaction for the issuer only with permission for the whole `MPTokenIssuanceSet` transaction type. Otherwise the transaction fails with `terNO_DELEGATE_PERMISSION`.

`ImmutableFlags` bits are monotonic: once set, a bit is never cleared by any transaction, so a field or flag that has been made immutable remains immutable for the life of the issuance, regardless of who submits subsequent `MPTokenIssuanceSet` transactions.

MPT issuance flags are one-way and cannot be disabled through `MPTokenIssuanceSet` after being enabled, whether or not the corresponding `ImmutableFlags` bit is also set. Enabling a flag and immediately making it immutable via `ImmutableFlags` in the same transaction is supported and introduces no additional risk: the flag was already permanent once enabled, so making it immutable merely records that fact rather than changing what is achievable.

## Appendix A: Changelog

- [XLS-94.1](./94.1-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. Invariant that no transaction clears a flag of an existing `MPTokenIssuance`, other than `lsfMPTLocked`.
