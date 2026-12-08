<pre>
  xls: 66.8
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

# 66.8 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment adds the `TransactionProposal` ledger entry, which collects the signatures of a transaction on the ledger. [XLS-103](../../XLS-0103-onchain-cosigner/README.md) is the full specification. This patch lists the change that the amendment makes to [XLS-66](../README.md): a `LoanSet` can be the proposed transaction of a `TransactionProposal`, and its `CounterpartySignature` is then collected on the ledger.

## 2. Motivation

A `LoanSet` needs the signatures of the Borrower and of the `LoanBroker.Owner`. Without `Cosign`, the two parties must exchange the transaction off the ledger to collect both signatures. With `Cosign`, the Borrower creates a proposal, and the counterparty signs it on the ledger ([XLS-103 §3.1.4](../../XLS-0103-onchain-cosigner/README.md#314-composability)).

## 3. Specification

### 3.1. Transaction: `LoanSet`

#### 3.1.1. Failure Conditions

Changes parent [§3.8.5.1](../README.md#3851-data-verification) check 2: when `TransactionProposalCreate` runs the stateless checks of a proposed `LoanSet`, a missing `CounterpartySignature` does not fail the check. All other checks apply. See [XLS-103 §3.3.3.1](../../XLS-0103-onchain-cosigner/README.md#3331-data-verification) check 2.

A `LoanSet` that is submitted after its signatures are collected is a normal transaction. Parent check 2 applies to it without change.

## 4. Rationale

A proposed transaction is stored unsigned, and its signature fields are filled on the ledger later ([XLS-103 §3.2.2.1](../../XLS-0103-onchain-cosigner/README.md#3221-proposedtransaction)). A check that fails only because a signature is absent cannot pass at creation, so it is skipped for the proposal.

## 5. Security Considerations

The change does not remove the counterparty signature. The completed `LoanSet` must carry a valid `CounterpartySignature` when it is submitted, and `LoanSet::checkSign` verifies it as before. See [XLS-103 §7](../../XLS-0103-onchain-cosigner/README.md#7-security-considerations).
