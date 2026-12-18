<pre>
  xls: 33.9
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  created: 2024-09-19
  updated: 2026-12-18
</pre>

# 33.9 MPT Integration into DEX

## 1. Abstract

The `MPTokensV2` amendment lets MPTs trade on the DEX and the AMM, and lets a `Payment` deliver an MPT through the payment engine. [XLS-82](../../XLS-0082-mpt-dex/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

Under `MPTokensV1`, an MPT `Payment` is direct: the sender and the destination hold the same MPT, and there are no paths. An MPT cannot be used in an offer, an AMM pool, or a check.

## 3. Specification

### 3.1. Transaction: `Payment`

#### 3.1.1. Fields

No fields are added or removed. A path element can hold an MPT ([XLS-82 §2.10.1](../../XLS-0082-mpt-dex/README.md#2101-fields)).

#### 3.1.2. Failure Conditions

The payment engine processes every `Payment` that delivers an MPT, also a payment of one MPT with no `Paths`. This changes parent [§3.6.3](../README.md#363-failure-conditions):

1. Parent §3.6.3.1 item 1: `tfNoRippleDirect` and `tfLimitQuality` are also allowed. With `tfNoRippleDirect`, `Paths` must be present and nonempty, or the payment fails with `temRIPPLE_EMPTY`.
2. Parent §3.6.3.1 items 3 and 4 do not apply: `Paths` is allowed, and `SendMax` can be a different asset from `Amount`.
3. Parent §3.6.3.2 item 4: a _pseudo-account_, such as the AMM account, is authorized to hold an MPT ([XLS-64 §3.2.3](../../XLS-0064-pseudo-account/README.md#323-authorization)). Before `fixCleanup3_3_0`, the checks on the underlying asset of Vault shares and on `DomainID` come first, so the check can still fail for the sender or the destination.
4. Parent §3.6.3.1 item 8: `temREDUNDANT` applies only if `Destination` is `Account`, the `SendMax` asset is the same as the `Amount` asset (or `SendMax` is absent), and `Paths` is absent.
5. The other failure conditions and their result codes are those of the payment engine ([XLS-82 §2.10.3](../../XLS-0082-mpt-dex/README.md#2103-failure-conditions)). For example, an issuer payment of an amount greater than `MaximumAmount` minus `OutstandingAmount` fails with `tecPATH_PARTIAL`, or, with `tfPartialPayment`, delivers only the remaining amount. If `OutstandingAmount` is already equal to `MaximumAmount`, the payment fails with `tecPATH_DRY`.

#### 3.1.3. State Changes

Changes parent [§3.6.4](../README.md#364-state-changes) item 5: the metadata of a successful MPT payment records `DeliveredAmount` whenever the delivered amount differs from `Amount`. This holds without `fixMPTDeliveredAmount`, and also for a payment of one MPT without `Paths`. The other state changes are those of the payment engine ([XLS-82 §2.10.4](../../XLS-0082-mpt-dex/README.md#2104-state-changes)).

### 3.2. Ledger Entry: `MPTokenIssuance`

#### 3.2.1. Fields

No fields are added or removed. The `lsfMPTCanTrade` flag of parent [§3.1.3](../README.md#313-flags) controls whether holders can trade the MPT on the DEX and the AMM ([XLS-82 §2.1](../../XLS-0082-mpt-dex/README.md#21-overview)).

#### 3.2.2. Invariants

Changes parent [§3.1.8](../README.md#318-invariants):

1. A violation of invariants 1 and 2, and of the `MPTAmount + LockedAmount` limit of invariant 8, fails the transaction, also without `fixCleanup3_4_0`.
2. A transaction with the result `tecINCOMPLETE` is checked as a successful transaction for invariants 3 to 6.

### 3.3. Ledger Entry: `MPToken`

#### 3.3.1. Fields

No fields are added or removed. Adds the `lsfMPTAMM` flag (`0x0004`) to the `MPToken` flags of parent [§3.2.3](../README.md#323-flags). `AMMCreate` sets it, with `lsfMPTAuthorized`, on the `MPToken` of the AMM account ([XLS-82 §2.2.5](../../XLS-0082-mpt-dex/README.md#225-mptoken-ledger-object)).

#### 3.3.2. Invariants

Changes parent [§3.2.7](../README.md#327-invariants):

1. A violation of invariant 4 fails the transaction, also without `fixCleanup3_4_0`. In `AMMCreate`, `AMMDeposit`, `OfferCreate`, and a `Payment` whose `SendMax` is in a different asset than `Amount`, the MPT must also have `lsfMPTCanTrade` set.
2. A transaction with the result `tecINCOMPLETE` is checked as a successful transaction for invariants 1, 2, 3, 5 and 7.
3. Invariant 6: a successful `Clawback` that changes both a trust line and an `MPToken` fails. A successful MPT `Clawback` changes only the `MPToken` of `Holder` for that MPT, and its `MPTAmount` decreases by the smaller of `Amount` and the balance before the transaction.

The other MPT invariants of this amendment are in [XLS-82 §2.15](../../XLS-0082-mpt-dex/README.md#215-invariants).

## 4. Rationale

The DEX and AMM rules are in XLS-82. This patch records only the changes to the XLS-33 entries, transactions and invariants.

## 5. Security Considerations

See [XLS-82 §4](../../XLS-0082-mpt-dex/README.md#4-security-considerations).
