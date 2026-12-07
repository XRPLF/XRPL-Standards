<pre>
  xls: 13.3
  title: Ticket Sequence in PermissionedDomain
  description: A PermissionedDomain that a ticketed PermissionedDomainSet creates uses the TicketSequence for its Sequence and ledger index
  implementation: https://github.com/XRPLF/rippled/pull/7129
  author: Oleksandr Pidskopnyi (@oleks-rip)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/18
  created: 2026-12-07
  updated: 2026-12-07
</pre>

# 13.3 Ticket Sequence in PermissionedDomain

## 1. Abstract

`PermissionedDomainSet` stores a sequence value in the `Sequence` field of a new `PermissionedDomain` and uses it to compute the ledger index. Before the `fixCleanup3_1_3` amendment, that value is always the `Sequence` field of the transaction, which is `0` if the transaction uses a `Ticket`. With the amendment, a transaction that uses a `Ticket` uses its `TicketSequence`, as the other ledger entries in [XLS-13 §3.3.4](../README.md#334-state-changes) do.

## 2. Motivation

Without the amendment, every `PermissionedDomain` that an account creates with a `Ticket` has `Sequence` 0 and the same ledger index. The second such transaction fails (`tefEXCEPTION`).

## 3. Specification

No fields are added or removed. [XLS-80.3](../../XLS-0080-permissioned-domains/80.3-fix-cleanup-3_1_3/README.md) holds the full specification of the `fixCleanup3_1_3` changes to `PermissionedDomain`. This patch states only the effect on [XLS-13](../README.md).

### 3.1. Transaction: Common Fields

#### 3.1.1. State Changes

This adds to state change 8 of parent [§3.3.4 State Changes](../README.md#334-state-changes):

8. A `PermissionedDomain` that a `PermissionedDomainSet` creates stores a sequence value in its `Sequence` field and uses it to build its ledger index ([XLS-80.3 §3.1.1](../../XLS-0080-permissioned-domains/80.3-fix-cleanup-3_1_3/README.md#311-fields)). With `fixCleanup3_1_3`, a transaction that uses a `Ticket` uses its `TicketSequence`. Without `fixCleanup3_1_3`, it uses the `Sequence` field of the transaction, which is `0`.

## 4. Rationale

The `TicketSequence` values and `Sequence` values of one account do not overlap, so the `TicketSequence` gives each `PermissionedDomain` a unique ledger index. This is the rule that `Offer`, `Check`, and the other entries already follow.

## 5. Security Considerations

The amendment does not change which `Ticket`s or sequence values a transaction can use. See [XLS-80.3](../../XLS-0080-permissioned-domains/80.3-fix-cleanup-3_1_3/README.md#5-security-considerations).
