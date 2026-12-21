<pre>
  xls: 33.3
  title: Single Asset Tokenized Vault
  description: On-chain primitive for aggregating assets from depositors using Multi-Purpose-Tokens for ownership shares
  implementation: https://github.com/XRPLF/rippled/pull/5224
  author: Vytautas Vito Tumas <vtumas@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/192
  created: 2024-04-12
  updated: 2026-12-18
</pre>

# 33.3 Single Asset Tokenized Vault

## 1. Abstract

The `SingleAssetVault` amendment adds vaults whose shares are MPTs and whose assets are held by a _pseudo-account_. [XLS-65](../../XLS-0065-single-asset-vault/README.md) is the full specification. Most of its MPT rules apply only to vault shares and pseudo-accounts. This patch lists the changes that the amendment makes to [XLS-33](../README.md) for every MPT.

## 2. Motivation

Vault shares and pseudo-account holders exposed some gaps in the MPT transactions: an `MPTokenIssuanceSet` with `Flags` of 0 and no field to change was accepted, a holder could delete a locked `MPToken`, an issuer could claw back from a pseudo-account, and a violation of the issuer-`MPToken` invariant was only logged. The amendment closes these gaps for all MPTs.

## 3. Specification

### 3.1. Transaction: `MPTokenIssuanceSet`

#### 3.1.1. Failure Conditions

1. Adds parent [§3.5.4.1](../README.md#3541-data-verification) item 5: a transaction with `Flags` of 0 (the raw value, so a universal flag such as `tfFullyCanonicalSig` makes the check pass) and none of `DomainID`, `IssuerEncryptionKey`, `AuditorEncryptionKey`, `MPTokenMetadata`, `TransferFee` and `ImmutableFlags` fails with `temMALFORMED`. Only the presence of a field counts. `DynamicMPT` and `ConfidentialTransfer` also turn on this check.
2. Changes parent [§3.5.4.2](../README.md#3542-protocol-level-failures) item 2: an issuance without `lsfMPTCanLock` fails with `tecNO_PERMISSION` only for `tfMPTLock` or `tfMPTUnlock`. `DynamicMPT` also turns on this change.

### 3.2. Transaction: `MPTokenAuthorize`

#### 3.2.1. Failure Conditions

Changes parent [§3.7.4.2](../README.md#3742-protocol-level-failures) item 4: a holder cannot delete a locked `MPToken` (`tecNO_PERMISSION`). `fixCleanup3_4_0` replaces this rule ([XLS-33.7](../33.7-fix-cleanup-3_4_0/README.md)).

### 3.3. Transaction: `Clawback`

#### 3.3.1. Failure Conditions

Adds parent [§3.9.3.2](../README.md#3932-protocol-level-failures) item 2: the `Holder` must not be a _pseudo-account_ (`tecPSEUDO_ACCOUNT`). A Vault asset is clawed back with `VaultClawback` instead.

### 3.4. Ledger Entry: `MPToken`

#### 3.4.1. Invariants

Changes parent [§3.2.7](../README.md#327-invariants) invariant 1: a transaction that creates an `MPToken` for the issuer of its MPT fails. `LendingProtocol` also turns on this change.

## 4. Rationale

These checks became necessary when vaults started to issue MPTs and to hold them through pseudo-accounts. They are useful for every MPT, so the amendment applies them without a restriction to vault shares. The vault rules stay in [XLS-65 §3.1.10](../../XLS-0065-single-asset-vault/README.md#3110-vault-shares).

## 5. Security Considerations

A pseudo-account cannot sign a transaction, so a clawback from it would move value out of a vault without the vault accounting. The `tecPSEUDO_ACCOUNT` check prevents that. See [XLS-65 §5](../../XLS-0065-single-asset-vault/README.md#5-security-considerations) for the vault security considerations.
