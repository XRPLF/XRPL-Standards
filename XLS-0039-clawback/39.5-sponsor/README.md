<pre>
  xls: 39.5
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-06
</pre>

# 39.5 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the fee of a transaction or carry the owner reserve of some ledger entries. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. This patch lists the parts of [XLS-39](../README.md) that the amendment changes:

- A sponsor can pay the fee of `Clawback` and of `AccountSet`.
- `Clawback` and `AccountSet` are on the reserve-sponsorship allow-list.
- When `Clawback` releases the holder's reserve for a trust line, it also releases the sponsor that carries that reserve.

## 2. Motivation

XLS-68 adds the `HighSponsor` and `LowSponsor` fields to `RippleState` and changes the owner count rules. `Clawback` can release the holder's reserve for a trust line, so a reader of XLS-39 must know how that release applies to a sponsored reserve.

## 3. Specification

### 3.1. Transaction: `AccountSet`

#### 3.1.1. Failure Conditions

`AccountSet` is on the reserve-sponsorship allow-list ([XLS-68 §3.6.3.4](../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)), so `spfSponsorReserve` does not fail with `temINVALID_FLAG`. `AccountSet` with `asfAllowTrustLineClawback` creates no ledger entry, so `spfSponsorReserve` has no effect. The common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) apply. Parent [§3.2.4](../README.md#324-failure-conditions) does not change.

### 3.2. Transaction: `Clawback`

#### 3.2.1. Failure Conditions

`Clawback` is on the reserve-sponsorship allow-list, so `spfSponsorReserve` does not fail with `temINVALID_FLAG`. `Clawback` creates no ledger entry that `Account` owns, so `spfSponsorReserve` has no effect ([XLS-68 §3.6.4.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes), rule 2). The common sponsorship checks of XLS-68 §3.6.3 apply. Parent [§3.3.4](../README.md#334-failure-conditions) does not change.

#### 3.2.2. State Changes

This changes parent [§3.3.5](../README.md#335-state-changes) state change 2. When `Clawback` clears the holder's reserve flag on the trust line:

- If the holder's side has a `HighSponsor` or `LowSponsor` field ([XLS-68 §3.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#35-ledger-entry-ripplestate)), the holder's `OwnerCount` and `SponsoredOwnerCount` decrease by one, and the sponsor's `SponsoringOwnerCount` decreases by one. The field is removed from the trust line.
- Otherwise, only the holder's `OwnerCount` decreases by one.

When parent state change 3 removes the trust line, its `HighSponsor` and `LowSponsor` fields are removed with it.

## 4. Rationale

The rules are in XLS-68 so that sponsorship has one definition for all transaction and ledger entry types.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations). A sponsor cannot stop a clawback: the sponsorship changes only who carries the reserve, and the clawback releases that reserve.
