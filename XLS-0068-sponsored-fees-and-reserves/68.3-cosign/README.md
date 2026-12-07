<pre>
  xls: 68.3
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

# 68.3 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment, specified in [XLS-103](../../XLS-0103-onchain-cosigner/README.md), adds the `TransactionProposal` ledger entry and the `TransactionProposalCreate` transaction. A proposal collects the signatures of a transaction on the ledger, and the reserve of a proposal can be sponsored. This patch lists the changes that the amendment makes to the parent [XLS-68](../README.md). The full rules are in [XLS-103 §3.2.4](../../XLS-0103-onchain-cosigner/README.md#324-reserves) and [XLS-103 §3.3.3.1](../../XLS-0103-onchain-cosigner/README.md#3331-data-verification). This patch does not repeat them.

`Cosign` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

A proposal holds a full transaction and has a large reserve. A sponsor can carry that reserve for the proposer. A proposed transaction is stored with no signatures, so the parent checks that require a `SponsorSignature` must not reject the proposal when it is created.

## 3. Specification

### 3.1. Ledger Entries: Common Fields

#### 3.1.1. Allowed Ledger Entry Types

Add to the list in parent [§3.2.3.1](../README.md#3231-allowed-ledger-entry-types):

- `Sponsor`: No change.
- `Cosign`: A `TransactionProposal` can have the `Sponsor` field ([XLS-103 §3.2.4](../../XLS-0103-onchain-cosigner/README.md#324-reserves)). Its owner is the account in its `Owner` field.

### 3.2. Transactions: Common Fields

#### 3.2.1. Transactions that cannot be sponsored

Add to the `spfSponsorReserve` allow-list in parent [§3.6.3.4](../README.md#3634-transactions-that-cannot-be-sponsored):

- `Sponsor`: No change.
- `Cosign`: `TransactionProposalCreate`. If the transaction is reserve-sponsored, the sponsor holds the reserve of the new `TransactionProposal` ([XLS-103 §3.3.4](../../XLS-0103-onchain-cosigner/README.md#334-state-changes)).

### 3.3. Transaction: `SponsorshipTransfer`

#### 3.3.1. Failure Conditions

Changes to parent [§3.8.5.1](../README.md#3851-data-verification) and [§3.8.5.2](../README.md#3852-protocol-level-failures):

- `Sponsor`: No change.
- `Cosign`:
  - §3.8.5.1 item 7. When `TransactionProposalCreate` checks a proposed `SponsorshipTransfer`, the check does not apply. The `SponsorSignature` is collected on the ledger after the proposal is created ([XLS-103 §3.3.3.1](../../XLS-0103-onchain-cosigner/README.md#3331-data-verification) item 2).
  - §3.8.5.2 item 3. `TransactionProposal` is a supported type, because it is on the list in parent §3.2.3.1.

### 3.4. Invariants

#### 3.4.1. Per-Object Owner-Count Cross-Check

Add to parent [§3.16.3](../README.md#3163-per-object-owner-count-cross-check):

- `Sponsor`: No change.
- `Cosign`: A sponsored `TransactionProposal` contributes 5 owner-count units, or 10 if its proposed transaction is a `Batch` ([XLS-103 §3.2.6](../../XLS-0103-onchain-cosigner/README.md#326-invariants)).

## 4. Rationale

See [XLS-103 §3.2.4](../../XLS-0103-onchain-cosigner/README.md#324-reserves). A proposal is an object that an account owns and that has a reserve, so the parent reserve sponsorship rules apply to it.

## 5. Security Considerations

See [XLS-103](../../XLS-0103-onchain-cosigner/README.md). A completed transaction that is submitted from a proposal is an ordinary transaction. All parent checks, including the `SponsorSignature` checks, apply to it.
