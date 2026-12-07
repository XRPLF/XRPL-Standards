<pre>
  xls: 85.8
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  requires: XLS-33, XLS-30
  created: 2024-09-19
  updated: 2026-12-07
</pre>

# 85.8 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment, specified in [XLS-82](../../XLS-0082-mpt-dex/README.md), changes two rules of the parent [XLS-85](../README.md) for MPT escrows:

- The MPT balance invariant fails a transaction when it finds a violation ([XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants) item 3).
- The MPT transfer fee of an `EscrowFinish` is computed in `Number` arithmetic, which does not overflow.

`MPTokensV2` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

`MPTokensV2` changes the MPT invariants and the MPT arithmetic that all transactions share. An MPT escrow uses both.

## 3. Specification

### 3.1. Ledger Entry: `MPToken`

#### 3.1.1. Invariants

This changes parent [§2.2.6](../README.md#226-invariants) invariant 2:

- `TokenEscrow`: the `ValidMPTBalanceChanges` invariant checks only a successful transaction, and a violation is only logged.
- `MPTokensV2`: a violation fails the transaction with `tecINVARIANT_FAILED` ([XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants) item 3). The invariant checks only a successful transaction.

Under `fixCleanup3_4_0`, [XLS-33.7 §3.1.3](../../XLS-0033-multi-purpose-tokens/33.7-fix-cleanup-3_4_0/README.md#313-invariants) applies, with or without `MPTokensV2`.

### 3.2. Transaction: `EscrowFinish`

#### 3.2.1. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 4.2, for an MPT escrow in which neither the source nor the destination is the issuer and the rate is not `1,000,000,000`, when `fixCleanup3_4_0` is not enabled. `MPTokensV2` applies the rule of [XLS-85.6](../85.6-fix-cleanup-3_5_0/README.md) §3.1.2 (`fixCleanup3_5_0`): the delivered amount is computed in `Number` arithmetic and rounded up. `MPTokensV2` also makes `Number` keep 19 significant digits.

When `fixCleanup3_4_0` is enabled, [XLS-85.5](../85.5-fix-cleanup-3_4_0/README.md) §3.2.2 specifies the delivered amount, with or without `MPTokensV2`.

## 4. Rationale

See [XLS-82 §3](../../XLS-0082-mpt-dex/README.md#3-rationale).

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations). An invariant that fails the transaction stops a defect in the MPT escrow accounting. An invariant that only logs the violation does not stop it.
