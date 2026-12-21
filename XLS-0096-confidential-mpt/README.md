<pre>
    title:  Confidential Transfers for Multi-Purpose Tokens
    description: This amendment introduces Confidential Transfers for Multi-Purpose Tokens (MPTs) on the XRP Ledger.
    implementation: https://github.com/XRPLF/rippled/pull/5860
    author: Murat Cenk <mcenk@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Ayo Akinyele <jakinyele@ripple.com>, Peter Chen <ychen@ripple.com>, Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
    category: Amendment
    status: Final
    proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/372
    requires: XLS-33
    created: 2026-01-15
    updated: 2026-12-21
</pre>

# Confidential Transfers for Multi-Purpose Tokens

## 1. Abstract

This specification introduces **Confidential Transfers for Multi-Purpose Tokens (Confidential MPTs)** on the XRP Ledger as an extension of XLS-33 (Multi-Purpose Token). Confidential MPTs enable **confidential balances and transfers** using EC-ElGamal encryption and zero-knowledge proofs (ZKPs), while preserving the core accounting semantics and supply invariants of XLS-33. The changes that the `ConfidentialTransfer` amendment makes to XLS-33 are in [XLS-33.6](../XLS-0033-multi-purpose-tokens/33.6-confidential-transfer/README.md).

The design provides the following properties:

- **Confidentiality:** Individual balances and transfer amounts are encrypted and are not revealed to validators or external observers.
- **Public auditability:** Issuance limits remain publicly enforceable through the existing invariant
  `OutstandingAmount ≤ MaximumAmount`, without requiring decryption of confidential balances.
- **Selective disclosure:** The protocol supports a trust-minimized, on-chain auditor model based on encrypted balance mirroring and zero-knowledge consistency proofs.
- **Compatibility:** Public and confidential balances may coexist for the same token. The issuer account itself cannot hold confidential balances; issuers who wish to participate in confidential circulation must use a separate dedicated holder account, which is treated identically to other non-issuer holders, preserving XLS-33 issuance semantics.
- **Issuer control:** Existing issuer controls are preserved and extended to confidential balances, including issuer-initiated freezing and clawback that burns the clawed-back funds.

Confidential MPTs align directly with XLS-33 by maintaining `OutstandingAmount` as the sum of all non-issuer balances. Supply consistency is enforced deterministically by validators using plaintext ledger fields, while confidentiality is achieved at the transaction level through AND-composed compact sigma proofs and range proofs.

## 2. Motivation

XLS-33 enables flexible tokenization on the XRP Ledger, but all balances and transfers remain publicly visible. This transparency limits adoption in institutional and privacy-sensitive contexts. Confidential MPTs address this gap by introducing encrypted balances and confidential transfers while preserving XLS-33 semantics.

The design maintains the standard definition of OutstandingAmount (OA) as the sum of all non-issuer balances. A complementary value, ConfidentialOutstandingAmount (COA), tracks the confidential portion of circulation, ensuring that while individual balances are encrypted, the global supply remains auditable. MaximumAmount (MA) continues to cap the total supply, allowing validators to enforce consistency with the existing invariant OA ≤ MA.

### 2.1. Benefits

- Confidentiality: Hides individual balances and transfer amounts using EC-ElGamal encryption and ZKPs.
- Auditability: Public auditability is preserved via XLS-33’s existing OA semantics.
- Flexible Compliance: Enables selective disclosure through a trust-minimized on-chain auditor model.
- Compatibility: Maintains backward compatibility with XLS-33. The issuer account cannot hold confidential balances; any issuer-controlled dedicated holder account is treated as a standard holder.
- Enhanced Issuer Control: Provides optional Freeze and a Clawback transaction, giving issuers the tools needed to manage assets and enforce compliance. Clawback burns the holder’s confidential balance.

### 2.2. Amendments

- `ConfidentialTransfer` (`featureConfidentialTransfer`): the original amendment. It adds the confidential fields on `MPTokenIssuance` and `MPToken`, the five confidential MPT transactions, and the confidential checks on `MPTokenIssuanceCreate`, `MPTokenIssuanceSet` and `MPTokenAuthorize`. This is the behavior of the parent specification.
- `fixCleanup3_5_0`, as described in [XLS-96.1](./96.1-fix-cleanup-3_5_0/README.md):
  - the confidential `MPToken` deletion invariant no longer rejects the deletion of an `MPToken` that has only a public balance
- `ConfidentialMPTKeyRotation` (Draft), as described in [XLS-96.2](./96.2-confidential-mpt-key-rotation/README.md):
  - lets the issuer replace `IssuerEncryptionKey` and `AuditorEncryptionKey`, adds the key epoch fields, and rejects a confidential transaction whose mirrors are not current ([XLS-99](../XLS-0099-confidential-mpt-key-rotation/README.md))

The parent specification also uses two earlier amendments. `DynamicMPT` ([XLS-94](../XLS-0094-dynamic-MPT/README.md)) is required for `ImmutableFlags` and to set `tfMPTSetCanHoldConfidentialBalance` in §3.11. It is not required to register keys. `Credentials` ([XLS-70](../XLS-0070-credentials/README.md)) is required for `CredentialIDs` in `ConfidentialMPTSend`.

## 3. Specification

### 3.1. Definitions & Terminology

- **MPT (Multi-Purpose Token):** A token standard defined by XLS-33, extended here to support confidential balances and transfers.
- **MPTokenIssuance (Object):** Ledger object storing metadata for an MPT, including `MPTokenIssuanceID`, `MaximumAmount` (MA), `OutstandingAmount` (OA) and etc.
- **MPToken (Object):** Ledger object representing a holder’s balance of a given MPT. Extended to include confidential balance fields.
- **Dedicated Account (Issuer-as-Holder):** An optional account controlled by the issuer but treated by the ledger as a standard non-issuer holder. The issuer account itself cannot hold confidential balances for it's own issuance; an issuer that wishes to participate in confidential circulation must use a dedicated account. This account is sometimes called the "Confidential Vault."
- **OutstandingAmount (OA):** The total of all non-issuer balances (public and confidential), including any issuer-controlled dedicated account.
- **ConfidentialOutstandingAmount (COA):** The total amount of an MPT currently held in confidential balances by non-issuers, including any issuer-controlled dedicated account.
- **MaximumAmount (MA):** The maximum allowed token supply. Invariant: `OA ≤ MA`.
- **EC-ElGamal Encryption:** A public-key encryption scheme with additive homomorphism, used for encrypted balances and homomorphic balance updates.
- **Zero-Knowledge Proofs (ZKPs):** Cryptographic proofs used to validate confidential transactions without revealing amounts, including:
  - **AND-composed compact sigma proofs** (referred to as _compact sigma proofs_ throughout this document): proofs that AND-compose multiple ZK statements under a single Fiat–Shamir challenge into a single fixed-size proof per transaction type, bundling ciphertext consistency, amount linkage, and balance linkage checks.
  - **Range proofs**, ensuring confidential amounts and post-transfer balances are non-negative and lie within a valid range.
- **Split-Balance Model:** Confidential balances are divided into:
  - **Spending (CB_S):** Stable balance used for spending and proofs.
  - **Inbox (CB_IN):** Receives incoming transfers and must be explicitly merged into `CB_S`, preventing stale-proof rejection.
- **Auditor Policy:** An optional issuance-level configuration that enables selective disclosure by encrypting balances under an auditor’s public key.
- **Clawback:** A privileged issuer-only operation performed via a `ConfidentialMPTClawback` transaction, which forcibly burns a holder’s entire confidential balance (decreasing both COA and OA) while preserving ledger accounting consistency through ZKPs. The burned funds are permanently removed from circulation.

### 3.2. Scope

This XLS specifies the protocol changes required to support confidential MPTs, including:

#### 3.2.1. New Transaction Types

- ConfidentialMPTConvert: Converts public MPT balances into encrypted form for a holder.
- ConfidentialMPTSend: Confidential transfer of tokens between accounts, with encrypted amounts validated by ZKPs.
- ConfidentialMPTMergeInbox: Merges a holder’s inbox balance into their spending balance, preventing stale-proof issues.
- ConfidentialMPTConvertBack: Converts confidential balances back into public form, restoring visible balances.
- ConfidentialMPTClawback: An issuer-only transaction to forcibly burn a holder’s entire confidential balance, permanently removing those tokens from circulation.

### 3.3. Protocol Overview

The Confidential MPT protocol is built on three core design principles: the **Dedicated Account** model, the **Split-Balance** model for reliable transfers, and a **Multi-Ciphertext** architecture for privacy and compliance.

#### 3.3.1. The Dedicated Account Model

The issuer account itself **cannot** hold or convert to it's own token to confidential balances. To participate in confidential circulation, the issuer may optionally use an issuer-controlled **Dedicated Account** (also known as a "Confidential Vault"). While this account remains under the control of the issuer, it is treated by the ledger as a standard **Holder** with no special privileges.

The operational setup, when the issuer wishes to seed confidential circulation, follows these steps:

1.  The **Issuer** creates an `MPTokenIssuance` object.
2.  The **Issuer** optionally creates a **Dedicated Account** to act as the "Confidential Vault."
3.  The **Issuer** sends a public MPT amount to the **Dedicated Account**.
4.  The **Dedicated Account** converts the public balance to a confidential balance.

- **Preserving invariants:** Because the dedicated account is a non-issuer, its balance is included in `OutstandingAmount` (OA). This preserves the existing `OA ≤ MaximumAmount` invariant and allows validators to enforce the supply cap without decrypting confidential balances. All subsequent confidential transfers between non-issuer holders are redistributions that do not modify OA.

#### 3.3.2. The Split-Balance Model

To prevent stale-proof failures—where an incoming transfer could invalidate a proof generated for an outgoing transfer—each account’s confidential balance is split into two components:

- **Spending balance (CB_S):** A stable balance used for generating proofs in outgoing `ConfidentialMPTSend` transactions.
- **Inbox balance (CB_IN):** A separate balance that receives all incoming confidential transfers.
- **Merging:** Holders explicitly merge `CB_IN` into `CB_S` using the proof-free `ConfidentialMPTMergeInbox` transaction. Each merge increments a monotonically increasing version number (`CB_S_Version`), which is bound to newly generated proofs to prevent replay and ensure proofs reference a stable balance.

#### 3.3.3. The Multi-Ciphertext Architecture

A single confidential balance is represented by multiple parallel ciphertexts, each serving a distinct purpose. Compact sigma proofs ensure that all ciphertexts correspond to the same hidden amount.

- **Holder encryption:** The primary balance is encrypted under the holder’s public key, granting exclusive spending authority.
- **Issuer encryption:** The same balance is also encrypted under the issuer’s public key (`IssuerEncryptedBalance`). This encrypted mirror supports supply consistency checks and issuer-level auditing without granting spending capability.
- **Optional auditor encryption:** If an auditor is set, balances are additionally encrypted under an auditor’s public key (`AuditorEncryptedBalance`), enabling on-chain selective disclosure.

#### 3.3.4. Proof System

The protocol relies on a set of ZKPs to validate confidential transactions without revealing balances or transfer amounts. The following proof types are used:

- **Schnorr Proof of Knowledge (64 bytes)**: Used in `ConfidentialMPTConvert` when registering a new holder key. Proves ownership of the private key associated with the ElGamal public key.
- **compact sigma proofs**: Cryptographic proofs that bundle multiple ZK statements into a single fixed-size blob verified in one pass. Each transaction uses a dedicated sigma proof optimized for its specific set of hidden values.
  - **Compact Send sigma proof (192 bytes)**: Used in `ConfidentialMPTSend`. Simultaneously proves:
    - **Ciphertext consistency**: All encrypted copies of the transfer amount (sender, receiver, issuer, optional auditor) encrypt the same value using shared randomness.
    - **Amount linkage**: The `AmountCommitment` commits to that same transfer amount. Critically, it intentionally reuses the ElGamal ciphertext randomness as its blinding factor rather than introducing an independent scalar, which means the relationship between the commitment and the ciphertexts is captured directly within the compact sigma proof, eliminating the need for a separate amount-linkage proof.
    - **Balance linkage**: The `BalanceCommitment` encodes the same spending balance as the sender's on-ledger encrypted balance, verified via knowledge of the sender's secret key.
  - **Compact ConvertBack sigma proof (128 bytes)**: Used in `ConfidentialMPTConvertBack`. Proves the holder owns the spending balance and that their balance commitment is correctly derived from it.
  - **Compact Clawback sigma proof (64 bytes)**: Used in `ConfidentialMPTClawback`. Proves the issuer's on-ledger encrypted balance mirror contains the plaintext amount being claimed.
- **Plaintext–ciphertext equality (deterministic):** In `ConfidentialMPTConvert` and `ConfidentialMPTConvertBack`, the disclosed blinding factor allows validators to verify ciphertexts deterministically without a ZKP.
- **Range proofs (Bulletproofs):** Prove that confidential amounts and post-transfer balances lie within a valid range, enforcing non-negativity and preventing overspending.
  - **Aggregated Bulletproof (754 bytes)**: Used in `ConfidentialMPTSend`. Proves both the transfer amount and the remaining balance are in [0, 2^64). The Bulletproof covers the full 64-bit range. The proof shows that the amount is not more than the sender's balance, and `OutstandingAmount ≤ maxMPTokenAmount` caps that balance, so accepted values lie in [0, 2^63 − 1].
  - **Single Bulletproof (688 bytes)**: Used in `ConfidentialMPTConvertBack`. Proves the remaining balance after withdrawal is non-negative.

#### 3.3.5. Delegate Accounts

The issuer may designate one or more **delegate accounts** to act on its behalf, for example, to submit `ConfidentialMPTClawback` transactions or to manage the dedicated account (Confidential Vault). Delegate accounts must be considered **fully trusted** by the issuer. A delegate account has complete operational authority within the scope delegated to it, and the protocol does not impose additional on-chain restrictions on delegate actions beyond those that apply to the issuer itself. Issuers should apply the same key-management standards to delegate accounts as to their primary issuer account.

`ConfidentialMPTSend`, `ConfidentialMPTMergeInbox`, `ConfidentialMPTConvertBack`, and `ConfidentialMPTClawback` are delegable. **`ConfidentialMPTConvert` is NOT delegable.** It is the transaction that registers an account's `HolderEncryptionKey`, and that key carries exclusive spending authority over the account's confidential balance — delegating it would let the delegate register a key whose secret it alone controls, and thereby take over the account's confidential funds.

#### 3.3.6. Batch

The five confidential transactions can be inner transactions of a `Batch`. The `Batch` fee includes the minimum fee of each inner transaction, so each inner confidential transaction adds its 9 extra base fees ([XLS-56 §2.2.3](../XLS-0056-batch/README.md#223-transaction-fee)).

### 3.4. Ledger Entry: `MPTokenIssuance`

To support confidential MPTs, the existing `MPTokenIssuance` ledger object is extended. These new fields and flags serve as the global configuration and control settings for the token's confidential features.

#### 3.4.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.4.2. Fields

| FieldName                       | Required? | JSON Type | Internal Type | Description                                                                                                                                                                                                                                                                 |
| :------------------------------ | :-------- | :-------- | :------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `IssuerEncryptionKey`           |           | `string`  | `Blob`        | A 33-byte compressed ElGamal public key for the issuer. **Required** to use the confidential transfer feature.                                                                                                                                                              |
| `AuditorEncryptionKey`          |           | `string`  | `Blob`        | A 33-byte compressed ElGamal public key for an optional on-chain auditor.                                                                                                                                                                                                   |
| `ConfidentialOutstandingAmount` | (default) | `string`  | `UINT64`      | The total amount of this token that is currently held in confidential balances. This value is adjusted with every `ConfidentialMPTConvert`, `ConfidentialMPTConvertBack`, and `ConfidentialMPTClawback` transaction. **Required** to use the confidential transfer feature. |

#### 3.4.3. Flags

Two new flags are introduced for the `MPTokenIssuance` ledger object. Note that **`lsfMPTCanHoldConfidentialBalance`** is stored in the standard `Flags` field, while **`lsifMPTCanHoldConfidentialBalance`** is stored in the `ImmutableFlags` field.

| Flag Name                           | Field            | Hex Value    | Description                                                                                         |
| :---------------------------------- | :--------------- | :----------- | :-------------------------------------------------------------------------------------------------- |
| `lsfMPTCanHoldConfidentialBalance`  | `Flags`          | `0x00000080` | Indicates that confidential transfers are enabled for this token issuance.                          |
| `lsifMPTCanHoldConfidentialBalance` | `ImmutableFlags` | `0x00000080` | If set, the `lsfMPTCanHoldConfidentialBalance` flag can never be changed after the token is issued. |

**Note**: `ImmutableFlags` is introduced in the amendment [`DynamicMPT`](../XLS-0094-dynamic-MPT/README.md#3121-immutableflags) (XLS-94 §3.1.2.1). To use this field, the `DynamicMPT` amendment must be enabled.

#### 3.4.4. Managing Confidentiality Settings

The `lsfMPTCanHoldConfidentialBalance` flag enables the use of confidential transactions for an `MPTokenIssuance`. Only when this flag is enabled can the token support confidential transfers.

##### 3.4.4.1. Mutability & Defaults

> **Note on Terminology:**

- `Flags`: The prefix `lsf` refers to ledger state flags, while `tf` refers to the transaction flags.
- `ImmutableFlags`: The prefix `lsif` refers to the immutable ledger state flags.

- **Default Behavior (Mutable):** By default, without setting `tifMPTCanHoldConfidentialBalance`, the issuer retains the ability to enable the confidential balance setting (`lsfMPTCanHoldConfidentialBalance`) via [`MPTokenIssuanceSet`](../XLS-0033-multi-purpose-tokens/README.md#35-transaction-mptokenissuanceset) (XLS-33 §3.5) transactions. Enabling is one-way; the flag cannot be cleared once set.
- **Permanent Lock (Immutable):** If the issuer sets the immutable flag `tifMPTCanHoldConfidentialBalance` through an [`MPTokenIssuanceCreate`](../XLS-0033-multi-purpose-tokens/README.md#33-transaction-mptokenissuancecreate) (XLS-33 §3.3) or `MPTokenIssuanceSet` transaction, the `lsfMPTCanHoldConfidentialBalance` flag can never be changed after that.

##### 3.4.4.2. Enabling Confidentiality

There are two ways to enable the `lsfMPTCanHoldConfidentialBalance` flag:

- **At Creation:** The issuer can set the `tfMPTCanHoldConfidentialBalance` flag (`0x00000080`) in the `MPTokenIssuanceCreate` transaction at the time the token is issued. If the `ConfidentialTransfer` amendment is not enabled, an `MPTokenIssuanceCreate` that sets this flag, or that sets `tifMPTCanHoldConfidentialBalance` in `ImmutableFlags`, fails with `temDISABLED`.
- **Post-Creation (Update):** If the issuance was created with confidential mutability allowed (that is, `lsifMPTCanHoldConfidentialBalance` was not set — which is the default behavior), the issuer may later submit an `MPTokenIssuanceSet` transaction to activate the `lsfMPTCanHoldConfidentialBalance` flag.

##### 3.4.4.3. Disabling Confidentiality

Enabling confidentiality is **one-way**. Once `lsfMPTCanHoldConfidentialBalance` is set it cannot be cleared — there is no transaction flag to disable confidential balance on an existing issuance. This guarantees that funds already converted to a confidential state can never be stranded by the capability being turned off underneath them.

#### 3.4.5. Transfer Fee Compatibility

Confidential MPTs are incompatible with non-zero `TransferFee`. An `MPTokenIssuance` MUST NOT have both a non-zero `TransferFee` and `lsfMPTCanHoldConfidentialBalance` enabled.

This restriction exists because [XLS-33 §3.1.2.6](../XLS-0033-multi-purpose-tokens/README.md#3126-transferfee) transfer fees are percentage-based while `ConfidentialMPTSend` hides the transferred amount; see §4.4.

The following cases are invalid:

- `MPTokenIssuanceCreate` with both a non-zero `TransferFee` and `tfMPTCanHoldConfidentialBalance`. (`temBAD_TRANSFER_FEE`)
- `MPTokenIssuanceSet` that sets `tfMPTSetCanHoldConfidentialBalance` while the issuance already has a non-zero `TransferFee`. (`tecNO_PERMISSION`)
- `MPTokenIssuanceSet` that sets a non-zero `TransferFee` while the issuance already has `lsfMPTCanHoldConfidentialBalance`. (`tecNO_PERMISSION`)
- `MPTokenIssuanceSet` that sets a non-zero `TransferFee` and `tfMPTSetCanHoldConfidentialBalance` in the same transaction. (`temBAD_TRANSFER_FEE`)

`ConfidentialMPTSend` will fail with `tecNO_PERMISSION` if the issuance has a non-zero `TransferFee`.

#### 3.4.6. Ownership

The ownership of this ledger entry does not change.

#### 3.4.7. Reserves

The reserves of this ledger entry do not change.

#### 3.4.8. Deletion

**Deletion Transactions:** `MPTokenIssuanceDestroy`.

**Deletion Conditions:**

- All [XLS-33 §3.1.6](../XLS-0033-multi-purpose-tokens/README.md#316-deletion) conditions continue to apply unchanged, in particular `OutstandingAmount == 0`.
- The issuance can only be destroyed while `ConfidentialOutstandingAmount` is 0, but this requires no confidential-specific condition on `MPTokenIssuanceDestroy`. Because `ConfidentialOutstandingAmount <= OutstandingAmount` holds at all times (§3.4.9), the existing XLS-33 requirement already implies it.
- Registered encryption keys (`IssuerEncryptionKey`, `AuditorEncryptionKey`) do not block destruction; they are removed with the issuance.

**Account Deletion Blocker:** Yes. This is unchanged from [XLS-33 §3.1.6](../XLS-0033-multi-purpose-tokens/README.md#316-deletion): an `MPTokenIssuance` must be deleted before its issuer account can be deleted, and this amendment adds no new exemption.

#### 3.4.9. Invariants

In the rules below, `ΔCOA` and `ΔOA` denote a transaction's net change to this issuance's `ConfidentialOutstandingAmount` and `OutstandingAmount`, and `ΔMPTAmount` denotes its net change to `MPTAmount` summed over _every_ `MPToken` of this issuance rather than that of any single holder.

- `ConfidentialOutstandingAmount` <= `OutstandingAmount`. Since `ConfidentialOutstandingAmount` is an unsigned 64-bit field, this also catches any underflow: a subtraction below zero wraps to a value that necessarily exceeds `OutstandingAmount`.
- Whenever `ΔCOA != 0`, the identity `ΔMPTAmount + ΔCOA = ΔOA` MUST hold.
- Whenever `ΔCOA = 0` and the transaction is one of the five confidential MPT transaction types, both `ΔMPTAmount = 0` and `ΔOA = 0` MUST hold. Besides `ConfidentialMPTSend` and `ConfidentialMPTMergeInbox`, this case also covers a zero-amount `ConfidentialMPTConvert` submitted purely to register a `HolderEncryptionKey`.

These rules and the rules in §3.5.6 apply only to a transaction that succeeds, and not to an issuance that does not exist after the transaction. The general MPT balance invariant does not apply to the five confidential transaction types.

#### 3.4.10. RPC Name

The RPC name of this ledger entry does not change.

#### 3.4.11. Example JSON

```json
{
  "LedgerEntryType": "MPTokenIssuance",
  "Flags": 128,
  "Issuer": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "Sequence": 1234,
  "OwnerNode": "0",
  "OutstandingAmount": "1000000",
  "MaximumAmount": "5000000",
  "ConfidentialOutstandingAmount": "500000",
  "IssuerEncryptionKey": "028d...",
  "AuditorEncryptionKey": "037c...",
  "PreviousTxnID": "5DFD494A15AED58DE4335DAEDD3E1EEFECE6D3F3A0D21A0AB6E3B8A7C9D1E2F3",
  "PreviousTxnLgrSeq": 1234567,
  "index": "711C927BA7EBD34148563F0C6ACEC5562082B38C6BF48BDF46DA2496D5823AD5"
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger. The `index` is the key of the `MPTokenIssuance` with `MPTokenIssuanceID` `000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9`.

### 3.5. Ledger Entry: `MPToken`

To support confidential MPTs, the existing `MPToken` ledger object is extended with the fields that hold a holder's confidential balance. All of these fields are absent until the holder opts in by submitting their first `ConfidentialMPTConvert`, and the issuer's own account never carries them, since the issuer cannot hold a confidential balance of its own issuance.

#### 3.5.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.5.2. Fields

| FieldName                     | Required? | JSON Type | Internal Type | Description                                                                                                                                                                                                                                   |
| :---------------------------- | :-------- | :-------- | :------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `HolderEncryptionKey`         |           | `string`  | `Blob`        | A 33-byte compressed ElGamal public key belonging to the holder. Registered by the holder's first `ConfidentialMPTConvert` and immutable thereafter. Possession of the matching secret key is what grants authority to spend the balance.     |
| `ConfidentialBalanceSpending` |           | `string`  | `Blob`        | A 66-byte ElGamal ciphertext (`CB_S`) encrypting the holder's spendable confidential balance under `HolderEncryptionKey`. Initialized to the canonical encrypted zero. Only this balance may be spent or converted back.                      |
| `ConfidentialBalanceInbox`    |           | `string`  | `Blob`        | A 66-byte ElGamal ciphertext (`CB_IN`) encrypting incoming confidential value under `HolderEncryptionKey`. Credited by `ConfidentialMPTConvert` and `ConfidentialMPTSend`, and folded into `CB_S` by `ConfidentialMPTMergeInbox` (§3.8).      |
| `ConfidentialBalanceVersion`  | (default) | `number`  | `UINT32`      | A counter bound into the holder's proofs to prevent stale-proof replay. Incremented whenever `ConfidentialBalanceSpending` changes; wraps to 0 after reaching the maximum 32-bit value.                                                       |
| `IssuerEncryptedBalance`      |           | `string`  | `Blob`        | A 66-byte ElGamal ciphertext encrypting the holder's **total** confidential balance (`CB_S` + `CB_IN`) under the issuance's `IssuerEncryptionKey`. The issuer's mirror, used for supply reconciliation and as the basis for clawback (§3.10). |
| `AuditorEncryptedBalance`     |           | `string`  | `Blob`        | A 66-byte ElGamal ciphertext encrypting the same total balance under the issuance's `AuditorEncryptionKey`. Present only when the issuance has an auditor configured.                                                                         |

#### 3.5.3. Ownership

The ownership of this ledger entry does not change.

#### 3.5.4. Reserves

The reserves of this ledger entry do not change.

#### 3.5.5. Deletion

**Deletion Transactions:** `MPTokenAuthorize` (with `tfMPTUnauthorize`), and implicitly by transactions that reclaim an empty holding on the holder's behalf — `VaultDelete`, `VaultWithdraw`, `VaultClawback`, and `LoanBrokerDelete`.

**Deletion Conditions:**

- All [XLS-33 §3.2.6](../XLS-0033-multi-purpose-tokens/README.md#326-deletion) conditions continue to apply unchanged, including a zero public `MPTAmount`.
- **Holder-initiated deletion:** An `MPToken` that carries confidential balance fields cannot be deleted while the issuance's `ConfidentialOutstandingAmount` is non-zero, because the ledger cannot tell from the ciphertexts alone whether that particular holder's balance is zero. The attempt fails with `tecHAS_OBLIGATIONS` ([XLS-33 §3.7.4.2](../XLS-0033-multi-purpose-tokens/README.md#3742-protocol-level-failures) item 5). Once `ConfidentialOutstandingAmount` reaches 0, every holder's confidential balance is necessarily zero and the `MPToken` may be deleted normally, even if the confidential fields are still present on it.
- **Implicit deletion:** Deletion performed implicitly by one of the vault or loan-broker transactions above is blocked whenever the `MPToken` still carries any confidential balance field (`ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`), irrespective of `ConfidentialOutstandingAmount`, and fails with `tecHAS_OBLIGATIONS`. This is deliberately stricter than the holder-initiated rule, as defense in depth: objects reachable through those paths cannot acquire confidential fields in the first place — vault share issuances are created without `lsfMPTCanHoldConfidentialBalance`, and a vault or loan-broker pseudo-account cannot submit the `ConfidentialMPTConvert` that would register the fields — so the two rules never disagree on a state the protocol can actually produce.

**Account Deletion Blocker:** This is unchanged from [XLS-33 §3.2.6](../XLS-0033-multi-purpose-tokens/README.md#326-deletion): an `MPToken` must be deleted before its owner account can be deleted, and this amendment adds no new exemption.

#### 3.5.6. Invariants

- `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, and `IssuerEncryptedBalance` are all present or all absent. A single `ConfidentialMPTConvert` creates all three at once.
- `AuditorEncryptedBalance` may be present only if the three core fields are present.
- If a transaction creates or modifies any of `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`, then the corresponding `MPTokenIssuance` MUST have the `lsfMPTCanHoldConfidentialBalance` flag enabled. The converse is deliberately not required: these fields may remain on an `MPToken` after all confidential balances have returned to zero, so merely carrying them is not constrained — only changing them is.
- If a transaction changes the value of `ConfidentialBalanceSpending` on an existing `MPToken`, then `ConfidentialBalanceVersion` MUST also change. Initial creation of `ConfidentialBalanceSpending` by the holder's first `ConfidentialMPTConvert` is exempt, since there is no prior value to invalidate.
- While the issuance's `ConfidentialOutstandingAmount` is greater than 0, an `MPToken` may not be removed from the ledger in these cases. This holds regardless of which transaction attempts the removal (§3.5.5).
  - `ConfidentialTransfer`, without `fixCleanup3_5_0`: before the transaction, the `MPToken` had a non-zero `MPTAmount` or carried any of `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`.
  - With `fixCleanup3_5_0`: before the transaction, the `MPToken` carried any of `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`. A non-zero `MPTAmount` is not part of this check ([XLS-96.1](./96.1-fix-cleanup-3_5_0/README.md)).

#### 3.5.7. RPC Name

The RPC name of this ledger entry does not change.

#### 3.5.8. Example JSON

```json
{
  "LedgerEntryType": "MPToken",
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "MPTAmount": "500000",
  "Flags": 0,
  "HolderEncryptionKey": "038d...",
  "ConfidentialBalanceSpending": "02a1...",
  "ConfidentialBalanceInbox": "03b2...",
  "ConfidentialBalanceVersion": 7,
  "IssuerEncryptedBalance": "02c3...",
  "AuditorEncryptedBalance": "03d4...",
  "OwnerNode": "0",
  "PreviousTxnID": "5DFD494A15AED58DE4335DAEDD3E1EEFECE6D3F3A0D21A0AB6E3B8A7C9D1E2F3",
  "PreviousTxnLgrSeq": 1234567,
  "index": "7F3B79471AD011793B3339AACA897FBA8953A9E7310EC06E8BFB6A9039BBB2BB"
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger.

### 3.6. Transaction: `ConfidentialMPTConvert`

**Purpose:**
Converts a holder’s own visible (public) MPT balance into confidential form. The converted amount is credited to the holder’s confidential inbox balance (`CB_IN`) to avoid immediate proof staleness, requiring an explicit merge into the spending balance (`CB_S`) before use. This transaction also serves as the opt-in mechanism for confidential MPT participation: by executing it (including a zero-amount conversion), a holder’s `HolderEncryptionKey` is recorded on their `MPToken` object, enabling the holder to receive and manage confidential funds.

This transaction is a **self-conversion only**. The issuer account itself **cannot** execute this transaction; only non-issuer holders may convert public balances to confidential form of its own MPT issuance. Issuers introduce supply exclusively through existing XLS-33 public issuance mechanisms. An issuer-controlled dedicated account participates in confidential MPTs by executing `ConfidentialMPTConvert` as a regular holder, with no special privileges. In all cases, `OutstandingAmount` (OA) and `ConfidentialOutstandingAmount` (COA) are maintained in plaintext according to existing invariants.

#### 3.6.1. Use Cases

- **Holder → self (public → confidential):**
  Public balance decreases and confidential balance increases; OA unchanged, COA increases (both in plaintext).
- **Issuer dedicated account → self (public → confidential):**
  After being funded publicly via XLS-33 issuance, the dedicated account converts its own balance like any holder; OA unchanged, COA increases.
- **Hybrid circulation:**
  Tokens may coexist in public and confidential form.

#### 3.6.2. Fields

| Field Name               | Required? | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                |
| :----------------------- | :-------- | :-------- | :------------ | :------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`        | Yes       | `string`  | `UINT16`      | N/A           | Identifies this as a `ConfidentialMPTConvert`, which is 85.                                                                                                                                                                |
| `Account`                | Yes       | `string`  | `ACCOUNTID`   | N/A           | The account initiating the conversion.                                                                                                                                                                                     |
| `MPTokenIssuanceID`      | Yes       | `string`  | `UINT192`     | N/A           | The unique identifier for the MPT issuance.                                                                                                                                                                                |
| `MPTAmount`              | Yes       | `string`  | `UINT64`      | N/A           | The public plaintext amount $inline$m$inline$ to convert.                                                                                                                                                                  |
| `HolderEncryptionKey`    | No        | `string`  | `BLOB`        | N/A           | The holder's 33-byte compressed ElGamal public key ($inline$pk_A$inline$). **Required** if initializing (no key registered). **Forbidden** if key already registered.                                                      |
| `HolderEncryptedAmount`  | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ElGamal ciphertext credited to the holder's $inline$CB\_{IN}$inline$.                                                                                                                                            |
| `IssuerEncryptedAmount`  | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ElGamal ciphertext credited to the issuer's mirror balance.                                                                                                                                                      |
| `AuditorEncryptedAmount` | No        | `string`  | `BLOB`        | N/A           | A 66-byte ElGamal Ciphertext for the auditor. **Required** if `AuditorEncryptionKey` is present on the issuance.                                                                                                           |
| `BlindingFactor`         | Yes       | `string`  | `UINT256`     | N/A           | The scalar value used to encrypt the amount. Used by validators to verify the ciphertexts match the plaintext `MPTAmount`. Its length is fixed at 32 bytes by the `UINT256` encoding, so no separate length check applies. |
| `ZKProof`                | No        | `string`  | `BLOB`        | N/A           | A 64-byte Schnorr Proof of Knowledge (PoK). **Required** only when `HolderEncryptionKey` is present. **MUST** be absent when `HolderEncryptionKey` is absent.                                                              |

**Notes:**

- This transaction performs **self-conversion only**; there is no `Receiver` field.
- Issuers introduce supply via existing XLS-33 public issuance. An issuer-controlled dedicated account executes this transaction as a regular holder.

#### 3.6.3. Transaction Fee

**Fee Structure:** Custom

The minimum fee is the standard transaction fee plus 9 times the base fee. For a single-signed transaction, this is 10 times the base fee. The extra fee is charged because zero-knowledge proof verification costs validators significantly more than processing a public MPT transaction.

#### 3.6.4. Failure Conditions

##### 3.6.4.1. Data Verification

1. The `ConfidentialTransfer` feature is not enabled on the ledger. (`temDISABLED`)
2. `Account` is the Issuer. (`temMALFORMED`)
3. `MPTAmount` exceeds the maximum allowable MPT amount (`0x7FFFFFFFFFFFFFFF`). (`temBAD_AMOUNT`)
4. `HolderEncryptionKey` is present and is not a valid 33-byte compressed elliptic curve point. (`temMALFORMED`)
5. `HolderEncryptionKey` is present but `ZKProof` is missing. (`temMALFORMED`)
6. `HolderEncryptionKey` is present and the length of `ZKProof` is not exactly 64 bytes. (`temMALFORMED`)
7. `HolderEncryptionKey` is absent but `ZKProof` is present. (`temMALFORMED`)
8. Any provided ciphertext (`HolderEncryptedAmount`, `IssuerEncryptedAmount`, or `AuditorEncryptedAmount`) is not exactly 66 bytes or does not hold two valid elliptic curve points. (`temBAD_CIPHERTEXT`)

##### 3.6.4.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The issuance does not have the `lsfMPTCanHoldConfidentialBalance` flag set, or has no registered `IssuerEncryptionKey`. (`tecNO_PERMISSION`)
3. The issuance has `AuditorEncryptionKey` set but the transaction does not include `AuditorEncryptedAmount`, or the issuance has no auditor key but the transaction includes `AuditorEncryptedAmount`. (`tecNO_PERMISSION`)
4. The holder's `MPToken` object does not exist. (`tecOBJECT_NOT_FOUND`)
5. The holder's `MPToken` is locked, or the entire issuance is locked. (`tecLOCKED`)
6. The issuance requires authorization (`lsfMPTRequireAuth`) and the holder is not authorized (`lsfMPTAuthorized` is not set on the holder's `MPToken`, and the holder is not a member of the issuance's `DomainID`). (`tecNO_AUTH`)
7. The holder does not have sufficient public MPT balance to cover the `MPTAmount`. (`tecINSUFFICIENT_FUNDS`)
8. No `HolderEncryptionKey` is provided in the transaction and the account does not have a registered `HolderEncryptionKey` on ledger. (`tecNO_PERMISSION`)
9. A public key is provided in the transaction, but the account already has a registered key. (`tecDUPLICATE`)
10. The `BlindingFactor` fails to reconstruct the provided ciphertexts given the plaintext `MPTAmount`, or the Schnorr `ZKProof` fails to verify the holder's knowledge of the secret key. (`tecBAD_PROOF`)

#### 3.6.5. State Changes

If the transaction is successful:

1. The holder's public **`MPTAmount`** is decreased by the converted amount.
2. The **`ConfidentialOutstandingAmount`** on the `MPTokenIssuance` object is increased by the converted amount.
3. The holder's **`HolderEncryptionKey`** is registered on their `MPToken` object if it was not already present.
4. The **`ConfidentialBalanceInbox`** and **`IssuerEncryptedBalance`** are updated by homomorphically adding `HolderEncryptedAmount` and `IssuerEncryptedAmount`. On the first conversion, they are set to these ciphertexts.
5. If the issuance has an auditor configured (`AuditorEncryptionKey` present), **`AuditorEncryptedBalance`** is likewise updated by homomorphically adding `AuditorEncryptedAmount`, or set to it on the first conversion.
6. If initializing confidential state for the first time, **`ConfidentialBalanceSpending`** is initialized with an encrypted zero and the version counter is set to 0.

#### 3.6.6. Example JSON

```json
{
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "TransactionType": "ConfidentialMPTConvert",
  "Fee": "100",
  "Sequence": 5,
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "MPTAmount": "1000",
  "HolderEncryptionKey": "038d...",
  "HolderEncryptedAmount": "AD3F...",
  "IssuerEncryptedAmount": "BC2E...",
  "AuditorEncryptedAmount": "C1A9...",
  "BlindingFactor": "EE21...",
  "ZKProof": "ABCD..."
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger. The issuance has an `AuditorEncryptionKey`, so `AuditorEncryptedAmount` is present. The `Fee` is the minimum for a single-signed transaction at a base fee of 10 drops.

### 3.7. Transaction: `ConfidentialMPTSend`

**Purpose:**
Performs a confidential transfer of MPT value between accounts while keeping the transfer amount hidden. The transferred amount is credited to the receiver’s confidential inbox balance (`CB_IN`) to avoid proof staleness; the receiver may later merge these funds into the spending balance (`CB_S`) via `ConfidentialMPTMergeInbox`.

This transaction honors **Deposit Authorization** and **Credentials** ([XLS-70 §3.7](../XLS-0070-credentials/README.md#37-transaction-common-fields)), ensuring that confidential transfers respect the same authorization requirements as standard MPT payments.

#### 3.7.1. Use Cases

- **Holder → holder (including any issuer-controlled dedicated account):**
  Confidential redistribution of value with the transfer amount hidden.
- **Dedicated account ↔ holder:**
  Confidential redistribution among non-issuer holders under identical rules.

#### 3.7.2. Fields

| Field Name                   | Required? | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                                                                    |
| :--------------------------- | :-------- | :-------- | :------------ | :------------ | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`            | Yes       | `string`  | `UINT16`      | N/A           | Identifies this as a `ConfidentialMPTSend`, which is 88.                                                                                                                                                                                                                                                                                       |
| `Account`                    | Yes       | `string`  | `ACCOUNTID`   | N/A           | The sender's XRPL account.                                                                                                                                                                                                                                                                                                                     |
| `Destination`                | Yes       | `string`  | `ACCOUNTID`   | N/A           | The receiver's XRPL account.                                                                                                                                                                                                                                                                                                                   |
| `DestinationTag`             | No        | `number`  | `UINT32`      | N/A           | Arbitrary tag identifying the reason for the transfer, or a hosted recipient at the destination. **Required** if the destination account has `lsfRequireDestTag` set.                                                                                                                                                                          |
| `MPTokenIssuanceID`          | Yes       | `string`  | `UINT192`     | N/A           | Identifier of the MPT issuance being transferred.                                                                                                                                                                                                                                                                                              |
| `SenderEncryptedAmount`      | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext used to homomorphically debit the sender's spending balance.                                                                                                                                                                                                                                                              |
| `DestinationEncryptedAmount` | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext credited to the receiver's inbox balance.                                                                                                                                                                                                                                                                                 |
| `IssuerEncryptedAmount`      | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext used to update the issuer mirror balance.                                                                                                                                                                                                                                                                                 |
| `ZKProof`                    | Yes       | `string`  | `BLOB`        | N/A           | A 946-byte bundle containing a **compact sigma proof** (192 bytes, proving ciphertext consistency across all recipients, amount linkage to `AmountCommitment`, and balance linkage to `BalanceCommitment`) and an **aggregated Bulletproof range proof** (754 bytes, proving both the transfer amount and remaining balance are non-negative). |
| `BalanceCommitment`          | Yes       | `string`  | `BLOB`        | N/A           | A 33-byte Pedersen commitment to the user's confidential spending balance.                                                                                                                                                                                                                                                                     |
| `AmountCommitment`           | Yes       | `string`  | `BLOB`        | N/A           | A 33-byte Pedersen commitment to the amount being transferred.                                                                                                                                                                                                                                                                                 |
| `AuditorEncryptedAmount`     | No        | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext for the auditor. **Required** if `AuditorEncryptionKey` is present on the issuance.                                                                                                                                                                                                                                       |
| `CredentialIDs`              | No        | `array`   | `Vector256`   | N/A           | 1 to 8 credential(s) to attach to the transaction for authorization purposes ([XLS-70 §3.7.1.1](../XLS-0070-credentials/README.md#3711-credentialids)).                                                                                                                                                                                        |

#### 3.7.3. Transaction Fee

**Fee Structure:** Custom

The minimum fee is the standard transaction fee plus 9 times the base fee. For a single-signed transaction, this is 10 times the base fee. The extra fee is charged because zero-knowledge proof verification costs validators significantly more than processing a public MPT transaction.

#### 3.7.4. Failure Conditions

##### 3.7.4.1. Data Verification

1. The `ConfidentialTransfer` feature is not enabled on the ledger. (`temDISABLED`)
2. `CredentialIDs` is present and the `Credentials` amendment is not enabled. (`temDISABLED`)
3. The sender is the issuer of the MPT. (`temMALFORMED`)
4. The sender and destination accounts are the same. (`temMALFORMED`)
5. The destination is the issuer of the MPT. (`temMALFORMED`)
6. Any required encrypted amount (`SenderEncryptedAmount`, `DestinationEncryptedAmount`, or `IssuerEncryptedAmount`), or the `AuditorEncryptedAmount` if present, is not exactly 66 bytes. (`temBAD_CIPHERTEXT`)
7. The `ZKProof` is not exactly 946 bytes. (`temMALFORMED`)
8. The `BalanceCommitment` or `AmountCommitment` is not a valid 33-byte compressed elliptic curve point. (`temMALFORMED`)
9. Any required encrypted amount, or the `AuditorEncryptedAmount` if present, does not hold two valid elliptic curve points. (`temBAD_CIPHERTEXT`)
10. `CredentialIDs` is present and is empty or has more than 8 entries. (`temMALFORMED`)
11. `fixCleanup3_4_0`: an entry of `CredentialIDs` is zero. (`temMALFORMED`) See [XLS-70.6 §3.1.1.1](../XLS-0070-credentials/70.6-fix-cleanup-3_4_0/README.md#3111-data-verification).
12. `CredentialIDs` contains a duplicate. (`temMALFORMED`)

##### 3.7.4.2. Protocol-Level Failures

1. The destination account does not exist. (`tecNO_TARGET`)
2. The destination account has `lsfRequireDestTag` set, but the transaction does not include a `DestinationTag`. (`tecDST_TAG_NEEDED`)
3. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
4. The issuance does not have the `lsfMPTCanTransfer` flag set. (`tecNO_AUTH`)
5. The issuance does not support confidential balance (`lsfMPTCanHoldConfidentialBalance` is not set). (`tecNO_PERMISSION`)
6. The issuance has a non-zero `TransferFee`. (`tecNO_PERMISSION`)
7. The issuance has no registered `IssuerEncryptionKey`. (`tecNO_PERMISSION`)
8. The issuance has `AuditorEncryptionKey` set but the transaction does not include `AuditorEncryptedAmount`, or the issuance has no auditor key but the transaction includes `AuditorEncryptedAmount`. (`tecNO_PERMISSION`)
9. The sender's `MPToken` object does not exist. (`tecOBJECT_NOT_FOUND`)
10. The sender's `MPToken` lacks `HolderEncryptionKey`, `ConfidentialBalanceSpending`, or `IssuerEncryptedBalance`. (`tecNO_PERMISSION`)
11. The destination's `MPToken` object does not exist. (`tecOBJECT_NOT_FOUND`)
12. The destination's `MPToken` lacks `HolderEncryptionKey`, `ConfidentialBalanceInbox`, or `IssuerEncryptedBalance`. (`tecNO_PERMISSION`)
13. The sender's balance is locked, or the destination's balance is locked. This includes a lock on the entire issuance. (`tecLOCKED`)
14. The issuance requires authorization (`lsfMPTRequireAuth`) and the sender, or the destination, is not authorized (`lsfMPTAuthorized` is not set on its `MPToken`, and it is not a member of the issuance's `DomainID`). (`tecNO_AUTH`)
15. The authorization checks in §3.7.4.2.1 fail.
16. The provided Zero-Knowledge Proof fails to verify equality or range constraints. (`tecBAD_PROOF`)
17. The sender account does not exist. The ledger runs this check before items 1 to 16. (`terNO_ACCOUNT`)

###### 3.7.4.2.1. Authorization Failures

The ledger runs items 1 to 3, and the `tecNO_PERMISSION` part of item 4, after items 1 to 14 above and before it verifies the proof. It deletes expired credentials with `tecEXPIRED` only after the proof passes.

1. A credential ID specified in `CredentialIDs` does not exist, does not belong to the sender, or is not accepted. (`tecBAD_CREDENTIALS`)
2. The destination account has Deposit Authorization enabled (`lsfDepositAuth`), the sender is not preauthorized, and the transaction has no `CredentialIDs`. (`tecNO_PERMISSION`)
3. The destination account has Deposit Authorization enabled (`lsfDepositAuth`), the sender is not preauthorized, and the credentials in `CredentialIDs` do not match a `DepositPreauth` entry of the destination. (`tecNO_PERMISSION`)
4. A credential in `CredentialIDs` is expired:
   - If deposit authorization otherwise passes and the proof passes, the ledger deletes the expired credentials and the transaction fails with `tecEXPIRED`. If the proof does not pass, the transaction fails with `tecBAD_PROOF` and the ledger deletes no credential.
   - If deposit authorization fails first because the credential issuer or type is not authorized, the transaction fails with `tecNO_PERMISSION` before the proof check, and the expired credentials are not deleted.

#### 3.7.5. State Changes

If the transaction is successful:

- **Sender Balance**: The sender's `ConfidentialBalanceSpending` is homomorphically decremented by `SenderEncryptedAmount`.
- **Sender Versioning**: The sender's `ConfidentialBalanceVersion` is incremented by 1 to prevent stale-proof replay.
- **Receiver Balance**: The receiver's `ConfidentialBalanceInbox` is homomorphically incremented by the **re-randomized** `DestinationEncryptedAmount`.
- **Issuer Mirrors**: The sender's `IssuerEncryptedBalance` is homomorphically decremented by `IssuerEncryptedAmount`, and the receiver's `IssuerEncryptedBalance` is homomorphically incremented by the **re-randomized** `IssuerEncryptedAmount`.
- **Auditor Mirrors**: If the issuance has an auditor configured (`AuditorEncryptionKey` present), the sender's `AuditorEncryptedBalance` is homomorphically decremented by `AuditorEncryptedAmount`, and the receiver's `AuditorEncryptedBalance` is homomorphically incremented by the **re-randomized** `AuditorEncryptedAmount`.
- **Expired Credentials**: If `CredentialIDs` names an expired credential, the ledger deletes it after the proof passes, and the transaction fails with `tecEXPIRED`. No confidential balance changes. If the proof does not pass, the transaction fails with `tecBAD_PROOF` and the ledger deletes no credential.
- **Receiver Versioning**: The receiver's `ConfidentialBalanceVersion` is **not** modified. Incoming transfers land in the inbox and therefore cannot invalidate proofs bound to the receiver's spending balance.
- **Global Supply**: Plaintext supply fields (`OA` and `COA`) remain unchanged.

**Note on re-randomization:** "Re-randomized" means that, before a ciphertext is credited to the receiver, an encryption of **zero** under the same public key is homomorphically added to it. The randomness for that zero encryption is the first 32 bytes of the `ZKProof` field. Since the added ciphertext encrypts 0, the credited value is unchanged; and since the randomness is read directly from the transaction, every validator derives identical ledger state. Only the three credit-side ciphertexts are treated this way, the ciphertexts subtracted from the sender are applied exactly as submitted. This prevents an attacker from choosing transfer randomness that cancels against a target holder's existing ciphertexts (see §5.8).

#### 3.7.6. Example JSON

```json
{
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "TransactionType": "ConfidentialMPTSend",
  "Fee": "100",
  "Sequence": 6,
  "Destination": "rBT9cUqK6UvpvZhPFNQ2qpUTin8rDokBeL",
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "SenderEncryptedAmount": "AD3F...",
  "DestinationEncryptedAmount": "DF4E...",
  "BalanceCommitment": "038A...",
  "AmountCommitment": "049B...",
  "IssuerEncryptedAmount": "BC2E...",
  "AuditorEncryptedAmount": "C1A9...",
  "CredentialIDs": ["DD40031C6C21164E7673...17D467CEEE9"],
  "ZKProof": "84af..."
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger. `CredentialIDs` is optional.

Net effect: Public balances unchanged; confidential balance is redistributed (sender CB_S ↓, receiver CB_IN ↑). OA (plaintext) unchanged; COA (plaintext) unchanged.

### 3.8. Transaction: `ConfidentialMPTMergeInbox`

**Purpose:** Moves all funds from the inbox balance into the spending balance, then resets the inbox to a canonical encrypted zero (EncZero). This ensures that proofs reference only stable spending balances and prevents staleness from incoming transfers.

This transaction respects **authorization** and **lock** constraints, ensuring that unauthorized or locked holders cannot merge funds.

#### 3.8.1. Use Cases

- A holder merges newly received confidential transfers into their spendable balance.
- An issuer-controlled dedicated account merges its own inbox into the spending balance, like any holder.
- Required periodically to combine funds before subsequent confidential sends.

#### 3.8.2. Fields

| Field Name          | Required? | JSON Type | Internal Type | Default Value | Description                                                                |
| :------------------ | :-------- | :-------- | :------------ | :------------ | :------------------------------------------------------------------------- |
| `TransactionType`   | Yes       | `string`  | `UINT16`      | N/A           | Identifies this as a `ConfidentialMPTMergeInbox` transaction, which is 86. |
| `Account`           | Yes       | `string`  | `ACCOUNTID`   | N/A           | The account performing the merge.                                          |
| `MPTokenIssuanceID` | Yes       | `string`  | `UINT192`     | N/A           | The unique identifier for the MPT issuance.                                |

#### 3.8.3. Transaction Fee

**Fee Structure:** Custom

The minimum fee is the standard transaction fee plus 9 times the base fee. For a single-signed transaction, this is 10 times the base fee. This transaction performs homomorphic operations on the holder's ciphertext balances. It carries no zero-knowledge proof, but pays the same fee as the other confidential MPT transactions.

#### 3.8.4. Failure Conditions

##### 3.8.4.1. Data Verification

1. The `ConfidentialTransfer` feature is not enabled. (`temDISABLED`)
2. The account submitting the transaction is the **Issuer**. (`temMALFORMED`)

##### 3.8.4.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The issuance does not have the `lsfMPTCanHoldConfidentialBalance` flag set. (`tecNO_PERMISSION`)
3. The user's `MPToken` object does not exist. (`tecOBJECT_NOT_FOUND`)
4. The user's `MPToken` object has not been initialized (missing `ConfidentialBalanceInbox`, `ConfidentialBalanceSpending`, or `HolderEncryptionKey`). (`tecNO_PERMISSION`)
5. The holder's `MPToken` is **locked** at the individual level (the `lsfMPTLocked` flag is set on the `MPToken`), or the entire token issuance is **locked** (the `lsfMPTLocked` flag is set on the `MPTokenIssuance`). (`tecLOCKED`)
6. The issuance requires authorization (`lsfMPTRequireAuth`) and the holder is not authorized (`lsfMPTAuthorized` is not set on the holder's `MPToken`, and the holder is not a member of the issuance's `DomainID`). (`tecNO_AUTH`)

#### 3.8.5. State Changes

If the transaction is successful:

- **Update Spending Balance:** The current `ConfidentialBalanceInbox` is homomorphically **added** to `ConfidentialBalanceSpending`.
- **Reset Inbox:** The `ConfidentialBalanceInbox` is reset to a canonical **encrypted zero**. This ensures the account is ready to receive new transfers without arithmetic errors.
- **Increment Version:** The `ConfidentialBalanceVersion` is incremented by 1. If the version reaches the maximum 32-bit integer value, it wraps around to 0.
- **Mirrors Untouched:** `IssuerEncryptedBalance` and `AuditorEncryptedBalance` are not written. They mirror the holder's _total_ confidential balance, and this transaction only moves value between `CB_IN` and `CB_S`, so that total is unchanged.
- **No-op with encrypted zero:** If either or both of `ConfidentialBalanceInbox` and `ConfidentialBalanceSpending` already contain an encrypted zero at the time of the merge, the transaction is still valid and succeeds. The inbox (EncZero) is homomorphically added to the spending balance (leaving it unchanged), the inbox is reset to EncZero, and `ConfidentialBalanceVersion` is still incremented. This is a valid no-op: no value moves, but the version bump still occurs, allowing holders to advance their proof version without any pending inbound funds.

#### 3.8.6. Example JSON

```json
{
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "TransactionType": "ConfidentialMPTMergeInbox",
  "Fee": "100",
  "Sequence": 7,
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9"
}
```

### 3.9. Transaction: `ConfidentialMPTConvertBack`

#### 3.9.1. Purpose: Convert confidential into public MPT value.

- For a holder: restore public balance from CB_S.
- For an issuer-controlled dedicated account: return confidential supply to public form (credited to the dedicated account’s public balance).

#### 3.9.2. Account Effects

- Confidential Supply (COA): Decreases (COA ↓).
- Total Supply (OA): Unchanged. (Tokens are converted to public form, not burned).
- Holder Public Balance: Increases.
- Holder Confidential Balance: Decreases.

The funds move between two balances of the same account. This transaction has no `CredentialIDs` field, and it does not check Deposit Authorization.

#### 3.9.3. Fields

| Field Name               | Required? | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                |
| :----------------------- | :-------- | :-------- | :------------ | :------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`        | Yes       | `string`  | `UINT16`      | N/A           | Identifies this as a `ConfidentialMPTConvertBack`, which is 87.                                                                                                                                                            |
| `Account`                | Yes       | `string`  | `ACCOUNTID`   | N/A           | The account performing the conversion.                                                                                                                                                                                     |
| `MPTokenIssuanceID`      | Yes       | `string`  | `UINT192`     | N/A           | The unique identifier for the MPT issuance.                                                                                                                                                                                |
| `MPTAmount`              | Yes       | `string`  | `UINT64`      | N/A           | The plaintext amount to credit to the public balance.                                                                                                                                                                      |
| `HolderEncryptedAmount`  | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext to be subtracted from the holder's `ConfidentialBalanceSpending`.                                                                                                                                     |
| `IssuerEncryptedAmount`  | Yes       | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext to be subtracted from the issuer's mirror balance.                                                                                                                                                    |
| `BlindingFactor`         | Yes       | `string`  | `UINT256`     | N/A           | The scalar value used to encrypt the amount. Used by validators to verify the ciphertexts match the plaintext `MPTAmount`. Its length is fixed at 32 bytes by the `UINT256` encoding, so no separate length check applies. |
| `AuditorEncryptedAmount` | No        | `string`  | `BLOB`        | N/A           | A 66-byte ciphertext for the auditor. **Required** if `AuditorEncryptionKey` is present on the issuance.                                                                                                                   |
| `BalanceCommitment`      | Yes       | `string`  | `BLOB`        | N/A           | A 33-byte cryptographic commitment to the user's confidential spending balance.                                                                                                                                            |
| `ZKProof`                | Yes       | `string`  | `BLOB`        | N/A           | An 816-byte bundle containing a **compact sigma proof** (128 bytes, proving balance ownership and key linkage) and a **single Bulletproof range proof** (688 bytes, proving the remaining balance is non-negative).        |

#### 3.9.4. Transaction Fee

**Fee Structure:** Custom

The minimum fee is the standard transaction fee plus 9 times the base fee. For a single-signed transaction, this is 10 times the base fee. The extra fee is charged because zero-knowledge proof verification costs validators significantly more than processing a public MPT transaction.

#### 3.9.5. Failure Conditions

##### 3.9.5.1. Data Verification

1. The `ConfidentialTransfer` feature is not enabled. (`temDISABLED`)
2. The account submitting the transaction is the Issuer. (`temMALFORMED`)
3. `MPTAmount` is zero or greater than the maximum allowable MPT amount (`0x7FFFFFFFFFFFFFFF`). (`temBAD_AMOUNT`)
4. The `BalanceCommitment` is not a valid 33-byte compressed elliptic curve point. (`temMALFORMED`)
5. Any provided ciphertext (`HolderEncryptedAmount`, `IssuerEncryptedAmount`, or `AuditorEncryptedAmount`) is not exactly 66 bytes or does not hold two valid elliptic curve points. (`temBAD_CIPHERTEXT`)
6. The `ZKProof` is not exactly 816 bytes. (`temMALFORMED`)

##### 3.9.5.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The issuance does not have the `lsfMPTCanHoldConfidentialBalance` flag set, or has no registered `IssuerEncryptionKey`. (`tecNO_PERMISSION`)
3. The issuance has `AuditorEncryptionKey` set but the transaction does not include `AuditorEncryptedAmount`, or the issuance has no auditor key but the transaction includes `AuditorEncryptedAmount`. (`tecNO_PERMISSION`)
4. The user's `MPToken` does not exist. (`tecOBJECT_NOT_FOUND`)
5. The user's `MPToken` is missing the `ConfidentialBalanceSpending`, `HolderEncryptionKey`, or `IssuerEncryptedBalance` fields. (`tecNO_PERMISSION`)
6. The global `ConfidentialOutstandingAmount` is less than the requested `MPTAmount`. (`tecINSUFFICIENT_FUNDS`)
7. The holder's `MPToken` is locked, or the entire issuance is locked. (`tecLOCKED`)
8. The issuance requires authorization (`lsfMPTRequireAuth`) and the holder is not authorized (`lsfMPTAuthorized` is not set on the holder's `MPToken`, and the holder is not a member of the issuance's `DomainID`). (`tecNO_AUTH`)
9. The `BlindingFactor` fails to verify the integrity of the ciphertexts, or the `ZKProof` fails the **compact sigma proof** check or the **Bulletproof range proof** check. (`tecBAD_PROOF`)

#### 3.9.6. State Changes

If the transaction is successful:

- **Public Balance:** The user's `MPTAmount` is increased by `MPTAmount`.
- **Global Supply:** The `ConfidentialOutstandingAmount` on the issuance is decreased by `MPTAmount`.
- **Spending Balance:** The `ConfidentialBalanceSpending` is updated via **homomorphic subtraction** of `HolderEncryptedAmount`.
- **Issuer Mirror:** The `IssuerEncryptedBalance` is updated via **homomorphic subtraction** of `IssuerEncryptedAmount`.
- **Auditor Mirror:** If the issuance has an auditor configured (`AuditorEncryptionKey` present), the `AuditorEncryptedBalance` is updated via **homomorphic subtraction** of `AuditorEncryptedAmount`.
- **Version:** The `ConfidentialBalanceVersion` is incremented by 1.

#### 3.9.7. Example JSON

```json
{
  "Account": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "TransactionType": "ConfidentialMPTConvertBack",
  "Fee": "100",
  "Sequence": 8,
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "MPTAmount": "500",
  "HolderEncryptedAmount": "AD3F...",
  "IssuerEncryptedAmount": "BC2E...",
  "AuditorEncryptedAmount": "C1A9...",
  "BlindingFactor": "12AB...",
  "BalanceCommitment": "038A...",
  "ZKProof": "ABCD..."
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger.

#### 3.9.8. Edge Case Analysis (Low-Volume Transaction Flow):

\*\* Alice, the issuer, funds her dedicated account with 50 ConfidentialMPT publicly, the dedicated account converts to confidential, performs a single confidential send of 20 to Bob (a holder), and then executes a ConvertBack of 30\.

Step 1. Issuer funds dedicated account, dedicated account converts (50\)

- Publicly revealed: Amount \= 50\.
- Ledger effect: OA ↑ 50, COA ↑ 50, IPB ↓ 50\.
- Outsiders now know: 50 CMPT entered confidential circulation.

Step 2. Confidential Send (Alice’s dedicated account → Bob, amount 20\)

- Public sees: sender \= Alice’s dedicated account, receiver \= Bob, ciphertexts, ZKPs.
- Amount 20 is hidden.
- Ledger effect: OA, COA, IPB unchanged (just redistribution).

Step 3. _ConvertBack_ (Alice’s dedicated account, 30\)

- Publicly revealed: Amount \= 30\.
- Ledger effect: OA unchanged, COA ↓ 30, IPB ↑ 30
- Alice’s confidential balance is now 0, but outsiders cannot know this since ElGamal ciphertexts for 0 look indistinguishable from nonzero.

##### 3.9.8.1. What Outsiders can Infer:

- Net change in the confidential pool is 50  −  30  = 20\. So, 20 CMPT remain somewhere in confidential circulation.
- But they cannot know whether Bob got 20, 15, 5, or even 0 — because Alice’s dedicated account may still hold some of the 20\.

##### 3.9.8.2. Why no exact leakage:

- ElGamal ciphertexts are randomized: encrypting 0 produces a different-looking ciphertext each time.
- Outsiders cannot look at the dedicated account’s balance ciphertext and say it is zero.
- Thus, they cannot deduce whether Alice’s dedicated account was emptied or kept some confidential balance.

**Note:** This design allows tokens to move between public and private states. While the Convert and ConvertBack transactions show their amounts to provide this flexibility, they still protect the privacy of individual balances and transfers. Observers can only see the total change in circulation, not how the private supply is shared among holders. ElGamal randomization makes it impossible to tell the difference between accounts with zero balances. This ensures that outsiders cannot know if a specific account is empty or still holds private tokens.

### 3.10. Transaction: `ConfidentialMPTClawback`

Clawback involves the issuer forcibly reclaiming funds from a holder's account. This action is fundamentally incompatible with standard confidential transfers, as the issuer does not possess the holder's private ElGamal key and therefore cannot generate the required ZKPs for a normal ConfidentialMPTSend. To solve this, the protocol introduces a single and privileged transaction that allows an issuer to verifiably reclaim funds in one uninterruptible step.

This issuer-only transaction is designed to forcibly burn a holder's entire confidential balance, permanently removing those tokens from circulation. Both `OutstandingAmount` (OA) and `ConfidentialOutstandingAmount` (COA) are reduced, effectively destroying the tokens rather than returning them to the issuer's reserve.

#### 3.10.1. How the Clawback Process Works

1. Issuer Decrypts and Prepares: The issuer takes the `IssuerEncryptedBalance` ciphertext from the HolderToClawback's MPToken object and uses its own private key to decrypt it, revealing the holder's total confidential balance, m.
2. Issuer Submits Transaction: The issuer creates and signs a ConfidentialMPTClawback transaction, setting the `MPTAmount` field to m. It also generates and includes a compact Clawback sigma proof.
3. Validator Verification and Execution: Validators receive the transaction and perform a series of checks and state changes as a single:
   - Verification: They first confirm the transaction was signed by the token Issuer and that the ZKProof is valid. The proof provides cryptographic certainty that `MPTAmount` is the true value hidden in the holder's on-ledger ciphertext.
   - Ledger Changes: If the proof is valid, the validators execute all of the following changes at once:
     1. The `ConfidentialBalanceSpending` and `ConfidentialBalanceInbox` are set to a valid encryption of zero.
     2. The global `ConfidentialOutstandingAmount` (COA) is decreased by `MPTAmount`.
     3. The global `OutstandingAmount` (OA) is decreased by `MPTAmount`, burning the clawed-back tokens. The funds are permanently removed from circulation and are **not** credited to any account.

**Note**: We recommend locking the MPT before clawing back. This prevents the holder from sending any more mpt transactions while the clawback is in progress.

#### 3.10.2. Fields

| Field Name          | Required? | JSON Type | Internal Type | Default Value | Description                                                                                                                           |
| :------------------ | :-------- | :-------- | :------------ | :------------ | :------------------------------------------------------------------------------------------------------------------------------------ |
| `TransactionType`   | Yes       | `string`  | `UINT16`      | N/A           | Identifies this as a `ConfidentialMPTClawback` transaction, which is 89.                                                              |
| `Account`           | Yes       | `string`  | `ACCOUNTID`   | N/A           | The **Issuer** account sending the transaction.                                                                                       |
| `Holder`            | Yes       | `string`  | `ACCOUNTID`   | N/A           | The account from which funds are being clawed back.                                                                                   |
| `MPTokenIssuanceID` | Yes       | `string`  | `UINT192`     | N/A           | The unique identifier for the MPT issuance.                                                                                           |
| `MPTAmount`         | Yes       | `string`  | `UINT64`      | N/A           | The plaintext total amount being removed.                                                                                             |
| `ZKProof`           | Yes       | `string`  | `BLOB`        | N/A           | A 64-byte **AND-composed compact Clawback sigma proof** proving that the `IssuerEncryptedBalance` encrypts the plaintext `MPTAmount`. |

This single transaction securely and verifiably burns the holder's confidential balance, removing the tokens from circulation without crediting them to any account, while ensuring the integrity of the ledger's public accounting is perfectly maintained.

#### 3.10.3. Transaction Fee

**Fee Structure:** Custom

The minimum fee is the standard transaction fee plus 9 times the base fee. For a single-signed transaction, this is 10 times the base fee. The extra fee is charged because zero-knowledge proof verification costs validators significantly more than processing a public MPT transaction.

#### 3.10.4. Failure Conditions

##### 3.10.4.1. Data Verification

1. The `ConfidentialTransfer` feature is not enabled. (`temDISABLED`)
2. The `Account` is not the issuer of the `MPTokenIssuanceID`. (`temMALFORMED`)
3. The `Account` is attempting to claw back from itself (`Account` == `Holder`). (`temMALFORMED`)
4. `MPTAmount` is zero or greater than the maximum allowable MPT amount (`0x7FFFFFFFFFFFFFFF`). (`temBAD_AMOUNT`)
5. The `ZKProof` is not exactly 64 bytes. (`temMALFORMED`)

##### 3.10.4.2. Protocol-Level Failures

1. The `Holder` account does not exist. (`tecNO_TARGET`)
2. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
3. The issuance is missing the `IssuerEncryptionKey`. (`tecNO_PERMISSION`)
4. The issuance does not have the `lsfMPTCanClawback` flag set. (`tecNO_PERMISSION`)
5. The issuance does not have the `lsfMPTCanHoldConfidentialBalance` flag set. (`tecNO_PERMISSION`)
6. The holder's `MPToken` object does not exist. (`tecOBJECT_NOT_FOUND`)
7. The holder's `MPToken` is missing the `IssuerEncryptedBalance`. (`tecNO_PERMISSION`)
8. The holder's `MPToken` is missing the `HolderEncryptionKey`. (`tecNO_PERMISSION`)
9. The `MPTAmount` exceeds the global `ConfidentialOutstandingAmount`, or exceeds the global `OutstandingAmount`. (`tecINSUFFICIENT_FUNDS`)
10. The ZKP fails to prove that the `IssuerEncryptedBalance` (the mirror balance) encrypts the plaintext `MPTAmount`. (`tecBAD_PROOF`)

#### 3.10.5. State Changes

If the transaction is successful, the holder's confidential state is reset, and the tokens are removed from the total supply:

- **Holder State Reset:**
  - `ConfidentialBalanceInbox` is set to the canonical **Encrypted Zero** under `HolderEncryptionKey`.
  - `ConfidentialBalanceSpending` is set to the canonical **Encrypted Zero** under `HolderEncryptionKey`.
  - `IssuerEncryptedBalance` is set to the canonical **Encrypted Zero** under `IssuerEncryptionKey`.
  - `AuditorEncryptedBalance` (if present) is set to the canonical **Encrypted Zero** under `AuditorEncryptionKey`.
  - `ConfidentialBalanceVersion` is **incremented by 1**.
- **Supply Reduction:**
  - The global `ConfidentialOutstandingAmount` (COA) is decreased by `MPTAmount`.
  - The global `OutstandingAmount` (OA) is decreased by `MPTAmount`.

#### 3.10.6. Example JSON

```json
{
  "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "TransactionType": "ConfidentialMPTClawback",
  "Fee": "100",
  "Sequence": 1240,
  "Holder": "rajgkBmMxmz161r8bWYH7CQAFZP5bA9oSG",
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "MPTAmount": "1000",
  "ZKProof": "a1b2..."
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger.

### 3.11. Transaction: `MPTokenIssuanceSet`

The existing `MPTokenIssuanceSet` transaction is extended to manage the confidential lifecycle of an MPT issuance. This includes enabling confidential balance status and registering encryption keys.

#### 3.11.1. Usage & Mutability

This transaction is the only method to register keys, and the only method to enable the confidential balance status (via the `Flags` field with the `tfMPTSetCanHoldConfidentialBalance` bit flag) of an issuance after it is created. `MPTokenIssuanceCreate` can enable the status at creation (§3.4.4.2). However, these actions are subject to strict state constraints to prevent funds from becoming locked or un-auditable.

**Key Registration:** Encryption keys (`IssuerEncryptionKey` and `AuditorEncryptionKey`) can be set in the same transaction that enables the `lsfMPTCanHoldConfidentialBalance` flag using `tfMPTSetCanHoldConfidentialBalance`, allowing issuers to enable confidential transfers and register keys in a single atomic operation.

#### 3.11.2. Fields

The following fields are introduced by this extension to support encryption key registration on the `MPTokenIssuance` object:

| Field Name             | Required? | JSON Type | Internal Type | Description                                                                      |
| :--------------------- | :-------- | :-------- | :------------ | :------------------------------------------------------------------------------- |
| `IssuerEncryptionKey`  | No        | `string`  | `BLOB`        | The 33-byte EC-ElGamal public key used for the issuer's mirror balances.         |
| `AuditorEncryptionKey` | No        | `string`  | `BLOB`        | The 33-byte EC-ElGamal public key used for regulatory oversight (if applicable). |

The following existing field is extended with a new bit flag to support enabling the confidential balance feature post-issuance:

| Field Name       | Required? | JSON Type | Internal Type | Description                                                                                |
| :--------------- | :-------- | :-------- | :------------ | :----------------------------------------------------------------------------------------- |
| `ImmutableFlags` | No        | `number`  | `UINT32`      | Indicates which fields or flags of this token issuance can NOT be modified after creation. |

#### 3.11.3. Flags

The following bit flag is added to the `Flags` field to enable the confidential balance feature:

| Flag Name                            | Hex Value    | Decimal Value | Description                                                                                                                              |
| :----------------------------------- | :----------- | :------------ | :--------------------------------------------------------------------------------------------------------------------------------------- |
| `tfMPTSetCanHoldConfidentialBalance` | `0x00000100` | 256           | Sets the `lsfMPTCanHoldConfidentialBalance` flag on the `MPTokenIssuance`. Only valid if `lsifMPTCanHoldConfidentialBalance` is not set. |

**Usage Notes:**

- These flags can only be used if the `lsifMPTCanHoldConfidentialBalance` flag was **not** set under `ImmutableFlags` during `MPTokenIssuanceCreate`.
- Setting `tfMPTSetCanHoldConfidentialBalance` enables confidential transfers for the token.
- Enabling confidential transfers is one-way: there is no flag to clear `lsfMPTCanHoldConfidentialBalance` once it has been set.

#### 3.11.4. Transaction Fee

The fee for this transaction does not change.

#### 3.11.5. Failure Conditions

##### 3.11.5.1. Data Verification

1. The transaction sets `tfMPTSetCanHoldConfidentialBalance` or `lsifMPTCanHoldConfidentialBalance` while the `DynamicMPT` amendment is not enabled. (`temDISABLED`)
2. The `ConfidentialTransfer` feature is not enabled and the transaction supplies `IssuerEncryptionKey` or `AuditorEncryptionKey`, sets `tfMPTSetCanHoldConfidentialBalance`, or sets `lsifMPTCanHoldConfidentialBalance` in `ImmutableFlags`. (`temDISABLED`)
3. The transaction attempts to mutate confidential amount fields while also acting as a Holder, that is, it includes `Holder` together with `IssuerEncryptionKey`, `AuditorEncryptionKey`, or `tfMPTSetCanHoldConfidentialBalance`. (`temMALFORMED`)
4. The transaction sets a non-zero `TransferFee` and `tfMPTSetCanHoldConfidentialBalance` in the same transaction (see §3.4.5). (`temBAD_TRANSFER_FEE`)
5. The transaction contains `AuditorEncryptionKey` but does **not** contain `IssuerEncryptionKey`. (`temMALFORMED`)
6. The provided `IssuerEncryptionKey` or `AuditorEncryptionKey` is not a valid 33-byte compressed elliptic curve point. (`temMALFORMED`)

##### 3.11.5.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The transaction attempts to use `tfMPTSetCanHoldConfidentialBalance`, but the `lsifMPTCanHoldConfidentialBalance` flag is set in `ImmutableFlags`. (`tecNO_PERMISSION`)
3. The transaction sets a non-zero `TransferFee` while the issuance already has `lsfMPTCanHoldConfidentialBalance` (see §3.4.5). (`tecNO_PERMISSION`)
4. The transaction provides a `IssuerEncryptionKey` (or Auditor Key), but the issuance object **already** has one. (`tecNO_PERMISSION`)
5. The transaction sets `tfMPTSetCanHoldConfidentialBalance` while the issuance already has a non-zero `TransferFee` (see §3.4.5). (`tecNO_PERMISSION`)
6. The transaction provides a `IssuerEncryptionKey` or `AuditorEncryptionKey`, but the issuance does not have the `lsfMPTCanHoldConfidentialBalance` flag enabled.
   - **Exception:** Keys can be set if the `lsfMPTCanHoldConfidentialBalance` flag is being enabled in the same transaction via `tfMPTSetCanHoldConfidentialBalance`. (`tecNO_PERMISSION`)
7. The transaction attempts to upload keys or set `tfMPTSetCanHoldConfidentialBalance`, but `ConfidentialOutstandingAmount` is greater than zero (tokens are already in confidential circulation). (`tecNO_PERMISSION`)

#### 3.11.6. State Changes

If successful:

- **Flags:** If `tfMPTSetCanHoldConfidentialBalance` is set, the `lsfMPTCanHoldConfidentialBalance` flag is set. The flag is never cleared.
- **Keys:** The `IssuerEncryptionKey` and/or `AuditorEncryptionKey` are stored on the `MPTokenIssuance` ledger entry.

#### 3.11.7. Example JSON

##### 3.11.7.1. Enabling Confidential Balance Feature

```json
{
  "Account": "rf1BiGeXwwQoi8Z2ueFYTEXSwuJYfV2Jpn",
  "TransactionType": "MPTokenIssuanceSet",
  "Fee": "10",
  "Sequence": 1236,
  "MPTokenIssuanceID": "000004D24B4E9C06F24296074F7BC48F92A97916C6DC5EA9",
  "Flags": 256,
  "IssuerEncryptionKey": "028d...",
  "AuditorEncryptionKey": "037c..."
}
```

Hex values that end in `...` are shortened. A real value has the size that the field table gives. This is an example. It is not taken from a ledger. `Flags` 256 is `tfMPTSetCanHoldConfidentialBalance`.

This transaction enables the confidential balance feature by setting the `tfMPTSetCanHoldConfidentialBalance` bit flag in the `Flags` field, and simultaneously registers the encryption keys in the same atomic operation. This demonstrates that keys can be set when the `lsfMPTCanHoldConfidentialBalance` flag is being enabled in the same transaction.

### 3.12. Operational Considerations

Issuers must choose between enabling transfer fees and enabling confidential transfers — these two features are mutually exclusive on the same `MPTokenIssuance`. `ConfidentialMPTSend` will fail with `tecNO_PERMISSION` if the issuance has a non-zero `TransferFee`.

## 4. Rationale

This section records why the design looks the way it does, which alternatives were considered, and which trade-offs were accepted. The normative rules themselves are in §3.4 through §3.11.

### 4.1. Issuer Participation Through a Dedicated Account

Under XLS-33, issuers don't hold MPTokens directly on their issuance object—OutstandingAmount only tracks tokens held by ordinary accounts. Changing OutstandingAmount to include issuer holdings would break accounting for existing MPTs, while tracking issuer holdings separately would destroy the safety check anchoring encrypted supply to plaintext supply. Instead, the issuer simply uses a dedicated holder account (§3.3.1), allowing its balance to be tracked in OutstandingAmount like any other user's.

### 4.2. Parallel Ciphertexts for the Issuer and Auditor

A confidential balance is stored as parallel ciphertexts of the same value under the holder's key, the issuer's key, and optionally an auditor's key (§3.3.3). Encrypting only under the holder's key would leave the issuer unable to verify its own supply and would leave no compliance path short of voluntary disclosure by each holder. Compact sigma proofs bind the parallel ciphertexts to a single hidden value, so a holder cannot present different amounts to different readers.

### 4.3. Amounts Are Revealed on Conversion

`ConfidentialMPTConvert` and `ConfidentialMPTConvertBack` disclose their amounts in plaintext, unlike `ConfidentialMPTSend`. Hiding them would require proving in zero knowledge that the public balance change matches the confidential one, and would force `OutstandingAmount` and `ConfidentialOutstandingAmount` to be tracked as ciphertexts. Keeping both totals in plaintext is what makes the supply invariants in §3.4.9 checkable at all. §3.9.8 works through the resulting leakage for a low-volume flow.

### 4.4. Incompatibility with Percentage Transfer Fees

XLS-33 transfer fees are based on a percentage of the amount being sent, but ConfidentialMPTSend intentionally hides that amount. To charge the fee correctly, you’d have to either reveal the transfer amount, trust the sender to report it honestly, or add a new zero-knowledge proof to verify the fee math.

Revealing the amount ruins privacy, and adding complex zero-knowledge proofs isn't worth the overhead for a feature issuers can just turn off. Because of this, an issuance cannot use both transfer fees and confidential transfers (§3.4.5).

### 4.5. A Flat Fee Multiplier

Every confidential transaction pays the standard transaction fee plus 9 times the base fee, which is 10 times the base fee for a single-signed transaction. Pricing each transaction type in proportion to its actual verification cost was considered and rejected as unnecessary complexity, with the consequence that `ConfidentialMPTMergeInbox`, which carries no proof at all, pays the same multiplier as `ConfidentialMPTSend`.

### 4.6. Proof System

An earlier version of this design used separate equality and range proofs in each transaction. Those were replaced by a single compact sigma proof per transaction type, which bundles the statements into a fixed-size blob verified in one pass and reduced the `ConfidentialMPTSend` sigma component from roughly 619 bytes to 192 bytes (§A.11). Range proofs use Bulletproofs, aggregated where a transaction must prove more than one range; their verification remains the dominant cost (§B.2).

The scheme is EC-ElGamal over secp256k1 and is not quantum-safe. Migration to a post-quantum construction is an open research area (§A.13).

## 5. Security Considerations

Confidential MPTs introduce cryptographic mechanisms that require careful validation and enforcement. This section summarizes key privacy guarantees, auditability mechanisms, proof requirements, and considerations against potential attack vectors.

### 5.1. Privacy Properties

Confidential MPT transactions are designed to minimize information leakage while preserving verifiability of supply and balances. Validators and external observers see only ciphertexts and ZKPs and never learn the underlying amounts except where amounts are already revealed in XLS-33 semantics.

#### 5.1.1. Publicly Visible Information

- Transaction type (ConfidentialMPTConvert, ConfidentialMPTSend, etc.).
- Involved accounts (Account, Issuer, Destination).
- MPTokenIssuanceID.
- Ciphertexts (ElGamal pairs under holder, issuer, optional auditor keys).
- ZKPs (non-interactive proofs of correctness).
- For issuer funding (issuer sends public MPT to dedicated account, which then converts): Amount is revealed, consistent with visible mint events in XLS-33.
- Whether a stored ciphertext is a canonical encrypted zero. Because that value is deterministic, anyone can compare a stored ciphertext against the known encrypted zero for that account; if they match, the balance is known to be exactly 0. This applies to a newly initialized spending balance and to a reset inbox. Non-zero ciphertexts remain opaque.

Note: `tecBAD_PROOF` and the other `tec` codes named in this specification are applied to the ledger: the fee is charged and the transaction is recorded in full, ciphertexts included, even though no confidential balance changed. A submitter can set `fail_hard` when submitting to request that the receiving node discard a locally failing `tec` result instead of applying it, and that node will not relay, queue, or apply the transaction; this does not prevent the transaction from being recorded if it is submitted to (or relayed by) another node. This only takes effect when the transaction already fails at that node, so it does not cover a proof that verifies on submission and fails later against changed ledger state.

#### 5.1.2. Hidden Information

- Amounts moved in ConfidentialMPTSend, ConfidentialMPTMergeInbox.
- Holder balances (except their public balance field).
- Distribution of confidential supply across holders.

#### 5.1.3. Transaction-Type Privacy Notes

- Convert (holder):
  - Public → Confidential: Amount is revealed once, but only as a conversion event.
  - Thereafter, spending is hidden.
  - OA unchanged, COA ↑.
- Send:
  - No amounts revealed.
  - OA unchanged, COA unchanged.
- Merge:
  - No amounts revealed.
  - OA unchanged, COA unchanged.
- Convert back:
  - Amount revealed.
  - OA unchanged, COA ↓.

### 5.2. Auditability & Compliance

The Confidential MPT model is designed to provide robust privacy for individual transactions while ensuring both the integrity of the total token supply and a high degree of flexibility for regulatory compliance and auditing.

#### 5.2.1. On-Chain Selective Disclosure

On-chain selective disclosure provides cryptographically enforced auditability directly on the ledger.

- Auditor-Specific Encryption: When an auditor is set, each confidential balance is dually encrypted under the designated auditor's public key and stored in the AuditorEncryptedBalance field on the ledger.
- Independent Verification: This allows the auditor to use their own private key to independently decrypt and verify any holder's balance at any time, without needing cooperation from the issuer or the holder.
- Adding or Replacing an Auditor After Issuance: This is not possible with this amendment. [XLS-99 §3.2.4](../XLS-0099-confidential-mpt-key-rotation/README.md#324-key-rotation-model) (Confidential MPT Key Rotation, a Draft) addresses this.

#### 5.2.2. Foundational Elements for Public Integrity

This model is built upon foundational elements that ensure the integrity of the total token supply remains publicly verifiable at all times.

- Issuer Ciphertexts (`IssuerEncryptedBalance`): Every confidential balance is dually encrypted under the issuer's public key. This allows the issuer to monitor aggregate confidential circulation and reconcile it with public issuance.
- Confidential Outstanding Amount (COA): This plaintext field on the ledger tracks the aggregate total of all non-issuer confidential balances. It provides a global, public view of the confidential supply, allowing any observer to validate the system's most important invariant: OutstandingAmount ≤ MaximumAmount.

#### 5.2.3. Example Audit Flows

- Public Supply Audit (No Keys Required)
  1. An observer reads the public ledger fields: OA, COA, and MA.
  2. They validate the invariant OA ≤ MA.
  3. They can conclude that the total supply is within its defined limits without seeing any individual balances.
- Selective Disclosure Audit (Auditor Uses Own Key)
  1. A regulator is designated as an auditor under the on-chain policy.
  2. The auditor fetches a holder’s ledger object and uses their own private key to decrypt the `AuditorEncryptedBalance` field, revealing the holder's confidential balance.
  3. This balance can be cross-checked against the global COA for consistency.

### 5.3. Proof Requirements

Every confidential transaction must carry appropriate ZKPs:

- Convert: Deterministic ElGamal verification using the disclosed
  blinding factor. If a new holder key is registered, a Schnorr
  Proof of Knowledge is required.
- Send: compact sigma proof (ciphertext consistency, amount linkage, and balance linkage) and aggregated range proof (transfer amount and remaining balance are non-negative).
- Optional auditor keys: The auditor ciphertext is covered by the same compact sigma proof; no separate proof is required.

### 5.4. Confidential Balance Consistency

- Each confidential balance entry maintains parallel ciphertexts:
- Holder key (spendable balance).
- Issuer key.
- Auditor key(s), if enabled.
- Validators require a proof that all ciphertexts encrypt the same plaintext, preventing divergence between views.

### 5.5. Dedicated Account Model

- The issuer account cannot hold or convert to confidential balances. Issuers who wish to participate in confidential circulation may optionally use a dedicated holder account (Confidential Vault), which is treated as a standard non-issuer holder of its own MPT issuance.
- Prevents redefinition of OA semantics and keeps compatibility with XLS-33.
- Validators enforce that `ConfidentialMPTConvert` from the issuer account is invalid.

### 5.6. Privacy Guarantees

- Transaction amounts are hidden in all confidential transfers except:
  - Issuer mint events (already visible in legacy MPTs).
  - Conversion from public → confidential, where only the converted amount is disclosed once.
- Redistribution among holders (including any issuer-controlled dedicated account) leaks no amounts.

### 5.7. Auditor & Compliance Controls

- If auditor is set, ciphertexts under auditor keys are validated by the compact sigma proof alongside holder, issuer, and other recipient ciphertexts.
- Prevents issuers from selectively encrypting incorrect balances for auditors.
- Selective disclosure allows compliance without undermining public confidentiality.

### 5.8. Attack Surface & Mitigations

- Replay attacks: Transactions bound to unique ledger indices/versions; proofs must include domain separation.
- Malformed ciphertexts: Validators reject invalid EC points.
- Balance underflow: Range proofs prevent spending more than available.
- Ciphertext cancellation: Homomorphic addition adds the ciphertexts' randomness, so ciphertexts with randomness `r` and `−r` sum to the point at infinity, which is not representable and makes the update fail. Because the canonical encrypted zero is deterministic, its randomness is publicly computable, so an attacker free to choose the transfer randomness could cancel it against a target holder's existing ciphertexts and permanently break their `ConfidentialMPTMergeInbox` or auditor-balance update. Any holder of the issuance can attempt this with an unsolicited, arbitrarily small transfer, since incoming confidential transfers cannot be refused. Mitigated by re-randomizing the credit-side ciphertexts (§3.7.5) with the proof's Fiat–Shamir challenge, which the attacker cannot steer.
- Auditor collusion: An auditor sees balances only if the issuer has registered that auditor's public key as `AuditorEncryptionKey` field, and only by decrypting `AuditorEncryptedBalance` with the auditor's own private key; public supply integrity remains trustless regardless.
- Issuer misbehavior: Enforced by supply invariants and public COA/OA/MA checks.

# Appendix

## Appendix A: FAQ

This section addresses common questions about Confidential MPTs and their design choices, ranging from basic functionality to advanced research topics.

### A.1 Can confidential and public balances coexist?

Yes, holders, including any issuer-controlled dedicated account, may simultaneously maintain both public and confidential balances of the same MPT, fully supporting hybrid ecosystems with explicit conversions between the two using ConfidentialMPTConvert transactions.

### A.2 Why introduce a separate Merge transaction?

A separate Merge transaction is introduced because incoming transfers could cause proofs to become stale if all balances were in a single field, while split balances (CB_S and CB_IN) isolate proofs to a stable spending balance, allowing the Merge transaction to consolidate funds deterministically and update the version counter without requiring a proof, making it cheap to validate.

### A.3 What happens if a user forgets to merge their inbox?

If a user forgets to merge their inbox, incoming funds will accumulate in CB_IN, remaining safe but unable to be spent until they are consolidated into CB_S via a merge, therefore wallets are expected to perform this merge before a send if necessary.

### A.4 Can confidential transactions be used in DEX, escrow, or checks?

No, this version of confidential MPT extensions focuses solely on regular confidential MPT payments between accounts, as integration with XRPL’s DEX, escrow, or checks would require further research into how to represent offers or locked balances without revealing their amounts.

### A.5 How does compliance fit in?

Compliance is supported by storing each confidential balance as parallel ciphertexts under the holder’s key (CB_S/CB_IN), the issuer’s key (`IssuerEncryptedBalance`), and an optional auditor’s key (`AuditorEncryptedBalance`) if enabled, with ZKPs ensuring all ciphertexts encrypt the same value, allowing the public to verify supply limits via issuer ciphertexts and auditors to decrypt balances if permitted.

### A.6 What happens if a holder loses their ElGamal private key?

If a holder loses their ElGamal private key, they will be unable to decrypt or spend their confidential balances, which will remain valid on-ledger but are effectively locked and irrecoverable by that holder.

### A.7 What prevents replay or proof reuse?

Replay and proof reuse are prevented because all ZKPs are transcript-bound with domain separation, meaning the binding includes the transaction type, the submitting account, the `MPTokenIssuanceID`, and the transaction sequence or ticket number. A `ConfidentialMPTSend` proof also binds the destination and the sender's `ConfidentialBalanceVersion`, a `ConfidentialMPTConvertBack` proof binds the `ConfidentialBalanceVersion`, and a `ConfidentialMPTClawback` proof binds the `Holder`, so attempting to replay a proof in another context will result in a failed verification.

### A.8 Are confidential transactions more expensive than standard MPT transactions?

Yes, confidential transactions are more expensive than standard MPT transactions as they include extra ciphertexts and ZKPs, which increase both transaction size and verification cost, though efficiency remains a design goal with lightweight proofs and future aggregation possibilities.

### A.9 What happens if validators cannot verify a ZKP?

If validators cannot verify a ZKP, the transaction is rejected during consensus, functioning identically to an invalid signature and thus preventing malformed or incorrect confidential balances from entering the ledger.

### A.10 Why can't the issuer account hold confidential balances of its own MPT Issuance?

The issuer account has a special role on the ledger: its balance is excluded from `OutstandingAmount` to preserve the XLS-33 accounting invariant. Allowing the issuer to hold confidential balances directly would break this invariant, since COA and OA would need to account for the issuer's hidden balance. Instead, an issuer that wishes to participate in confidential circulation uses an optional dedicated holder account (Confidential Vault), which is treated as a standard non-issuer holder. Its confidential balance is included in both OA and COA, keeping all accounting consistent and validators able to enforce `OA ≤ MaximumAmount` without decryption. (See §4.1 for the full rationale.)

### A.11 Will proofs be optimized in future versions?

The original design employed separate range and equality proofs for each transaction. This has been superseded by the compact sigma proof construction, which replaces the separate sigma proofs with a single fixed-size proof per transaction type, reducing the `ConfidentialMPTSend` sigma component from ~619 bytes to 192 bytes (a 27% reduction in total transaction size). Further optimizations to range proof aggregation or batched verification may be explored in future versions. (See §4.6 for the full rationale.)

### A.12 Can there be more than one auditor?

At present, the protocol supports only a single optional auditor. Future extensions could explore multi-auditor setups, potentially leveraging advanced cryptographic techniques such as threshold encryption or more sophisticated policy-driven key distribution mechanisms.

### A.13 Is the system quantum-safe?

Today's design relies on EC-ElGamal over secp256k1, which is not considered quantum-safe. The long-term plan includes migrating to post-quantum friendly schemes, such as those based on lattice cryptography. The specific migration path and timeline for achieving quantum resistance remain an open area of research.

### A.14 Why require explicit Merge instead of eliminating it in future?

The explicit MergeInbox transaction is currently required because it deterministically solves the issue of "staleness," ensuring that all received funds are consolidated before spending. While issuers and wallets might prefer less operational overhead, the current design offers clear, verifiable guarantees. Future designs may revisit whether we can eliminate this explicit merge requirement.

### A.15 Can an issuance use both confidential balances and a transfer fee?

No. As specified in §3.4.5, an issuance cannot have both a non-zero `TransferFee` and `lsfMPTCanHoldConfidentialBalance` enabled. Issuers should note that this choice is effectively permanent:

- Once `lsfMPTCanHoldConfidentialBalance` is enabled it cannot be disabled (§3.4.4.3), so the issuance can never charge a non-zero `TransferFee` afterwards.
- An issuance that currently charges a `TransferFee` must reduce it to zero before confidential balances can be enabled. This is only possible if the transfer fee was not declared immutable; otherwise the issuer would need to create a new issuance.
- Both steps above (lowering the `TransferFee` and enabling `lsfMPTCanHoldConfidentialBalance` after creation) require the DynamicMPT amendment (XLS-94) in addition to ConfidentialTransfer. Until DynamicMPT is enabled, confidential balances can only be enabled when the issuance is created.

Issuers that expect to charge a percentage-based fee on transfers should decide before enabling confidential balances. (See §4.4 for the full rationale.)

## Appendix B: Analysis of Transaction Cost and Performance

The efficiency of Confidential MPT transactions is critical to their practical deployment within XRPL’s performance constraints. This section analyzes the cryptographic payload size and verification cost of the ConfidentialMPTSend transaction, which represents the most complex confidential operation in the protocol.

We assume the common configuration where the transfer amount is encrypted under four public keys (sender, receiver, issuer mirror, auditor mirror), hence Nciphers = 4 throughout this section. All estimates assume secp256k1, 32-byte scalars, compressed curve points of 33 bytes, and EC–ElGamal ciphertexts of 66 bytes. The cryptographic payload consists of ElGamal ciphertexts, two Pedersen commitments, a compact sigma proof binding all ciphertexts under a single Fiat-Shamir challenge, and an aggregated Bulletproof enforcing range constraints.

### B.1 Cryptographic Payload Structure (Nciphers = 4)

Each EC–ElGamal ciphertext contains two compressed curve points, giving 66 bytes per ciphertext and 4 × 66 = 264 bytes in total. Two Pedersen commitments are included, one for the transfer amount m and one for the balance b, contributing 2 × 33 = 66 bytes. The compact sigma proof (`ZKProof` prefix) is a fixed 192 bytes regardless of recipient count, replacing the legacy shared-randomness equality proof. An aggregated Bulletproof proves that both the transfer amount and the post-spend remainder lie in [0, 2^64), though the transfer amount is bounded by the sender's balance, which `OutstandingAmount ≤ maxMPTokenAmount` (2^63 − 1) caps; for two aggregated 64-bit values, the proof size is 754 bytes. The `ZKProof` field therefore carries 192 + 754 = 946 bytes total. Combining all components:

Total crypto size = 264 bytes (ciphertexts) + 66 bytes (Pedersen commitments) + 946 bytes (ZKProof: 192-byte compact sigma proof + 754 aggregated Bulletproof)
= 1276 bytes (with auditor). Without auditor (Nciphers = 3): 198 + 66 + 946 = 1210 bytes. Ledger metadata and transaction headers are excluded from this estimate, as the goal is to isolate the cryptographic overhead.

### B.2 Computational Complexity

For `ConfidentialMPTSend`, the dominant cost is verification of the aggregated Bulletproof, whose work grows linearly with the total bit length being proved: the verifier derives a scalar per bit and folds the generator vectors, both proportional to that length. `ConfidentialMPTConvertBack` carries a single Bulletproof over one 64-bit value rather than two, and behaves the same way. The remaining transaction types carry no range proof, and `ConfidentialMPTMergeInbox` carries no proof at all.

The compact sigma proof adds only a small overhead compared to Bulletproof verification: its size is fixed regardless of recipient count, and its verification is constant work apart from a few point operations per recipient ciphertext, of which there are three or four. Ledger execution following proof validation performs deterministic homomorphic ciphertext updates and version checks, which add negligible computational overhead relative to proof verification.

## Appendix C: Changelog

- [XLS-96.1](./96.1-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. The confidential `MPToken` deletion invariant ignores the public balance.
- [XLS-96.2](./96.2-confidential-mpt-key-rotation/README.md): `ConfidentialMPTKeyRotation` (Draft). Confidential MPT key rotation ([XLS-99](../XLS-0099-confidential-mpt-key-rotation/README.md)).

# Acknowledgements

We would like to thank David Schwartz, Ayo Akinyele, Kenny Lei, Shashwat Mittal, Shawn Xie, Yinyi Qian, and Peter Chen for their invaluable feedback and insightful discussions which improved this specification.
