<pre>
  xls: 70.7
  title: Smart Escrows
  description: Custom release conditions for escrows written in WebAssembly (WASM)
  implementation: https://github.com/XRPLF/rippled/pull/8215
  author: Mayukha Vadari (@mvadari), David Fuelling (@sappenin)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/270
  created: 2025-02-25
  updated: 2026-12-07
</pre>

# 70.7 Smart Escrows

## 1. Abstract

The `SmartEscrow` amendment changes the order of the checks in `EscrowFinish`. [XLS-100](../../XLS-0100-smart-escrows/README.md) holds the full specification. This patch lists the part of [XLS-70](../README.md) that it changes.

`SmartEscrow` is `Supported::No` in rippled 3.5.0. It is not enabled on any network.

## 2. Motivation

The credential checks of `EscrowFinish` run at a different point in the transaction under `SmartEscrow`. A reader of XLS-70 must know where they run.

## 3. Specification

### 3.1. Transaction: Common Fields

#### 3.1.1. Failure Conditions

Changes [XLS-70 §3.7.4](../README.md#374-state-changes), for `EscrowFinish` checks 4 and 5 of [XLS-70 §3.7.3.2](../README.md#3732-protocol-level-failures):

- `Credentials` (parent): `EscrowFinish` runs checks 4 and 5 after its time checks and after its crypto-condition check (`tecCRYPTOCONDITION_ERROR`).
- `SmartEscrow`: `EscrowFinish` runs checks 4 and 5 after its time checks and before its crypto-condition check ([XLS-100 §3.5.3.2](../../XLS-0100-smart-escrows/README.md#3532-protocol-level-failures)).

Checks 1 to 3 do not change. In both cases, `EscrowFinish` returns `tecNO_DST` if the destination does not exist before it runs checks 4 and 5.

## 4. Rationale

See [XLS-100 §4](../../XLS-0100-smart-escrows/README.md#4-rationale).

## 5. Security Considerations

See [XLS-100 §5](../../XLS-0100-smart-escrows/README.md#5-security-considerations).
