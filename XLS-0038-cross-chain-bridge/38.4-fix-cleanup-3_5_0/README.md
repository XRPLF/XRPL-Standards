<pre>
  xls: 38.4
  title: Cross-Chain Attestation Key Checks
  description: Rejects a weak Ed25519 public key in cross-chain attestation transactions
  implementation: https://github.com/XRPLF/rippled/commit/ae2c8c62c4dcd0a781e46c31b44c975ec658d28a
  author: mrtcnk (@mrtcnk)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/92
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 38.4 Cross-Chain Attestation Key Checks

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, `XChainAddClaimAttestation` and `XChainAddAccountCreateAttestation` fail with `temMALFORMED` if `PublicKey` is a weak Ed25519 key.

This patch changes the parent [XLS-38](../README.md) attestation transactions only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

Some Ed25519 public key encodings are known to be weak. A signature check against such a key does not prove that the holder of the key signed the attestation.

The amendment applies the same key check to other transactions. This patch describes only its effect on the attestation `PublicKey` field.

## 3. Specification

A weak Ed25519 key is a 33-byte key with the `0xED` prefix that is one of these:

- one of the known small-order point encodings, or
- an encoding whose y-coordinate is not fully reduced (y is greater than or equal to 2^255 - 19).

### 3.1. Transaction: `XChainAddClaimAttestation`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Data Verification

Adds to parent [§3.9.3.1](../README.md#3931-data-verification), as item 2:

- `PublicKey` is a weak Ed25519 key. (`temMALFORMED`)

Without the amendment, the key is not checked for these encodings.

### 3.2. Transaction: `XChainAddAccountCreateAttestation`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Data Verification

Adds to parent [§3.12.3.1](../README.md#31231-data-verification), as item 2:

- `PublicKey` is a weak Ed25519 key. (`temMALFORMED`)

Without the amendment, the key is not checked for these encodings.

## 4. Rationale

The check is in data verification because it needs only the transaction. It uses the same result code as the existing check for a `PublicKey` that is not a valid key.

## 5. Security Considerations

An attestation moves funds from the door account. A weak key could let an attacker make a signature that verifies for an `AttestationSignerAccount` without its private key. The check removes that path before any ledger state is read.
