<pre>
  xls: 7.8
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

# 7.8 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets one account pay the fees and reserves of another account ([XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md)). XLS-68 holds the full specification. This patch lists the parts of [XLS-7](../README.md) that it changes:

- A sponsored account must send its remaining XRP to its sponsor.
- An account that sponsors an object or an account cannot be deleted.
- The `Sponsorship` ledger entry blocks deletion of the sponsor and of the sponsee.

## 2. Motivation

A sponsor pays the account reserve of a sponsored account. When the sponsored account is deleted, the sponsor must get the XRP back. A sponsor that is deleted would leave sponsored objects and accounts with a `Sponsor` that does not exist.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds to [XLS-7 §3.1.5](../README.md#315-deletion):

- The account has no `SponsoringOwnerCount` and no `SponsoringAccountCount` field.
- `Sponsorship` blocks deletion. A `Sponsorship` is in the owner directories of the sponsor and of the sponsee.

#### 3.1.2. Invariants

The `AccountRootsDeletedClean` invariant ([XLS-7 §3.1.6](../README.md#316-invariants)) also checks that a deleted account has no `SponsoredOwnerCount`, `SponsoringOwnerCount`, `SponsoringAccountCount`, or `Sponsor` field. If `Sponsor` is enabled, a failed check fails the transaction.

Two invariants check sponsor counts for every transaction, `AccountDelete` included:

- **SponsorshipOwnerCountsMatch.** The net change of `SponsoredOwnerCount` over all accounts is equal to the net change of `SponsoringOwnerCount`, and to the net change of the reserve count of the sponsored objects. After the transaction, no `OwnerCount` is less than the `SponsoredOwnerCount` of the same account.
- **SponsorshipAccountCountMatchesField.** The net change of `SponsoringAccountCount` over all accounts is equal to the net change of the number of `AccountRoot` entries that have a `Sponsor` field.

These invariants have no amendment gate. Before `Sponsor`, no ledger entry has these fields, so the checks always pass.

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Data Verification

`AccountDelete` is not a transaction type that allows reserve sponsorship:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

A fee sponsor (`spfSponsorFee`) can pay the fee of an `AccountDelete`. The fee check of [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures) then uses the funds of the sponsor, as [XLS-68 §3.6.3.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#3632-fee-sponsorship-failures) describes.

##### 3.2.1.2. Protocol-Level Failures

Adds to [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures), after the NFT checks and before the `Sequence` gap check:

- `Account` has a `Sponsor` field, and `Destination` is not that sponsor. (`tecNO_SPONSOR_PERMISSION`)
- `Account` has a `SponsoringOwnerCount` or `SponsoringAccountCount` field. (`tecHAS_OBLIGATIONS`)

#### 3.2.2. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes), after the XRP transfer: if `Account` has a `Sponsor`, the `SponsoringAccountCount` of the sponsor goes down by one, and the `Sponsor` field is removed from `Account`.

Changes [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: if a deleted object has a `Sponsor`, the `SponsoredOwnerCount` of its owner and the `SponsoringOwnerCount` of its sponsor also go down by the reserve count of the object.

### 3.3. RPC: `account_objects`

With `deletion_blockers_only`, the response includes `Sponsorship` entries (type `sponsorship`).

## 4. Rationale

See [XLS-68 §5.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#52-changes-to-accountdelete-behavior).

## 5. Security Considerations

See [XLS-68 §8.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#81-security-axioms).
