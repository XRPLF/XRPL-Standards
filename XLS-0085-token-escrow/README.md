<pre>
  xls: 85
  title: Token-Enabled Escrows
  description: Enhancement to existing Escrow functionality to support both Trustline-based tokens (IOUs) and Multi-Purpose Tokens (MPTs)
  implementation: https://github.com/XRPLF/rippled/pull/5185
  author: Denis Angell (@dangell7)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  requires: XLS-33
  created: 2024-11-07
  updated: 2026-12-07
</pre>

# Token-Enabled Escrows

> This proposal, XLS-85, replaces [XLS-34](../XLS-0034-paychan-escrow-for-tokens/README.md) and draws inspiration from https://github.com/XRPLF/XRPL-Standards/discussions/133.

## 1. Abstract

The proposed `TokenEscrow` amendment to the XRP Ledger (XRPL) protocol enhances the existing `Escrow` functionality by enabling support for both Trustline-based tokens (IOUs) and Multi-Purpose Tokens (MPTs). This amendment introduces changes to ledger objects, transactions, and transaction processing logic to allow escrows to use IOU tokens and MPTs, while respecting issuer controls and maintaining ledger integrity.

### 1.1. Amendments

- `TokenEscrow` (`featureTokenEscrow`): the original amendment. It lets `EscrowCreate` lock an IOU or MPT amount, and it adds the `asfAllowTrustLineLocking` `AccountSet` flag. That behavior is the parent of the patches below. The MPT part of this amendment is also listed in [XLS-33.1](../XLS-0033-multi-purpose-tokens/33.1-token-escrow/README.md).
- `fixTokenEscrowV1`, as described in [XLS-85.1](./85.1-fix-token-escrow-v1/README.md):
  - when an MPT escrow finishes with a transfer fee, releases the full escrowed amount from `LockedAmount` and removes the fee from `OutstandingAmount`
- `fixCleanup3_1_3`, as described in [XLS-85.2](./85.2-fix-cleanup-3_1_3/README.md):
  - keeps an `MPToken` that has a `LockedAmount` when a transaction removes empty holdings, and stops the `LockedAmount` invariant from hiding other escrow invariant failures
- `fixCleanup3_2_0`, as described in [XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md):
  - lets `EscrowCancel` create the source's trust line again (the reserve check reads the source's `AccountRoot`, not the `Escrow`), makes an MPT `EscrowCreate` need the `MPTokensV1` amendment, and applies the underlying asset's transfer check to an escrow of vault shares
- `Sponsor`, as described in [XLS-85.4](./85.4-sponsor/README.md):
  - lets a sponsor pay the reserve of an `Escrow` and of the trust line or `MPToken` that `EscrowFinish` or `EscrowCancel` creates ([XLS-68 §3.6.4.2](../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes))
- `fixCleanup3_4_0`, as described in [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md):
  - releases the escrow's owner reserve before `EscrowFinish` and `EscrowCancel` create a trust line or `MPToken`, and rounds the MPT amount delivered with a transfer fee down
- `fixCleanup3_5_0`, as described in [XLS-85.6](./85.6-fix-cleanup-3_5_0/README.md):
  - when `fixCleanup3_4_0` is not enabled, computes the MPT transfer fee of an `EscrowFinish` without the overflow that fails a finish of a large amount
- `SmartEscrow` (`Supported::No`, not enabled on any network), as described in [XLS-85.7](./85.7-smart-escrow/README.md) (Draft) and [XLS-100 §3.2.4](../XLS-0100-smart-escrows/README.md#324-reserves):
  - makes the owner count of an `Escrow` with a `Bytecode` more than 1, and uses that count in the reserve checks and `OwnerCount` changes of this specification
- `MPTokensV2` (`Supported::No`, not enabled on any network), as described in [XLS-85.8](./85.8-mptokens-v2/README.md) (Draft) and [XLS-82 §2.15](../XLS-0082-mpt-dex/README.md#215-invariants):
  - makes the MPT balance invariant fail the transaction on a violation, and computes the MPT transfer fee of an `EscrowFinish` in `Number` arithmetic

`SingleAssetVault` ([XLS-65 §3.1.10.2.2](../XLS-0065-single-asset-vault/README.md#311022-flags)) adds vault shares, which are MPTs with `lsfMPTCanEscrow` set. For a vault share, the MPT authorization and lock checks of this specification also check the underlying asset of the vault (§2.5.3.2, §2.6.3.2). `SingleAssetVault` and `LendingProtocol` also make the MPT issuance invariant check `EscrowFinish` (§2.2.6).

## 2. Specification

This amendment extends the functionality of escrows to support both IOUs and MPTs, accounting for the specific behaviors and constraints associated with each token type. [Appendix A](#appendix-a-overview-of-token-types) gives an overview of the two token types.

### 2.1. Ledger Entry: `Escrow`

#### 2.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 2.1.2. Fields

The `Escrow` ledger object is updated as follows:

| Field Name     | Constant | Required    | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                     |
| -------------- | -------- | ----------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Amount`       | Yes      | Yes         | AMOUNT        | N/A           | The amount to be delivered by the held payment. Can represent XRP, an IOU token, or an MPT. Must always be a positive value. JSON type: object or string.                                                                                                                                       |
| `TransferRate` | Yes      | Conditional | UINT32        | N/A           | The transfer rate of the token when the escrow was created: the issuer's `TransferRate` for an IOU, or `1,000,000,000 + 10,000 × TransferFee` for an MPT. Present only for an IOU or MPT escrow whose rate at creation is not `1,000,000,000` (no fee). Absent means no fee. JSON type: number. |
| `IssuerNode`   | Yes      | Conditional | UINT64        | N/A           | The page of the issuer's owner directory that lists the `Escrow`. Present only for an IOU escrow when the issuer is not the destination. An MPT escrow does not have this field. JSON type: string.                                                                                             |

#### 2.1.3. Ownership

The `Escrow` is in the owner directory of the source account, and of the destination account if the destination is not the source. An IOU escrow is also in the owner directory of the issuer if the issuer is not the destination (`IssuerNode`). An MPT escrow has no `IssuerNode`: it is in the issuer's owner directory only if the issuer is the destination. `LockedAmount` on the `MPTokenIssuance` records the locked total.

#### 2.1.4. Reserves

The reserves of this ledger entry do not change. The `Escrow` counts as one owner entry of the source account. Under `Sponsor`, see [XLS-85.4](./85.4-sponsor/README.md).

#### 2.1.5. Deletion

`EscrowFinish` and `EscrowCancel` delete the `Escrow` and remove it from each owner directory that lists it, including the issuer's directory if `IssuerNode` is present. An account whose owner directory lists an `Escrow` (the source, the destination, or the issuer of an IOU escrow) cannot be deleted. `AccountDelete` fails with `tecHAS_OBLIGATIONS`.

#### 2.1.6. Invariants

The `NoZeroEscrow` invariant checks items 1 to 4 for each `Escrow` that the transaction changes, before and after the transaction. The `XRPNotCreated` invariant checks item 5. No amendment gates these checks.

1. `Escrow.Amount > 0`.
2. For an XRP `Escrow`, `Escrow.Amount` is less than the initial XRP supply.
3. For an IOU `Escrow`, `Escrow.Amount` does not use the bad currency code.
4. For an MPT `Escrow`, `Escrow.Amount <= 0x7FFFFFFFFFFFFFFF`.
5. Only an XRP `Escrow` counts in the XRP total. The `Amount` of an IOU or MPT `Escrow` is not XRP.

#### 2.1.7. RPC Name

The RPC name of this ledger entry does not change.

The `gateway_balances` RPC adds a `locked` object to its response. For each currency, it gives the total `Amount` of the IOU escrows in the issuer's owner directory. It does not include MPT escrows.

#### 2.1.8. Example JSON

An IOU escrow with a 1% transfer rate, in which the issuer is neither the source nor the destination:

```json
{
  "LedgerEntryType": "Escrow",
  "Account": "rQL4U8K5UPKsiZLsAk9189jPnW6eGtAsJS",
  "Destination": "rsCBk7GHR1xmuPYjWnpfwkuvjYj4d1Uv2G",
  "Amount": {
    "currency": "USD",
    "issuer": "rhy4DLjZTi8EzFJxtV69DunDL6tHqRU8g7",
    "value": "1000"
  },
  "TransferRate": 1010000000,
  "FinishAfter": 815000000,
  "CancelAfter": 815086400,
  "Flags": 0,
  "OwnerNode": "0",
  "DestinationNode": "0",
  "IssuerNode": "0",
  "PreviousTxnID": "C0B2B7B0E8B5E8A6F3C3E1D4A5B6C7D8E9F0A1B2C3D4E5F60718293A4B5C6D7E",
  "PreviousTxnLgrSeq": 12345678
}
```

### 2.2. Ledger Entry: `MPToken`

#### 2.2.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 2.2.2. Fields

The `MPToken` ledger object is updated as follows:

| Field Name     | Constant | Required    | Internal Type | Default Value | Description                                                                                                                         |
| -------------- | -------- | ----------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `LockedAmount` | No       | Conditional | UINT64        | 0             | The total amount of this MPT that this holder has in escrows. The field is absent when the total is 0. JSON type: string (base 10). |

#### 2.2.3. Ownership

The ownership of this ledger entry does not change.

#### 2.2.4. Reserves

The reserves of this ledger entry do not change.

#### 2.2.5. Deletion

An `MPToken` with a non-zero `LockedAmount` cannot be deleted with `MPTokenAuthorize` and `tfMPTUnauthorize`. The transaction fails with `tecHAS_OBLIGATIONS`. `AMMDelete` also does not delete an AMM's `MPToken` that has a non-zero `LockedAmount` (`tecINTERNAL`).

- `TokenEscrow`: a transaction that removes an empty holding as a side effect (for example, the vault share `MPToken` after a full `VaultWithdraw`) checks only `MPTAmount`. It can delete an `MPToken` that has a non-zero `LockedAmount`.
- `fixCleanup3_1_3`: see [XLS-85.2](./85.2-fix-cleanup-3_1_3/README.md).

#### 2.2.6. Invariants

1. `MPToken.MPTAmount` and `MPToken.LockedAmount` are each between 0 and `0x7FFFFFFFFFFFFFFF`. The `NoZeroEscrow` invariant checks this for each `MPToken` that the transaction changes, and fails the transaction (`tecINVARIANT_FAILED`).
2. For each MPT, the change in `OutstandingAmount` is equal to the sum of the changes in `MPTAmount` and `LockedAmount` of all `MPToken` entries for that MPT ([XLS-33.1 §3.2.3](../XLS-0033-multi-purpose-tokens/33.1-token-escrow/README.md#323-invariants)). The `ValidMPTBalanceChanges` invariant checks this. Under `TokenEscrow`, a violation is only logged, and the invariant checks only successful transactions. Under `fixCleanup3_4_0`, see [XLS-33.7](../XLS-0033-multi-purpose-tokens/33.7-fix-cleanup-3_4_0/README.md).
3. When `SingleAssetVault` or `LendingProtocol` is enabled, the `ValidMPTIssuance` invariant fails a successful `EscrowFinish` that creates or deletes an `MPTokenIssuance`, creates an `MPToken` for the issuer of its MPT, or (under `LendingProtocol`) creates and deletes more than one `MPToken` in total. Before them, it does not check `EscrowFinish`.
4. The `ValidMPTIssuance` invariant fails any successful `EscrowCreate` or `EscrowCancel` that creates or deletes an `MPToken` or `MPTokenIssuance`. No amendment gates this check. The transactor checks of §2.7.3.2 already stop an `EscrowCancel` that would create an `MPToken`, so no invariant checker tests that case.

The `ValidMPTTransfer` invariant does not see an escrow as a transfer between holders, because `EscrowCreate` changes only the source's `MPTAmount` and `EscrowFinish` changes only the destination's `MPTAmount`.

#### 2.2.7. RPC Name

The RPC name of this ledger entry does not change.

#### 2.2.8. Example JSON

```json
{
  "LedgerEntryType": "MPToken",
  "Account": "rQL4U8K5UPKsiZLsAk9189jPnW6eGtAsJS",
  "MPTokenIssuanceID": "00000004A407AF5856CCF3C42619DAA925813FC955C72983",
  "MPTAmount": "9000",
  "LockedAmount": "1000",
  "Flags": 0,
  "OwnerNode": "0",
  "PreviousTxnID": "C0B2B7B0E8B5E8A6F3C3E1D4A5B6C7D8E9F0A1B2C3D4E5F60718293A4B5C6D7E",
  "PreviousTxnLgrSeq": 12345678
}
```

### 2.3. Ledger Entry: `MPTokenIssuance`

#### 2.3.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 2.3.2. Fields

The `MPTokenIssuance` ledger object is updated as follows:

| Field Name     | Constant | Required    | Internal Type | Default Value | Description                                                                                                                   |
| -------------- | -------- | ----------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `LockedAmount` | No       | Conditional | UINT64        | 0             | The total of all outstanding escrows for this issuance. The field is absent when the total is 0. JSON type: string (base 10). |

#### 2.3.3. Ownership

The ownership of this ledger entry does not change.

#### 2.3.4. Reserves

The reserves of this ledger entry do not change.

#### 2.3.5. Deletion

An `MPTokenIssuance` with a non-zero `LockedAmount` cannot be deleted. `MPTokenIssuanceDestroy` fails with `tecHAS_OBLIGATIONS`.

#### 2.3.6. Invariants

The `NoZeroEscrow` invariant checks items 1 and 2 for each `MPTokenIssuance` that the transaction changes, and fails the transaction (`tecINVARIANT_FAILED`).

1. `MPTokenIssuance.OutstandingAmount` and `MPTokenIssuance.LockedAmount` are each between 0 and `0x7FFFFFFFFFFFFFFF`.
2. `MPTokenIssuance.LockedAmount <= MPTokenIssuance.OutstandingAmount`. Under `fixCleanup3_1_3`, see [XLS-85.2](./85.2-fix-cleanup-3_1_3/README.md).

#### 2.3.7. RPC Name

The RPC name of this ledger entry does not change.

#### 2.3.8. Example JSON

```json
{
  "LedgerEntryType": "MPTokenIssuance",
  "Issuer": "rExKpRKXNz25UAjbckCRtQsJFcSfjL9Er3",
  "Sequence": 4,
  "OutstandingAmount": "20000",
  "LockedAmount": "1000",
  "TransferFee": 100,
  "Flags": 40,
  "OwnerNode": "0",
  "PreviousTxnID": "C0B2B7B0E8B5E8A6F3C3E1D4A5B6C7D8E9F0A1B2C3D4E5F60718293A4B5C6D7E",
  "PreviousTxnLgrSeq": 12345678
}
```

### 2.4. Ledger Entry: `AccountRoot`

#### 2.4.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 2.4.2. Fields

The fields of this ledger entry do not change.

#### 2.4.3. Flags

This proposal introduces 1 additional flag for the `Flags` field of `AccountRoot`:

| Flag Name                  | Flag Value   | Description                                                                                                                            |
| -------------------------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfAllowTrustLineLocking` | `0x40000000` | Allow trust line tokens (IOUs) issued by this account to be held in escrow. Set with the `asfAllowTrustLineLocking` `AccountSet` flag. |

The `account_info` RPC reports this flag as `allowTrustLineLocking` in `account_flags` when the `TokenEscrow` amendment is enabled.

#### 2.4.4. Ownership

The ownership of this ledger entry does not change.

#### 2.4.5. Reserves

The reserves of this ledger entry do not change.

#### 2.4.6. Deletion

The deletion rules of this ledger entry do not change.

#### 2.4.7. Invariants

The invariants of this ledger entry do not change.

#### 2.4.8. RPC Name

The RPC name of this ledger entry does not change.

#### 2.4.9. Example JSON

The JSON format of this ledger entry does not change.

### 2.5. Transaction: `EscrowCreate`

#### 2.5.1. Fields

The `EscrowCreate` transaction is modified as follows:

| Field Name | Required | JSON Type        | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ---------- | -------- | ---------------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Amount`   | Yes      | object or string | AMOUNT        | N/A           | The amount to deduct from the sender's balance and set aside in escrow. Once escrowed, this amount can either go to the Destination address (after any `Finish` times/conditions) or returned to the sender (after any cancellation times/conditions). Can represent [XRP, in drops](https://xrpl.org/docs/references/protocol/data-types/basic-data-types#specifying-currency-amounts), an [IOU](https://xrpl.org/docs/concepts/tokens/fungible-tokens#fungible-tokens) token, or an [MPT](https://xrpl.org/docs/concepts/tokens/fungible-tokens/multi-purpose-tokens). Must always be a positive value. |

#### 2.5.2. Transaction Fee

The fee for this transaction does not change.

#### 2.5.3. Failure Conditions

##### 2.5.3.1. Data Verification

1. `Amount` is not XRP and the `TokenEscrow` amendment is not enabled (`temBAD_AMOUNT`).
2. `Amount` is an IOU and is 0 or negative (`temBAD_AMOUNT`).
3. `Amount` is an IOU with the bad currency code (`temBAD_CURRENCY`).
4. `Amount` is an MPT and the `MPTokensV1` amendment is not enabled (`temDISABLED`). Under `fixCleanup3_2_0`, see [XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md).
5. `Amount` is an MPT and is 0, negative, or more than `0x7FFFFFFFFFFFFFFF` (`temBAD_AMOUNT`).

The checks of `CancelAfter`, `FinishAfter` and `Condition` do not change.

##### 2.5.3.2. Protocol-Level Failures

These checks apply to an IOU or MPT `Amount`, after the destination account check (`tecNO_DST`) and the pseudo-account destination check (`tecNO_PERMISSION`), in this order.

**IOU tokens:**

1. **Issuer is the Source:** The source account is the issuer of the token (`tecNO_PERMISSION`).
2. **Issuer Does Not Exist:** The issuer account does not exist (`tecNO_ISSUER`).
3. **Issuer Does Not Allow Token Escrow:** The issuer's account does not have the `lsfAllowTrustLineLocking` flag set. This flag must be set by the token issuer account before any escrows can be created with their IOUs (`tecNO_PERMISSION`).
4. **Source Lacks Trustline:** The source does not have a trust line with the issuer (`tecNO_LINE`).
5. **Source Owes the Issuer:** The trust line balance shows that the issuer holds the source's IOU, not the reverse (`tecNO_PERMISSION`).
6. **Source Account Not Authorized to Hold Token:** The issuer has `lsfRequireAuth` set and the source's trust line is not authorized (`tecNO_AUTH`).
7. **Destination Account Not Authorized to Hold Token:** The issuer has `lsfRequireAuth` set and the destination does not have a trust line with the issuer (`tecNO_LINE`), or has one that is not authorized (`tecNO_AUTH`). If the issuer is the destination, this check does not apply.
8. **Source Account is Frozen:** The issuer has a global freeze, or the issuer has frozen the source's trust line (`tecFROZEN`).
9. **Destination Account is Frozen:** The issuer has a global freeze, or the issuer has frozen the destination's trust line (`tecFROZEN`).
10. **Insufficient Spendable Balance:** The source's balance is 0 or less, or less than `Amount` (`tecINSUFFICIENT_FUNDS`).
11. **Precision Loss:** `Amount` cannot be added to the source's balance without loss of precision (`tecPRECISION_LOSS`).

**MPTs:**

1. **Issuer is the Source:** The source account is the issuer of the token (`tecNO_PERMISSION`).
2. **Issuance Does Not Exist:** The `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`).
3. **Issuer Does Not Allow Token Escrow:** The `MPTokenIssuance` of the token being escrowed lacks the `lsfMPTCanEscrow` flag (`tecNO_PERMISSION`).
4. **Source Account's Token Holding Issues:** The source does not hold the MPT (`tecOBJECT_NOT_FOUND`).
5. **Source Account Not Authorized to Hold Token:** The issuance has `lsfMPTRequireAuth` set and the source's `MPToken` is not authorized (`tecNO_AUTH`). If the issuance has a `DomainID`, an account with valid credentials for that domain is authorized ([XLS-90 §3](../XLS-0090-multi-purpose-token-domain/README.md#3-specification)).
6. **Destination Account Not Authorized to Hold Token:** The issuance has `lsfMPTRequireAuth` set and the destination does not have an authorized `MPToken` (`tecNO_AUTH`). If the issuance has a `DomainID`, an account with valid credentials for that domain is authorized ([XLS-90 §3](../XLS-0090-multi-purpose-token-domain/README.md#3-specification)). An account that is not authorized and has no `MPToken` gets the code of the domain check (`tecNO_AUTH`, `tecEXPIRED` or `tecOBJECT_NOT_FOUND`). If the issuance has `lsfMPTRequireAuth` clear, the destination does not need an `MPToken`. If the issuer is the destination, this check does not apply.
7. **Source Account is Locked:** The issuance is locked, or the source's `MPToken` is locked (`tecLOCKED`).
8. **Destination Account is Locked:** The issuance is locked, or the destination's `MPToken` is locked (`tecLOCKED`).
9. **Issuer Does Not Allow Token Transfer:** The `MPTokenIssuance` lacks the `lsfMPTCanTransfer` flag, unless the destination of the escrow is the issuer of the MPT (`tecNO_AUTH`). Under `fixCleanup3_2_0`, see [XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md).
10. **Insufficient Spendable Balance:** The source's `MPTAmount` is 0, or less than `Amount` (`tecINSUFFICIENT_FUNDS`).

For vault shares under `SingleAssetVault`, MPT checks 5 and 6 also apply the authorization rule of the vault's underlying asset to the account, and checks 7 and 8 also fail if the underlying asset is frozen or locked for the vault pseudo-account or for the account ([XLS-65 §3.1.8](../XLS-0065-single-asset-vault/README.md#318-freezelock), [XLS-65 A.3](../XLS-0065-single-asset-vault/README.md#a3-how-can-a-depositor-transfer-shares-to-another-account)).

The source is not checked for deep freeze at creation. A deep frozen trust line is also frozen, so IOU check 8 rejects it.

The time checks (`tecNO_PERMISSION`), the reserve check (`tecINSUFFICIENT_RESERVE`) and the destination tag check (`tecDST_TAG_NEEDED`) do not change. The XRP balance check after the lock applies only to XRP escrows.

`EscrowCreate` fails with `tecDIR_FULL` if the owner directory of the source, of the destination, or (for an IOU escrow in which the issuer is not the destination) of the issuer cannot take another entry.

#### 2.5.4. State Changes

1. **Adjustment from Source to Issuer (IOU Tokens):** The escrow `Amount` is deducted from the source's trustline balance. The issuer's `TransferRate` is not charged. As in a `Payment` to the issuer, if the source's balance becomes 0 and the source's side of the trust line is in its default state, the source's reserve for the line is released (`OwnerCount` decreases by 1), and the line is deleted if the issuer's side is also in its default state.
2. **Adjustment from Source to Issuer (MPTs):** The escrow `Amount` is deducted from the source's MPT balance. The `OutstandingAmount` of the MPT issuance remains unchanged. The `LockedAmount` is increased on both the source's MPT and the MPT issuance.
3. **Escrow Object Creation:** The `Escrow` ledger object includes:
   - `Amount`: Tokens held in escrow.
   - `TransferRate`: the token's transfer rate at creation, if it is not `1,000,000,000`: the issuer's `TransferRate` (IOUs), or `1,000,000,000 + 10,000 × TransferFee` (MPTs).
   - `IssuerNode`: the issuer's owner directory page, for an IOU escrow when the issuer is not the destination.
4. **Owner Directories:** The `Escrow` is added to the source's owner directory, to the destination's owner directory if the destination is not the source, and, for an IOU escrow, to the issuer's owner directory if the issuer is not the destination.
5. **Owner Count:** The source's `OwnerCount` increases by 1 for the `Escrow`.

#### 2.5.5. Example JSON

```json
{
  "TransactionType": "EscrowCreate",
  "Account": "rQL4U8K5UPKsiZLsAk9189jPnW6eGtAsJS",
  "Destination": "rsCBk7GHR1xmuPYjWnpfwkuvjYj4d1Uv2G",
  "Amount": {
    "mpt_issuance_id": "00000004A407AF5856CCF3C42619DAA925813FC955C72983",
    "value": "1000"
  },
  "FinishAfter": 815000000,
  "CancelAfter": 815086400,
  "Fee": "12",
  "Sequence": 7
}
```

### 2.6. Transaction: `EscrowFinish`

#### 2.6.1. Fields

The fields of this transaction do not change.

#### 2.6.2. Transaction Fee

The fee for this transaction does not change.

#### 2.6.3. Failure Conditions

##### 2.6.3.1. Data Verification

The data verification checks of this transaction do not change.

##### 2.6.3.2. Protocol-Level Failures

When the `TokenEscrow` amendment is enabled, a missing `Escrow` fails in preclaim with `tecNO_TARGET`, for all escrows. Before it, the check is in apply. The checks below apply to an IOU or MPT escrow. Checks 1 to 3 run before the time and condition checks; checks 4 to 8 run after them.

1. **Destination Not Authorized to Hold Token (IOU Tokens):** The issuer has `lsfRequireAuth` set and the destination does not have a trust line (`tecNO_LINE`), or has one that is not authorized (`tecNO_AUTH`).
2. **Destination Not Authorized to Hold Token (MPTs):** The issuance does not exist (`tecOBJECT_NOT_FOUND`), or it has `lsfMPTRequireAuth` set and the destination does not have an authorized `MPToken` (`tecNO_AUTH`). If the issuance has a `DomainID`, an account with valid credentials for that domain is authorized ([XLS-90 §3](../XLS-0090-multi-purpose-token-domain/README.md#3-specification)).
3. **Destination Account is Frozen or Locked:** The issuer has deep frozen the destination's trust line (IOU, `tecFROZEN`), or the issuance or the destination's `MPToken` is locked (MPT, `tecLOCKED`).
4. **Cannot Create Trust Line:** The destination submits the transaction, has no trust line, and cannot pay the reserve for a new one (`tecNO_LINE_INSUF_RESERVE`). If the destination is also the source, the reserve check counts the `Escrow` that the transaction deletes. Under `Sponsor` or `fixCleanup3_4_0`, see [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md).
5. **Cannot Create MPT Holding:** The destination submits the transaction, has no `MPToken`, and cannot pay the reserve for a new one (`tecINSUFFICIENT_RESERVE`). The reserve check counts the `Escrow` in the same way as check 4. If the destination is also the source, the new `MPToken` has no `LockedAmount` to release, and the transaction fails (`tecINTERNAL`). The source cannot delete an `MPToken` that has a `LockedAmount` except as in §2.2.5, so this case occurs only after such a deletion.
6. **Destination Lacks Trustline (IOU Tokens):** Another account submits the transaction and the destination does not have a trust line with the issuer (`tecNO_LINE`).
7. **Destination Lacks MPT Holding (MPTs):** Another account submits the transaction and the destination does not hold the MPT (`tecNO_PERMISSION`).
8. **Trust Line Limit Exceeded (IOU Tokens):** Another account submits the transaction and the delivered amount would make the destination's balance more than its trust line limit (`tecLIMIT_EXCEEDED`).

If the issuer is the destination, checks 1 to 8 do not apply.

**Global/Individual Freeze (IOU Tokens):** The transaction succeeds despite the token being globally or individually frozen.

#### 2.6.4. State Changes

1. **Auto create Trustline or MPToken:** A new trustline or MPT holding may be created during `EscrowFinish` if authorization is not required, or if the destination has valid credentials for the `DomainID` of the MPT issuance.
   1. **IOU Tokens**: If the destination has no trust line and the account submitting the transaction is the destination, then a trust line with a limit of 0 is created. `lsfNoRipple` is set on the destination's side unless the destination has `lsfDefaultRipple`. The destination's `OwnerCount` increases by 1.
   2. **MPTs**: If the destination has no `MPToken`, is not the issuer, and is the account submitting the transaction, then an `MPToken` is created. The destination's `OwnerCount` increases by 1.
2. **Adjustment from Issuer to Destination (IOU Tokens):** The delivered amount is added to the destination's trustline balance. If the issuer is the destination, no balance changes.
3. **Adjustment from Issuer to Destination (MPTs):**
   1. If the escrow sender is not the issuer of the asset but the destination is the issuer of the asset, then:
      1. The `LockedAmount` on the `MPTokenIssuance` of the asset that was held in escrow is decreased by `Amount`.
      2. The `LockedAmount` on the source's `MPToken` is decreased by `Amount`.
      3. No destination `MPToken` is changed because MPT issuers may not hold MPTokens.
      4. The `OutstandingAmount` on the `MPTokenIssuance` of the asset that was held in escrow is decreased by `Amount` (i.e., this escrow finish is a "redemption").
   2. If neither the escrow source nor destination is the issuer of the asset that was escrowed, then
      1. The `LockedAmount` on the `MPTokenIssuance` of the asset that was held in escrow is decreased by the delivered amount.
      2. The `LockedAmount` on the source's `MPToken` is decreased by the delivered amount.
      3. The `MPTAmount` on the destination's `MPToken` is increased by the delivered amount.
      4. The `OutstandingAmount` on the `MPTokenIssuance` of the asset that was held in escrow is unchanged.
      5. Under `fixTokenEscrowV1`, see [XLS-85.1](./85.1-fix-token-escrow-v1/README.md).
   3. A `LockedAmount` that becomes 0 is removed from the ledger entry.
4. **Transfer Rates and Fees:**
   1. **Locked Transfer Rate:** The rate used at settlement is the lower of the `TransferRate` stored in the `Escrow` (or no fee, if it is absent) and the current rate of the token. An issuer can lower the fee of an escrow after creation, but cannot raise it.
   2. **Fee from the Escrowed Amount:** If neither the source nor the destination is the issuer and the rate is not `1,000,000,000`, the fee is taken from the escrowed amount. The delivered amount is `Amount / (rate / 1,000,000,000)`, and the fee is `Amount` minus the delivered amount. The delivered amount is rounded up, so the fee is rounded down. The fee is not charged on top of `Amount`, as it is in a `Payment`. For an MPT under `fixCleanup3_4_0`, see [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md). For an MPT under `fixCleanup3_5_0`, see [XLS-85.6](./85.6-fix-cleanup-3_5_0/README.md).
5. **Deletion of Escrow Object:** The `Escrow` object is deleted after successful settlement. It is removed from the issuer's owner directory if `IssuerNode` is present. The source's `OwnerCount` decreases by 1 after the delivery. Under `Sponsor` or `fixCleanup3_4_0`, see [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md).

#### 2.6.5. Example JSON

The JSON format of this transaction does not change.

### 2.7. Transaction: `EscrowCancel`

#### 2.7.1. Fields

The fields of this transaction do not change.

#### 2.7.2. Transaction Fee

The fee for this transaction does not change.

#### 2.7.3. Failure Conditions

##### 2.7.3.1. Data Verification

The data verification checks of this transaction do not change.

##### 2.7.3.2. Protocol-Level Failures

When the `TokenEscrow` amendment is enabled, a missing `Escrow` fails in preclaim with `tecNO_TARGET`, for all escrows. Before it, the check is in apply. The checks below apply to an IOU or MPT escrow. Checks 1 and 2 run before the time checks; checks 3 to 7 run after them. If the issuer is the source, checks 1 and 2 do not apply. The issuer cannot be the source of an escrow (§2.5.3.2).

1. **Source Not Authorized to Hold Token (IOU Tokens):** The issuer has `lsfRequireAuth` set and the source does not have a trust line (`tecNO_LINE`), or has one that is not authorized (`tecNO_AUTH`).
2. **Source Not Authorized to Hold Token (MPTs):** The issuance does not exist (`tecOBJECT_NOT_FOUND`), or it has `lsfMPTRequireAuth` set and the source does not have an authorized `MPToken` (`tecNO_AUTH`). If the issuance has a `DomainID`, an account with valid credentials for that domain is authorized ([XLS-90 §3](../XLS-0090-multi-purpose-token-domain/README.md#3-specification)).
3. **Cannot Create Trust Line:** The source submits the transaction and has no trust line. The reserve check for the new trust line reads the `Escrow` entry in place of the source's `AccountRoot`, and fails (`tefINTERNAL`). Under `fixCleanup3_2_0`, see [XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md).
4. **Cannot Create MPT Holding:** The source submits the transaction, has no `MPToken`, and cannot pay the reserve for a new one (`tecINSUFFICIENT_RESERVE`). The reserve check counts the `Escrow` that the transaction deletes. Under `fixCleanup3_4_0`, see [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md). Before `fixCleanup3_2_0`, the reserve check reads the `Escrow` entry in place of the source's `AccountRoot`, and fails (`tefINTERNAL`). If the reserve check passes, the new `MPToken` has no `LockedAmount` to release, and the transaction fails (`tecINTERNAL`). The source cannot delete an `MPToken` that has a `LockedAmount` except as in §2.2.5, so this case occurs only after such a deletion.
5. **Source Lacks Trustline (IOU Tokens):** Another account submits the transaction and the source does not have a trust line with the issuer (`tecNO_LINE`).
6. **Source Lacks MPT Holding (MPTs):** Another account submits the transaction and the source does not hold the MPT (`tecNO_PERMISSION`).
7. **Trust Line Limit Exceeded (IOU Tokens):** Another account submits the transaction and the escrow `Amount` would make the source's balance more than its trust line limit (`tecLIMIT_EXCEEDED`).

**Source Account is Frozen or Token is Locked:** The transaction succeeds, allowing the escrow to be canceled, in each of these cases: IOU Tokens with Deep Freeze, IOU Tokens with Global/Individual Freeze, and MPTs with Lock Conditions (Deep Freeze Equivalent).

#### 2.7.4. State Changes

1. **Auto create Trustline or MPToken:** A new trustline or MPT holding may be created during `EscrowCancel` if authorization is not required.
   1. **IOU Tokens**: Under `fixCleanup3_2_0`, if the source has no trust line and the account submitting the transaction is the source, then a trust line with a limit of 0 is created ([XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md)). Before it, the transaction fails (§2.7.3.2 check 3).
   2. **MPTs**: No `MPToken` is created. If the source has no `MPToken`, the transaction fails (§2.7.3.2 checks 4 and 6).
2. **Adjustment from Issuer to Source (IOU Tokens):** The escrow `Amount` is added to the source's trustline balance. No transfer fee applies.
3. **Adjustment from Issuer to Source (MPTs):** The escrow `Amount` is added to the source's MPT balance. The `OutstandingAmount` of the MPT issuance remains unchanged. The `LockedAmount` is decreased on both the source's MPT and the MPT issuance. No transfer fee applies.
4. **Deletion of Escrow Object:** The `Escrow` object is deleted after successful cancellation. It is removed from the issuer's owner directory if `IssuerNode` is present. The source's `OwnerCount` decreases by 1 after the return. Under `fixCleanup3_4_0`, see [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md).

#### 2.7.5. Example JSON

The JSON format of this transaction does not change.

### 2.8. Transaction: `AccountSet`

To enable IOU tokens to be held in escrow, issuers must set the `lsfAllowTrustLineLocking` flag on their account. This is done using the AccountSet transaction with the new `asfAllowTrustLineLocking` flag.

#### 2.8.1. Fields

The fields of this transaction do not change.

#### 2.8.2. Flags

The following AccountSet flag is added to enable trust line locking for escrows:

| Flag Name                  | Flag Value | Description                                                                                                                                                                                                                                            |
| -------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `asfAllowTrustLineLocking` | 17         | Allow trust line tokens (IOUs) issued by this account to be held in escrow. _(Requires the TokenEscrow amendment.)_ Any account can set it. It has an effect only on IOUs that the account issues: holders of those IOUs can create escrows with them. |

#### 2.8.3. Transaction Fee

The fee for this transaction does not change.

#### 2.8.4. Failure Conditions

The failure conditions of this transaction do not change. `asfAllowTrustLineLocking` has no flag-specific checks.

#### 2.8.5. State Changes

1. With `SetFlag` set to `asfAllowTrustLineLocking`, the `lsfAllowTrustLineLocking` flag is set on the account. The flag applies only to IOU tokens (trust line based tokens). For MPTs, the `lsfMPTCanEscrow` flag of the `MPTokenIssuance` controls escrow permission.
2. With `ClearFlag` set to `asfAllowTrustLineLocking`, the `lsfAllowTrustLineLocking` flag is cleared. Existing escrows are not changed and can still finish or be canceled.
3. If the `TokenEscrow` amendment is not enabled, `asfAllowTrustLineLocking` has no effect.

#### 2.8.6. Example JSON

To enable trust line locking for an issuer account:

```json
{
  "TransactionType": "AccountSet",
  "Account": "rhy4DLjZTi8EzFJxtV69DunDL6tHqRU8g7",
  "SetFlag": 17,
  "Fee": "12",
  "Sequence": 5
}
```

## 3. Rationale

### 3.1. Consistent Fee Application

Both IOUs and MPTs use the transfer rate or fee stored at escrow creation, ensuring predictability for the destination. If the issuer lowers the rate later, the lower rate applies, so an issuer cannot raise the fee on value that is already locked.

### 3.2. Future Considerations

1. Clawback: XLS-85 currently does not provide a direct “clawback” mechanism within an active Escrow. If your use case requires clawback, you can either finish or cancel the Escrow (as appropriate) and then perform a clawback of the funds outside of the Escrow context. In other words, once the token amount returns to the issuer or source account, the existing clawback features for IOUs or MPTs can be used on those returned funds.

2. Issuer as Source: XLS-85 currently does not allow the issuer to be the source of the Escrow. If your use case requires this functionality, you should create a new account, send the MPT or IOU to that account, and then Escrow the token.

## 4. Security Considerations

An escrow moves token value out of the holder's spendable balance, so each issuer control must also apply to escrows:

- **Opt-in.** An issuer must opt in with `lsfAllowTrustLineLocking` (IOU) or `lsfMPTCanEscrow` (MPT). Without it, holders cannot lock the issuer's tokens.
- **Authorization.** `EscrowCreate` checks the authorization of the source and the destination. `EscrowFinish` checks the destination again, and `EscrowCancel` checks the source again, because the issuer can remove authorization while the escrow is open.
- **Freeze and lock.** A frozen or locked source or destination cannot create an escrow. A deep frozen or locked destination cannot receive it. The source can cancel after `CancelAfter`, if the escrow has one; without it, a deep freeze or lock of the destination can trap the value.
- **Supply accounting.** IOU value moves to the issuer while it is in escrow. MPT value moves from `MPTAmount` to `LockedAmount` and stays in `OutstandingAmount`. The invariants in §2.2.6 and §2.3.6 make sure that the locked value is counted once, and the deletion rules in §2.2.5 and §2.3.5 make sure that the `MPToken` and `MPTokenIssuance` exist when the escrow settles.
- **Trust line spam.** Only the destination (or, for a cancel, the source) can make the transaction create its own trust line or `MPToken`. Another account cannot make a holding for it.

# Appendix

## Appendix A: Overview of Token Types

### A.1: IOU Tokens

- **Trustlines**: IOUs rely on trustlines between accounts.
- **Issuer Controls**:
  - **Require Authorization (`lsfRequireAuth`)**: Issuers may require accounts to be authorized to hold their tokens.
  - **Freeze Conditions (`lsfGlobalFreeze`, `lsfLowFreeze`/`lsfHighFreeze`, `lsfLowDeepFreeze`/`lsfHighDeepFreeze`)**: Issuers can freeze tokens, affecting their transferability.
- **Transfer Mechanics**: Transfers occur via adjustments to trustline balances.
- **Transfer Rates**: Issuers can set a `TransferRate` that affects transfers involving their tokens.

### A.2: Multi-Purpose Tokens (MPTs)

- **No Trustlines**: MPTs do not utilize trustlines.
- **Issuer Controls**:
  - **Transfer Flags (`tfMPTCanTransfer`)**: Tokens must have this flag enabled to be transferable and to participate in transactions like escrows.
  - **Require Authorization (`tfMPTRequireAuth`)**: Issuers may require authorization for accounts to hold their tokens.
  - **Lock Conditions (`lsfMPTLocked`)**: Tokens can be locked by the issuer, affecting their transferability.
- **Transfer Mechanics**: Transfers occur by moving token balances directly between accounts.
- **Transfer Fees**: Issuers can set a `TransferFee` (analogous to `TransferRate` for IOUs) that affects transfers involving their tokens.

## Appendix B: Key Differences Between IOU and MPT Escrows

| Aspect                        | IOU Tokens                                                                                                          | Multi-Purpose Tokens (MPTs)                                                                              |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| **Trustlines**                | Required between accounts and issuer                                                                                | Not used                                                                                                 |
| **Issuer Flag for Escrow**    | `lsfAllowTrustLineLocking` (account flag)                                                                           | `tfMPTCanEscrow` (token flag)                                                                            |
| **Transfer Flags**            | N/A                                                                                                                 | `tfMPTCanTransfer` must be enabled for escrow                                                            |
| **Require Auth**              | Applicable (`lsfRequireAuth`); accounts must be authorized prior to holding tokens                                  | Applicable (`tfMPTRequireAuth`); accounts must be authorized prior to holding tokens                     |
| **Destination Authorization** | Checked at creation and at settlement; cannot be granted during `EscrowFinish` if authorization required            | Checked at creation and at settlement; cannot be granted during `EscrowFinish` if authorization required |
| **Freeze/Lock Conditions**    | **Deep Freeze** prevents `EscrowFinish`, but allows `EscrowCancel`; Global/Individual Freeze allows both operations | **Lock Conditions (Deep Freeze Equivalent)** prevent `EscrowFinish`, but allow `EscrowCancel`            |
| **Transfer Rates/Fees**       | `TransferRate` stored at creation and applied during settlement                                                     | `TransferFee` stored at creation and applied during settlement                                           |
| **Outstanding Amount**        | Remains unchanged during escrow                                                                                     | Remains unchanged during escrow                                                                          |
| **Account Deletion**          | Escrows prevent account deletion                                                                                    | Escrows prevent account deletion                                                                         |

## Appendix C: Changelog

- [XLS-85.1](./85.1-fix-token-escrow-v1/README.md): `fixTokenEscrowV1`. MPT `LockedAmount` and `OutstandingAmount` accounting when an escrow finishes with a transfer fee.
- [XLS-85.2](./85.2-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. `MPToken` with a `LockedAmount` kept on empty-holding removal, and the `LockedAmount` invariant correction.
- [XLS-85.3](./85.3-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. IOU `EscrowCancel` trust line creation, the `MPTokensV1` requirement for an MPT `EscrowCreate`, and vault share transfer checks.
- [XLS-85.4](./85.4-sponsor/README.md): `Sponsor`. Sponsored reserves for escrows and for the holdings they create ([XLS-68](../XLS-0068-sponsored-fees-and-reserves/README.md)).
- [XLS-85.5](./85.5-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Escrow reserve released before the holding is created, and MPT transfer fee rounding.
- [XLS-85.6](./85.6-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. MPT transfer fee of `EscrowFinish` computed without overflow when `fixCleanup3_4_0` is not enabled.
- [XLS-85.7](./85.7-smart-escrow/README.md): `SmartEscrow` (Draft). Owner count of an `Escrow` with a `Bytecode` ([XLS-100](../XLS-0100-smart-escrows/README.md)).
- [XLS-85.8](./85.8-mptokens-v2/README.md): `MPTokensV2` (Draft). Enforced MPT balance invariant and `Number` arithmetic for the MPT transfer fee ([XLS-82](../XLS-0082-mpt-dex/README.md)).
