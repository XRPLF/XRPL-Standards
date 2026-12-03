<pre>
  xls: 66.6
  title: Lending Protocol Cleanup 3.5.0
  description: Lending Protocol changes of the fixCleanup3_5_0 amendment to value range checks and the LoanBrokerDelete cover payout
  author: Vytautas Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/190
  created: 2026-11-25
  updated: 2026-12-02
</pre>

# 66.6 Lending Protocol Cleanup 3.5.0

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, `LoanBrokerSet` and `LoanSet` reject value fields outside the range of the Vault asset with `tecPRECISION_LOSS`. `LoanBrokerDelete` checks that the remaining first-loss capital can be paid to the broker owner, frees the broker's owner reserve before the payout, and creates the owner's holding of the asset if it has none.

## 2. Motivation

A value field above the largest amount of the asset (for example, an XRP amount above the maximum number of drops) could not be converted to an amount, and the conversion failed while the transaction was being checked. `LoanBrokerDelete` paid the remaining cover to the owner without the transfer and authorization checks of `LoanBrokerCoverWithdraw`, so an owner that had removed its holding could not delete the broker.

## 3. Specification

### 3.1. Ledger Entry: `LoanBroker`

#### 3.1.1. Pseudo-Account

[XLS-64.2](../../XLS-0064-pseudo-account/64.2-fix-cleanup-3_5_0/README.md) requires every entry a transaction adds to a _pseudo-account_'s owner directory to be one that the owning object's specification allows. The `LoanBroker` _pseudo-account_ (the `AccountRoot` with `LoanBrokerID`) may own only:

- a `Loan` whose `LoanBrokerID` is this `LoanBroker`;
- its holding of the `Vault.Asset` of the Vault the `LoanBroker` belongs to: the `RippleState` for an `IOU` or the `MPToken` for an `MPT`. `XRP` has no holding entry.

This changes parent [§3.1.6](../README.md#316-pseudo-account).

### 3.2. Transaction: `LoanBrokerSet`

#### 3.2.1. Failure Conditions

When `fixCleanup3_5_0` is enabled, parent §3.3.3.2 check 11 also fails if a value field is outside the range of the `Vault.Asset` type. (`tecPRECISION_LOSS`)

### 3.3. Transaction: `LoanSet`

#### 3.3.1. Failure Conditions

When `fixCleanup3_5_0` is enabled, parent §3.8.5.2 check 7 also fails if a value field is outside the range of the `Vault.Asset` type. (`tecPRECISION_LOSS`)

### 3.4. Transaction: `LoanBrokerDelete`

#### 3.4.1. Failure Conditions

Parent §3.4.3.2 check 7: when `fixCleanup3_5_0` is enabled and `LoanBroker.CoverAvailable > 0`, the following run before parent check 5:

- The asset cannot be transferred from the broker _pseudo-account_ to the owner. `lsfMPTCanTransfer` is not checked.
  1. For MPTs. (`tecNO_AUTH`)
  2. For IOUs. (`terNO_RIPPLE`)
- The owner is not authorized to hold the asset.
- The owner has no holding of the asset, and a holding cannot be added.

When `fixCleanup3_5_0` is not enabled, check 7 does not apply.

#### 3.4.2. State Changes

When `fixCleanup3_5_0` is enabled, parent §3.4.4 changes as follows:

- Step 7 (decrement the owner's `OwnerCount` by 2) runs before step 3.
- Before step 3, if `LoanBroker.CoverAvailable > 0` and the owner has no holding of the asset, a holding is created for the owner. The owner's reserve is checked against its balance before the transaction fee.

When `fixCleanup3_5_0` is not enabled, step 7 runs after the broker _pseudo-account_ is deleted, and no holding is created; a payout of an MPT to an owner without an `MPToken` fails.

## 4. Rationale

Freeing the broker's reserve first lets the reserve cover the new holding. The checks match those of a `LoanBrokerCoverWithdraw` to the owner, so an issuer cannot trap the cover by clearing `lsfMPTCanTransfer`.

## 5. Security Considerations

The range check replaces a failed conversion with a defined result code. The `LoanBrokerDelete` checks only add conditions under which the deletion fails before any state changes.
