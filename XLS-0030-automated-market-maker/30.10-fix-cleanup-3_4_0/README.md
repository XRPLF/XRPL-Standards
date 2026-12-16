<pre>
  xls: 30.10
  title: AMM Bid Price and Amount Overflow
  description: Sets a minimum AMMBid price for zero-fee AMMs, and fails deposits and withdrawals that overflow with tecAMM_FAILED
  implementation: https://github.com/XRPLF/rippled/pull/7430; https://github.com/XRPLF/rippled/pull/7537
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>, Zhiyuan Wang (@Kassaking7)
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 30.10 AMM Bid Price and Amount Overflow

## 1. Abstract

The `fixCleanup3_4_0` amendment makes these changes to the parent [XLS-30](../README.md):

- **Zero trading fee bid.** `AMMBid` on an AMM with a `TradingFee` of 0 pays at least the minimum slot price for a `TradingFee` of 1 ([rippled#7430](https://github.com/XRPLF/rippled/pull/7430)).
- **Out-of-range amounts.** `AMMDeposit` and `AMMWithdraw` fail with `tecAMM_FAILED` (`tecINTERNAL` for some flags) when a calculated amount is out of range for its asset ([rippled#7537](https://github.com/XRPLF/rippled/pull/7537)).

[XLS-73.5 §3.1](../../XLS-0073-amm-clawback/73.5-fix-cleanup-3_4_0/README.md#31-transaction-ammclawback) describes the `AMMClawback` changes of this amendment ([rippled#7796](https://github.com/XRPLF/rippled/pull/7796)). All other parent behavior is unchanged.

## 2. Motivation

The minimum slot price is $LPTokenBalance * TFee / 25$. For a zero fee, the price is zero, so the slot was free. A free slot does not give a discount on a zero fee, but it gives the slot holder control of `AuthAccounts` for no cost.

A deposit with a very large single-asset amount could compute an amount that does not fit its asset type. The transaction then stopped with `tefEXCEPTION`, which is not a clear result.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMBid`

#### 3.1.1. State Changes

Adds to parent [§3.10.4.2](../README.md#31042-slot-pricing-scheduling-algorithm): if the AMM's `TradingFee` is 0, the computed price `X` is at least $LPTokenBalance / 2500000$ (the `MinSlotPrice` for a `TradingFee` of 1). `BidMin` and `BidMax` apply after this. When the amendment is not enabled, the price can be 0.

### 3.2. Transactions: `AMMDeposit` and `AMMWithdraw`

#### 3.2.1. Failure Conditions

Adds to parent [§3.6.4.2](../README.md#3642-protocol-level-failures) and [§3.7.4.2](../README.md#3742-protocol-level-failures), during `doApply`: a calculated amount is out of range for its asset, for example more than the maximum XRP amount. (`tecAMM_FAILED`) When the amendment is not enabled, the transaction fails with `tefEXCEPTION`. `AMMDeposit` with `tfLPToken`, and `AMMWithdraw` with `tfLPToken` or `tfWithdrawAll`, fail with `tecINTERNAL` instead, with or without the amendment.

## 4. Rationale

The minimum for a fee of 1 is the smallest nonzero price of the same formula, so the slot price stays continuous with the fee.

## 5. Security Considerations

The minimum price stops an account from getting the auction slot of a zero-fee AMM for nothing. The overflow rule changes only the result code, not the ledger state.
