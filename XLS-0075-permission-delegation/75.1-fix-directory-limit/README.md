<pre>
  xls: 75.1
  title: Delegate Owner Directory Limit
  description: Removes the owner-directory page limit for Delegate objects
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 75.1 Delegate Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `DelegateSet` adds a new `Delegate` object to the owner directory of `Account` and to the owner directory of `Authorize`. Without this amendment, it fails with `tecDIR_FULL` if one of these directories has 262,144 pages and no space on its last page. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

An account can delegate permissions to many accounts, and many accounts can delegate permissions to one account. Each `Delegate` object is in two owner directories. The page limit put a fixed cap on the number of these objects.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-75](../README.md).

### 3.1. Transaction: `DelegateSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition in [XLS-75](../README.md) §3.2.3.2:

- Without `fixDirectoryLimit`: the owner directory of `Account` or of `Authorize` has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each `Delegate` object still costs an owner reserve to `Account`, so the reserve limits the size of the owner directory of `Account`. The `Authorize` account pays no reserve for the objects in its directory, but each one costs a reserve to the account that created it.
