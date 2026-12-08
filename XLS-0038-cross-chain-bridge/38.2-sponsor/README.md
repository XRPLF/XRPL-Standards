<pre>
  xls: 38.2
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

# 38.2 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor pay the fee of a transaction or carry the owner reserve of some ledger entries. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. `Bridge`, `XChainOwnedClaimID`, and `XChainOwnedCreateAccountClaimID` are not ledger entry types that a sponsor can carry ([XLS-68 §3.2.3.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#3231-allowed-ledger-entry-types)), and the eight bridge transactions are not on the reserve-sponsorship allow-list ([XLS-68 §3.6.3.4](../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)). A sponsor can pay the fee of the bridge transactions. This patch lists the parts of [XLS-38](../README.md) that the amendment changes.

## 2. Motivation

XLS-68 adds a common `Sponsor` field to all ledger entries and changes the reserve calculation. A reader of XLS-38 must know how these rules apply to the bridge ledger entries.

## 3. Specification

### 3.1. Ledger Entry: `Bridge`

This section changes parent [§3.2](../README.md#32-ledger-entry-bridge).

#### 3.1.1. Fields

The common `Sponsor` field is defined for this object, but no transaction sets it. A `SponsorshipTransfer` that names a `Bridge` object in `ObjectID` fails with `tecNO_PERMISSION` ([XLS-68 §3.8.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#385-failure-conditions)).

#### 3.1.2. Reserves

The owner reserve of the object (parent §3.2.4) is always carried by its owner. The `tecINSUFFICIENT_RESERVE` check of `XChainCreateBridge` (parent §3.5.3.2) uses the account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation), which counts the objects that the account sponsors and the objects that are sponsored for it.

### 3.2. Ledger Entry: `XChainOwnedClaimID`

This section changes parent [§3.3](../README.md#33-ledger-entry-xchainownedclaimid).

#### 3.2.1. Fields

The common `Sponsor` field is defined for this object, but no transaction sets it. A `SponsorshipTransfer` that names a `XChainOwnedClaimID` object in `ObjectID` fails with `tecNO_PERMISSION` ([XLS-68 §3.8.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#385-failure-conditions)).

#### 3.2.2. Reserves

The owner reserve of the object (parent §3.3.4) is always carried by its owner. The `tecINSUFFICIENT_RESERVE` check of `XChainCreateClaimID` (parent §3.7.3.2) uses the account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation), which counts the objects that the account sponsors and the objects that are sponsored for it.

### 3.3. Ledger Entry: `XChainOwnedCreateAccountClaimID`

This section changes parent [§3.4](../README.md#34-ledger-entry-xchainownedcreateaccountclaimid).

#### 3.3.1. Fields

The common `Sponsor` field is defined for this object, but no transaction sets it. A `SponsorshipTransfer` that names a `XChainOwnedCreateAccountClaimID` object in `ObjectID` fails with `tecNO_PERMISSION` ([XLS-68 §3.8.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#385-failure-conditions)).

#### 3.3.2. Reserves

The owner reserve of the object (parent §3.4.4) is always carried by its owner. The `tecINSUFFICIENT_RESERVE` check of `XChainAddAccountCreateAttestation` (parent §3.12.3.2) uses the account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation), which counts the objects that the account sponsors and the objects that are sponsored for it.

### 3.4. Transaction: `XChainCreateBridge`

This section changes parent [§3.5](../README.md#35-transaction-xchaincreatebridge).

#### 3.4.1. Failure Conditions

##### 3.4.1.1. Data Verification

Adds to parent §3.5.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.5. Transaction: `XChainModifyBridge`

This section changes parent [§3.6](../README.md#36-transaction-xchainmodifybridge).

#### 3.5.1. Failure Conditions

##### 3.5.1.1. Data Verification

Adds to parent §3.6.4.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.6. Transaction: `XChainCreateClaimID`

This section changes parent [§3.7](../README.md#37-transaction-xchaincreateclaimid).

#### 3.6.1. Failure Conditions

##### 3.6.1.1. Data Verification

Adds to parent §3.7.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.7. Transaction: `XChainCommit`

This section changes parent [§3.8](../README.md#38-transaction-xchaincommit).

#### 3.7.1. Failure Conditions

##### 3.7.1.1. Data Verification

Adds to parent §3.8.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.8. Transaction: `XChainAddClaimAttestation`

This section changes parent [§3.9](../README.md#39-transaction-xchainaddclaimattestation).

#### 3.8.1. Failure Conditions

##### 3.8.1.1. Data Verification

Adds to parent §3.9.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.9. Transaction: `XChainClaim`

This section changes parent [§3.10](../README.md#310-transaction-xchainclaim).

#### 3.9.1. Failure Conditions

##### 3.9.1.1. Data Verification

Adds to parent §3.10.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.10. Transaction: `XChainAccountCreateCommit`

This section changes parent [§3.11](../README.md#311-transaction-xchainaccountcreatecommit).

#### 3.10.1. Failure Conditions

##### 3.10.1.1. Data Verification

Adds to parent §3.11.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

### 3.11. Transaction: `XChainAddAccountCreateAttestation`

This section changes parent [§3.12](../README.md#312-transaction-xchainaddaccountcreateattestation).

#### 3.11.1. Failure Conditions

##### 3.11.1.1. Data Verification

Adds to parent §3.12.3.1:

- `SponsorFlags` has `spfSponsorReserve` set. (`temINVALID_FLAG`)

The other common sponsorship checks of [XLS-68 §3.6.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#363-failure-conditions) also apply.

The account reserve calculation of [XLS-68 §3.4.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation) also sets the reserve that a transfer of XRP from an account must leave, in `XChainCommit`, `XChainClaim`, `XChainAccountCreateCommit`, and the attestation transactions.

## 4. Rationale

The rules are in [XLS-68 §3.6](../../XLS-0068-sponsored-fees-and-reserves/README.md#36-transactions-common-fields) so that sponsorship has one definition for all transaction and ledger entry types.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations).
