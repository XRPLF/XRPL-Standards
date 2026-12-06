<pre>
  xls: 80.3
  title: Permissioned Domain Ticket Sequence and Invariants
  description: Uses the ticket sequence for new domains, applies the domain invariant to every transaction, and stops a membership check if it cannot delete an expired credential
  implementation: https://github.com/XRPLF/rippled/pull/7129; https://github.com/XRPLF/rippled/pull/6134; https://github.com/XRPLF/rippled/pull/6962
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/228
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 80.3 Permissioned Domain Ticket Sequence and Invariants

## 1. Abstract

The `fixCleanup3_1_3` amendment makes three changes to [XLS-80](../README.md):

1. A `PermissionedDomainSet` that creates a domain and uses a ticket takes the domain's `Sequence`, and so its ID, from the `TicketSequence`.
2. The `PermissionedDomain` invariant checks every transaction, not only a successful `PermissionedDomainSet`.
3. A membership check that deletes expired credentials stops and returns the error if a deletion fails.

## 2. Motivation

A transaction that uses a ticket has a `Sequence` of 0. Without this amendment, every domain that an account creates with a ticket has the same ID, so the second such transaction fails (`tefEXCEPTION`).

Without this amendment, the invariant does not check failed transactions, `PermissionedDomainDelete`, or other transaction types. A defect in one of them could change a domain without an invariant failure.

A deletion fails only if the ledger is not in the state that the transaction expects. To continue after the failure can leave a credential in one owner directory but not in the other.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `PermissionedDomain`

#### 3.1.1. Fields

Changes the `Sequence` row in [XLS-80](../README.md) §3.1.2:

- With `fixCleanup3_1_3`: if the `PermissionedDomainSet` transaction that created the domain used a ticket, `Sequence` is that transaction's `TicketSequence`. If not, it is the transaction's `Sequence`.
- Without `fixCleanup3_1_3`: `Sequence` is always the transaction's `Sequence` field, which is 0 if the transaction used a ticket.

The object ID (XLS-80 §3.1.1) uses this `Sequence`.

#### 3.1.2. Domain Membership

Changes check 2 in [XLS-80](../README.md) §3.1.2.2:

- With `fixCleanup3_1_3`: if the deletion of an expired credential fails, the check returns the result of the deletion (for example `tefBAD_LEDGER` or `tecINTERNAL`), and does not delete the other matching credentials.
- Without `fixCleanup3_1_3`: the error is ignored, and the check continues.

This is the same rule as [XLS-70.4 §3.1.1.1](../../XLS-0070-credentials/70.4-fix-cleanup-3_1_3/README.md#3111-protocol-level-failures) for `CredentialIDs`.

#### 3.1.3. Invariants

Replaces the scope of the invariant in [XLS-80](../README.md) §3.1.6. With `fixCleanup3_1_3`, these rules apply to every transaction:

1. If the transaction fails, no `PermissionedDomain` object is created, modified, or deleted.
2. A successful transaction affects at most 1 `PermissionedDomain` object.
3. A successful `PermissionedDomainSet` creates or modifies exactly 1 `PermissionedDomain` object, does not delete it, and the object passes checks 1 to 4 of XLS-80 §3.1.6.
4. A successful `PermissionedDomainDelete` deletes exactly 1 `PermissionedDomain` object, and does not modify one.
5. A successful transaction of any other type does not affect a `PermissionedDomain` object.

Without `fixCleanup3_1_3`, only checks 1 to 4 of XLS-80 §3.1.6 apply, and only to a successful `PermissionedDomainSet` that affects a `PermissionedDomain` object.

### 3.2. Transaction: `PermissionedDomainSet`

#### 3.2.1. State Changes

Changes state change 3 in [XLS-80](../README.md) §3.2.4: the new object's `Sequence` follows §3.1.1 of this patch.

## 4. Rationale

The ticket sequence is unique for the account, the same as a normal `Sequence`. Other objects whose ID uses a sequence number use the ticket sequence in the same way.

To stop is safer than to continue with a partial change to an inconsistent ledger.

## 5. Security Considerations

The invariant change can only cause more transactions to fail with `tecINVARIANT_FAILED`. On a ledger that the transactors keep consistent, no transaction fails because of it.
