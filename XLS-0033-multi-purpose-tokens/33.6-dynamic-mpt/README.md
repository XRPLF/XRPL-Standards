<pre>
  xls: 33.6
  title: Dynamic Multi-Purpose Tokens
  description: This amendment enables selected fields and flags of MPTokenIssuance to be updated after creation.
  implementation: https://github.com/XRPLF/rippled/commit/033dca2f0e709360cc305b0e7a18615d642d114a; https://github.com/XRPLF/rippled/pull/7439; https://github.com/XRPLF/rippled/pull/5705
  author: Yinyi Qian <yqian@ripple.com>, Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/289
  created: 2025-06-09
  updated: 2026-12-07
</pre>

# 33.6 Dynamic Multi-Purpose Tokens

## 1. Abstract

The `DynamicMPT` amendment lets an issuer change `MPTokenMetadata` and `TransferFee`, and set capability flags, after an `MPTokenIssuance` is created. The issuer can make each of them permanent with `ImmutableFlags`. [XLS-94](../../XLS-0094-dynamic-MPT/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

Under `MPTokensV1`, all issuance properties except `lsfMPTLocked` are fixed at creation. An issuer that needs to change its metadata or fee must create a new MPT.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds the `ImmutableFlags` field. `TransferFee`, `MPTokenMetadata` and the capability flags become mutable unless `ImmutableFlags` prevents it. Changes parent [§3.1.2](../README.md#312-fields) and [§3.1.3](../README.md#313-flags). The field moves from [XLS-94 §2.1.2](../../XLS-0094-dynamic-MPT/README.md#212-fields) and [§2.1.2.1](../../XLS-0094-dynamic-MPT/README.md#2121-immutableflags). The rule that each capability flag can only be set moves from [XLS-94 §2.3.2](../../XLS-0094-dynamic-MPT/README.md#232-flags).

### 3.2. Transaction: `MPTokenIssuanceCreate`

#### 3.2.1. Fields

Adds the optional `ImmutableFlags` field. Changes parent [§3.3.1](../README.md#331-fields) and [§3.3.4.1](../README.md#3341-data-verification). The field and its `tif` bits move from [XLS-94 §2.2.1](../../XLS-0094-dynamic-MPT/README.md#221-fields) and [§2.2.1.1](../../XLS-0094-dynamic-MPT/README.md#2211-immutableflags). The data checks that move are items 1 and 3 of [XLS-94 §2.2.3.1](../../XLS-0094-dynamic-MPT/README.md#2231-data-verification).

### 3.3. Transaction: `MPTokenIssuanceSet`

#### 3.3.1. Fields

Adds the optional `MPTokenMetadata`, `TransferFee` and `ImmutableFlags` fields, and the `tfMPTSetCanLock` to `tfMPTSetCanClawback` flags. Changes parent [§3.5.1](../README.md#351-fields), [§3.5.2](../README.md#352-flags), [§3.5.4](../README.md#354-failure-conditions) and [§3.5.5](../README.md#355-state-changes). The fields and flags move from [XLS-94 §2.3.1](../../XLS-0094-dynamic-MPT/README.md#231-fields) and [§2.3.2](../../XLS-0094-dynamic-MPT/README.md#232-flags). The data checks that move are items 1, 4 to 6, 8 and 9 of [XLS-94 §2.3.4.1](../../XLS-0094-dynamic-MPT/README.md#2341-data-verification). The protocol-level checks that move are items 13, 14 and 17 of [§2.3.4.2](../../XLS-0094-dynamic-MPT/README.md#2342-protocol-level-failures) (`lsif` bits) and item 15 (`TransferFee` needs `lsfMPTCanTransfer`). The `TransferFee` rules are in [§2.3.5](../../XLS-0094-dynamic-MPT/README.md#235-transferfee-modification-rules).

#### 3.3.2. Failure Conditions

Changes parent [§3.5.4.2](../README.md#3542-protocol-level-failures) item 2: an issuance without `lsfMPTCanLock` fails with `tecNO_PERMISSION` only for `tfMPTLock` or `tfMPTUnlock`, not for other changes. This is item 11 of [XLS-94 §2.3.4.2](../../XLS-0094-dynamic-MPT/README.md#2342-protocol-level-failures).

## 4. Rationale

The capability flags can only be set, not cleared, so a holder never loses a capability, such as transferability, that the MPT had when the holder acquired it. The rules are in [XLS-94 §2.3.2](../../XLS-0094-dynamic-MPT/README.md#232-flags). This patch records only where XLS-33 changes.

## 5. Security Considerations

An issuer can add capabilities such as `lsfMPTCanClawback` or `lsfMPTCanLock` after a holder acquires the MPT, unless `ImmutableFlags` prevents it. Holders should read `ImmutableFlags` before they acquire an MPT. See [XLS-94 §4](../../XLS-0094-dynamic-MPT/README.md#4-security-considerations).
