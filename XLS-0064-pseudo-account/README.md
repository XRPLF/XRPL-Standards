<pre>
xls: 64
title: Pseudo-Account
description: A standard for a "pseudo-account" AccountRoot object to be associated with one or more ledger entries.
author: Vytautas Vito Tumas <vtumas@ripple.com>
implementation: https://github.com/XRPLF/rippled/pull/5224; https://github.com/XRPLF/rippled/pull/5590; https://github.com/XRPLF/rippled/pull/5270
category: Amendment
status: Final
proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/191
created: 2025-03-04
updated: 2026-12-07
</pre>

# Pseudo-Account

## 1. Abstract

This document proposes a standard for a _pseudo-account_, an `AccountRoot` ledger entry that can be associated with one or more other ledger entries. A pseudo-account is designed to hold and/or issue assets on behalf of its associated entries, enabling protocol-level functionality that requires an on-ledger entity to manage funds.

## 2. Motivation

The XRP Ledger is an account-based system where assets (XRP, IOUs, etc.) can only be held by an `AccountRoot` entry. However, several advanced protocols, such as Automated Market Makers (AMMs), lending pools, and vaults, require a ledger _object_ itself to hold and manage assets.

The [XLS-30 (AMM) §3.2.6](../XLS-0030-automated-market-maker/README.md#326-pseudo-account) specification pioneered this concept by introducing a pseudo-account linked to each `AMM` instance. This allows the AMM to track its token balances and issue Liquidity Provider Tokens (`LPTokens`).

This specification formalizes and standardizes the requirements for an `AccountRoot` when it functions as a pseudo-account, ensuring a consistent and secure implementation across different protocols. It defines mandatory flags, a naming convention for linking fields, and the core invariants that any protocol using a pseudo-account must enforce.

### 2.1. Amendments

Pseudo-accounts have no amendment of their own. Each kind of pseudo-account comes with the amendment that adds its object:

| Pseudo-account field | Object       | Amendment          | Specification                                                                    |
| :------------------- | :----------- | :----------------- | :------------------------------------------------------------------------------- |
| `AMMID`              | `AMM`        | `AMM`              | [XLS-30 §3.2.6](../XLS-0030-automated-market-maker/README.md#326-pseudo-account) |
| `VaultID`            | `Vault`      | `SingleAssetVault` | [XLS-65 §3.1.7](../XLS-0065-single-asset-vault/README.md#317-pseudo-account)     |
| `LoanBrokerID`       | `LoanBroker` | `LendingProtocol`  | [XLS-66 §3.1.6](../XLS-0066-lending-protocol/README.md#316-pseudo-account)       |

Some common rules in this specification take effect only when `SingleAssetVault` or `LendingProtocol` is enabled. Each of these rules names its amendment.

These later amendments change pseudo-accounts:

- `fixCleanup3_3_0`, as described in [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md):
  - standardizes the freeze and lock checks for assets transferred into or out of pseudo-accounts.
  - refuses a pseudo-account as the subject of a `CredentialCreate` or the `Authorize` account of a `DepositPreauth`, and requires that a deleted AMM, Vault or LoanBroker takes its pseudo-account with it.
- `Sponsor`, as described in [XLS-64.2](./64.2-sponsor/README.md) and [XLS-68 §3.14.3](../XLS-0068-sponsored-fees-and-reserves/README.md#3143-pseudo-accounts):
  - a pseudo-account must not carry sponsorship fields, and must not take part in a sponsorship.
- `fixCleanup3_4_0`, as described in [XLS-64.3](./64.3-fix-cleanup-3_4_0/README.md):
  - treats a pseudo-account as authorized on an existing trust line for an issuer that requires authorization.
- `fixCleanup3_5_0`, as described in [XLS-64.4](./64.4-fix-cleanup-3_5_0/README.md):
  - limits the entries a pseudo-account may own to those of its own AMM, Vault or LoanBroker.

This amendment is not yet supported. It changes pseudo-accounts as described in a Draft patch:

- `MPTokensV2`, as described in [XLS-64.5](./64.5-mptokens-v2/README.md) and [XLS-82](../XLS-0082-mpt-dex/README.md):
  - also enables the MPT authorization exemption of §3.2.3, and makes the MPT transfer invariant fail the transaction.

Two more amendments are each one of several gates on a common rule. They have no patch of their own:

- `fixCleanup3_2_0`: one of the four amendments that make invariant 8 of §3.1.8 fail the transaction.
- `BatchV1_1` ([XLS-56 §2.2.4.2](../XLS-0056-batch/README.md#2242-protocol-level-failures)): one of the three amendments that make the signature check of §3.2.1 fail early with `tefBAD_AUTH`.

## 3. Specification

This specification defines a set of mandatory properties and fields for an `AccountRoot` ledger entry when it is used as a pseudo-account.

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Object Identifier

The address of the pseudo-account's `AccountRoot` must be derived deterministically and be difficult to predict before creation. This prevents malicious actors from front-running the creation transaction by pre-funding the address. The protocol creating the `AccountRoot` must ensure the derived address is unoccupied.

A nonce-based approach is used to generate the unique `AccountRoot` ID:

1. Initialize a nonce, $i$, to $0$. The nonce is a 16-bit unsigned integer, serialized as 2 bytes in big-endian order.
2. Compute a candidate ID: `AccountID` = `RIPEMD-160`(`SHA-256`(`SHA512-Half`($i$ || `ParentLedgerHash` || `<ObjectID>`))). `ParentLedgerHash` is the hash of the parent of the ledger in which the transaction is applied. `<ObjectID>` is the 256-bit ID of the associated ledger object.
3. Check if an `AccountRoot` with this `AccountID` already exists on the ledger.
4. If it exists, increment the nonce $i$ and repeat from step 2. At most 256 values of $i$ ($0$ to $255$) are tried.
5. If it does not exist, the computed `AccountID` is used for the new pseudo-account.

If all 256 candidates are already in use, no pseudo-account can be created. `AMMCreate` (when `SingleAssetVault` is enabled) and `VaultCreate` check this before they apply, and fail with `terADDRESS_COLLISION`. Otherwise, the transaction that creates the pseudo-account fails with `tecDUPLICATE`.

#### 3.1.2. Fields

| Field Name   | Constant | Required | Internal Type | Default Value | Description                                                                        |
| :----------- | :------: | :------: | :-----------: | :-----------: | :--------------------------------------------------------------------------------- |
| `<Object>ID` |   Yes    |   Yes    |   `HASH256`   |      N/A      | The unique identifier of the ledger object this pseudo-account is associated with. |
| `Flags`      |   Yes    |   Yes    |   `UINT32`    |      N/A      | A set of flags that must be set for a pseudo-account.                              |
| `Sequence`   |   Yes    |   Yes    |   `UINT32`    |      `0`      | The sequence number. It is `0`, except on some AMM pseudo-accounts.                |
| `RegularKey` |   Yes    |    No    |   `ACCOUNT`   |      N/A      | A regular key, which must not be set for a pseudo-account.                         |

A detailed description of these fields follows:

##### 3.1.2.1. `<Object>ID`

This field links the pseudo-account to its parent ledger object. Any protocol introducing a pseudo-account must define a new, optional field on the `AccountRoot` object to store this ID. The field name must follow this convention:

- `<Object>` is the name of the associated ledger object (e.g., `AMM`, `Vault`). Names that are acronyms should be fully capitalized (`AMMID`). Otherwise, use PascalCase (`VaultID`).
- The suffix `ID` must always be appended.

The pseudo-account fields are `AMMID`, `VaultID` and `LoanBrokerID`. An `AccountRoot` is a pseudo-account if it has at least one of these fields.

##### 3.1.2.2. `Sequence`

The `Sequence` number of a pseudo-account must not be changed. This, combined with the disabled master key, prevents the account from ever submitting a transaction on its own behalf.

- `SingleAssetVault` or `LendingProtocol`: a new pseudo-account has `Sequence` set to `0`.
- Before either amendment is enabled: a new AMM pseudo-account has `Sequence` set to the sequence number of the ledger in which it is created.

##### 3.1.2.3. `RegularKey`

A `RegularKey` must not be set on a pseudo-account.

#### 3.1.3. Flags

The following flags must be set on a pseudo-account's `AccountRoot` and must be immutable:

| Flag Name          |  Hex Value   | Description                                                                                                                                                                        |
| :----------------- | :----------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfDisableMaster` | `0x00100000` | Disables the master key pair, ensuring no entity can sign transactions directly for this account. Control is ceded entirely to protocol rules.                                     |
| `lsfDefaultRipple` | `0x00800000` | Enables rippling by default on the trust lines of the pseudo-account.                                                                                                              |
| `lsfDepositAuth`   | `0x01000000` | Requires authorization for deposits, typically meaning that funds can only be sent to this account via specific protocol transactions rather than standard `Payment` transactions. |

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The cost of creating a pseudo-account depends on whether it is owned and controlled by another account.

- **Owned Pseudo-Accounts:** For objects like a `Vault` where a single account owns and controls the associated pseudo-account, the transaction must increase the owner's XRP reserve by one increment. This is in addition to any other reserve requirements of the transaction (e.g., for the `Vault` object itself). The transaction fee is the standard network fee.

- **Unowned Pseudo-Accounts:** For objects like an `AMM` that are not owned by any account, the creation transaction must charge a special, higher-than-normal transaction fee. This fee must be at least the value of one incremental owner reserve, as set by Fee Voting. This amount is burned, compensating for the permanent ledger space without tying the reserve to a specific owner.

A pseudo-account itself has no reserve requirement. All of its XRP balance is available to the protocol that controls it.

#### 3.1.6. Deletion

A pseudo-account must be deleted together with the associated object. These transactions delete a pseudo-account:

| Pseudo-account field | Transactions                                                                        |
| :------------------- | :---------------------------------------------------------------------------------- |
| `AMMID`              | `AMMDelete`; `AMMWithdraw` and `AMMClawback` when the LP token balance becomes zero |
| `VaultID`            | `VaultDelete`                                                                       |
| `LoanBrokerID`       | `LoanBrokerDelete`                                                                  |

`AccountDelete` cannot delete a pseudo-account, because a pseudo-account cannot sign a transaction (§3.2.1).

#### 3.1.7. Freeze/Lock

Freeze semantics for pseudo-accounts differ from those of regular accounts. Protocols using a pseudo-account must enforce the following rules for any transaction that moves assets into or out of the pseudo-account.

Throughout this section, an asset is _globally frozen_ when its issuance is frozen or locked, and an account is _locally frozen_ for an asset when it is individually frozen for that asset. A local freeze is a regular freeze; deep freeze is called out explicitly where it applies. For a Multi-Purpose Token, `lsfMPTLocked` on the `MPTokenIssuance` is a global freeze/lock of the issuance, and `lsfMPTLocked` on the holder's `MPToken` satisfies both a local-freeze check and a deep-freeze check for that holder, so the “locally frozen” rows include a locked MPT holder and return `tecLOCKED`. The common freeze table in this section applies to the asset transferred into or out of the pseudo-account. For a Vault deposit or withdrawal, that asset is the Vault's underlying asset. [XLS-65 §3.5.3.2](../XLS-0065-single-asset-vault/README.md#3532-protocol-level-failures) and [XLS-65 §3.6.3.2](../XLS-0065-single-asset-vault/README.md#3632-protocol-level-failures) give the Vault Share checks.

**Deposits (external account → pseudo-account)**

- Before `fixCleanup3_3_0`: there is no common deposit rule. Each transaction applies its own freeze checks:
  - Vault deposits fail if the underlying asset is frozen for the depositor (`tecFROZEN` for an IOU, `tecLOCKED` for an MPT).
  - Loan Broker cover deposits check the depositor for a regular freeze, but the broker pseudo-account only for a deep freeze.
  - AMM deposits retain their inline, per-asset freeze checks.
- `fixCleanup3_3_0`: a deposit must be rejected if any of the following conditions hold:

| Condition                                                                               | Code                      |
| :-------------------------------------------------------------------------------------- | :------------------------ |
| The asset is globally frozen                                                            | `tecFROZEN` / `tecLOCKED` |
| The depositor is locally frozen for the asset, unless the depositor is the asset issuer | `tecFROZEN` / `tecLOCKED` |
| The pseudo-account is locally frozen for the asset                                      | `tecFROZEN` / `tecLOCKED` |

A freeze on the pseudo-account blocks deposits. Unlike regular accounts — where a frozen counterparty can still redeem to the issuer — a pseudo-account cannot initiate a redemption on its own. Allowing deposits into a frozen pseudo-account would trap the depositor's funds.

**Withdrawals (pseudo-account → destination)**

- Before `fixCleanup3_3_0`: there is no common withdrawal rule. Each transaction applies its own freeze checks:
  - Vault withdrawals fail if the underlying asset is frozen for the destination (`tecFROZEN` for an IOU, `tecLOCKED` for an MPT). "Frozen" here includes a regular freeze and a global freeze.
  - Loan Broker cover withdrawals skip the freeze checks when the destination is the issuer; otherwise they check the broker pseudo-account for a regular freeze and the destination for a deep freeze.
  - AMM withdrawals retain their inline, per-asset freeze checks.
- `fixCleanup3_3_0`: a withdrawal must be rejected if any of the following conditions hold, evaluated in order. Note that the issuer can always receive its own token: if the destination is the asset issuer the withdrawal is allowed and none of the conditions below are evaluated.

| Condition                                                                                  | Code                      |
| :----------------------------------------------------------------------------------------- | :------------------------ |
| The asset is globally frozen                                                               | `tecFROZEN` / `tecLOCKED` |
| The pseudo-account (source) is locally frozen for the asset                                | `tecFROZEN` / `tecLOCKED` |
| The submitter is locally frozen for the asset **and** the submitter is not the destination | `tecFROZEN` / `tecLOCKED` |
| The destination is deep frozen for the asset                                               | `tecFROZEN` / `tecLOCKED` |

Rule 3 intentionally skips the submitter freeze check when the submitter and the destination are the same account (self-withdrawal). A regular freeze on the submitter must not block them from recovering their own funds from the pool.

Rule 4 uses deep freeze for the destination rather than a regular freeze, because a regular freeze on the destination does not prevent the destination from receiving; only deep freeze does.

**MPT-specific rules**

For Multi-Purpose Tokens (MPTs), the `lsfMPTLocked` flag on either the `MPTokenIssuance` or the holder's `MPToken` is equivalent to deep-frozen semantics. This affects Rule 4: for IOUs a regular local freeze does not block self-withdrawal, but for MPTs a locked holder is always blocked from self-withdrawal because locked and deep-frozen are the same state.

The issuer exemption applies to MPTs in the same way as IOUs — a withdrawal to the asset issuer bypasses all lock checks.

#### 3.1.8. Invariants

Invariants 1 to 5 are checked for every `AccountRoot` that a transaction creates or modifies, if it is a pseudo-account or its `Sequence` is `0`. Invariant 6 is checked only for pseudo-accounts, for every entry that a transaction adds to the owner directory, also if the transaction does not change the `AccountRoot`. The invariants are:

1. Exactly one `<Object>ID` field must be present on the `AccountRoot` (e.g., an account cannot be linked to both an `AMMID` and a `VaultID`).
2. The `Sequence` number must not change.
3. The `lsfDisableMaster`, `lsfDefaultRipple` and `lsfDepositAuth` flags must be set.
4. A `RegularKey` must not be set.
5. `Sponsor`: the `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount` and `SponsoringAccountCount` fields must not be set. See [XLS-64.2](./64.2-sponsor/README.md).
6. `fixCleanup3_5_0`: Every entry a transaction adds to the pseudo-account's owner directory belongs to the AMM, Vault or LoanBroker the pseudo-account was created for. See [XLS-64.4](./64.4-fix-cleanup-3_5_0/README.md).

`SingleAssetVault`: a transaction that breaks invariants 1 to 5 fails. Before `SingleAssetVault` is enabled, the failure is logged and the transaction result does not change.

The following invariants apply when a pseudo-account is created or deleted:

7. `SingleAssetVault` or `LendingProtocol`: only `AMMCreate`, `VaultCreate` and `LoanBrokerSet` can create a pseudo-account. A new pseudo-account has `Sequence` set to `0`, and its `Flags` are exactly `lsfDisableMaster`, `lsfDefaultRipple` and `lsfDepositAuth`.
8. `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault` or `LendingProtocol`: a transaction must not delete a pseudo-account while the object that its `<Object>ID` field identifies still exists. The same checker applies to every deleted `AccountRoot`, and also requires a zero `Balance`, a zero `OwnerCount`, no sponsorship fields, and no remaining entry that the account ID addresses directly. When none of these amendments is enabled, the failure is logged and the transaction result does not change.
9. `fixCleanup3_3_0`: a transaction that deletes an `AMM`, `Vault` or `LoanBroker` must also delete its pseudo-account. See [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md).
10. Only the transactions in §3.1.6 can delete a pseudo-account. `AMMDelete`, `VaultDelete` and `LoanBrokerDelete` must delete exactly one `AccountRoot` when they succeed. `AMMWithdraw` and `AMMClawback` may delete one. Any other deletion of an `AccountRoot`, except by `AccountDelete`, fails. This invariant has no amendment gate.

#### 3.1.9. RPC Name

The RPC name of this ledger entry does not change.

For a pseudo-account, the `account_info` response includes a `pseudo_account` object. Its `type` field is the name of the pseudo-account field without the `ID` suffix: `AMM`, `Vault` or `LoanBroker`.

#### 3.1.10. Example JSON

The pseudo-account of a Vault that holds XRP, after `VaultCreate`. The account owns the `MPTokenIssuance` of the Vault shares. The values are examples.

```json
{
  "LedgerEntryType": "AccountRoot",
  "Account": "rNkz9fQKcxKLbuW14JNpvhx62u5FixCGzT",
  "Balance": "0",
  "Flags": 26214400,
  "OwnerCount": 1,
  "PreviousTxnID": "C3A6A4D3D3B3C5F7A2E4B1D8E9F0A1B2C3D4E5F6A7B8C9D0E1F2A3B4C5D6E7F8",
  "PreviousTxnLgrSeq": 12345678,
  "Sequence": 0,
  "VaultID": "8B5E3A1F0C9D2E4B6A7C8D9E0F1A2B3C4D5E6F7A8B9C0D1E2F3A4B5C6D7E8F90",
  "index": "0D4B7C2E9F1A3B5C6D8E0F2A4B6C8D0E2F4A6B8C0D2E4F6A8B0C2D4E6F8A0B2C"
}
```

`Flags` is `0x01900000`: `lsfDisableMaster`, `lsfDefaultRipple` and `lsfDepositAuth`.

### 3.2. Transactions That Name a Pseudo-Account

A pseudo-account field is written only when the amendment of its object is enabled. The checks in this section therefore have no amendment gate, unless the rule names one.

#### 3.2.1. Signing

A pseudo-account cannot sign a transaction, because it has no enabled key.

- `LendingProtocol`, `BatchV1_1` or `fixCleanup3_3_0`: when any one of these amendments is enabled, the signature check for a pseudo-account fails with `tefBAD_AUTH` before the keys are examined. This includes a pseudo-account in `BatchSigners` ([XLS-56 §2.2.4.2](../XLS-0056-batch/README.md#2242-protocol-level-failures)).
- When none of the three is enabled, the normal key checks reject the signature, because the master key is disabled, no regular key is set, and a pseudo-account has no signer list. A signature with the master key fails with `tefMASTER_DISABLED`. A signature with any other key fails with `tefBAD_AUTH`. A multi-signature fails with `tefNOT_MULTI_SIGNING`.

The early check applies to every account whose signature is checked: the `Account` of the transaction, each account in `BatchSigners`, and a `Sponsor` that co-signs ([XLS-68 §3.6.3.1.2](../XLS-0068-sponsored-fees-and-reserves/README.md#36312-protocol-level-failures)).

#### 3.2.2. Failure Conditions

Each of these transactions fails when the named account is a pseudo-account:

1. `Payment`: `Destination`. (`tecNO_PERMISSION`) A direct XRP payment checks this explicitly. An IOU or MPT payment fails the deposit authorization check with the same code, because the pseudo-account has `lsfDepositAuth` and has no `DepositPreauth` entries.
2. `CheckCreate`: `Destination`. (`tecNO_PERMISSION`)
3. `EscrowCreate`: `Destination`. (`tecNO_PERMISSION`)
4. `PaymentChannelCreate`: `Destination`. (`tecNO_PERMISSION`)
5. `TrustSet`: the issuer of `LimitAmount` is an AMM pseudo-account, the trust line does not exist, and the AMM has no LP tokens outstanding. (`tecAMM_EMPTY`)
6. `TrustSet`: the issuer of `LimitAmount` is an AMM pseudo-account, the trust line does not exist, and the currency is not the LP token of the AMM. (`tecNO_PERMISSION`)
7. `TrustSet`: the issuer of `LimitAmount` is a Vault or LoanBroker pseudo-account, and the trust line does not exist. (`tecNO_PERMISSION`)
8. `Clawback`: the holder, when `SingleAssetVault` is enabled. (`tecPSEUDO_ACCOUNT`) When `SingleAssetVault` is not enabled, an AMM pseudo-account holder fails with `tecAMM_ACCOUNT` ([XLS-73 §3.4.3.1](../XLS-0073-amm-clawback/README.md#3431-protocol-level-failures)).
9. `MPTokenAuthorize`, submitted by the issuer: `Holder`. (`tecNO_PERMISSION`)
10. `DelegateSet`: `Authorize`. (`tecPSEUDO_ACCOUNT`)
11. `fixCleanup3_3_0`: `CredentialCreate`: `Subject`. (`tecPSEUDO_ACCOUNT`) Without `fixCleanup3_3_0` and with `fixCleanup3_5_0`, the transaction creates a credential that links into the owner directory of the pseudo-account, and the invariant of [XLS-64.4](./64.4-fix-cleanup-3_5_0/README.md) fails it with `tecINVARIANT_FAILED`. See [XLS-70.4](../XLS-0070-credentials/70.4-fix-cleanup-3_3_0/README.md).
12. `fixCleanup3_3_0`: `DepositPreauth`: `Authorize`. (`tecPSEUDO_ACCOUNT`) See [XLS-70.4](../XLS-0070-credentials/70.4-fix-cleanup-3_3_0/README.md).
13. `Sponsor`: `SponsorshipSet`: the sponsor or the sponsee. (`tecPSEUDO_ACCOUNT`) See [XLS-64.2](./64.2-sponsor/README.md).
14. `AccountDelete`: `Destination`. (`tecNO_PERMISSION`) This follows from `lsfDepositAuth`, because the pseudo-account has no `DepositPreauth` entries.

The transactions of the protocol that owns a pseudo-account move assets into and out of it. XLS-30, XLS-65 and XLS-66 specify those transactions, including these checks that name a pseudo-account:

| Transaction               | Check                                                                                | Code                    | Specification                                                                                |
| :------------------------ | :----------------------------------------------------------------------------------- | :---------------------- | :------------------------------------------------------------------------------------------- |
| `AMMCreate`               | An asset is issued by an AMM pseudo-account (an LP token).                           | `tecAMM_INVALID_TOKENS` | [XLS-30 §3.4.3.2](../XLS-0030-automated-market-maker/README.md#3432-protocol-level-failures) |
| `AMMCreate`               | `SingleAssetVault`: an asset is an MPT that a pseudo-account issues.                 | `tecWRONG_ASSET`        | [XLS-30 §3.4.3.2](../XLS-0030-automated-market-maker/README.md#3432-protocol-level-failures) |
| `VaultCreate`             | `Asset` is issued by a pseudo-account.                                               | `tecWRONG_ASSET`        | [XLS-65 §3.2.4.2](../XLS-0065-single-asset-vault/README.md#3242-protocol-level-failures)     |
| `VaultWithdraw`           | `fixCleanup3_4_0`: the destination is a pseudo-account.                              | `tecPSEUDO_ACCOUNT`     | [XLS-65 §3.6.3.2](../XLS-0065-single-asset-vault/README.md#3632-protocol-level-failures)     |
| `VaultClawback`           | `fixCleanup3_4_0`: `Holder` is a pseudo-account.                                     | `tecPSEUDO_ACCOUNT`     | [XLS-65 §3.7.3.2](../XLS-0065-single-asset-vault/README.md#3732-protocol-level-failures)     |
| `LoanBrokerCoverWithdraw` | The destination is a pseudo-account.                                                 | `tecPSEUDO_ACCOUNT`     | [XLS-66 §3.6.3.2](../XLS-0066-lending-protocol/README.md#3632-protocol-level-failures)       |
| `LoanBrokerCoverClawback` | The issuer of an IOU `Amount` is an account that is not a LoanBroker pseudo-account. | `tecOBJECT_NOT_FOUND`   | [XLS-66 §3.7.3.2](../XLS-0066-lending-protocol/README.md#3732-protocol-level-failures)       |

#### 3.2.3. Authorization

`SingleAssetVault` or `MPTokensV2`: a pseudo-account is authorized for every MPT it holds. This includes Vault shares whose underlying asset requires authorization. Item 9 of §3.2.2 prevents the issuer from removing that authorization. Before `fixCleanup3_3_0`, the exemption applies only after the underlying-asset, `DomainID` and `MPToken` checks pass, and a failed `DomainID` check is ignored if the pseudo-account has an `MPToken`. See [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md).

The MPT transfer invariant also treats a pseudo-account as authorized for every MPT. That invariant fails the transaction only when `fixCleanup3_4_0` is enabled. Otherwise it logs the failure.

For an IOU whose issuer requires authorization, see [XLS-64.3](./64.3-fix-cleanup-3_4_0/README.md) (`fixCleanup3_4_0`).

## 4. Rationale

AMMs first used an `AccountRoot` that no person controls. Vaults and lending need the same pattern. This specification is the single definition of that account: how it is addressed, which flags it must carry, how it is linked to its object, how it is reserved and deleted, and which invariants it must keep. Protocols then add only what is specific to them.

## 5. Security Considerations

The design of pseudo-accounts includes several critical security features:

- **No Direct Control:** The mandatory `lsfDisableMaster` flag and the absence of a `RegularKey` ensure that no user can directly control the pseudo-account or its assets. All fund movements are governed exclusively by the rules of the associated protocol.
- **Transaction Prevention:** The disabled master key, the absence of a `RegularKey` and of a signer list, and the early signature check of §3.2.1 make it impossible for the account to submit transactions. A `Sequence` of `0` makes a pseudo-account easy to identify.
- **Address Front-running Prevention:** The deterministic but unpredictable method for generating the account address prevents attackers from guessing the address and sending funds to it before it is officially created by the protocol.
- **Controlled Deposits:** The `lsfDepositAuth` flag prevents arbitrary `Payment` transactions from being sent to the account, ensuring that its balances can only be modified through legitimate protocol transactions.

# Appendix

## Appendix A: Changelog

- [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md): Introduces common freeze and lock checks for assets transferred into or out of pseudo-accounts.
- [XLS-64.2](./64.2-sponsor/README.md): Pseudo-account rules of the `Sponsor` amendment, specified in [XLS-68 §3.14.3](../XLS-0068-sponsored-fees-and-reserves/README.md#3143-pseudo-accounts).
- [XLS-64.3](./64.3-fix-cleanup-3_4_0/README.md): Treats a pseudo-account as authorized on an existing trust line.
- [XLS-64.4](./64.4-fix-cleanup-3_5_0/README.md): Restricts the entries a pseudo-account may own.
- [XLS-64.5](./64.5-mptokens-v2/README.md) (Draft): Pseudo-account changes of the `MPTokensV2` amendment, specified in [XLS-82](../XLS-0082-mpt-dex/README.md).
