<pre>
  xls: 7.6
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-04
</pre>

# 7.6 Sponsored Fees and Reserves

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

Adds to XLS-7 §3.1.5:

- The account has no `SponsoringOwnerCount` and no `SponsoringAccountCount` field.
- `Sponsorship` blocks deletion. A `Sponsorship` is in the owner directories of the sponsor and of the sponsee.

#### 3.1.2. Invariants

The `AccountRootsDeletedClean` invariant (XLS-7 §3.1.6) also checks that a deleted account has no `SponsoredOwnerCount`, `SponsoringOwnerCount`, `SponsoringAccountCount`, or `Sponsor` field. If `Sponsor` is enabled, a failed check fails the transaction.

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Adds to XLS-7 §3.2.3.2, after the NFT checks and before the `Sequence` gap check:

- `Account` has a `Sponsor` field, and `Destination` is not that sponsor. (`tecNO_SPONSOR_PERMISSION`)
- `Account` has a `SponsoringOwnerCount` or `SponsoringAccountCount` field. (`tecHAS_OBLIGATIONS`)

#### 3.2.2. State Changes

Adds to XLS-7 §3.2.4, after the XRP transfer: if `Account` has a `Sponsor`, the `SponsoringAccountCount` of the sponsor goes down by one, and the `Sponsor` field is removed from `Account`.

### 3.3. RPC: `account_objects`

With `deletion_blockers_only`, the response includes `Sponsorship` entries (type `sponsorship`).

## 4. Rationale

See XLS-68.

## 5. Security Considerations

See XLS-68.
