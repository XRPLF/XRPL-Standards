<pre>
  xls: 40.2
  title: DID Owner Directory Limit
  description: Removes the owner-directory page limit for DID objects
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/100
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 40.2 DID Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `DIDSet` adds a new `DID` object to the owner directory of `Account`. Without this amendment, it fails with `tecDIR_FULL` if the directory has 262,144 pages and no space on its last page. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

An account can have only one `DID` object, but the owner directory also holds the other objects of the account. If the directory reached the page limit, the account could not create a `DID` object.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-40](../README.md).

### 3.1. Transaction: `DIDSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition in [XLS-40 §3.3.3.2](../README.md#3332-protocol-level-failures):

- Without `fixDirectoryLimit`: the owner directory of `Account` has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each object still costs an owner reserve, so the reserve limits the size of a directory.
