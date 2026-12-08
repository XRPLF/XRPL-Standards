<pre>
  xls: 39.2
  title: AMMClawback
  description: Amendment to enable token issuers to claw back tokens from AMM pools for regulatory compliance
  implementation: https://github.com/XRPLF/rippled/pull/5142
  author: Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  created: 2024-08-02
  updated: 2026-12-06
</pre>

# 39.2 AMMClawback

## 1. Abstract

The `AMMClawback` amendment, specified in [XLS-73](../../XLS-0073-amm-clawback/README.md), lets `AMMCreate` use a token whose issuer has `lsfAllowTrustLineClawback`. It also adds the `AMMClawback` transaction, which claws back an issuer's tokens from an AMM pool.

The `Clawback` transaction does not change: it still fails when the holder is an AMM account. [XLS-73 §3.3](../../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback) holds the full specification. This patch lists the parent [XLS-39](../README.md) sections that relate to the amendment. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, a clawback-enabled issuer's tokens could not enter an AMM pool. The amendment removes that limit, and gives the issuer a way to claw back from a pool that keeps the pool's accounting correct.

## 3. Specification

### 3.1. Transaction: `Clawback`

The amendment relates to these parent sections:

- [§3.3.4.2 Protocol-Level Failures](../README.md#3342-protocol-level-failures): check 3 (`tecAMM_ACCOUNT`) applies with and without the amendment. To claw back from an AMM pool, the issuer uses `AMMClawback`.
- [§5.1 Compatibility with Automated Market Maker](../README.md#51-compatibility-with-automated-market-maker-xls-30): with the amendment, `AMMCreate` does not fail when an asset's issuer has `lsfAllowTrustLineClawback`. Without it, `AMMCreate` fails with `tecNO_PERMISSION` ([XLS-73 §3.2](../../XLS-0073-amm-clawback/README.md#32-transaction-ammcreate)).

## 4. Rationale

`AMMClawback` adds a new transaction type for AMM pools, and XLS-73 is its home. `Clawback` keeps its rule against AMM accounts, because a direct clawback from the AMM account would change the pool balance without the LP token bookkeeping.

## 5. Security Considerations

See [XLS-73 §8](../../XLS-0073-amm-clawback/README.md#8-security-considerations).
