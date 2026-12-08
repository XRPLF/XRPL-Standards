<pre>
  xls: 85.3
  title: Token Escrow Cancel and Create Checks
  description: Lets EscrowCancel create the source's trust line again, makes MPT escrows need MPTokensV1, and checks vault share transfers
  implementation: https://github.com/XRPLF/rippled/pull/6171, https://github.com/XRPLF/rippled/pull/7117, https://github.com/XRPLF/rippled/pull/7077
  author: Denis Angell (@dangell7), Vito Tumas <vtumas@ripple.com>, Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 85.3 Token Escrow Cancel and Create Checks

## 1. Abstract

The `fixCleanup3_2_0` amendment makes three corrections to token escrows:

- `EscrowCancel` of an IOU escrow can create the source's trust line again, if the source deleted it while the escrow was open.
- `EscrowCreate` with an MPT `Amount` needs the `MPTokensV1` amendment, and the check moves to the first preflight step.
- `EscrowCreate` of vault shares also checks that the underlying asset of the vault can be transferred between the source and the destination.

This patch changes the parent [XLS-85](../README.md) §2.5.3 and §2.7.3 Failure Conditions and §2.7.4 State Changes only. All other parent behavior is unchanged.

## 2. Motivation

A source can pay out its IOU balance and delete its trust line while its escrow is open. Before the amendment, `EscrowCancel` passed the `Escrow` entry, not the source's `AccountRoot`, to the reserve check for the new trust line. The transaction failed with `tefINTERNAL`, and the escrowed value could not return to the source.

Before the amendment, `EscrowCreate` checked `MPTokensV1` only in the MPT-specific preflight step, and the error code depended on the order of other checks. The amendment makes the check the same as the other amendment checks.

Vault shares are MPTs. A vault share issuance can allow transfers while the underlying asset of the vault does not. Without the underlying check, an escrow could move shares between two holders that could not transfer the underlying asset.

## 3. Specification

### 3.1. Transaction: `EscrowCreate`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. Failure Conditions

This changes parent [§2.5.3.1](../README.md#2531-data-verification) check 4:

- `TokenEscrow`: if `Amount` is an MPT and `MPTokensV1` is not enabled, the transaction fails with `temDISABLED` after parent check 1 and before the MPT `Amount` check (check 5).
- `fixCleanup3_2_0`: if `Amount` is an MPT and `MPTokensV1` is not enabled, the transaction fails with `temDISABLED` before any other preflight check.

This changes parent [§2.5.3.2](../README.md#2532-protocol-level-failures) MPT check 9:

- `TokenEscrow`: the check reads only `lsfMPTCanTransfer` of the escrowed issuance.
- `fixCleanup3_2_0`: if the escrowed issuance has a `ReferenceHolding` (vault shares, [XLS-65.2 §3.2.2](../../XLS-0065-single-asset-vault/65.2-fix-cleanup-3_2_0/README.md#322-share-transferability-and-tradability)), the transaction also fails if the underlying asset of the vault cannot be transferred from the source to the destination. The result code is the one that the underlying transfer check returns: `tecNO_AUTH` for an MPT without `lsfMPTCanTransfer`, or `terNO_RIPPLE` for an IOU when rippling is disabled on the trust lines of both accounts. If the destination is the issuer of the shares, the check does not apply.

### 3.2. Transaction: `EscrowCancel`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Failure Conditions

This changes parent [§2.7.3.2](../README.md#2732-protocol-level-failures) checks 3 and 4:

- `TokenEscrow`: if the source submits the transaction and has no trust line, the reserve check for the new trust line reads the `Escrow` entry and fails with `tefINTERNAL`.
- `fixCleanup3_2_0`: if the source submits the transaction, has no trust line, and cannot pay the reserve for a new one, the transaction fails with `tecNO_LINE_INSUF_RESERVE`. The reserve check uses the source's `AccountRoot`.

The same change applies to parent §2.7.3.2 check 4 for an MPT escrow: before the amendment, the reserve check for a new `MPToken` reads the `Escrow` entry and fails with `tefINTERNAL`. Under the amendment, it reads the source's `AccountRoot`. The parent rules that follow the reserve check do not change.

#### 3.2.3. State Changes

This changes parent [§2.7.4](../README.md#274-state-changes) item 1.1:

- `TokenEscrow`: no trust line is created. The transaction fails (§3.2.2).
- `fixCleanup3_2_0`: if the source has no trust line and is the account submitting the transaction, a trust line with a limit of 0 is created. The source's `OwnerCount` increases by 1.

## 4. Rationale

A cancel returns value to the source, so it must be able to recreate the holding that the value returns to, in the same way as `EscrowFinish` does for the destination.

A vault share has the same holders as the underlying asset in the vault. The transfer rules of the underlying asset must also apply to the shares, so that an issuer that blocks transfers of its asset also blocks transfers of the shares that represent it.

## 5. Security Considerations

Before the amendment, the source of an IOU escrow could not cancel its escrow if it deleted its trust line, and only the destination could finish it. The amendment removes that state. The reserve check uses the source's own `AccountRoot`, so the source cannot avoid the trust line reserve.

The vault share check closes a path in which an escrow moved vault shares between accounts that the underlying asset's issuer did not allow to transfer that asset.
