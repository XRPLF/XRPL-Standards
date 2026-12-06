<pre>
  xls: 70.1
  title: Credential Transaction Flag Checks
  description: Makes CredentialCreate, CredentialAccept, and CredentialDelete reject flags other than the universal transaction flags
  implementation: https://github.com/XRPLF/rippled/pull/5250
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/202
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 70.1 Credential Transaction Flag Checks

## 1. Abstract

Under the `fixInvalidTxFlags` amendment, `CredentialCreate`, `CredentialAccept`, and `CredentialDelete` fail with `temINVALID_FLAG` if the `Flags` field has a bit set other than the universal transaction flags (`tfFullyCanonicalSig` and `tfInnerBatchTxn`). Without this amendment, these transactions accept any flags and ignore them.

## 2. Motivation

None of the three credential transactions defines a flag. Most transactions reject flags that they do not define. Without this amendment, the credential transactions accept any value. A later amendment that adds a flag to one of these transactions would then change the meaning of transactions that are already valid.

## 3. Specification

The fields of the three transactions do not change.

### 3.1. Transaction: `CredentialCreate`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to [XLS-70 §3.3.3.1](../README.md#3331-data-verification), as the first check:

- A flag other than the universal transaction flags is set. (`temINVALID_FLAG`)

### 3.2. Transaction: `CredentialAccept`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Data Verification

Adds to [XLS-70 §3.4.3.1](../README.md#3431-data-verification), as the first check:

- A flag other than the universal transaction flags is set. (`temINVALID_FLAG`)

### 3.3. Transaction: `CredentialDelete`

#### 3.3.1. Failure Conditions

##### 3.3.1.1. Data Verification

Adds to [XLS-70 §3.5.3.1](../README.md#3531-data-verification), as the first check:

- A flag other than the universal transaction flags is set. (`temINVALID_FLAG`)

## 4. Rationale

The check uses the same universal mask as other transactions that have no flags of their own. It runs with the common transaction checks, before the checks of each transaction. It is gated by an amendment, because a transaction with an unknown flag that was valid must stay valid until the amendment is enabled.

## 5. Security Considerations

The change only rejects transactions that were valid without it. It does not change any ledger state.
