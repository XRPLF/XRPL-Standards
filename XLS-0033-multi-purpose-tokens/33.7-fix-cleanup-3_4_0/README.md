<pre>
  xls: 33.7
  title: MPT Lock and Balance Invariant Checks
  description: Refuses deletion of a locked MPToken and makes the MPT balance and transfer invariants fail the transaction
  implementation: https://github.com/XRPLF/rippled/pull/7889, https://github.com/XRPLF/rippled/pull/8004
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-18
</pre>

# 33.7 MPT Lock and Balance Invariant Checks

## 1. Abstract

The `fixCleanup3_4_0` amendment makes three changes to MPTs:

- **Locked `MPToken` deletion.** A holder cannot delete a locked `MPToken` with `MPTokenAuthorize`, if the `MPTokenIssuance` exists.
- **MPT invariants.** The MPT balance invariant, the `MPTAmount + LockedAmount` limit and the MPT transfer invariant fail the transaction when they find a violation, and they also check failed transactions.
- **Loan default.** The locked check of the MPT transfer invariant does not apply to the `LoanBroker` and `Vault` pseudo-accounts in a `LoanManage` default, for the `Vault` asset only ([XLS-66.5 §3.1.3](../../XLS-0066-lending-protocol/66.5-fix-cleanup-3_4_0/README.md#313-invariants)).

This patch changes the parent [XLS-33](../README.md) §3.1.8 and §3.2.7 Invariants, §3.2.6 Deletion, and §3.7.4.2 Protocol-Level Failures only. All other parent behavior is unchanged.

## 2. Motivation

An issuer locks an `MPToken` to stop the holder from using it. If the holder can delete the locked `MPToken` and create a new one, the new `MPToken` is not locked, and the lock has no effect. `SingleAssetVault` added this check, but only while that amendment is enabled. This amendment applies it independently of `SingleAssetVault`.

Under `MPTokensV1`, the MPT invariants only log a violation. A transaction that breaks the relation between `OutstandingAmount` and the holder balances, or moves an MPT between holders against the transfer rules, still succeeds. A failed (`tec`) transaction is not checked at all.

## 3. Specification

### 3.1. Ledger Entry: `MPToken`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Deletion

This changes parent [§3.2.6](../README.md#326-deletion) deletion condition 3: with `fixCleanup3_4_0`, the `MPToken` must not be locked if its `MPTokenIssuance` exists. If the `MPTokenIssuance` was destroyed, a locked `MPToken` with a zero balance can be deleted. This replaces the `SingleAssetVault` rule, which checks the lock also when the issuance does not exist.

#### 3.1.3. Invariants

This changes parent [§3.2.7](../README.md#327-invariants) invariant 4 and [§3.1.8](../README.md#318-invariants) invariants 1 and 2, and the `MPTAmount + LockedAmount` limit of invariant 8:

1. A violation fails the transaction with `tecINVARIANT_FAILED`.
2. The invariants are also checked for a transaction that fails with a `tec` code. For such a transaction:
   1. The change in `OutstandingAmount` must be equal to the sum of the changes in the holder balances, as for a successful transaction.
   2. For each MPT, the sum of the changes in `MPTAmount` and `LockedAmount` of all `MPToken` entries is 0.
   3. No `MPToken` is deleted.
   4. The `MPTAmount` of every `MPToken` that exists after the transaction is unchanged. A new `MPToken` has an `MPTAmount` of 0.
3. The loan-default exemption of parent §3.2.7 invariant 4 starts with this amendment.

### 3.2. Transaction: `MPTokenAuthorize`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Failure Conditions

This changes parent [§3.7.4.2](../README.md#3742-protocol-level-failures) item 4. A holder submits the transaction with `tfMPTUnauthorize`, and the `MPToken` has `lsfMPTLocked` set:

- `MPTokensV1`: not checked.
- `SingleAssetVault`: the transaction fails. (`tecNO_PERMISSION`)
- `fixCleanup3_4_0`: the transaction fails if the `MPTokenIssuance` exists. (`tecNO_PERMISSION`)

## 4. Rationale

The `MPToken` of a destroyed issuance can never be used again, so a lock on it protects nothing. The holder can delete it to recover the reserve.

A failed transaction changes no MPT balance, so the stricter checks for a failed transaction do not reject a valid transaction.

## 5. Security Considerations

The amendment closes a way for a locked holder to remove the lock. It also turns an MPT accounting error from a log message into a failed transaction, so that the error cannot reach the ledger.
