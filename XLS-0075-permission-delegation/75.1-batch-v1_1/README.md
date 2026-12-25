<pre>
  xls: 75.1
  title: Atomic/Batch Transactions
  description: A design to allow multiple transactions to be packaged together and executed as a single atomic unit
  implementation: https://github.com/XRPLF/rippled/pull/6446
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/162
  created: 2023-12-13
  updated: 2026-12-15
</pre>

# 75.1 Atomic/Batch Transactions

## 1. Abstract

The `BatchV1_1` amendment adds the `Batch` transaction. An inner transaction of a `Batch` can have a `Delegate` field. [XLS-56](../../XLS-0056-batch/README.md) holds the full specification. This patch lists the parts of [XLS-75](../README.md) that it changes.

## 2. Motivation

[XLS-56 §2.2.1.2](./../../XLS-0056-batch/README.md#2212-batchsigners) changes how a delegated transaction is signed when it is an inner transaction. A reader of XLS-75 must know where those rules are.

## 3. Specification

### 3.1. Transaction: `DelegateSet`

#### 3.1.1. Failure Conditions

`Batch` is not delegable (XLS-75 §3.2.3.3). A `DelegateSet` that includes the tx-level permission for `Batch` fails with `temMALFORMED`. A transaction of type `Batch` with a `Delegate` field fails with `temINVALID` ([XLS-56 §2.2.4.1](./../../XLS-0056-batch/README.md#2241-data-verification), item 2).

### 3.2. Transaction: Common Fields

#### 3.2.1. Fields

An inner transaction of a `Batch` can include the `Delegate` field (XLS-75 §3.3.1.1). It has no signature of its own. The `Delegate`, not the `Account`, is the account that must sign for it. If the `Delegate` is not the outer `Account` of the `Batch`, it must be in the `BatchSigners` of the `Batch` ([XLS-56 §2.2.1.2.1](./../../XLS-0056-batch/README.md#22121-account)).

#### 3.2.2. Failure Conditions

Items 1 to 5 of XLS-75 §3.3.3.2 apply to a delegated inner transaction in the same way. Items 6 to 9 do not apply, because an inner transaction has no signature of its own and no fee. An inner transaction that fails a data verification check of XLS-75 §3.3.3.1 makes the `Batch` fail with `temINVALID_INNER_BATCH`. The signature checks apply to the `BatchSigners` entry of the `Delegate`, as [XLS-56 §2.2.1.2.3](./../../XLS-0056-batch/README.md#22123-signingpubkey-and-txnsignature) and [§2.2.1.2.4](./../../XLS-0056-batch/README.md#22124-signers) specify.

## 4. Rationale

The rules are in [XLS-56 §2.2.1.2](./../../XLS-0056-batch/README.md#2212-batchsigners) so that the signing of inner transactions has one definition.

## 5. Security Considerations

See [XLS-56 §5](./../../XLS-0056-batch/README.md#5-security-considerations).
