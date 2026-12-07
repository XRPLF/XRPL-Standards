<pre>
  xls: 56.5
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

# 56.5 On-Chain Cosigner

## 1. Abstract

The `Cosign` amendment, specified in [XLS-103](../../XLS-0103-onchain-cosigner/README.md), lets accounts collect the signatures of a transaction on the ledger. The proposed transaction can be a `Batch`. This patch lists the changes that the amendment makes to the parent [XLS-56](../README.md) `Batch` checks when `TransactionProposalCreate` checks a proposed `Batch`. The full rules are in [XLS-103 §3.3.3.1](../../XLS-0103-onchain-cosigner/README.md#3331-data-verification). This patch does not repeat them.

`Cosign` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

A proposed `Batch` is stored with no signatures. The `BatchSigners` entries are collected on the ledger after the proposal is created. The `Batch` checks that require these signatures must not reject the proposal when it is created.

## 3. Specification

### 3.1. Transaction: `Batch`

#### 3.1.1. Failure Conditions

When `TransactionProposalCreate` runs the Data Verification checks of a proposed `Batch` ([XLS-103 §3.3.3.1](../../XLS-0103-onchain-cosigner/README.md#3331-data-verification) item 2), these parent [§2.2.4.1](../README.md#2241-data-verification) checks change:

- `BatchV1_1`: No change. A `Batch` is never checked as a proposed transaction.
- `Cosign`:
  - Item 10.14. Each inner transaction runs its own Data Verification checks in the same proposal mode. The checks that require a signature to be present (for example, the `SponsorSignature` of an account-level `SponsorshipTransfer`) do not apply.
  - Item 11. The outer signature and the `BatchSigners` signatures are not verified.
  - Items 12 and 13. The checks do not apply. The `BatchSigners` entries are checked when the completed `Batch` is submitted.

A completed `Batch` that is submitted from a proposal is an ordinary transaction. All parent checks apply to it.

## 4. Rationale

See [XLS-103 §3.2.2.1](../../XLS-0103-onchain-cosigner/README.md#3221-proposedtransaction). The proposed transaction is stored in its unsigned form, and signers sign that form.

## 5. Security Considerations

See [XLS-103](../../XLS-0103-onchain-cosigner/README.md). The skipped checks run when the completed `Batch` is submitted, so a `Batch` cannot apply without its required signatures.
