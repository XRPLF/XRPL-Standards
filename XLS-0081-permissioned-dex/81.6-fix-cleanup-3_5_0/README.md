<pre>
  xls: 81.6
  title: Permissioned DEX Zero Book Directory Repair
  description: Rejects a LedgerStateFix book directory repair with a zero BookDirectory
  implementation: https://github.com/XRPLF/rippled/commit/b397cccaf220ad770fbdadf50c4675d75ba05121
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 81.6 Permissioned DEX Zero Book Directory Repair

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, a `LedgerStateFix` with `LedgerFixType` 2 ([XLS-81.3](../81.3-fix-cleanup-3_2_0/README.md)) fails with `temINVALID` if `BookDirectory` is zero.

## 2. Motivation

A zero `BookDirectory` cannot identify a ledger entry. Without this amendment, the transaction reads the zero key and fails later with `tecOBJECT_NOT_FOUND`, and the sender pays the fee of one owner reserve.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `LedgerStateFix`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds check 4 to [XLS-81.3](../81.3-fix-cleanup-3_2_0/README.md) §3.5.3.1: with `fixCleanup3_5_0`, if `LedgerFixType` is 2 and `BookDirectory` is zero, the transaction fails with `temINVALID`.

## 4. Rationale

A malformed field is found without the ledger, so it is a `tem` failure.

## 5. Security Considerations

The change only rejects a transaction that cannot succeed.
