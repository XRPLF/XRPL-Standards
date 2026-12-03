<pre>
  xls: 33.1
  title: MPTokenIssuance Reference Count
  description: Adds a ReferenceCount field to MPTokenIssuance and refuses to destroy the issuance while the count is non-zero
  author: Jingchen Wu (@a1q123456)
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/82
  status: Draft
  category: Amendment
  created: 2026-12-02
  updated: 2026-12-03
</pre>

# 33.1 MPTokenIssuance Reference Count

## 1. Abstract

The `fixLending1_2_0` amendment keeps an `MPTokenIssuance` on the ledger while another ledger entry depends on it:

1. The `MPTokenIssuance` gains a `ReferenceCount` field that holds the number of entries that reference the issuance.
2. `MPTokenIssuanceDestroy` fails while the count is non-zero.

The specification of the referencing entry states which transactions change the count. Under `fixLending1_2_0` the only referencing entry is the `Loan` ([XLS-66.8](../../XLS-0066-lending-protocol/66.8-fix-lending-1_2_0/README.md)).

This patch changes the parent [XLS-33](../README.md) `MPTokenIssuance` ledger entry and `MPTokenIssuanceDestroy` transaction only. All other parent behavior is unchanged.

## 2. Motivation

`MPTokenIssuanceDestroy` requires only that no account holds a balance of the `MPT`.

A ledger entry may depend on the issuance without holding a balance:

- A Loan denominated in the `MPT` records its debt as a number on the `Loan`, the `LoanBroker` and the `Vault`.
- The issuer can therefore destroy the issuance while the Loan is outstanding. The Loan can then never be repaid.

[XLS-66.8 section 2](../../XLS-0066-lending-protocol/66.8-fix-lending-1_2_0/README.md#2-motivation) gives the full sequence.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Add to the `MPTokenIssuance` fields of parent [section 2.1.1.2](../README.md#2112-fields):

| Field Name       | Constant |  Required   | JSON Type | Internal Type | Default Value | Description                                                                                                               |
| ---------------- | :------: | :---------: | :-------: | :-----------: | :-----------: | ------------------------------------------------------------------------------------------------------------------------- |
| `ReferenceCount` |    No    | Conditional | `string`  |   `UINT64`    |       0       | The number of ledger entries that reference this issuance. The value is a hexadecimal string. The field is absent when 0. |

#### 3.1.2. Deletion

Parent [section 2.1.1.4.3](../README.md#21143-removing-a-mptokenissuance-object) allows the deletion only if `OutstandingAmount` is 0. Add the following condition:

- Before `fixLending1_2_0`: The condition does not apply.
- `fixLending1_2_0`: `ReferenceCount` is 0.

#### 3.1.3. Invariants

The parent defines no invariants for the `MPTokenIssuance` of [section 2.1.1](../README.md#211-the-mptokenissuance-object). Add the following:

- Before `fixLending1_2_0`: The checks do not apply.
- `fixLending1_2_0`:
  1. A newly created `MPTokenIssuance` has no `ReferenceCount`.
  2. A transaction changes the `ReferenceCount` of an existing `MPTokenIssuance` by at most 1.
  3. An `MPTokenIssuance` is not deleted if its `ReferenceCount` is non-zero before or after the transaction.
  4. A transaction changes a `ReferenceCount` only as the specification of the referencing entry allows.

Each specification lists its transactions under `fixLending1_2_0`:

| Referencing entry | Transactions that change the count | Specified in                                                                                      |
| :---------------- | :--------------------------------- | :------------------------------------------------------------------------------------------------ |
| `Loan`            | `LoanSet`, `LoanDelete`            | [XLS-66.8](../../XLS-0066-lending-protocol/66.8-fix-lending-1_2_0/README.md) sections 3.1 and 3.2 |

### 3.2. Transaction: `MPTokenIssuanceDestroy`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Parent [section 3.2](../README.md#32-the-mptokenissuancedestroy-transaction) requires that the `MPT` has no holders. Add the following check:

- Before `fixLending1_2_0`: The check does not apply.
- `fixLending1_2_0`: `MPTokenIssuance.ReferenceCount` is non-zero. (`tecHAS_OBLIGATIONS`)

The check runs after two existing checks of the transaction:

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. The submitter is not the issuer. (`tecNO_PERMISSION`)

## 4. Rationale

**`OutstandingAmount` cannot carry the reference.** The borrowed amount of a Loan is already part of `OutstandingAmount` while the borrower holds it. Three rules also rely on the present meaning of the field:

- An invariant requires its change to equal the sum of the changes in the holders' balances.
- The issuer may issue only `MaximumAmount - OutstandingAmount`. A debt held in `OutstandingAmount` could prevent the issuer from issuing the amount that the borrower needs to repay.
- Clients read it as the amount in circulation.

**`LockedAmount` cannot carry the reference.** An invariant requires `OutstandingAmount >= LockedAmount`. A borrower who pays part of the borrowed amount to the issuer would violate it.

**A flag on the `MPTokenIssuance` is not sufficient.** A flag cannot record when the last referencing entry is deleted. It could never be cleared, and the issuance could never be destroyed.

**The referencing specification lists its transactions.** A later entry type that depends on an issuance changes only its own specification and the table in section 3.1.3.

## 5. Test Plan

Each case runs with `fixLending1_2_0` enabled unless it states otherwise. A Loan supplies the reference in every case, because the `Loan` is the only referencing entry. [XLS-66.8 section 5](../../XLS-0066-lending-protocol/66.8-fix-lending-1_2_0/README.md#5-test-plan) covers the transactions that change the count.

| Case | Scenario                                                                                 | Expected result                                    |
| :--: | :--------------------------------------------------------------------------------------- | :------------------------------------------------- |
|  1   | `MPTokenIssuanceCreate` succeeds.                                                        | The new `MPTokenIssuance` has no `ReferenceCount`. |
|  2   | `MPTokenIssuanceDestroy` while no Loan in the `MPT` exists and `OutstandingAmount` is 0. | `tesSUCCESS`                                       |
|  3   | `MPTokenIssuanceDestroy` while a Loan in the `MPT` exists and `OutstandingAmount` is 0.  | `tecHAS_OBLIGATIONS`. The issuance remains.        |
|  4   | Case 3 where the issuer reduced `OutstandingAmount` to 0 by clawback.                    | `tecHAS_OBLIGATIONS`                               |
|  5   | Case 3 submitted by an account that is not the issuer.                                   | `tecNO_PERMISSION`                                 |
|  6   | `MPTokenIssuanceDestroy` after the last Loan in the `MPT` is deleted.                    | `tesSUCCESS`                                       |
|  7   | Case 3 with `fixLending1_2_0` disabled.                                                  | `tesSUCCESS`. No `ReferenceCount` is ever set.     |
|  8   | A transaction that breaks one check of section 3.1.3.                                    | `tecINVARIANT_FAILED`                              |

Case 8 is repeated for each of the four checks.

## 6. Security Considerations

**A referencing entry blocks the destruction of the issuance until that entry releases the count.**

- The issuer cannot remove the count.
- An issuer with `lsfMPTCanClawback` can no longer make the issuance destroyable by clawing back every balance. Clawback does not remove a referencing entry.
- [XLS-66.8 section 6](../../XLS-0066-lending-protocol/66.8-fix-lending-1_2_0/README.md#6-security-considerations) states who can release the count of a Loan.

**The count protects the existence of the issuance only.**

- It does not oblige the issuer to issue any amount.
- It does not change the issuer's ability to lock or claw back the `MPT`.

**The invariants bound the count.** A transaction that the referencing specification does not list cannot change it.
