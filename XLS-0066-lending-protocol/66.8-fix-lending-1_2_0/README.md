<pre>
  xls: 66.8
  title: Loan Reference Count on an MPT Asset
  description: Counts the Loans denominated in an MPT in the ReferenceCount of its MPTokenIssuance
  author: Jingchen Wu (@a1q123456)
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/190
  status: Draft
  category: Amendment
  requires: XLS-33.1
  created: 2026-12-01
  updated: 2026-12-03
</pre>

# 66.8 Loan Reference Count on an MPT Asset

## 1. Abstract

The `fixLending1_2_0` amendment keeps an `MPTokenIssuance` on the ledger while a Loan is denominated in it:

1. [XLS-33.1](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md) adds a `ReferenceCount` field to the `MPTokenIssuance` and makes `MPTokenIssuanceDestroy` fail while the count is non-zero.
2. `LoanSet` increases the count when the new Loan is denominated in an `MPT`.
3. `LoanDelete` decreases the count when the deleted Loan is denominated in an `MPT`.

A Loan is denominated in the `Asset` of the Vault that its `LoanBroker` belongs to.

This patch specifies items 2 and 3. It changes the parent [XLS-66](../README.md) `LoanSet` and `LoanDelete` transactions only.

## 2. Motivation

`MPTokenIssuanceDestroy` requires only that no account holds a balance of the `MPT`. It checks that `OutstandingAmount` and `LockedAmount` are zero.

A Loan is a claim on the `MPT` that no balance records. The debt is a number on the `Loan`, the `LoanBroker` and the `Vault`. The following sequence therefore removes the asset while a Loan is outstanding:

1. A depositor places the `MPT` in a Vault and the Vault lends all of it to a borrower.
2. The borrower pays the borrowed amount to the issuer. `OutstandingAmount` falls to zero.
3. The issuer submits `MPTokenIssuanceDestroy`. The transaction succeeds.
4. The Loan can no longer be repaid, because the asset it is denominated in does not exist. `LoanPay` fails with `tecOBJECT_NOT_FOUND`.

The borrower does not need to be the issuer. Any holder may pay an `MPT` to its issuer.

A Loan in an `IOU` does not have this problem:

- An `IOU` has no issuance entry that can be destroyed.
- The issuer account cannot be deleted, because the `RippleState` of the Vault _pseudo-account_ is in the issuer's owner directory.

## 3. Specification

No fields are added or removed. [XLS-33.1 section 3.1.1](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#311-fields) defines `ReferenceCount`.

### 3.1 Transaction: `LoanSet`

#### 3.1.1 Failure Conditions

No failure conditions are added or removed.

#### 3.1.2 State Changes

Extend parent [section 3.8.6](../README.md#386-state-changes) step 1:

- Before `fixLending1_2_0`: `ReferenceCount` is not changed.
- `fixLending1_2_0`: If `Vault.Asset` is an `MPT`, increase `MPTokenIssuance(Vault.Asset).ReferenceCount` by 1 ([XLS-33.1 section 3.1.1](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#311-fields)).

The share `MPTokenIssuance` of a Vault never has a `ReferenceCount`. `VaultCreate` rejects an `Asset` issued by a _pseudo-account_ ([XLS-65 section 3.2.5.2](../../XLS-0065-single-asset-vault/README.md#3252-protocol-level-failures) item 2), so no Loan is denominated in Vault shares.

#### 3.1.3 Invariants

Add to parent [section 3.8.7](../README.md#387-invariants):

- Before `fixLending1_2_0`: The checks do not apply.
- `fixLending1_2_0`:
  1. Only `LoanSet` increases a `ReferenceCount`. It increases the count of at most one `MPTokenIssuance`.
  2. A transaction that creates a Loan whose `Vault.Asset` is an `MPT` increases `MPTokenIssuance(Vault.Asset).ReferenceCount` by 1. A transaction that creates no such Loan increases none.

### 3.2 Transaction: `LoanDelete`

#### 3.2.1 Failure Conditions

No failure conditions are added or removed.

#### 3.2.2 State Changes

Extend parent [section 3.9.4](../README.md#394-state-changes) step 3:

- Before `fixLending1_2_0`: `ReferenceCount` is not changed.
- `fixLending1_2_0`: If `Vault.Asset` is an `MPT`:
  1. Decrease `MPTokenIssuance(Vault.Asset).ReferenceCount` by 1.
  2. Remove the field if the result is 0.

#### 3.2.3 Invariants

Add to parent [section 3.9.5](../README.md#395-invariants):

- Before `fixLending1_2_0`: The checks do not apply.
- `fixLending1_2_0`:
  1. Only `LoanDelete` decreases a `ReferenceCount`. It decreases the count of at most one `MPTokenIssuance`.
  2. A transaction that deletes a Loan whose `Vault.Asset` is an `MPT` decreases `MPTokenIssuance(Vault.Asset).ReferenceCount` by 1. A transaction that deletes no such Loan decreases none.

## 4. Rationale

**The count covers Loans and not Vaults.** Only a Loan needs the issuance when no account holds the `MPT`:

| Object                                  | Needs the issuance when no account holds the `MPT`?                                                                                                    |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `Loan` with payments remaining          | Yes. `LoanPay` transfers the asset.                                                                                                                    |
| Empty `Vault`                           | No. `VaultDelete` deletes the `MPToken` of the Vault _pseudo-account_ and places no condition on the asset.                                            |
| `LoanBroker` with `CoverAvailable` of 0 | No. The asset checks of `LoanBrokerDelete` apply only when `CoverAvailable > 0` (parent [section 3.4.3.2](../README.md#3432-protocol-level-failures)). |

The two counts also differ in who can keep an issuance on the ledger:

| Count  | Who can keep the issuance on the ledger                                                           |
| ------ | ------------------------------------------------------------------------------------------------- |
| Vaults | Any account that creates an empty Vault for the `MPT`. The account never needs to hold the `MPT`. |
| Loans  | An account that deposits the `MPT` in a Vault and borrows it. Section 6 describes this case.      |

**The count follows the `Loan` entry and not the debt.** The count changes when a `Loan` is created and when it is deleted:

- Only `LoanSet` creates a `Loan` and only `LoanDelete` deletes one ([XLS-66.4.3](../66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md)). Two transactions therefore modify the count.
- A count of Loans with outstanding principal would also change in `LoanPay` and `LoanManage`.

**The count is a field of its own.** [XLS-33.1 section 4](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#4-rationale) explains why `OutstandingAmount`, `LockedAmount` and a flag cannot record the reference.

**The issuer is still allowed to borrow.** Refusing a Loan to the issuer of the asset does not prevent the sequence in the Motivation, because any other borrower can pay the borrowed amount to the issuer.

## 5. Test Plan

Each case runs with `fixLending1_2_0` enabled unless it states otherwise. [XLS-33.1 section 5](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#5-test-plan) covers `MPTokenIssuanceDestroy`.

| Case | Scenario                                                                   | Expected result                                                                               |
| :--: | :------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------- |
|  1   | `LoanSet` on a Vault whose `Asset` is an `MPT`.                            | `ReferenceCount` appears with the value 1.                                                    |
|  2   | A second `LoanSet` in the same `MPT` through a different Vault.            | `ReferenceCount` is 2.                                                                        |
|  3   | `LoanDelete` of one of the two Loans.                                      | `ReferenceCount` is 1. `MPTokenIssuanceDestroy` fails with `tecHAS_OBLIGATIONS`.              |
|  4   | `LoanDelete` of the last Loan.                                             | `ReferenceCount` is removed. `MPTokenIssuanceDestroy` succeeds once `OutstandingAmount` is 0. |
|  5   | `LoanSet` or `LoanDelete` that fails with a `tec` code.                    | `ReferenceCount` is unchanged.                                                                |
|  6   | `LoanPay` that pays the Loan in full. `LoanManage` that defaults the Loan. | `ReferenceCount` is unchanged until `LoanDelete`.                                             |
|  7   | `LoanSet` and `LoanDelete` on a Vault whose `Asset` is `XRP` or an `IOU`.  | No `MPTokenIssuance` is modified.                                                             |
|  8   | The sequence in section 2.                                                 | Step 3 fails with `tecHAS_OBLIGATIONS`. The `MPTokenIssuance` remains.                        |
|  9   | The sequence in section 2 with `fixLending1_2_0` disabled.                 | Step 3 succeeds. `LoanSet` and `LoanDelete` set no `ReferenceCount`.                          |
|  10  | A transaction that breaks one check of section 3.1.3 or 3.2.3.             | `tecINVARIANT_FAILED`                                                                         |

Case 10 is repeated for each check.

No case covers a Loan created before `fixLending1_2_0`. The amendment is enabled no later than `LendingProtocol` (section 6).

## 6. Security Considerations

**A Loan blocks the destruction of the issuance until the Loan is deleted.** A Loan that is fully paid or defaulted stays counted until `LoanDelete`.

- The issuer cannot remove the count.
- Either the Borrower or the `LoanBroker` owner may submit `LoanDelete` (parent [section 3.2.6](../README.md#326-deletion)).
- An `MPT` without `lsfMPTCanTransfer` cannot be the asset of a Vault ([XLS-65 section 3.2.5.2](../../XLS-0065-single-asset-vault/README.md#3252-protocol-level-failures) item 1). Its issuance is therefore never counted.

**A holder can keep the issuance on the ledger permanently.** One account may be the Vault owner, the `LoanBroker` owner and the Borrower. `LoanSet` takes `Account` as the Borrower when `Account` is the `LoanBroker` owner and `Counterparty` is absent. The two signatures then come from the same account.

1. The account creates a Vault and a `LoanBroker` for the `MPT` and deposits 1 unit.
2. The account borrows the unit from itself, repays it and withdraws it.
3. The account never submits `LoanDelete`. The count stays 1 after the account no longer holds the `MPT`.

The consequences are as follows:

- Before `fixLending1_2_0` a holder blocks `MPTokenIssuanceDestroy` only while it holds a balance. An issuer with `lsfMPTCanClawback` can remove that balance. Clawback does not remove a Loan.
- The account never recovers the owner reserves of the Loan, the `LoanBroker` and the Vault. `LoanBrokerDelete` and `VaultDelete` fail while the Loan exists. This is the only cost.
- `lsfMPTRequireAuth` limits the case to accounts that the issuer has authorized, because `LoanSet` requires the Borrower to be authorized.
- A Loan with payments remaining has the same effect for as long as its term runs. The protocol cannot distinguish it from a Loan that exists only to hold the count.

**`fixLending1_2_0` must be enabled no later than `LendingProtocol`.** Every Loan in an `MPT` is then counted.

**The count protects the existence of the asset only.**

- It does not oblige the issuer to issue the amount that a borrower needs to repay a Loan.
- It does not prevent a borrower from defaulting.
- [XLS-33.1 section 6](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#6-security-considerations) states what the count leaves unchanged for the issuer.

**The invariants bound the count.**

- No transaction other than `LoanSet` and `LoanDelete` can change it ([XLS-33.1 section 3.1.3](../../XLS-0033-multi-purpose-tokens/33.1-fix-lending-1_2_0/README.md#313-invariants)).
- A transaction that creates a Loan in an `MPT` must increase the count of `MPTokenIssuance(Vault.Asset)` (section 3.1.3). A `LoanSet` therefore fails an invariant if it omits the count or changes the count of a different issuance.
- A transaction that deletes a Loan in an `MPT` must decrease the same count (section 3.2.3). A Loan therefore releases only the count of its own asset.
