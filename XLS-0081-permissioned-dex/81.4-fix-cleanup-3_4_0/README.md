<pre>
  xls: 81.4
  title: Permissioned DEX Credential Expiry
  description: Deletes the expired credentials of domain members in OfferCreate and Payment, and adds domain checks to the payment engine and the invariant
  implementation: https://github.com/XRPLF/rippled/pull/6827; https://github.com/XRPLF/rippled/pull/7749; https://github.com/XRPLF/rippled/pull/7387; https://github.com/XRPLF/rippled/pull/6736
  author: Zhiyuan Wang (@Kassaking7), Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 81.4 Permissioned DEX Credential Expiry

## 1. Abstract

The `fixCleanup3_4_0` amendment makes three changes to [XLS-81](../README.md):

- **Offer with the wrong `DomainID`.** If the payment engine finds an offer in a domain order book that does not have the `DomainID` of that book, the payment engine does not use the offer and does not remove it.
- **Invariant and deleted entries.** The `Offer` invariant does not count the `DomainID` of a deleted offer or directory.
- **Expired credentials.** `OfferCreate` and `Payment` with a `DomainID` delete the expired credentials of the accounts that must be domain members. If no valid credential remains, the transaction fails with `tecEXPIRED`, and the deletions stay in the ledger.

## 2. Motivation

Without this amendment, an expired credential stays in the ledger, and each `OfferCreate` or `Payment` that uses it fails with `tecNO_PERMISSION`. Other transactions that use credentials delete expired credentials and return `tecEXPIRED` ([XLS-80 §3.1.2.2](../../XLS-0080-permissioned-domains/README.md#3122-domain-membership)). The permissioned DEX did not.

An offer in a domain order book always has the `DomainID` of the book. If it does not, the ledger is corrupt. Without this amendment, an offer with no `DomainID` in a domain order book is not checked for domain membership, and can be crossed by a domain transaction. An offer with the `DomainID` of a different domain is checked against its own domain, and if it is used, the `Offer` invariant makes the transaction fail with `tecINVARIANT_FAILED`.

A domain transaction can delete an offer or a directory of another domain, for example when it crosses a hybrid offer. Without this amendment, the invariant counts the deleted object, and the transaction fails with `tecINVARIANT_FAILED`.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Deletion

Adds to [XLS-81](../README.md) §3.1.6: with `fixCleanup3_4_0`, before the payment engine checks the domain membership of an offer in a domain order book, it checks that the offer has a `DomainID` and that it is the `DomainID` of the book. If not, the payment engine does not use the offer and does not remove it. The whole strand fails, so valid offers later in the same book are not used. Liquidity on other strands is still available. If no other liquidity is available, a `Payment` fails with a dry-path result, for example `tecPATH_DRY` or `tecPATH_PARTIAL`, and an `OfferCreate` places its offer without crossing.

#### 3.1.2. Invariants

Replaces check 3 in [XLS-81](../README.md) §3.1.7:

- Without `fixCleanup3_4_0`: if the transaction has a `DomainID`, each `Offer` and `DirectoryNode` object with a `DomainID` that the transaction creates, modifies, or deletes has the `DomainID` of the transaction.
- With `fixCleanup3_4_0`: if the transaction has a `DomainID`, each `Offer` and `DirectoryNode` object with a `DomainID` that the transaction creates or modifies has the `DomainID` of the transaction. A deleted object is not checked.

### 3.2. Transaction: `OfferCreate`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Replaces check 2 in [XLS-81](../README.md) §3.3.4.2:

- Without `fixCleanup3_4_0`: the `Account` is not the domain owner and does not have a valid credential for the domain. (`tecNO_PERMISSION`)
- With `fixCleanup3_4_0`: the `Account` is not the domain owner, does not have a valid credential for the domain, and does not have an expired credential for the domain. (`tecNO_PERMISSION`) An expired credential counts here also if it is not accepted.

With `fixCleanup3_4_0`, an `Account` that has only expired credentials for the domain passes this check, and the state changes below apply.

#### 3.2.2. State Changes

Adds to [XLS-81](../README.md) §3.3.5. With `fixCleanup3_4_0`, if `DomainID` is included and the `Account` is not the domain owner, the transaction does these steps before it crosses or places the offer:

1. It deletes each `Credential` object of the `Account` that matches an entry of the domain's `AcceptedCredentials` and is expired.
2. With `fixCleanup3_1_3`, if the deletion of a credential fails, the transaction fails with the result of the deletion.
3. If an accepted matching credential remains, the transaction continues.
4. If not, and a credential was deleted, the transaction fails with `tecEXPIRED`. The deletions stay in the ledger.
5. If not, and no credential was deleted, the transaction fails with `tecNO_PERMISSION`.

These steps are the state-change membership check of [XLS-80 §3.1.2.2](../../XLS-0080-permissioned-domains/README.md#3122-domain-membership).

### 3.3. Transaction: `Payment`

#### 3.3.1. Failure Conditions

##### 3.3.1.1. Protocol-Level Failures

Replaces check 2 in [XLS-81](../README.md) §3.4.3.2:

- Without `fixCleanup3_4_0`: the `Account` or the `Destination` is not the domain owner and does not have a valid credential for the domain. (`tecNO_PERMISSION`)
- With `fixCleanup3_4_0`: the `Account` or the `Destination` is not the domain owner, does not have a valid credential for the domain, and does not have an expired credential for the domain. (`tecNO_PERMISSION`) An expired credential counts here also if it is not accepted. The `Account` is checked first.

#### 3.3.2. State Changes

Replaces state change 2 in [XLS-81](../README.md) §3.4.4. With `fixCleanup3_4_0`, if `DomainID` is included, the transaction does the steps of §3.2.2 of this patch for the `Account`, and then for the `Destination`, before any other state change. It does them once if the `Account` is the `Destination`, and does not do them for an account that is the domain owner. It does the steps for both accounts before it returns an error. If both fail, the result is the result for the `Account`.

This does not change state change 1 in [XLS-81 §3.4.4](../README.md#344-state-changes): the transaction does not delete the expired credentials of offer owners.

## 4. Rationale

The rule is the same as for the other users of credentials. An expired credential is deleted by the first transaction that finds it, and the failure tells the user why.

## 5. Security Considerations

Any account can make a domain transaction fail with `tecEXPIRED` only for its own expired credentials, or for a `Destination` whose credentials are expired. A deleted credential was already not valid, so the deletion does not change who is a domain member.
