<pre>
  xls: 66.6
  title: Lending Protocol Cleanup 3.5.0
  description: Lending Protocol changes of the fixCleanup3_5_0 amendment to value checks, signing keys and the LoanBrokerDelete cover payout
  implementation: https://github.com/XRPLF/rippled/pull/8527; https://github.com/XRPLF/rippled/pull/8204; https://github.com/XRPLF/rippled/pull/8231; https://github.com/XRPLF/rippled/pull/8181; https://github.com/XRPLF/rippled/commit/cea79d0174f8d106a3cd757ab820ae646e33d998; https://github.com/XRPLF/rippled/commit/ae2c8c62c4dcd0a781e46c31b44c975ec658d28a; https://github.com/XRPLF/rippled/commit/c2b95e777c6ac8450d5d47bdbd34d2e0e523ec2c
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>, Timur Yalymov (@tyalymov), mrtcnk (@mrtcnk), Mayukha Vadari <mvadari@ripple.com>, Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Final
  created: 2026-11-25
  updated: 2026-12-07
</pre>

# 66.6 Lending Protocol Cleanup 3.5.0

## 1. Abstract

Under the `fixCleanup3_5_0` amendment:

- **Pseudo-account ownership.** The `LoanBroker` _pseudo-account_ can own only its Loans and its holding of the `Vault.Asset`.
- **Value range check.** `LoanBrokerSet` and `LoanSet` reject value fields outside the range of the Vault asset with `tecPRECISION_LOSS`.
- **Overpayment rate limit.** `LoanSet` rejects a Loan that allows overpayments when its overpayment rates add up to 100% or more.
- **Signing key checks.** `LoanSet` rejects an empty `CounterpartySignature.SigningPubKey` when `CounterpartySignature` contains `Signers`.
- **LoanBrokerDelete cover payout.** `LoanBrokerDelete` checks that the remaining first-loss capital can be paid to the broker owner, frees the broker's owner reserve before the payout, and creates the owner's holding of the asset if it has none.
- **CanTransfer waivers.** The MPT transfer invariant does not require `lsfMPTCanTransfer` for the First-Loss Capital transfer of a default (when `fixCleanup3_4_0` is also enabled) or for the cover payout of `LoanBrokerDelete`.

## 2. Motivation

A value field above the largest amount of the asset (for example, an XRP amount above the maximum number of drops) could not be converted to an amount, and the conversion failed while the transaction was being checked. `LoanBrokerDelete` paid the remaining cover to the owner without the transfer and authorization checks of `LoanBrokerCoverWithdraw`, so an owner that had removed its holding could not delete the broker.

When `OverpaymentInterestRate + OverpaymentFee` is 100% or more, no part of an overpayment can reduce the principal, so `LoanPay` skips every overpayment on that Loan, and `tfLoanOverpayment` has no effect.

The MPT transfer invariant checked `lsfMPTCanTransfer` on the First-Loss Capital transfer of a default and on the `LoanBrokerDelete` cover payout. An issuer that cleared the flag could make these transactions fail.

## 3. Specification

### 3.1. Ledger Entry: `LoanBroker`

#### 3.1.1. Pseudo-Account

[XLS-64.4 §3.1.1](../../XLS-0064-pseudo-account/64.4-fix-cleanup-3_5_0/README.md#311-invariants) requires every entry a transaction adds to a _pseudo-account_'s owner directory to be one that the owning object's specification allows. The `LoanBroker` _pseudo-account_ (the `AccountRoot` with `LoanBrokerID`) may own only:

- a `Loan` whose `LoanBrokerID` is this `LoanBroker`;
- its holding of the `Vault.Asset` of the Vault the `LoanBroker` belongs to: the `RippleState` for an `IOU` or the `MPToken` for an `MPT`. `XRP` has no holding entry.

This changes parent [§3.1.6](../README.md#316-pseudo-account).

### 3.2. Transaction: `LoanBrokerSet`

#### 3.2.1. Failure Conditions

When `fixCleanup3_5_0` is enabled, parent §3.3.3.2 check 11 also fails if a value field is outside the range of the `Vault.Asset` type. (`tecPRECISION_LOSS`)

### 3.3. Transaction: `LoanSet`

#### 3.3.1. Failure Conditions

When `fixCleanup3_5_0` is enabled, parent §3.8.5.2 check 7 also fails if a value field is outside the range of the `Vault.Asset` type. (`tecPRECISION_LOSS`)

When `fixCleanup3_5_0` is enabled, the following checks are added to parent §3.8.5.1. When it is not enabled, they do not apply.

- `tfLoanOverpayment` is set and `OverpaymentInterestRate + OverpaymentFee >= 100000` (100%). An absent rate counts as `0`. (`temINVALID`) This check runs after parent check 13.
- The `LoanSet` is not a `Batch` inner transaction, `CounterpartySignature` contains `Signers`, and `CounterpartySignature.SigningPubKey` is present and empty. (`temBAD_SIGNATURE`) This check runs before parent check 4. It changes parent §3.8.1.1 option 2: `SigningPubKey` must be absent.

### 3.4. Transaction: `LoanBrokerDelete`

#### 3.4.1. Failure Conditions

Parent §3.4.3.2 check 7: when `fixCleanup3_5_0` is enabled and `LoanBroker.CoverAvailable > 0`, the following run before parent check 5. None of these checks fails if the asset is `XRP` or if the owner is the issuer of the asset. The checks are:

- The asset cannot be transferred from the broker _pseudo-account_ to the owner. `lsfMPTCanTransfer` is not checked.
  1. For MPTs, the `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
  2. For IOUs, rippling is disabled on both trust lines. (`terNO_RIPPLE`)
- The owner is not authorized to hold the asset. A missing holding passes this check unless authorization is required.
  1. For IOUs, the `Issuer` requires authorization and the owner has no trust line (`tecNO_LINE`), or its trust line is not authorized (`tecNO_AUTH`).
  2. For MPTs, the `MPTokenIssuance` requires authorization and the owner's `MPToken` is missing or not authorized. (`tecNO_AUTH`) If the `MPTokenIssuance` has a `DomainID`, a valid credential of the owner authorizes the owner ([XLS-90 §3](../../XLS-0090-multi-purpose-token-domain/README.md#3-specification)). Without a valid credential and without an `MPToken`, the result is the domain result: `tecOBJECT_NOT_FOUND` if the domain does not exist, `tecEXPIRED` if a matching credential is expired, otherwise `tecNO_AUTH`.
- The owner has no holding of the asset, and a holding cannot be added.
  1. For IOUs, the `Issuer` account does not exist (`terNO_ACCOUNT`), or it does not have `lsfDefaultRipple` set (`terNO_RIPPLE`).
  2. For MPTs, the `MPTokenIssuance` does not have `lsfMPTCanTransfer` set. (`tecNO_AUTH`)

When `fixCleanup3_5_0` is not enabled, check 7 does not apply.

#### 3.4.2. State Changes

When `fixCleanup3_5_0` is enabled, parent §3.4.4 changes as follows:

- Step 7 (decrement the owner's `OwnerCount` by 2) runs before step 3.
- Before step 3, if `LoanBroker.CoverAvailable > 0` and the owner has no holding of the asset, a holding is created for the owner. The owner's reserve is checked against its balance before the transaction fee. If the balance is too low, the result is `tecNO_LINE_INSUF_RESERVE` for an IOU and `tecINSUFFICIENT_RESERVE` for an MPT. For an MPT, the reserve is checked only if the owner has at least two owned objects at this point (after step 7), as for any `MPToken` creation.

When `fixCleanup3_5_0` is not enabled, step 7 runs after the broker _pseudo-account_ is deleted, and no holding is created; a payout of an MPT to an owner without an `MPToken` fails.

#### 3.4.3. Invariants

When `fixCleanup3_5_0` is enabled, the following change parent §3.4.5:

- The MPT invariants allow a `LoanBrokerDelete` to create at most one `MPToken` (the owner's holding) and to delete at most one `MPToken` (the _pseudo-account_ holding). When `fixCleanup3_5_0` is not enabled, the transaction may create or delete at most one `MPToken` in total.
- The MPT transfer invariant does not require `lsfMPTCanTransfer` for an MPT moved between holders by `LoanBrokerDelete`. When `fixCleanup3_5_0` is not enabled, it does.

### 3.5. Transaction: `LoanManage`

#### 3.5.1. Invariants

When both `fixCleanup3_4_0` and `fixCleanup3_5_0` are enabled, the MPT transfer invariant does not require `lsfMPTCanTransfer` for the `Vault.Asset` of a `LoanManage` with `tfLoanDefault`. The waiver does not apply to another MPT. When either amendment is not enabled, an MPT without `lsfMPTCanTransfer` fails the invariant. This changes parent §3.10.6.

## 4. Rationale

Freeing the broker's reserve first lets the reserve cover the new holding. The checks match those of a `LoanBrokerCoverWithdraw` to the owner, so an issuer cannot trap the cover by clearing `lsfMPTCanTransfer`. The invariant waivers apply the same rule to the default and the deletion, which move First-Loss Capital that is already in the protocol.

A `LoanSet` with overpayment rates of 100% or more would create a Loan whose `lsfLoanOverpayment` flag cannot take effect. Rejecting it makes the flag mean what it says.

## 5. Security Considerations

The range check replaces a failed conversion with a defined result code. The `LoanBrokerDelete` checks only add conditions under which the deletion fails before any state changes.

The default waiver covers only the `Vault.Asset`; another MPT moved by the same `LoanManage` is checked as before. The `LoanBrokerDelete` waiver covers the transaction, which moves only the `Vault.Asset`.
