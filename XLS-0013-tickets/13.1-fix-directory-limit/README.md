<pre>
  xls: 13.1
  title: Ticket Owner Directory Limit
  description: Removes the owner-directory page limit that can make TicketCreate fail with tecDIR_FULL
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Nik Bougalis (@nbougalis)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/18
  created: 2026-12-04
  updated: 2026-12-04
</pre>

# 13.1 Ticket Owner Directory Limit

## 1. Abstract

Before the `fixDirectoryLimit` amendment, a directory has at most 262,144 pages. `TicketCreate` adds each `Ticket` to the owner directory of the account, and it fails with `tecDIR_FULL` if that directory is full. With the amendment, the only limit is the 64-bit page index.

## 2. Motivation

The page limit put a fixed cap on the number of objects that one account can own. An account that owns many other objects could not create a `Ticket`, even when it had the reserve for it.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on [XLS-13](../README.md).

### 3.1. Transaction: `TicketCreate`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This changes check 3 of parent [§3.4.4.2 Protocol-Level Failures](../README.md#3442-protocol-level-failures):

3. A `Ticket` cannot be added to the owner directory of the Account. Before `fixDirectoryLimit`, a directory that has 262,144 pages and no space on its last page cannot take another page. With `fixDirectoryLimit`, a directory cannot take another page only when the page index would overflow. (`tecDIR_FULL`)

Check 1 of the parent does not change. An account can hold at most 250 `Ticket`s.

## 4. Rationale

The amendment changes a limit that applies to all directories. This patch states its effect on `TicketCreate`.

## 5. Security Considerations

Each `Ticket` costs one owner reserve, and an account can hold at most 250 `Ticket`s. The reserve still limits the size of an owner directory.
