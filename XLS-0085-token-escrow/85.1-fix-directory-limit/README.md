<pre>
  xls: 85.1
  title: Escrow Owner Directory Limit
  description: Removes the page limit of the owner directories that hold Escrow entries
  implementation: https://github.com/XRPLF/rippled/pull/5935
  author: Bronek Kozicki <brok@incorrekt.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  created: 2026-12-05
  updated: 2026-12-06
</pre>

# 85.1 Escrow Owner Directory Limit

## 1. Abstract

Under the `fixDirectoryLimit` amendment, an owner directory has no limit on the number of pages. Before the amendment, an owner directory could have at most 262,144 pages of 32 entries each. An `EscrowCreate` that added the `Escrow` to a full directory failed with `tecDIR_FULL`.

This patch changes the parent [XLS-85](../README.md) §2.5.3.2 Protocol-Level Failures only. All other parent behavior is unchanged. The amendment changes every ledger entry type that an owner directory holds, not only `Escrow` entries.

## 2. Motivation

An IOU escrow is also listed in the owner directory of the issuer when the issuer is not the destination ([XLS-85](../README.md) §2.1.3). An issuer of a widely held IOU can have entries from many holders in its directory. Before the amendment, after the issuer's directory was full, no holder could create an escrow of that IOU, although each holder pays the reserve for its own `Escrow`.

## 3. Specification

### 3.1. Transaction: `EscrowCreate`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Failure Conditions

This changes the `tecDIR_FULL` rule in parent [§2.5.3.2](../README.md#2532-protocol-level-failures):

- `TokenEscrow`: the transaction fails with `tecDIR_FULL` if the owner directory of the source, of the destination, or (for an IOU escrow) of the issuer has 262,144 pages and the last page is full.
- `fixDirectoryLimit`: the page count is not limited. The transaction fails with `tecDIR_FULL` only if the page index cannot be represented in 64 bits.

## 4. Rationale

The reserve already limits the number of entries an account can own. The issuer does not pay a reserve for the IOU escrows in its directory, so a page limit on its directory limited the escrows of other accounts.

## 5. Security Considerations

The source still pays the reserve for each `Escrow`, so an account cannot add entries without limit at no cost. The directory pages are linked, and `EscrowFinish` and `EscrowCancel` remove the `Escrow` with the page number that the entry stores (`OwnerNode`, `DestinationNode`, `IssuerNode`), so a large directory does not make them slower.
