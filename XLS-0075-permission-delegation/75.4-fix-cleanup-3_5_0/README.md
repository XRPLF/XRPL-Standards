<pre>
  xls: 75.4
  title: Pseudo-Account Delegate Invariant
  description: Adds an invariant check that stops a pseudo-account from owning a Delegate object
  implementation: https://github.com/XRPLF/rippled/pull/8181
  author: Timur Yalymov (@tyalymov)
  category: Amendment
  status: Final
  created: 2026-12-07
  updated: 2026-12-07
</pre>

# 75.4 Pseudo-Account Delegate Invariant

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, a new invariant check stops a pseudo-account from owning a `Delegate` object.

## 2. Motivation

A pseudo-account cannot sign transactions, so a `Delegate` object that names it has no use. `DelegateSet` rejects a pseudo-account as `Authorize`, but no invariant checks this rule.

The invariant also applies to other ledger entries. This patch describes only its effect on [XLS-75](../README.md).

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Delegate`

#### 3.1.1. Invariants

Add to parent [§3.1.6](../README.md#316-invariants):

- Without `fixCleanup3_5_0`: what a pseudo-account owns is not checked.
- With `fixCleanup3_5_0`: the `ValidPseudoAccounts` invariant checker fails the transaction (`tecINVARIANT_FAILED`) if a pseudo-account owner directory gets a link to an object that does not belong to its AMM, Vault, or LoanBroker. A `Delegate` object is never such an object. `DelegateSet` already rejects a pseudo-account as `Authorize` (`tecPSEUDO_ACCOUNT`), so the transactor checks enforce this rule first.

## 4. Rationale

An invariant check finds an error in a transactor that would let a pseudo-account own an object that it cannot manage.

## 5. Security Considerations

The transactor checks reject a pseudo-account as `Authorize` first, so the invariant does not change which transactions succeed. It does not change which permissions a `Delegate` object can hold.
