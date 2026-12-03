<pre>
xls: 64
title: Pseudo-Account
description: A standard for a "pseudo-account" AccountRoot object to be associated with one or more ledger entries.
author: Vytautas Vito Tumas <vtumas@ripple.com>
category: Amendment
status: Draft
proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/191
created: 2025-03-04
updated: 2026-12-02
</pre>

# Pseudo-Account

## 1. Abstract

This document proposes a standard for a _pseudo-account_, an `AccountRoot` ledger entry that can be associated with one or more other ledger entries. A pseudo-account is designed to hold and/or issue assets on behalf of its associated entries, enabling protocol-level functionality that requires an on-ledger entity to manage funds.

## 2. Motivation

The XRP Ledger is an account-based system where assets (XRP, IOUs, etc.) can only be held by an `AccountRoot` entry. However, several advanced protocols, such as Automated Market Makers (AMMs), lending pools, and vaults, require a ledger _object_ itself to hold and manage assets.

The [XLS-30 (AMM)](https://github.com/XRPLF/XRPL-Standards/tree/master/XLS-0030-automated-market-maker#readme) specification pioneered this concept by introducing a pseudo-account linked to each `AMM` instance. This allows the AMM to track its token balances and issue Liquidity Provider Tokens (`LPTokens`).

This specification formalizes and standardizes the requirements for an `AccountRoot` when it functions as a pseudo-account, ensuring a consistent and secure implementation across different protocols. It defines mandatory flags, a naming convention for linking fields, and the core invariants that any protocol using a pseudo-account must enforce.

### 2.1. Amendments

- `fixCleanup3_3_0`, as described in [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md):
  - standardizes the freeze and lock checks for assets transferred into or out of pseudo-accounts.
- `fixCleanup3_5_0`, as described in [XLS-64.2](./64.2-fix-cleanup-3_5_0/README.md):
  - limits the entries a pseudo-account may own to those of its own AMM, Vault or LoanBroker.

## 3. Specification

This specification defines a set of mandatory properties and fields for an `AccountRoot` ledger entry when it is used as a pseudo-account.

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Object Identifier

The address of the pseudo-account's `AccountRoot` must be derived deterministically and be difficult to predict before creation. This prevents malicious actors from front-running the creation transaction by pre-funding the address. The protocol creating the `AccountRoot` must ensure the derived address is unoccupied.

A nonce-based approach is used to generate the unique `AccountRoot` ID:

1. Initialize a nonce, $i$, to $0$.
2. Compute a candidate ID: `AccountID` = `SHA512-Half`($i$ || `ParentLedgerHash` || `<ObjectID>`).
3. Check if an `AccountRoot` with this `AccountID` already exists on the ledger.
4. If it exists, increment the nonce $i$ and repeat from step 2.
5. If it does not exist, the computed `AccountID` is used for the new pseudo-account.

#### 3.1.2. Fields

| Field Name   | Constant | Required | Internal Type | Default Value | Description                                                                        |
| :----------- | :------: | :------: | :-----------: | :-----------: | :--------------------------------------------------------------------------------- |
| `<Object>ID` |   Yes    |   Yes    |   `HASH256`   |      N/A      | The unique identifier of the ledger object this pseudo-account is associated with. |
| `Flags`      |   Yes    |   Yes    |   `UINT32`    |      N/A      | A set of flags that must be set for a pseudo-account.                              |
| `Sequence`   |   Yes    |   Yes    |   `UINT32`    |      `0`      | The sequence number, which must be `0`.                                            |
| `RegularKey` |   Yes    |    No    |   `ACCOUNT`   |      N/A      | A regular key, which must not be set for a pseudo-account.                         |

A detailed description of these fields follows:

##### 3.1.2.1. `<Object>ID`

This field links the pseudo-account to its parent ledger object. Any protocol introducing a pseudo-account must define a new, optional field on the `AccountRoot` object to store this ID. The field name must follow this convention:

- `<Object>` is the name of the associated ledger object (e.g., `AMM`, `Vault`). Names that are acronyms should be fully capitalized (`AMMID`). Otherwise, use PascalCase (`VaultID`).
- The suffix `ID` must always be appended.

##### 3.1.2.2. `Sequence`

The `Sequence` number of a pseudo-account must be initialized to `0` and must not be changed. This, combined with the disabled master key, prevents the account from ever submitting a transaction on its own behalf.

##### 3.1.2.3. `RegularKey`

A `RegularKey` must not be set on a pseudo-account.

#### 3.1.3. Flags

The following flags must be set on a pseudo-account's `AccountRoot` and must be immutable:

| Flag Name          |  Hex Value   | Description                                                                                                                                                                        |
| :----------------- | :----------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfDisableMaster` | `0x00040000` | Disables the master key pair, ensuring no entity can sign transactions directly for this account. Control is ceded entirely to protocol rules.                                     |
| `lsfDepositAuth`   | `0x01000000` | Requires authorization for deposits, typically meaning that funds can only be sent to this account via specific protocol transactions rather than standard `Payment` transactions. |

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The cost of creating a pseudo-account depends on whether it is owned and controlled by another account.

- **Owned Pseudo-Accounts:** For objects like a `Vault` where a single account owns and controls the associated pseudo-account, the transaction must increase the owner's XRP reserve by one increment. This is in addition to any other reserve requirements of the transaction (e.g., for the `Vault` object itself). The transaction fee is the standard network fee.

- **Unowned Pseudo-Accounts:** For objects like an `AMM` that are not owned by any account, the creation transaction must charge a special, higher-than-normal transaction fee. This fee must be at least the value of one incremental owner reserve (currently **2 XRP**, subject to change via Fee Voting). This amount is burned, compensating for the permanent ledger space without tying the reserve to a specific owner.

#### 3.1.6. Deletion

A pseudo-account must be deleted together with the associated object.

#### 3.1.7. Freeze/Lock

Freeze semantics for pseudo-accounts differ from those of regular accounts. Protocols using a pseudo-account must enforce the following rules for any transaction that moves assets into or out of the pseudo-account.

Throughout this section, an asset is _globally frozen_ when its issuance is frozen or locked, and an account is _locally frozen_ for an asset when it is individually frozen for that asset. A local freeze is a regular freeze; deep freeze is called out explicitly where it applies. For a Multi-Purpose Token, `lsfMPTLocked` on the `MPTokenIssuance` is a global freeze/lock of the issuance, and `lsfMPTLocked` on the holder's `MPToken` satisfies both a local-freeze check and a deep-freeze check for that holder, so the “locally frozen” rows include a locked MPT holder and return `tecLOCKED`. The common freeze table in this section applies to the asset transferred into or out of the pseudo-account. For a Vault deposit or withdrawal that is the Vault's underlying asset. `VaultDeposit` and `VaultWithdraw` still apply their own Vault Share freeze and lock checks from XLS-65.

**Deposits (external account → pseudo-account)**

- `PseudoAccount`: there is no common deposit rule. Each transaction applies its own freeze checks:
  - Vault deposits check the depositor's underlying asset and the depositor's Vault Share.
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

- `PseudoAccount`: there is no common withdrawal rule. Each transaction applies its own freeze checks:
  - Vault withdrawals check the destination's underlying asset and the submitter's Vault Share.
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

The following invariants must hold true for any `AccountRoot` entry functioning as a pseudo-account:

1. The ledger object identified by the `<Object>ID` field must exist.
2. Exactly one `<Object>ID` field must be present on the `AccountRoot` (e.g., an account cannot be linked to both an `AMMID` and a `VaultID`).
3. The `lsfDisableMaster` and `lsfDepositAuth` flags must always be set.
4. The `Sequence` number must always be `0`, and must never change.
   - AMM pseudo-accounts created under old rules will have a sequence number set to the index of the ledger they were created in. They still must never change.
5. A `RegularKey` must not be set.
6. `fixCleanup3_5_0`: Every entry a transaction adds to the pseudo-account's owner directory belongs to the AMM, Vault or LoanBroker the pseudo-account was created for. See [XLS-64.2](./64.2-fix-cleanup-3_5_0/README.md).

#### 3.1.9. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.10. Example JSON

TODO: content pass.

## 4. Rationale

AMMs first used an `AccountRoot` that no person controls. Vaults and lending need the same pattern. This specification is the single definition of that account: how it is addressed, which flags it must carry, how it is linked to its object, how it is reserved and deleted, and which invariants it must keep. Protocols then add only what is specific to them.

## 5. Security Considerations

The design of pseudo-accounts includes several critical security features:

- **No Direct Control:** The mandatory `lsfDisableMaster` flag and the absence of a `RegularKey` ensure that no user can directly control the pseudo-account or its assets. All fund movements are governed exclusively by the rules of the associated protocol.
- **Transaction Prevention:** A `Sequence` of `0` makes it impossible for the account to submit transactions, preventing any misuse of the account itself.
- **Address Front-running Prevention:** The deterministic but unpredictable method for generating the account address prevents attackers from guessing the address and sending funds to it before it is officially created by the protocol.
- **Controlled Deposits:** The `lsfDepositAuth` flag prevents arbitrary `Payment` transactions from being sent to the account, ensuring that its balances can only be modified through legitimate protocol transactions.

# Appendix

## Appendix A: Changelog

- [XLS-64.1](./64.1-fix-cleanup-3_3_0/README.md): Introduces common freeze and lock checks for assets transferred into or out of pseudo-accounts.
- [XLS-64.2](./64.2-fix-cleanup-3_5_0/README.md): Restricts the entries a pseudo-account may own.
