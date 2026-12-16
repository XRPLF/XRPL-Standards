<pre>
  xls: 7.8
  title: On-Chain Cosigner
  description: Native on-ledger proposal and multi-signature collection for XRPL transactions.
  implementation: https://github.com/XRPLF/rippled/pull/8205; https://github.com/XRPLF/rippled/pull/8538; https://github.com/XRPLF/rippled/pull/8130
  author: Shawn Xie (@shawnxie999), Zhiyuan Wang (@Kassaking7), Chenna Keshava B S (@ckeshava), Mayukha Vadari (@mvadari)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/589
  created: 2026-07-14
  updated: 2026-12-15
</pre>

# 7.8 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment adds the `TransactionProposal` ledger entry ([XLS-103](../../XLS-0103-onchain-cosigner/README.md)). XLS-103 holds the full specification. This patch lists the parts of [XLS-7](../README.md) that it changes:

- A `TransactionProposal` blocks deletion of the account that owns it.
- When `AccountDelete` deletes a `Ticket` of the account, it also deletes the `TransactionProposal` that is keyed to that `Ticket`.
- `account_objects` with `deletion_blockers_only` returns `TransactionProposal` entries.

## 2. Motivation

A `TransactionProposal` holds a reserve of 5 or 10 owner-reserve increments. If its owner is deleted, the entry has no account to release the reserve to.

A `TransactionProposal` is keyed to a `Ticket` of its target account. After `AccountDelete` deletes that `Ticket`, the proposed transaction cannot run, so the proposal must not stay in the ledger.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds a row to the table in [XLS-7 §3.1.5](../README.md#315-deletion):

| Ledger entry type     | `AccountDelete`               | Amendment                                                                           |
| --------------------- | ----------------------------- | ----------------------------------------------------------------------------------- |
| `TransactionProposal` | Blocks (`tecHAS_OBLIGATIONS`) | `Cosign` ([XLS-103 §3.2.5](../../XLS-0103-onchain-cosigner/README.md#325-deletion)) |

A `TransactionProposal` is only in the owner directory of its `Owner` (the proposer). It does not block deletion of the target account, unless the target account is also the `Owner`.

#### 3.1.2. Invariants

The `ValidTransactionProposal` invariant ([XLS-103 §3.2.6](../../XLS-0103-onchain-cosigner/README.md#326-invariants)) also checks `AccountDelete`, while `Cosign` is enabled:

- `AccountDelete` deletes a `TransactionProposal` only together with the `Ticket` that it is keyed to.
- After `AccountDelete` deletes a `Ticket`, no `TransactionProposal` keyed to that `Ticket` is in the ledger.
- `AccountDelete` does not create or modify a `TransactionProposal`.

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

No check is added. A `TransactionProposal` in the owner directory of `Account` fails [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures) check 12. (`tecHAS_OBLIGATIONS`)

#### 3.2.2. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: when `AccountDelete` deletes a `Ticket`, it also deletes the `TransactionProposal` whose key is computed from `Account` and the `TicketSequence` of that `Ticket`, if one exists. It removes the proposal from the owner directory of its `Owner`, and reduces the `OwnerCount` of the `Owner` by the proposal reserve count (5, or 10 for a `Batch`). If the proposal has a `Sponsor`, the `SponsoredOwnerCount` of the `Owner` and the `SponsoringOwnerCount` of the `Sponsor` also go down by that count. The `Owner` is a different account from `Account`, because a `TransactionProposal` of `Account` blocks the deletion.

### 3.3. RPC: `account_objects`

With `deletion_blockers_only`, the response includes `TransactionProposal` entries (type `transaction_proposal`).

## 4. Rationale

See [XLS-103 §3.2.5](../../XLS-0103-onchain-cosigner/README.md#325-deletion).

## 5. Security Considerations

The `Owner` of a deleted proposal gets back its reserve, so a target account cannot lock the reserve of a proposer when it deletes itself. See [XLS-103 §7.6](../../XLS-0103-onchain-cosigner/README.md#76-denial-of-service-and-reserve-pressure).
