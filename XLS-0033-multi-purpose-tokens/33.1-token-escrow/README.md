<pre>
  xls: 33.1
  title: Token-Enabled Escrows
  description: Enhancement to existing Escrow functionality to support both Trustline-based tokens (IOUs) and Multi-Purpose Tokens (MPTs)
  implementation: https://github.com/XRPLF/rippled/pull/5185
  author: Denis Angell (@dangell7)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  created: 2024-11-07
  updated: 2026-12-18
</pre>

# 33.1 Token-Enabled Escrows

## 1. Abstract

The `TokenEscrow` amendment lets a holder lock an MPT balance in an `Escrow`. [XLS-85](../../XLS-0085-token-escrow/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the amendment changes.

## 2. Motivation

An MPT in an escrow is no longer in the holder's `MPTAmount`, but it is still outstanding. The MPT ledger entries need a field that records the locked amount, so that the issuance and the holder cannot be deleted while an escrow holds the MPT, and so that the balance invariant stays correct.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds the optional `LockedAmount` field: the total MPT amount in all escrows for this issuance ([XLS-85 §2.3.2](../../XLS-0085-token-escrow/README.md#232-fields)). Changes parent [§3.1.2](../README.md#312-fields).

#### 3.1.2. Deletion

Adds parent [§3.1.6](../README.md#316-deletion) deletion condition 2: `LockedAmount` is absent or 0. `MPTokenIssuanceDestroy` fails with `tecHAS_OBLIGATIONS` otherwise (parent [§3.4.3.2](../README.md#3432-protocol-level-failures) item 4). The rule moves from [XLS-85 §2.3.5](../../XLS-0085-token-escrow/README.md#235-deletion).

#### 3.1.3. Flags

The `lsfMPTCanEscrow` flag of parent [§3.1.3](../README.md#313-flags) takes effect: an `EscrowCreate` for an MPT fails with `tecNO_PERMISSION` if the flag is not set. The check is item 3 of [XLS-85 §2.5.3.2](../../XLS-0085-token-escrow/README.md#2532-protocol-level-failures).

#### 3.1.4. Invariants

Changes parent [§3.1.8](../README.md#318-invariants):

1. Invariant 2: the sum of holder balances includes `LockedAmount`. The rule moves from item 2 of [XLS-85 §2.2.6](../../XLS-0085-token-escrow/README.md#226-invariants).
2. Invariant 8: the limit `0x7FFF'FFFF'FFFF'FFFF` also applies to the `LockedAmount` of an `MPTokenIssuance` and of an `MPToken`. The `LockedAmount` of an `MPTokenIssuance` is not greater than its `OutstandingAmount`.

### 3.2. Ledger Entry: `MPToken`

#### 3.2.1. Fields

Adds the optional `LockedAmount` field: the MPT amount of this holder in escrows ([XLS-85 §2.2.2](../../XLS-0085-token-escrow/README.md#222-fields)). Changes parent [§3.2.2](../README.md#322-fields).

#### 3.2.2. Deletion

Adds parent [§3.2.6](../README.md#326-deletion) deletion condition 2: `LockedAmount` is absent or 0. `MPTokenAuthorize` with `tfMPTUnauthorize` fails with `tecHAS_OBLIGATIONS` otherwise (parent [§3.7.4.2](../README.md#3742-protocol-level-failures) item 3). The rule moves from the first sentence of [XLS-85 §2.2.5](../../XLS-0085-token-escrow/README.md#225-deletion).

#### 3.2.3. Invariants

The invariants on the `LockedAmount` of an `MPToken` are in [§3.1.4](#314-invariants).

## 4. Rationale

XLS-85 adds a new use of MPT balances, not a change to MPTs themselves. Its own specification holds the escrow rules ([XLS-85 §2](../../XLS-0085-token-escrow/README.md#2-specification)). This patch records only the MPT fields and checks that it adds, so that the XLS-33 parent stays complete.

## 5. Security Considerations

The `LockedAmount` deletion checks make sure that an escrowed MPT always has an issuance and a holder entry to return to. See [XLS-85 §4](../../XLS-0085-token-escrow/README.md#4-security-considerations) for the security considerations of token escrows.
