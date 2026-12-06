<pre>
  xls: 56.1
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-06
</pre>

# 56.1 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment, specified in [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md), lets an account pay the fees and reserves of another account. This patch lists the changes that the amendment makes to the parent [XLS-56](../README.md) `Batch` transaction. The full rules are in [XLS-68 §3.11](../../XLS-0068-sponsored-fees-and-reserves/README.md#311-transaction-batch). This patch does not repeat them.

## 2. Motivation

An inner transaction of a `Batch` is not signed, so its sponsor cannot sign it in the inner `SponsorSignature` field. The sponsor signs through `BatchSigners`, as every other required signer of an inner transaction does. The outer `Batch` pays the fee of every inner transaction, so an inner transaction cannot have a fee sponsor.

## 3. Specification

### 3.1. Transaction: `Batch`

#### 3.1.1. Fields

Parent [§2.2.1.2.1](../README.md#22121-account): the `Sponsor` of an inner transaction that has a `SponsorSignature` field is a required signer in `BatchSigners`, unless it is the outer `Account`. See [XLS-68 §3.11.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#3113-inner-transactions).

#### 3.1.2. Failure Conditions

Add to parent [§2.2.4.1](../README.md#2241-data-verification):

- `BatchV1_1`: The checks do not apply. Before the `Sponsor` amendment, a transaction with a `Sponsor`, `SponsorFlags`, or `SponsorSignature` field fails with `temDISABLED` (parent item 4.1).
- `Sponsor`:
  - Item 4.2. The outer transaction has `SponsorFlags` with `spfSponsorReserve` set (`temINVALID_FLAG`). The common sponsor checks reject it, because `Batch` is not a transaction type that allows reserve sponsorship. The `Batch` checks repeat the same check after item 7.
  - Item 10.11. An inner transaction has a `SponsorSignature` field that includes `TxnSignature` (`temBAD_SIGNATURE`), includes `Signers` (`temBAD_SIGNER`), or has a non-empty `SigningPubKey` (`temBAD_REGKEY`).
  - Item 10.13. An inner transaction has a `Sponsor` field and `SponsorFlags` with `spfSponsorFee` set (`temINVALID_FLAG`).
  - Items 12.7 and 13. The required signers include the sponsors in §3.1.1.

The failure conditions for a sponsored inner transaction are in [XLS-68 §3.11.5](../../XLS-0068-sponsored-fees-and-reserves/README.md#3115-failure-conditions).

## 4. Rationale

See [XLS-68 §4](../../XLS-0068-sponsored-fees-and-reserves/README.md#4-rationale). The sponsor of an inner transaction signs through `BatchSigners` for the same reason as the other inner signers: an inner transaction must not carry a signature that lets it apply outside its `Batch`.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations). A sponsor signs the whole `Batch`, so it approves every inner transaction, not only the one it sponsors.
