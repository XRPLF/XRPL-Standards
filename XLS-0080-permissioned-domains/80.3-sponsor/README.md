<pre>
  xls: 80.3
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-15
</pre>

# 80.3 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the fee of a transaction or carry the owner reserve of some ledger entries. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. `PermissionedDomain` is not one of the ledger entry types that a sponsor can carry ([XLS-68 §3.2.3.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)), and `PermissionedDomainSet` and `PermissionedDomainDelete` are not on the reserve-sponsorship allow-list ([XLS-68 §3.6.3.4](../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)). A sponsor can pay the fee of both transactions. This patch lists the parts of [XLS-80](../README.md) that the amendment changes.

## 2. Motivation

XLS-68 adds a common `Sponsor` field to all ledger entries ([XLS-68 §3.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#32-ledger-entries-common-fields)) and changes the reserve calculation ([XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation)). A reader of XLS-80 must know how these rules apply to the `PermissionedDomain` object.

## 3. Specification

### 3.1. Ledger Entry: `PermissionedDomain`

#### 3.1.1. Fields

The common `Sponsor` field is defined for the `PermissionedDomain` object (XLS-80 §3.1.2), but no transaction sets it. A `SponsorshipTransfer` that names a `PermissionedDomain` object in `ObjectID` fails with `tecNO_PERMISSION` ([XLS-68 §3.8.5.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#3852-protocol-level-failures), check 3).

#### 3.1.2. Reserves

The owner reserve of a `PermissionedDomain` object (XLS-80 §3.1.4) is always carried by `Owner`. `PermissionedDomainDelete` releases it from `Owner`.

### 3.2. Transaction: `PermissionedDomainSet`

#### 3.2.1. Failure Conditions

Adds to XLS-80 §3.2.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

Changes the `tecINSUFFICIENT_RESERVE` check (check 4) of XLS-80 §3.2.3.2: the check uses the account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation), which counts the objects that `Account` sponsors and the objects that are sponsored for it. It also counts the accounts that `Account` sponsors, and it leaves out the account reserve of `Account` if `Account` is itself sponsored. If a sponsor pays the fee, the fee does not reduce the balance of `Account`.

### 3.3. Transaction: `PermissionedDomainDelete`

#### 3.3.1. Failure Conditions

Adds to XLS-80 §3.3.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

## 4. Rationale

The rules are in XLS-68 so that sponsorship has one definition for all transaction and ledger entry types.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations).
