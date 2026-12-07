<pre>
  xls: 75.5
  title: Permissions Element Type Check
  description: Rejects a DelegateSet whose Permissions array has an entry that is not a Permission object
  implementation: https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e; https://github.com/XRPLF/rippled/pull/8181
  author: Mayukha Vadari <mvadari@ripple.com>, Yinyi Qian <yqian@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2026-12-07
  updated: 2026-12-07
</pre>

# 75.5 Permissions Element Type Check

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, every array field of a transaction must contain only elements of the type that the array declares. For `DelegateSet`, each entry in `Permissions` must be a `Permission` object. If an entry is another object type, the transaction fails with `temMALFORMED`. The amendment also adds an invariant check that stops a pseudo-account from owning a `Delegate` object.

## 2. Motivation

The binary format lets an array hold any inner object. `DelegateSet` reads `PermissionValue` from each entry. An entry of another object type has no `PermissionValue` field, so the read fails with an exception and the transaction fails with `tefEXCEPTION`. Servers already reject such a transaction as a local check, but the result of a transaction in a ledger must not depend on local checks. A check in transaction processing gives a clear result code.

The array element check also applies to other transactions. This patch describes only its effect on [XLS-75](../README.md).

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Delegate`

#### 3.1.1. Invariants

Add to parent [§3.1.6](../README.md#316-invariants):

- Without `fixCleanup3_5_0`: what a pseudo-account owns is not checked.
- With `fixCleanup3_5_0`: the `ValidPseudoAccounts` invariant checker fails the transaction (`tecINVARIANT_FAILED`) if a pseudo-account owner directory gets a link to an object that does not belong to its AMM, Vault, or LoanBroker. A `Delegate` object is never such an object. `DelegateSet` already rejects a pseudo-account as `Authorize` (`tecPSEUDO_ACCOUNT`), so the transactor checks enforce this rule first.

### 3.2. Transaction: `DelegateSet`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Data Verification

Add to parent [§3.2.3.1](../README.md#3231-data-verification), between items 1 and 2:

- Without `fixCleanup3_5_0`: the check is not part of transaction processing. An entry in `Permissions` of another object type has no `PermissionValue` field, and the transaction fails with `tefEXCEPTION` at item 4. A server still runs the same check as a local check when it receives the transaction, so it does not relay or apply a submitted transaction that fails it.
- With `fixCleanup3_5_0`: an entry in `Permissions`, or in any other array field of the transaction, is not of the declared element type. (`temMALFORMED`)

## 4. Rationale

The check is stateless, so it belongs in preflight. A transaction that fails it is not relayed and pays no fee.

## 5. Security Considerations

The check changes only the result code of a transaction that already fails. It does not change which permissions a `Delegate` object can hold.
