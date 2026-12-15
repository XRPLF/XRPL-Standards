<pre>
  xls: 70.8
  title: Private Loan Broker
  description: Adds a private LoanBroker that only lends to members of a Permissioned Domain
  implementation: https://github.com/XRPLF/rippled/pull/6517
  author: Vytautas Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/190
  created: 2026-11-25
  updated: 2026-12-07
</pre>

# 70.8 Private Loan Broker

## 1. Abstract

The `LendingProtocolV1_2` amendment adds a private `LoanBroker`, which lends only to members of a Permissioned Domain. [XLS-66.7.2](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md) holds the full specification. This patch lists the part of [XLS-70](../README.md) that it changes.

`LendingProtocolV1_2` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

A `LoanSet` with a private `LoanBroker` reads and deletes `Credential` objects. A reader of XLS-70 must know that this transaction can delete a credential.

## 3. Specification

### 3.1. Ledger Entry: `Credential`

#### 3.1.1. Deletion

Adds to [XLS-70 §3.1.6](../README.md#316-deletion) and [XLS-70.2 §3.1.2](../70.2-permissioned-domains/README.md#312-deletion): a `LoanSet` with a private `LoanBroker` checks the domain membership of the Borrower when it is applied ([XLS-66.7.2 §3.3.1](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md#331-failure-conditions)). It deletes each expired credential of the Borrower that matches the domain. If the Borrower has no accepted, unexpired matching credential and a matching credential has expired, the transaction fails with `tecEXPIRED`, and the deletions stay in the ledger. If the Borrower has no matching credential, the transaction fails with `tecNO_AUTH`. If the domain does not exist, it fails with `tecOBJECT_NOT_FOUND`. The domain owner has no exemption.

## 4. Rationale

See [XLS-66.7.2 §4](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md#4-rationale).

## 5. Security Considerations

See [XLS-66.7.2 §5](../../XLS-0066-lending-protocol/66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md#5-security-considerations).
