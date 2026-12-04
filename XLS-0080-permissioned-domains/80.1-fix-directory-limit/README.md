<pre>
  xls: 80.1
  title: Permissioned Domain Owner Directory Limit
  description: Removes the owner-directory page limit for PermissionedDomain objects
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/228
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 80.1 Permissioned Domain Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `PermissionedDomainSet` adds a new `PermissionedDomain` object to the owner's directory. Without this amendment, it fails with `tecDIR_FULL` if the directory has 262,144 pages and no space on its last page. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

The page limit put a fixed cap on the number of objects that one account can own, which includes its domains.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-80](../README.md).

### 3.1. Transaction: `PermissionedDomainSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition (check 5) in [XLS-80](../README.md) §3.2.3.2:

- Without `fixDirectoryLimit`: the `Account`'s owner directory has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each object still costs an owner reserve, so the reserve limits the size of a directory.
