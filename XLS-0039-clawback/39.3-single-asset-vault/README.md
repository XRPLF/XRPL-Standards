<pre>
  xls: 39.3
  title: Clawback from Pseudo-Accounts
  description: Pointer to XLS-65, under whose amendment Clawback refuses a pseudo-account holder
  implementation: https://github.com/XRPLF/rippled/pull/5224
  author: Vytautas Vito Tumas <vtumas@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/94
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 39.3 Clawback from Pseudo-Accounts

## 1. Abstract

Under the `SingleAssetVault` amendment, specified in [XLS-65](../../XLS-0065-single-asset-vault/README.md), a `Clawback` transaction fails with `tecPSEUDO_ACCOUNT` when the holder is a _pseudo-account_ ([XLS-64](../../XLS-0064-pseudo-account/README.md)), for example a Vault, AMM, or LoanBroker account.

XLS-65 holds the full Vault specification. This patch lists the parent [XLS-39](../README.md) section that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

A _pseudo-account_ holds assets for its ledger object. A `Clawback` from it would change the object's balance without the object's own accounting. The Vault has its own clawback path, `VaultClawback`, and the AMM has `AMMClawback`.

## 3. Specification

### 3.1. Transaction: `Clawback`

#### 3.1.1. Failure Conditions

The amendment adds parent [§3.3.4.2](../README.md#3342-protocol-level-failures) check 2: the holder is a _pseudo-account_ (`tecPSEUDO_ACCOUNT`).

This check runs before check 3 (`tecAMM_ACCOUNT`). Thus with the amendment, a `Clawback` from an AMM account fails with `tecPSEUDO_ACCOUNT`, not `tecAMM_ACCOUNT`. When the amendment is not enabled, only check 3 applies.

## 4. Rationale

The check generalizes the AMM-account rule to every _pseudo-account_ type. It is gated by `SingleAssetVault` because that amendment adds the Vault _pseudo-account_.

## 5. Security Considerations

The check stops an issuer from removing assets from a Vault or other _pseudo-account_ by a path that skips the object's accounting and invariants.
