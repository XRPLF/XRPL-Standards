<pre>
  xls: 40.3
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

# 40.3 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the fee of a transaction or carry the owner reserve of some ledger entries. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. `DID` is not one of the ledger entry types that a sponsor can carry, and `DIDSet` and `DIDDelete` are not on the reserve-sponsorship allow-list. A sponsor can pay the fee of `DIDSet` and `DIDDelete`. This patch lists the parts of [XLS-40](../README.md) that the amendment changes.

## 2. Motivation

XLS-68 adds a common `Sponsor` field to all ledger entries and changes the reserve calculation. A reader of XLS-40 must know how these rules apply to the `DID` object.

## 3. Specification

### 3.1. Ledger Entry: `DID`

#### 3.1.1. Fields

The common `Sponsor` field is defined for the `DID` object (XLS-40 §3.2.2), but no transaction sets it. A `SponsorshipTransfer` that names a `DID` object in `ObjectID` fails with `tecNO_PERMISSION`.

#### 3.1.2. Reserves

The owner reserve of a `DID` object (XLS-40 §3.2.4) is always carried by `Account`. The `tecINSUFFICIENT_RESERVE` check of `DIDSet` (XLS-40 §3.3.3.2) uses the account reserve calculation of XLS-68, which counts the objects that `Account` sponsors and the objects that are sponsored for it.

### 3.2. Transaction: `DIDSet`

#### 3.2.1. Failure Conditions

Adds to XLS-40 §3.3.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of XLS-68 also apply.

### 3.3. Transaction: `DIDDelete`

#### 3.3.1. Failure Conditions

Adds to XLS-40 §3.4.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of XLS-68 also apply.

## 4. Rationale

The rules are in XLS-68 so that sponsorship has one definition for all transaction and ledger entry types.

## 5. Security Considerations

See XLS-68.
