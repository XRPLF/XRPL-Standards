<pre>
  xls: 85.7
  title: MPT Escrow Transfer Fee Overflow
  description: Computes the MPT transfer fee of EscrowFinish without overflow when fixCleanup3_4_0 is not enabled
  implementation: https://github.com/XRPLF/rippled/pull/8302
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 85.7 MPT Escrow Transfer Fee Overflow

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, the division that computes the MPT transfer fee of an `EscrowFinish` uses arithmetic that does not overflow. The change has an effect only when `fixCleanup3_4_0` is not enabled. When `fixCleanup3_4_0` is enabled, the integer rule of [XLS-85.6](../85.6-fix-cleanup-3_4_0/README.md) applies, and this amendment does not change it.

This patch changes the parent [XLS-85](../README.md) §2.6.4 State Changes item 4.2 only. All other parent behavior is unchanged.

## 2. Motivation

The parent rule divides `Amount` by the rate in the legacy `STAmount` arithmetic, which scales `Amount` by 10^17 and keeps the quotient in 64 bits. An MPT `Amount` can have up to 19 digits. If `Amount` is more than approximately 1.84 × 10^17 × rate / 1,000,000,000 (1.86 × 10^17 for a 1% fee), the quotient does not fit in 64 bits, and the `EscrowFinish` fails with `tefEXCEPTION`. The escrow cannot finish, and only a cancel can release the value.

The two cleanup amendments can be enabled in either order, so a ledger can have `fixCleanup3_5_0` without `fixCleanup3_4_0`.

## 3. Specification

### 3.1. Transaction: `EscrowFinish`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 4.2, for an MPT escrow in which neither the source nor the destination is the issuer and the rate is not `1,000,000,000`, when `fixCleanup3_4_0` is not enabled:

- `TokenEscrow`: the delivered amount is `Amount / (rate / 1,000,000,000)`, computed in the legacy `STAmount` arithmetic and rounded up. If the quotient does not fit in 64 bits, the transaction fails with `tefEXCEPTION` and the `Escrow` does not change.
- `fixCleanup3_5_0`: the delivered amount is `Amount / (rate / 1,000,000,000)`, computed in `Number` arithmetic and rounded up. The computation does not overflow for any valid MPT `Amount`. `Number` keeps 16 significant digits, or 19 digits when `SingleAssetVault` or `LendingProtocol` is enabled, so the quotient of an `Amount` with more than 16 digits is rounded up to that precision.

In both rules, the fee is `Amount` minus the delivered amount.

When `fixCleanup3_4_0` is enabled, [XLS-85.6](../85.6-fix-cleanup-3_4_0/README.md) §3.2.2 specifies the delivered amount, with or without `fixCleanup3_5_0`. The IOU rule does not change.

## 4. Rationale

The amendment changes the arithmetic of the MPT division that all transactions share, so that a large MPT amount does not overflow. For `EscrowFinish`, the rounding direction stays the same: the delivered amount is rounded up, as in the parent rule.

## 5. Security Considerations

Before the amendment, a holder could not finish an escrow of a large MPT amount with a transfer fee. The amendment removes that state. It does not change which accounts can finish an escrow, and the delivered amount is never more than `Amount`.
