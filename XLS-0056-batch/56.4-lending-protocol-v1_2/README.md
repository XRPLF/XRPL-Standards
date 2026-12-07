<pre>
  xls: 56.4
  title: Lending Transactions in Batch
  description: Allows the Lending Protocol transactions as Batch inner transactions
  implementation: https://github.com/XRPLF/rippled/pull/8244
  author: Vytautas Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/190
  created: 2026-11-25
  updated: 2026-12-07
</pre>

# 56.4 Lending Transactions in Batch

## 1. Abstract

The `LendingProtocolV1_2` amendment lets the Vault and Lending Protocol transactions be `Batch` inner transactions. This patch lists the change that the amendment makes to the parent [XLS-56](../README.md) `Batch` transaction. The full rules are in [XLS-66.7.3 §3.1.1](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md#311-failure-conditions) for the Lending Protocol transactions, and in [XLS-65.7.2 §3.1.2](../../XLS-0065-single-asset-vault/65.7-lending-protocol-v1_2/65.7.2-vault-transactions-in-batch.md#312-failure-conditions) for the Vault transactions. This patch does not repeat them.

`LendingProtocolV1_2` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

Vault and lending workflows combine several transactions, for example creating a Vault and making the first deposit. `Batch` lets these run atomically.

## 3. Specification

### 3.1. Transaction: `Batch`

#### 3.1.1. Failure Conditions

Change parent [§2.2.4.1](../README.md#2241-data-verification) item 10.3:

- `BatchV1_1`: An inner transaction of type `VaultCreate`, `VaultSet`, `VaultDelete`, `VaultDeposit`, `VaultWithdraw`, `VaultClawback`, `LoanBrokerSet`, `LoanBrokerDelete`, `LoanBrokerCoverDeposit`, `LoanBrokerCoverWithdraw`, `LoanBrokerCoverClawback`, `LoanSet`, `LoanDelete`, `LoanManage`, or `LoanPay` fails the `Batch` with `temINVALID_INNER_BATCH`.
- `LendingProtocolV1_2`: The check does not apply. These inner transactions go through the other parent item 10 checks, as any other inner transaction does.

## 4. Rationale

See [XLS-66.7.3 §4](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md#4-rationale).

## 5. Security Considerations

See [XLS-66.7.3 §5](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md#5-security-considerations). The `Counterparty` of an inner `LoanSet` signs through `BatchSigners`, as parent [§2.2.1.2.1](../README.md#22121-account) requires.
