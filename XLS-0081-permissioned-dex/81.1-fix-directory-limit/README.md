<pre>
  xls: 81.1
  title: Permissioned DEX Directory Limit
  description: Removes the directory page limit for the book directories of domain and hybrid offers
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 81.1 Permissioned DEX Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, a directory has no page limit. `OfferCreate` adds a domain offer to the owner directory and to the domain book directory, and a hybrid offer also to the open book directory. Without this amendment, it fails with `tecDIR_FULL` if one of these directories has 262,144 pages and no space on its last page. With the amendment, it fails with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

The page limit put a fixed cap on the number of offers in one book directory and on the number of objects that one account can own.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every directory. This patch states its effect on the objects in [XLS-81](../README.md).

### 3.1. Transaction: `OfferCreate`

#### 3.1.1. State Changes

Replaces state change 5 in [XLS-81](../README.md) §3.3.5:

- Without `fixDirectoryLimit`: if the owner directory, the domain book directory, or (for a hybrid offer) the open book directory has 262,144 pages and no space for the offer, the transaction fails with `tecDIR_FULL`.
- With `fixDirectoryLimit`: the transaction fails with `tecDIR_FULL` only if the next page index of one of these directories overflows a 64-bit integer.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each offer still costs an owner reserve, so the reserve limits the size of a directory.
