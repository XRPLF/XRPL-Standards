<pre>
  xls: 30.4
  title: AMM Changes Under AMMClawback
  description: Lets AMMCreate accept clawback-enabled assets, changes the AMMDeposit checks, and adds AMMClawback for AMM pools
  implementation: https://github.com/XRPLF/rippled/pull/5142
  author: Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2024-08-02
  updated: 2026-12-15
</pre>

# 30.4 AMM Changes Under AMMClawback

## 1. Abstract

The `AMMClawback` amendment, specified in [XLS-73](../../XLS-0073-amm-clawback/README.md), makes these changes to the parent [XLS-30](../README.md):

- `AMMCreate` accepts an asset whose issuer can claw back.
- `AMMDeposit` checks authorization and freeze for both pool assets, not only for the assets that the account deposits.
- It adds the `AMMClawback` transaction, which claws back an issuer's tokens from an AMM pool and redeems the holder's LP tokens. `AMMClawback` can delete the `AMM` entry, as `AMMWithdraw` can.

XLS-73 holds the full specification. This patch lists the parent sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, a clawback-enabled issuer's tokens could not enter an AMM pool. An account could also deposit one asset of a pool when the other asset was frozen for it, or when it was not authorized to hold the other asset.

## 3. Specification

### 3.1. Transaction: `AMMCreate`

#### 3.1.1. Failure Conditions

Parent [§3.4.3.2](../README.md#3432-protocol-level-failures) check 9 (`tecNO_PERMISSION` when the issuer of a token asset has `lsfAllowTrustLineClawback`) applies only when the amendment is not enabled.

### 3.2. Transaction: `AMMDeposit`

#### 3.2.1. Failure Conditions

Adds parent [§3.6.4.2](../README.md#3642-protocol-level-failures) check 3, for ledgers without `fixCleanup3_3_0`: for each of the two pool assets, the account is not the asset issuer and is not authorized to hold the asset (weak check: `tecNO_AUTH`, or `tecNO_LINE` if the issuer has `lsfRequireAuth` and the account has no trust line), or the asset is frozen for the account, globally or on its trust line (`tecFROZEN`). With `fixCleanup3_3_0`, the rules of [XLS-30.9](../30.9-fix-cleanup-3_3_0/README.md) apply instead.

### 3.3. Ledger Entry: `AMM`

#### 3.3.1. Deletion and Invariants

`AMMClawback` is a deletion transaction for the `AMM` entry in parent [§3.3.5](../README.md#335-deletion). It follows the `AMMWithdraw` rule in parent [§3.3.6](../README.md#336-invariants).

## 4. Rationale

A deposit adds to both pool assets, through the LP token. Checking both assets stops an account from getting a claim on an asset that it cannot hold. With `AMMClawback`, an issuer keeps control of its tokens in a pool, so `AMMCreate` does not need to reject clawback-enabled tokens.

## 5. Security Considerations

See [XLS-73 §8](../../XLS-0073-amm-clawback/README.md#8-security-considerations).
