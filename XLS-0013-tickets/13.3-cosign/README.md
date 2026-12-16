<pre>
  xls: 13.3
  title: On-Chain Cosigner
  description: Native on-ledger proposal and multi-signature collection for XRPL transactions.
  implementation: https://github.com/XRPLF/rippled/pull/8205; https://github.com/XRPLF/rippled/pull/8538; https://github.com/XRPLF/rippled/pull/8130
  author: Shawn Xie (@shawnxie999), Zhiyuan Wang (@Kassaking7), Chenna Keshava B S (@ckeshava), Mayukha Vadari (@mvadari)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/589
  created: 2026-07-14
  updated: 2026-12-07
</pre>

# 13.3 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment adds the `TransactionProposal` ledger entry ([XLS-103](../../XLS-0103-onchain-cosigner/README.md)). Each `TransactionProposal` is keyed to a `Ticket` of its target account. XLS-103 holds the full specification. This patch lists the parts of [XLS-13](../README.md) that it changes:

- While a `TransactionProposal` is keyed to a `Ticket`, only the proposed transaction of that proposal can use the `Ticket`. Other transactions fail with `terTICKET_RESERVED`.
- When a transaction consumes a `Ticket`, or `AccountDelete` deletes it, the `TransactionProposal` keyed to that `Ticket` is also deleted.

## 2. Motivation

A proposal collects signatures over time. If another transaction of the target account could use the `Ticket`, that transaction could make the proposal invalid before the signatures are complete. After the `Ticket` is gone, the proposed transaction cannot run, so the proposal must not stay in the ledger.

## 3. Specification

### 3.1. Ledger Entry: `Ticket`

#### 3.1.1. Deletion

Adds to [XLS-13 §3.1.5](../README.md#315-deletion): when a `Ticket` is removed from the ledger (deletion condition 1 or 2), the `TransactionProposal` whose key is computed from the `Ticket` owner and the `TicketSequence` is also deleted, if one exists. Its reserve goes back to the account that holds it. With `Sponsor`, if a sponsor carries the reserve of the proposal, the reserve goes back to that sponsor ([XLS-103 §3.2.5](../../XLS-0103-onchain-cosigner/README.md#325-deletion), condition 5).

#### 3.1.2. Invariants

Adds to [XLS-13 §3.1.6](../README.md#316-invariants): while `Cosign` is enabled, the `ValidTransactionProposal` invariant checks that no `TransactionProposal` keyed to a deleted `Ticket` stays in the ledger ([XLS-103 §3.2.6](../../XLS-0103-onchain-cosigner/README.md#326-invariants), invariant 10).

### 3.2. Transaction: Common Fields

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Adds a check after check 2 of [XLS-13 §3.3.3.2](../README.md#3332-protocol-level-failures):

- The transaction uses a `TicketSequence`, a `TransactionProposal` is keyed to that `Ticket`, and the transaction is not the proposed transaction of that proposal. The transaction is the proposed transaction when all of its fields, other than the signature fields, match the `ProposedTransaction` of the proposal ([XLS-103 §3.2.2.1](../../XLS-0103-onchain-cosigner/README.md#3221-proposedtransaction)). The `Ticket` becomes free again when the proposal is deleted, so this is a retry code. (`terTICKET_RESERVED`)

#### 3.2.2. State Changes

Adds to [XLS-13 §3.3.4](../README.md#334-state-changes) state change 1: when the consumed `Ticket` is removed, the `TransactionProposal` keyed to it is also removed (see [§3.1.1](#311-deletion)).

## 4. Rationale

See [XLS-103 §4.2](../../XLS-0103-onchain-cosigner/README.md#42-avoiding-sequence-invalidation-with-tickets).

## 5. Security Considerations

A proposer can reserve a `Ticket` of the target account without its consent. The target account can delete the proposal with `TransactionProposalCancel` to free the `Ticket` ([XLS-103 §3.5.2](../../XLS-0103-onchain-cosigner/README.md#352-authorization)). See [XLS-103 §7](../../XLS-0103-onchain-cosigner/README.md#7-security-considerations).
