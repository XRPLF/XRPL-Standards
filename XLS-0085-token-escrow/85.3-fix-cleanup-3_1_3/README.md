<pre>
  xls: 85.3
  title: Escrowed MPToken Deletion and Invariant
  description: Keeps an MPToken that has a LockedAmount when empty holdings are removed, and corrects the escrow amount invariant
  implementation: https://github.com/XRPLF/rippled/pull/6635, https://github.com/XRPLF/rippled/pull/6609
  author: Zhiyuan Wang (@Kassaking7), Vito Tumas <vtumas@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/248
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 85.3 Escrowed MPToken Deletion and Invariant

## 1. Abstract

The `fixCleanup3_1_3` amendment makes two corrections to token escrows:

- A transaction that removes an empty `MPToken` as a side effect keeps the `MPToken` if its `LockedAmount` is not 0.
- The escrow amount invariant keeps an earlier failure when it checks the `LockedAmount` of an `MPTokenIssuance`.

This patch changes the parent [XLS-85](../README.md) §2.2.5 Deletion and §2.3.6 Invariants only. All other parent behavior is unchanged.

## 2. Motivation

Some transactions remove the holder's empty `MPToken` when they finish, for example `VaultWithdraw` after the holder redeems all of its vault shares. Vault shares can have `lsfMPTCanEscrow`, so a holder can have shares in an escrow. Before the amendment, the removal checked only `MPTAmount`. It could delete an `MPToken` whose `LockedAmount` was not 0, and the open escrow then had no holding to return to.

The escrow amount invariant checks each `Escrow`, `MPTokenIssuance` and `MPToken` that a transaction changes. Before the amendment, the check of an `MPTokenIssuance` that has a `LockedAmount` replaced the result of the earlier checks, in place of adding to it. A bad `Escrow` amount could then pass if an `MPTokenIssuance` was checked after it.

## 3. Specification

### 3.1. Ledger Entry: `MPToken`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Deletion

This changes parent [§2.2.5](../README.md#225-deletion):

- `TokenEscrow`: a transaction that removes an empty holding as a side effect deletes the `MPToken` if `MPTAmount` is 0. It does not check `LockedAmount`.
- `fixCleanup3_1_3`: the removal keeps the `MPToken` if `MPTAmount` is not 0 or `LockedAmount` is not 0. The removal returns `tecHAS_OBLIGATIONS`. `VaultWithdraw` and `VaultClawback` then keep the `MPToken` and succeed. A transaction that requires the removal, such as `VaultDelete`, fails with that code.

`MPTokenAuthorize` with `tfMPTUnauthorize` already checks `LockedAmount` under `TokenEscrow`. It does not change.

### 3.2. Ledger Entry: `MPTokenIssuance`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Invariants

This changes how parent [§2.3.6](../README.md#236-invariants) invariant 2 combines with the other escrow amount invariants (parent §2.1.6, §2.2.6 invariant 1, §2.3.6 invariant 1). They are one check, which fails the transaction with `tecINVARIANT_FAILED` if any of them fails.

- `TokenEscrow`: when the check reads an `MPTokenIssuance` that has a `LockedAmount`, the result of invariant 2 for that entry replaces the result so far. A failure found earlier in the same transaction can be lost.
- `fixCleanup3_1_3`: the check fails if any entry fails any of the invariants.

## 4. Rationale

The `LockedAmount` check on deletion is the same check that `MPTokenAuthorize` already makes. It applies the same rule to each path that deletes an `MPToken`.

The invariant correction does not add a rule. It makes the existing rules apply to every entry that the transaction changes.

## 5. Security Considerations

Without the deletion check, a holder could lose the `MPToken` that an open escrow returns to, and `EscrowCancel` or `EscrowFinish` then had to create a new holding or fail. Without the invariant correction, a transaction that wrote a bad `Escrow` amount and also changed an `MPTokenIssuance` could pass the invariant.
