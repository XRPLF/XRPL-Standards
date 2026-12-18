<pre>
  xls: 33.5
  title: Dynamic Multi-Purpose Tokens
  description: This amendment enables selected fields and flags of MPTokenIssuance to be updated after creation.
  implementation: https://github.com/XRPLF/rippled/commit/033dca2f0e709360cc305b0e7a18615d642d114a, https://github.com/XRPLF/rippled/pull/7439, https://github.com/XRPLF/rippled/pull/5705
  author: Yinyi Qian <yqian@ripple.com>, Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/289
  created: 2025-06-09
  updated: 2026-12-18
</pre>

# 33.5 Dynamic Multi-Purpose Tokens

## 1. Abstract

The `DynamicMPT` amendment lets an issuer change `MPTokenMetadata` and `TransferFee`, and set capability flags, after an `MPTokenIssuance` is created. The issuer can make each of them permanent with `ImmutableFlags`. [XLS-94](../../XLS-0094-dynamic-MPT/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

Under `MPTokensV1`, all issuance properties except `lsfMPTLocked` are fixed at creation. An issuer that needs to change its metadata or fee must create a new MPT.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds the `ImmutableFlags` field. `TransferFee`, `MPTokenMetadata` and the capability flags become mutable unless `ImmutableFlags` prevents it. Changes parent [§3.1.2](../README.md#312-fields) and [§3.1.3](../README.md#313-flags). The field moves from [XLS-94 §3.1.2](../../XLS-0094-dynamic-MPT/README.md#312-fields) and [§3.1.2.1](../../XLS-0094-dynamic-MPT/README.md#3121-immutableflags). The rule that each capability flag can only be set moves from [XLS-94 §3.3.2](../../XLS-0094-dynamic-MPT/README.md#332-flags).

### 3.2. Transaction: `MPTokenIssuanceCreate`

#### 3.2.1. Fields

Adds the optional `ImmutableFlags` field. Changes parent [§3.3.1](../README.md#331-fields) and [§3.3.4.1](../README.md#3341-data-verification). The field and its `tif` bits move from [XLS-94 §3.2.1](../../XLS-0094-dynamic-MPT/README.md#321-fields) and [§3.2.1.1](../../XLS-0094-dynamic-MPT/README.md#3211-immutableflags). The data checks that move are items 1 and 3 of [XLS-94 §3.2.3.1](../../XLS-0094-dynamic-MPT/README.md#3231-data-verification).

### 3.3. Transaction: `MPTokenIssuanceSet`

#### 3.3.1. Fields

Adds the optional `MPTokenMetadata`, `TransferFee` and `ImmutableFlags` fields, and the `tfMPTSetCanLock` to `tfMPTSetCanClawback` flags. Changes parent [§3.5.1](../README.md#351-fields), [§3.5.2](../README.md#352-flags), [§3.5.4](../README.md#354-failure-conditions) and [§3.5.5](../README.md#355-state-changes). The fields and flags move from [XLS-94 §3.3.1](../../XLS-0094-dynamic-MPT/README.md#331-fields) and [§3.3.2](../../XLS-0094-dynamic-MPT/README.md#332-flags). The data checks that move are items 1, 4 to 6, 8 and 9 of [XLS-94 §3.3.4.1](../../XLS-0094-dynamic-MPT/README.md#3341-data-verification). The protocol-level checks that move are items 13, 14 and 17 of [§3.3.4.2](../../XLS-0094-dynamic-MPT/README.md#3342-protocol-level-failures) (`lsif` bits) and item 15 (`TransferFee` needs `lsfMPTCanTransfer`). The `TransferFee` rules are in [§3.3.5](../../XLS-0094-dynamic-MPT/README.md#335-transferfee-modification-rules). The state changes of parent §3.5.5 move from [§3.3.6](../../XLS-0094-dynamic-MPT/README.md#336-state-changes): a supplied `ImmutableFlags` value is added (bitwise OR) to the stored value and no bit is cleared, a `TransferFee` of 0 removes the field, and an empty `MPTokenMetadata` removes the field.

#### 3.3.2. Failure Conditions

Changes parent [§3.5.4.2](../README.md#3542-protocol-level-failures) item 2: an issuance without `lsfMPTCanLock` fails with `tecNO_PERMISSION` only for `tfMPTLock` or `tfMPTUnlock`, not for other changes. This is item 11 of [XLS-94 §3.3.4.2](../../XLS-0094-dynamic-MPT/README.md#3342-protocol-level-failures).

## 4. Rationale

The capability flags can only be set, not cleared, so the issuer cannot remove a capability, such as transferability, that the MPT had when the holder acquired it. A holder can still lose access if the issuer sets `lsfMPTRequireAuth` and does not authorize the holder, or locks the MPT. The rules are in [XLS-94 §3.3.2](../../XLS-0094-dynamic-MPT/README.md#332-flags). This patch records only where XLS-33 changes.

## 5. Security Considerations

An issuer can add capabilities such as `lsfMPTCanClawback` or `lsfMPTCanLock` after a holder acquires the MPT, unless `ImmutableFlags` prevents it. Holders should read `ImmutableFlags` before they acquire an MPT. See [XLS-94 §5](../../XLS-0094-dynamic-MPT/README.md#5-security-considerations).
