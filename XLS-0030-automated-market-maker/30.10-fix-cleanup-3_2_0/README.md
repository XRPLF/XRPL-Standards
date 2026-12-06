<pre>
  xls: 30.10
  title: AMM Empty-State Auction Slot
  description: Removes the AuthAccounts of the earlier auction slot when an empty AMM gets new liquidity
  implementation: https://github.com/XRPLF/rippled/pull/6996
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 30.10 AMM Empty-State Auction Slot

## 1. Abstract

Under the `fixCleanup3_2_0` amendment, an `AMMDeposit` with `tfTwoAssetIfEmpty` removes the `AuthAccounts` of the earlier auction slot when it gives the auction slot to the depositor. This patch changes the parent [XLS-30](../README.md) `AMMDeposit` state changes. All other parent behavior is unchanged.

## 2. Motivation

An AMM in the empty state keeps its `AMM` entry, with the last auction slot. Before the amendment, a deposit into the empty AMM set a new slot holder but kept the earlier holder's `AuthAccounts`. Those accounts then traded at the discounted fee on the new holder's slot.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMDeposit`

#### 3.1.1. State Changes

Adds to parent [§3.6.5](../README.md#365-state-changes) item 5: with `tfTwoAssetIfEmpty`, the `AuthAccounts` field of the `AuctionSlot` is removed. When the amendment is not enabled, it stays.

## 4. Rationale

The new slot holder did not choose the earlier `AuthAccounts`, so they must not share its discount.

## 5. Security Considerations

The change stops accounts of an earlier, unrelated slot holder from trading at the discounted fee.
