<pre>
  xls: 33.6
  title: Confidential Transfers for Multi-Purpose Tokens
  description: This amendment introduces Confidential Transfers for Multi-Purpose Tokens (MPTs) on the XRP Ledger.
  implementation: https://github.com/XRPLF/rippled/pull/5860
  author: Murat Cenk <mcenk@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Ayo Akinyele <jakinyele@ripple.com>, Peter Chen <ychen@ripple.com>, Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/372
  created: 2026-01-15
  updated: 2026-12-18
</pre>

# 33.6 Confidential Transfers for Multi-Purpose Tokens

## 1. Abstract

The `ConfidentialTransfer` amendment lets an MPT holder keep an encrypted balance and send encrypted amounts. [XLS-96](../../XLS-0096-confidential-mpt/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

Under `MPTokensV1`, every MPT balance and payment amount is public. Confidential balances need new fields on both MPT ledger entries and new checks on the existing MPT transactions.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds `IssuerEncryptionKey`, `AuditorEncryptionKey` and `ConfidentialOutstandingAmount`, and the `lsfMPTCanHoldConfidentialBalance` flag (`0x0080`). Changes parent [§3.1.2](../README.md#312-fields) and [§3.1.3](../README.md#313-flags). The fields move from [XLS-96 §3.4.2](../../XLS-0096-confidential-mpt/README.md#342-fields). The flag moves from [§3.4.3](../../XLS-0096-confidential-mpt/README.md#343-flags).

#### 3.1.2. Invariants

Changes parent [§3.1.8](../README.md#318-invariants) invariants 1 and 2, and the `MPTAmount + LockedAmount` limit of invariant 8: they do not apply to the confidential MPT transaction types. The rules for them are in [XLS-96 §3.4.9](../../XLS-0096-confidential-mpt/README.md#349-invariants). The other limits of invariant 8 still apply.

### 3.2. Ledger Entry: `MPToken`

#### 3.2.1. Fields

Adds the confidential balance fields and `HolderEncryptionKey`. Changes parent [§3.2.2](../README.md#322-fields). The fields move from [XLS-96 §3.5.2](../../XLS-0096-confidential-mpt/README.md#352-fields). The key epoch and recovery fields come from `ConfidentialMPTKeyRotation` ([XLS-33.10](../33.10-confidential-mpt-key-rotation/README.md)).

#### 3.2.2. Deletion

Adds parent [§3.2.6](../README.md#326-deletion) deletion condition 4: while the issuance has a `ConfidentialOutstandingAmount` other than 0, the test is whether `ConfidentialBalanceInbox` or `ConfidentialBalanceSpending` is present, also if the encrypted balance is 0. The rule moves from the "Holder-initiated deletion" bullet of [XLS-96 §3.5.5](../../XLS-0096-confidential-mpt/README.md#355-deletion).

#### 3.2.3. Invariants

Adds to parent [§3.2.7](../README.md#327-invariants) an invariant that applies to every successful transaction: while the issuance has a `ConfidentialOutstandingAmount` greater than 0, no `MPToken` is deleted if it has any of `ConfidentialBalanceInbox`, `ConfidentialBalanceSpending`, `IssuerEncryptedBalance` or `AuditorEncryptedBalance`, or if its `MPTAmount` was greater than 0 at the start of the transaction. This holds also if the transaction empties the `MPToken` before it deletes it.

### 3.3. Transaction: `MPTokenIssuanceCreate`

Adds the `tfMPTCanHoldConfidentialBalance` flag. A non-zero `TransferFee` is not allowed with it. Changes parent [§3.3.2](../README.md#332-flags) and [§3.3.4.1](../README.md#3341-data-verification). The transfer-fee rule moves from the first bullet of [XLS-96 §3.4.5](../../XLS-0096-confidential-mpt/README.md#345-transfer-fee-compatibility) (`temBAD_TRANSFER_FEE`); the flag moves from "At Creation" in [§3.4.4.2](../../XLS-0096-confidential-mpt/README.md#3442-enabling-confidentiality). Without `ConfidentialTransfer`, the `tfMPTCanHoldConfidentialBalance` flag fails with `temDISABLED`, and so does `ImmutableFlags` with `tifMPTCanHoldConfidentialBalance`, also when `DynamicMPT` is enabled ([XLS-33.5](../33.5-dynamic-mpt/README.md), [XLS-94 §3.2.3.1](../../XLS-0094-dynamic-MPT/README.md#3231-data-verification) item 2).

### 3.4. Transaction: `MPTokenIssuanceSet`

Adds the `IssuerEncryptionKey` and `AuditorEncryptionKey` fields and the `tfMPTSetCanHoldConfidentialBalance` flag. Changes parent [§3.5.1](../README.md#351-fields), [§3.5.2](../README.md#352-flags), [§3.5.4](../README.md#354-failure-conditions) and [§3.5.5](../README.md#355-state-changes). The fields move from [XLS-96 §3.11.2](../../XLS-0096-confidential-mpt/README.md#3112-fields) and the flag from [§3.11.3](../../XLS-0096-confidential-mpt/README.md#3113-flags). The failure conditions that move are items 2 to 6 of [§3.11.5.1](../../XLS-0096-confidential-mpt/README.md#31151-data-verification) and items 2 to 7 of [§3.11.5.2](../../XLS-0096-confidential-mpt/README.md#31152-protocol-level-failures). The transfer-fee rules are in [§3.4.5](../../XLS-0096-confidential-mpt/README.md#345-transfer-fee-compatibility). The `tfMPTSetCanHoldConfidentialBalance` flag needs `ConfidentialTransfer` and `DynamicMPT`; without `DynamicMPT` the transaction fails with `temDISABLED`. Without `ConfidentialTransfer`, it also fails with `temDISABLED`. On success, the keys are stored on the `MPTokenIssuance`, and `tfMPTSetCanHoldConfidentialBalance` sets `lsfMPTCanHoldConfidentialBalance`, which is never cleared ([XLS-96 §3.11.6](../../XLS-0096-confidential-mpt/README.md#3116-state-changes)).

### 3.5. Transaction: `MPTokenAuthorize`

Adds parent [§3.7.4.2](../README.md#3742-protocol-level-failures) item 5, with the same field-presence test and the same `ConfidentialOutstandingAmount` condition as in §3.2.2. The rule moves from the "Holder-initiated deletion" bullet of [XLS-96 §3.5.5](../../XLS-0096-confidential-mpt/README.md#355-deletion).

## 4. Rationale

The confidential transactions and the cryptography are new primitives with their own XLS. This patch records only the changes to the XLS-33 entries and transactions.

## 5. Security Considerations

See [XLS-96 §5](../../XLS-0096-confidential-mpt/README.md#5-security-considerations). The `MPToken` deletion check makes sure that a holder cannot delete an entry that may still hold an encrypted balance.
