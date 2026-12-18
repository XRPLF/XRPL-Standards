<pre>
  xls: 85.6
  title: MPT Escrow Transfer Fee Overflow
  description: Computes the MPT transfer fee of EscrowFinish without overflow when fixCleanup3_4_0 is not enabled
  implementation: https://github.com/XRPLF/rippled/pull/8302
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-15
</pre>

# 85.6 MPT Escrow Transfer Fee Overflow

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, the division that computes the MPT transfer fee of an `EscrowFinish` uses arithmetic that does not overflow. The change has an effect only when `fixCleanup3_4_0` is not enabled. When `fixCleanup3_4_0` is enabled, the integer rule of [XLS-85.5](../85.5-fix-cleanup-3_4_0/README.md) applies, and this amendment does not change it.

This patch changes the parent [XLS-85](../README.md) §2.6.4 State Changes item 4.2 only. All other parent behavior is unchanged.

## 2. Motivation

The parent rule divides `Amount` by the rate. An MPT `Amount` can have up to 19 digits. If `Amount` is more than approximately (2^64 − 1) × rate / 10^11 (1.86 × 10^17 for a 1% fee), the intermediate result of the division, which is scaled by 10^17, does not fit in 64 bits, even if the delivered amount fits. The `EscrowFinish` then fails with `tefEXCEPTION`. The escrow cannot finish, and only a cancel can release the value.

A ledger can have `fixCleanup3_5_0` without `fixCleanup3_4_0`.

## 3. Specification

### 3.1. Transaction: `EscrowFinish`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 4.2, for an MPT escrow in which neither the source nor the destination is the issuer and the rate is not `1,000,000,000`, when `fixCleanup3_4_0` is not enabled:

- `TokenEscrow`: the delivered amount is `Amount / (rate / 1,000,000,000)`, rounded up. If `Amount` is more than approximately (2^64 − 1) × rate / 10^11, the intermediate result of the division does not fit in 64 bits, even if the delivered amount fits, and the transaction fails with `tefEXCEPTION` and the `Escrow` does not change.
- `fixCleanup3_5_0`: the delivered amount is `Amount / (rate / 1,000,000,000)`, rounded up. The computation does not overflow for any valid MPT `Amount`. `Amount` is first rounded up to 16 significant digits, and then the quotient is rounded up to 16 significant digits. When `SingleAssetVault`, `LendingProtocol`, or `MPTokensV2` is enabled, both use 19 digits.

In both rules, the fee is `Amount` minus the delivered amount.

When `fixCleanup3_4_0` is enabled, [XLS-85.5](../85.5-fix-cleanup-3_4_0/README.md) §3.2.2 specifies the delivered amount, with or without `fixCleanup3_5_0`. The IOU rule does not change.

## 4. Rationale

The amendment changes the arithmetic of the MPT division that all transactions share, so that a large MPT amount does not overflow. For `EscrowFinish`, the rounding direction stays the same: the delivered amount is rounded up, as in the parent rule.

## 5. Security Considerations

Before the amendment, a holder could not finish an escrow of a large MPT amount with a transfer fee. The amendment removes that state. It does not change which accounts can finish an escrow, and the delivered amount is never more than `Amount`.
