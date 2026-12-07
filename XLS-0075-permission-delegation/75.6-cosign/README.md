<pre>
  xls: 75.6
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

# 75.6 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment, specified in [XLS-103](../../XLS-0103-onchain-cosigner/README.md), adds the `TransactionProposalCreate` and `TransactionProposalCancel` transactions. Neither transaction is delegable. This patch adds them to the list of non-delegable transactions in the parent [XLS-75](../README.md). The full rules are in [XLS-103 §3.3.1](../../XLS-0103-onchain-cosigner/README.md#331-fields) and [XLS-103 §3.5.1](../../XLS-0103-onchain-cosigner/README.md#351-fields). This patch does not repeat them.

`Cosign` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

The parent states that all transaction types that it does not list as non-delegable are delegable. The `Cosign` transactions are not delegable, so the list must include them.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `DelegateSet`

#### 3.1.1. Non-Delegable Transactions

Add to parent [§3.2.3.3](../README.md#3233-non-delegable-transactions):

- With `Cosign`: `TransactionProposalCreate` and `TransactionProposalCancel` are not delegable. A `DelegateSet` that names one of them as a tx-level permission fails with `temMALFORMED` (parent [§3.2.3.1](../README.md#3231-data-verification) item 6).

### 3.2. Transaction: Common Fields

#### 3.2.1. Failure Conditions

With `Cosign`, a `TransactionProposalCreate` or `TransactionProposalCancel` that has a `Delegate` field fails with `temINVALID` (parent [§3.3.3.1](../README.md#3331-data-verification) item 3).

A `Delegate` field inside the `ProposedTransaction` of a proposal is a different case. [XLS-103 §3.3.1.1](../../XLS-0103-onchain-cosigner/README.md#3311-creation-authorization) specifies it, and uses the parent permission checks.

## 4. Rationale

See [XLS-103 §3.3.1.1](../../XLS-0103-onchain-cosigner/README.md#3311-creation-authorization). The `Delegate` of a proposed transaction can already create a proposal for it, so the proposal transactions do not need delegation of their own.

## 5. Security Considerations

See [XLS-103 §7](../../XLS-0103-onchain-cosigner/README.md#7-security-considerations). This patch adds no new delegated authority.
