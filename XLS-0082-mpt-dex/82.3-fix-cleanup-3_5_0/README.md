<pre>
  xls: 82.3
  title: AMM MPT Owned Entries and LP Token Authorization
  description: Lets an AMM pseudo-account own the MPToken of an MPT pool asset, and requires MPT authorization to bid with, buy, or get LP tokens
  implementation: https://github.com/XRPLF/rippled/pull/8181; https://github.com/XRPLF/rippled/commit/9660c6069ac303f9cc7797c9cbdfc55d2e83fc59
  author: Timur Yalymov (@tyalymov), Chenna Keshava B S <ckeshavabs@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 82.3 AMM MPT Owned Entries and LP Token Authorization

## 1. Abstract

The `fixCleanup3_5_0` amendment makes these changes to the parent [XLS-82](../README.md) for an AMM with an MPT pool asset:

- [XLS-30.12 §3.1.1](../../XLS-0030-automated-market-maker/30.12-fix-cleanup-3_5_0/README.md#311-invariants) lists the entries that an AMM _pseudo-account_ may own. For an MPT pool asset, the holding is the `MPToken` of the AMM account.
- The LP token authorization of [XLS-30.12 §3.2](../../XLS-0030-automated-market-maker/30.12-fix-cleanup-3_5_0/README.md#32-lp-token-authorization) also checks each MPT pool asset.

All other parent behavior is unchanged.

## 2. Motivation

An AMM with an MPT pool asset holds that asset in an `MPToken`. The owned-entries invariant must allow that `MPToken`, or a valid AMM transaction fails the invariant.

An LP token is a claim on both pool assets. An account that is not authorized to hold an MPT pool asset could get that claim through the LP token, and so go around the `lsfMPTRequireAuth` of the issuer.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Owned Entries

This applies to the AMM account in parent [§2.1](../README.md#21-overview). It adds to the list in [XLS-30.12 §3.1.1](../../XLS-0030-automated-market-maker/30.12-fix-cleanup-3_5_0/README.md#311-invariants): the AMM _pseudo-account_ may own its `MPToken` for `AMM.Asset` or `AMM.Asset2`, if that asset is an MPT.

When the amendment is not enabled, the entries the AMM _pseudo-account_ owns are not checked.

### 3.2. LP Token Authorization

This applies to the AMM transactions in parent [§2.1](../README.md#21-overview). It adds to [XLS-30.12 §3.2](../../XLS-0030-automated-market-maker/30.12-fix-cleanup-3_5_0/README.md#32-lp-token-authorization): for an MPT pool asset, the account passes the weak authorization check. That is, the `MPTokenIssuance` exists (else `tecOBJECT_NOT_FOUND`), and if `lsfMPTRequireAuth` is set, the account has an `MPToken` with `lsfMPTAuthorized`, or is the issuer (else `tecNO_AUTH`). The account does not need to have an `MPToken` if `lsfMPTRequireAuth` is not set. If the `MPTokenIssuance` has a `DomainID`, an account with valid credentials for that domain passes, and an account with no `MPToken` and no valid credentials fails with the result of the domain check (for example `tecNO_AUTH` or `tecEXPIRED`). A _pseudo-account_ passes.

The check applies in the same places as in [XLS-30.12 §3.2](../../XLS-0030-automated-market-maker/30.12-fix-cleanup-3_5_0/README.md#32-lp-token-authorization): `AMMBid`, an `OfferCreate` that gets an LP token, a payment step from or to the AMM account, an order book offer that pays or gets an LP token, and an NFT offer for an amount in an LP token.

## 4. Rationale

The weak check is the check that `AMMDeposit` uses for an MPT pool asset. An account can be authorized for an MPT before it has a balance.

## 5. Security Considerations

The owned-entries list must include the `MPToken` of each MPT pool asset. If it did not, every AMM transaction on such an AMM would fail the invariant.

The authorization check stops an account that the MPT issuer did not authorize from getting a claim on the MPT through the LP token.
