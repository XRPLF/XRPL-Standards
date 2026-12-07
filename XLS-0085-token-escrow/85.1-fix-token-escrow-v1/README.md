<pre>
  xls: 85.1
  title: MPT Escrow Transfer Fee Accounting
  description: Releases the full escrowed MPT amount on finish and removes the transfer fee from the outstanding amount
  implementation: https://github.com/XRPLF/rippled/pull/5571
  author: Denis Angell (@dangell7)
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 85.1 MPT Escrow Transfer Fee Accounting

## 1. Abstract

Under the `fixTokenEscrowV1` amendment, an `EscrowFinish` of an MPT escrow that charges a transfer fee makes these changes:

- **`LockedAmount`.** `EscrowFinish` decreases `LockedAmount` by the full escrowed `Amount`, not by the delivered amount.
- **`OutstandingAmount`.** The fee is removed from the `OutstandingAmount` of the `MPTokenIssuance`.

This patch changes the parent [XLS-85](../README.md) §2.6.4 State Changes item 3.2 only. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, `EscrowFinish` decreased each `LockedAmount` by the delivered amount only. The fee stayed in the source's and the issuance's `LockedAmount` after the `Escrow` was deleted. No escrow could release it, so the source could not delete its `MPToken`, and the issuer could not destroy the `MPTokenIssuance`. The fee also stayed in `OutstandingAmount`, although no holder had it.

## 3. Specification

### 3.1. Transaction: `EscrowFinish`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. State Changes

This changes parent [§2.6.4](../README.md#264-state-changes) item 3.2, for an MPT escrow in which neither the source nor the destination is the issuer. Let `fee` be `Amount` minus the delivered amount (parent §2.6.4 item 4).

- `TokenEscrow`:
  1. The `LockedAmount` on the `MPTokenIssuance` is decreased by the delivered amount.
  2. The `LockedAmount` on the source's `MPToken` is decreased by the delivered amount.
  3. The `MPTAmount` on the destination's `MPToken` is increased by the delivered amount.
  4. The `OutstandingAmount` on the `MPTokenIssuance` is unchanged.
- `fixTokenEscrowV1`:
  1. The `LockedAmount` on the `MPTokenIssuance` is decreased by `Amount`.
  2. The `LockedAmount` on the source's `MPToken` is decreased by `Amount`.
  3. The `MPTAmount` on the destination's `MPToken` is increased by the delivered amount.
  4. The `OutstandingAmount` on the `MPTokenIssuance` is decreased by `fee`.

If `fee` is 0, the two rules give the same result.

#### 3.1.3. Example

An MPT has a `TransferFee` of 25,000 (25%), so the rate is 1,250,000,000. The source escrows 125. The delivered amount is `125 / 1.25 = 100`, and `fee` is 25.

| Value                          | `TokenEscrow` | `fixTokenEscrowV1` |
| ------------------------------ | ------------- | ------------------ |
| Destination `MPTAmount` change | +100          | +100               |
| Source `LockedAmount` after    | 25            | 0 (absent)         |
| Issuance `LockedAmount` after  | 25            | 0 (absent)         |
| Issuance `OutstandingAmount`   | unchanged     | −25                |

## 4. Rationale

The escrow locked `Amount`, so the finish must release `Amount`. The fee is value that leaves circulation, as it does in an MPT `Payment` with a transfer fee, so it is removed from `OutstandingAmount`.

## 5. Security Considerations

The amendment keeps `LockedAmount` equal to the sum of the open escrows. Without it, a fee left a balance in `LockedAmount` that no escrow could release, and the `MPToken` and `MPTokenIssuance` could not be deleted. The `OutstandingAmount` balance invariant ([XLS-85](../README.md) §2.2.6) holds under both rules: under `fixTokenEscrowV1`, the decrease of `OutstandingAmount` is equal to the net decrease of the `MPTAmount` and `LockedAmount` of the holders.
