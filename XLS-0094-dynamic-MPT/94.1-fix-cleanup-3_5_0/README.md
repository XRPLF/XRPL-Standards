<pre>
  xls: 94.1
  title: MPT Issuance Flag Invariant
  description: Adds an invariant that no transaction clears a flag of an existing MPTokenIssuance other than lsfMPTLocked
  implementation: https://github.com/XRPLF/rippled/pull/8152
  author: Timur Yalymov (@tyalymov)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/289
  created: 2026-12-05
  updated: 2026-12-06
</pre>

# 94.1 MPT Issuance Flag Invariant

## 1. Abstract

The `fixCleanup3_5_0` amendment adds an invariant: no transaction clears a flag of an existing `MPTokenIssuance` other than `lsfMPTLocked`. This makes the one-way rule for the capability flags that `MPTokenIssuanceSet` sets under `DynamicMPT` a checked property of every transaction.

This patch changes the parent [XLS-94 §2.1.6](../README.md#216-invariants) Invariants only. All other parent behavior is unchanged. The same invariant is in [XLS-33.4 §3.2.2](../../XLS-0033-multi-purpose-tokens/33.4-fix-cleanup-3_5_0/README.md#322-invariants).

## 2. Motivation

Under `DynamicMPT`, `MPTokenIssuanceSet` can set the capability flags but cannot clear them. Code that reads `lsfMPTCanTransfer` or another capability flag assumes that the flag does not go away once it is set. Before this amendment, no invariant checks this assumption, so a defect in any transaction could clear a flag without detection.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Invariants

This adds invariant 3 to parent [§2.1.6](../README.md#216-invariants):

3. `fixCleanup3_5_0`: if an `MPTokenIssuance` exists before and after the transaction, every flag set before the transaction, other than `lsfMPTLocked`, is also set after it.

`lsfMPTLocked` is excluded because `MPTokenIssuanceSet` with `tfMPTUnlock` clears it. The invariant is checked for every transaction, also a failed one. It does not check `ImmutableFlags`.

## 4. Rationale

The invariant states the one-way rule of the capability flags as a property of the ledger, not of one transactor. It applies to every transaction type, so a later transaction that changes an `MPTokenIssuance` cannot break the rule.

## 5. Security Considerations

The invariant is a check on the result of a transaction. It does not change a valid transaction. It stops a defect that clears a capability flag, for example `lsfMPTCanTransfer` or `lsfMPTCanClawback`, after holders have relied on it.
