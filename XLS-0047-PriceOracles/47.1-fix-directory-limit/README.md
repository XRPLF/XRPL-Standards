<pre>
  xls: 47.1
  title: Price Oracle Owner Directory Limit
  description: Removes the owner-directory page limit for PriceOracle objects
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/129
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 47.1 Price Oracle Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `OracleSet` adds a new `PriceOracle` to the owner directory of `Account`. Without this amendment, it fails with `tecDIR_FULL` if the directory has 262,144 pages and no space on its last page. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

The page limit put a fixed cap on the number of objects that one account can own, and thus on the number of `PriceOracle` objects that one Oracle Provider account can create.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-47](../README.md).

### 3.1. Transaction: `OracleSet`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Replaces the `tecDIR_FULL` condition in [XLS-47 §3.3.3.2](../README.md#3332-protocol-level-failures) (item 15):

- Without `fixDirectoryLimit`: the object does not exist, and the owner directory of `Account` has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each `PriceOracle` still costs one or two owner reserves, so the reserve limits the size of a directory.
