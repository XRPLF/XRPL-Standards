<pre>
  xls: 47.3
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-07
</pre>

# 47.3 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the fee of a transaction or carry the owner reserve of some ledger entries. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. `PriceOracle` is not one of the ledger entry types that a sponsor can carry, and `OracleSet` and `OracleDelete` are not on the reserve-sponsorship allow-list. A sponsor can pay the fee of both transactions when they are not inner transactions of a `Batch`. An inner transaction with `spfSponsorFee` fails with `temINVALID_FLAG` ([XLS-68 §3.11.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#3113-inner-transactions)). This patch lists the parts of [XLS-47](../README.md) that the amendment changes.

## 2. Motivation

XLS-68 adds a common `Sponsor` field to all ledger entries and changes the reserve calculation. A reader of XLS-47 must know how these rules apply to the `PriceOracle` object.

## 3. Specification

### 3.1. Ledger Entry: `PriceOracle`

#### 3.1.1. Fields

The common `Sponsor` field ([XLS-68 §3.2.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#321-fields)) must be omitted from a `PriceOracle` object. No transaction sets it. `PriceOracle` is not in the list of [XLS-68 §3.2.3.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types). A `SponsorshipTransfer` that names a `PriceOracle` object in `ObjectID` fails with `tecNO_PERMISSION`.

#### 3.1.2. Reserves

The owner reserve of a `PriceOracle` object ([XLS-47 §3.2.4](../README.md#324-reserves)), one or two `OwnerCount`, is always carried by `Owner`. `OracleDelete` and `AccountDelete` release it from `Owner`.

### 3.2. Transaction: `OracleSet`

#### 3.2.1. Failure Conditions

Adds to [XLS-47 §3.3.3.1](../README.md#3331-data-verification), in the common checks (check 2):

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)
- The transaction is an inner transaction of a `Batch` and `SponsorFlags` has `spfSponsorFee` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

Changes the `tecINSUFFICIENT_RESERVE` check (check 14) of [XLS-47 §3.3.3.2](../README.md#3332-protocol-level-failures): the check uses the account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation), which counts the objects that `Account` sponsors and the objects that are sponsored for it.

### 3.3. Transaction: `OracleDelete`

#### 3.3.1. Failure Conditions

Adds to [XLS-47 §3.4.3.1](../README.md#3431-data-verification), in the common checks (check 2):

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)
- The transaction is an inner transaction of a `Batch` and `SponsorFlags` has `spfSponsorFee` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

## 4. Rationale

The rules are in XLS-68 so that sponsorship has one definition for all transaction and ledger entry types.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations).
