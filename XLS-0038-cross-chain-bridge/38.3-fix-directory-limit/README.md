<pre>
  xls: 38.3
  title: Cross-Chain Owner Directory Limit
  description: Removes the owner-directory page limit for cross-chain bridge ledger entries
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Mayukha Vadari <mvadari@ripple.com>, Scott Determan <scott.determan@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/92
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 38.3 Cross-Chain Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no page limit. `XChainCreateBridge`, `XChainCreateClaimID`, and `XChainAddAccountCreateAttestation` add an object to an owner directory. Without this amendment, they fail with `tecDIR_FULL` if the directory has 262,144 pages and no space on its last page. With the amendment, they fail with `tecDIR_FULL` only if the next page index overflows a 64-bit integer.

## 2. Motivation

A door account owns a `XChainOwnedCreateAccountClaimID` for each account create that waits for attestations, and a user owns a `XChainOwnedClaimID` for each open transfer. If the owner directory reached the page limit, these transactions could not create the object.

## 3. Specification

No fields are added or removed. The amendment changes the shared directory code, so it applies to every owner directory. This patch states its effect on the objects in [XLS-38](../README.md).

### 3.1. Transaction: `XChainCreateBridge`

#### 3.1.1. State Changes

Replaces the `tecDIR_FULL` condition in parent [§3.5.4](../README.md#354-state-changes), item 2:

- Without `fixDirectoryLimit`: the owner directory of the sender has 262,144 pages and no space for the object. (`tecDIR_FULL`)
- With `fixDirectoryLimit`: there is no page limit. The transaction fails with `tecDIR_FULL` only if the next page index overflows.

### 3.2. Transaction: `XChainCreateClaimID`

#### 3.2.1. State Changes

Replaces the `tecDIR_FULL` condition in parent [§3.7.4](../README.md#374-state-changes), item 3, with the rule in §3.1.1.

### 3.3. Transaction: `XChainAddAccountCreateAttestation`

#### 3.3.1. State Changes

Replaces the `tecDIR_FULL` condition in parent [§3.12.4](../README.md#3124-state-changes), item 1, with the rule in §3.1.1, for the owner directory of the door account.

## 4. Rationale

The page index is a 64-bit integer. The page limit was lower than the format requires.

## 5. Security Considerations

Each object still costs an owner reserve, so the reserve limits the size of a directory. The reserve of a `XChainOwnedCreateAccountClaimID` is paid by the door account, and the number of these objects is limited to 128 for each bridge.
