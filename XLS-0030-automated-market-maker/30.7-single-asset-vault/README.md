<pre>
  xls: 30.7
  title: AMM Changes Under SingleAssetVault
  description: AMMCreate fails with terADDRESS_COLLISION if no free AMM account address exists, and a new AMM account has a Sequence of 0
  implementation: https://github.com/XRPLF/rippled/pull/5224
  author: Vytautas Vito Tumas <vtumas@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/192
  created: 2024-04-12
  updated: 2026-12-15
</pre>

# 30.7 AMM Changes Under SingleAssetVault

## 1. Abstract

The `SingleAssetVault` amendment, specified in [XLS-65](../../XLS-0065-single-asset-vault/README.md), makes these changes to the parent [XLS-30](../README.md):

- `AMMCreate` fails with `terADDRESS_COLLISION` if no free AMM account address exists.
- A new AMM account has a `Sequence` of 0.

XLS-65 holds the full Vault specification, and [XLS-64 §3.1](../../XLS-0064-pseudo-account/README.md#31-ledger-entry-accountroot) holds the _pseudo-account_ rules. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

The amendment adds the Vault, a second kind of _pseudo-account_. It makes the _pseudo-account_ rules common to the AMM and the Vault.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Pseudo-Account

Changes parent [§3.2.6](../README.md#326-pseudo-account): the `Sequence` of a new AMM account is 0. When neither this amendment nor `LendingProtocol` is enabled, it is the sequence of the ledger that creates the account. The `Sequence` of an existing AMM account does not change.

### 3.2. Transaction: `AMMCreate`

#### 3.2.1. Failure Conditions

Adds parent [§3.4.3.2](../README.md#3432-protocol-level-failures) check 8, after the LP token check: all 256 AMM account addresses for the `AMMID` already exist. (`terADDRESS_COLLISION`) Without the amendment, `AMMCreate` fails with `tecDUPLICATE` in `doApply` in this case.

## 4. Rationale

The address check in `preclaim` finds the collision before the transaction does any other work. A `Sequence` of 0 marks an account that cannot submit transactions.

## 5. Security Considerations

See [XLS-65 §5](../../XLS-0065-single-asset-vault/README.md#5-security-considerations).
