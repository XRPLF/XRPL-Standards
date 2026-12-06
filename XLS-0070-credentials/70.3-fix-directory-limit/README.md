<pre>
  xls: 70.3
  title: Credential Owner Directory Limit
  description: Removes the owner-directory page limit for Credential and DepositPreauth objects
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/202
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 70.3 Credential Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `CredentialCreate` and `DepositPreauth` add objects to owner directories. Without this amendment, they fail with `tecDIR_FULL` if the directory has 262,144 pages and no space on its last page. With the amendment, they fail with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

A credential issuer can issue many credentials, and each one is in the issuer's owner directory. The page limit put a fixed cap on the number of credentials that one issuer can have.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-70](../README.md).

### 3.1. Transaction: `CredentialCreate`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition in [XLS-70 §3.3.3.2](../README.md#3332-protocol-level-failures):

- Without `fixDirectoryLimit`: the issuer's or the subject's owner directory has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

### 3.2. Transaction: `DepositPreauth`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition in [XLS-70 §3.6.3.2](../README.md#3632-protocol-level-failures) in the same way.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each object still costs an owner reserve, so the reserve limits the size of a directory.
