<pre>
  xls: 7.7
  title: Permission Delegation
  description: Authorization delegation mechanism to enhance flexibility and usability of XRPL accounts
  implementation: https://github.com/XRPLF/rippled/pull/5354
  author: Mayukha Vadari <mvadari@ripple.com>, Yinyi Qian <yqian@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2024-08-21
  updated: 2026-12-06
</pre>

# 7.7 Permission Delegation

## 1. Abstract

The `PermissionDelegationV1_1` amendment adds the `Delegate` ledger entry ([XLS-75](../../XLS-0075-permission-delegation/README.md)). XLS-75 holds the full specification. This patch lists the part of [XLS-7](../README.md) that it changes: `AccountDelete` deletes each `Delegate` that the account granted or received.

## 2. Motivation

A `Delegate` is not an obligation. An account must be able to delete itself while it has given or received permissions. A `Delegate` that names a deleted account must not stay in the ledger.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds `Delegate` to the types that `AccountDelete` deletes ([XLS-7 §3.1.5](../README.md#315-deletion)). A `Delegate` is in the owner directory of the account that grants the permissions (`Account`) and of the authorized account (`Authorize`). `AccountDelete` removes it from both directories, and reduces the `OwnerCount` of the granting account. A `Delegate` that has no `DestinationNode` field is only in the owner directory of the granting account, so deleting the authorized account does not delete it.

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: each `Delegate` in the owner directory is deleted. This includes a `Delegate` that another account granted to the deleted account.

#### 3.2.2. Delegation

`AccountDelete` is not delegable, and it has no granular permissions. An `AccountDelete` with a `Delegate` field fails in the common checks, in this order:

1. `PermissionDelegationV1_1` is not enabled. (`temDISABLED`)
2. `Delegate` is the same as `Account`. (`temBAD_SIGNER`)
3. Otherwise. (`temINVALID`)

## 4. Rationale

See [XLS-75 §3.1.5](../../XLS-0075-permission-delegation/README.md#315-deletion).

## 5. Security Considerations

See [XLS-75 §5](../../XLS-0075-permission-delegation/README.md#5-security-considerations).
