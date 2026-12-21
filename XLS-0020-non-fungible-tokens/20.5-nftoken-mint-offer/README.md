<pre>
  xls: 20.5
  title: NFTokenMintOffer
  description: Extension to NFTokenMint transaction to allow NFToken Sell Offer creation at the same time as minting
  implementation: https://github.com/XRPLF/rippled/pull/4845
  author: tequ (@tequdev)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/147
  created: 2023-11-21
  updated: 2026-12-06
</pre>

# 20.5 NFTokenMintOffer

## 1. Abstract

The `NFTokenMintOffer` amendment, specified in [XLS-52](../../XLS-0052-NFTokenMintOffer/README.md), adds the optional `Amount`, `Destination` and `Expiration` fields to `NFTokenMint`. If `Amount` is present, the transaction creates a sell offer for the new NFT. It also lets the NFT issuer receive a transfer fee in its own IOU without a trust line.

XLS-52 holds the full specification. This patch lists the parent [XLS-20](../README.md) sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

Without the amendment, an issuer must submit `NFTokenMint` and then `NFTokenCreateOffer` to mint an NFT and offer it for sale.

## 3. Specification

### 3.1. Ledger Entry: `NFTokenOffer`

The amendment changes this parent section:

- [§3.2 Ledger Entry: `NFTokenOffer`](../README.md#32-ledger-entry-nftokenoffer): `NFTokenMint` can create a sell offer. The `Owner` of that offer is the `Account` of the `NFTokenMint`.

### 3.2. Transaction: `NFTokenMint`

The amendment changes these parent sections:

- [§3.4.1 Fields](../README.md#341-fields): adds `Amount`, `Destination` and `Expiration`. Without the amendment, a transaction with any of them fails with `temDISABLED`.
- [§3.4.4 Failure Conditions](../README.md#344-failure-conditions): if `Destination` or `Expiration` is present, `Amount` must be present (`temMALFORMED`). If `Amount` is present, the transaction fails if the `Expiration` has passed (`tecEXPIRED`), and it applies the sell-offer checks of parent [§3.6.4 Failure Conditions](../README.md#364-failure-conditions) to the new NFT, except the `Flags` check (check 1 of §3.6.4.1; `NFTokenMint` has its own flag mask), the `Owner` checks and the `tecNO_ENTRY` check. These checks use the transaction flags as the flags of the new NFT, the `Issuer` (or `Account`) as the NFT issuer, and the `TransferFee` of the transaction.
- [§3.4.5 State Changes](../README.md#345-state-changes): if `Amount` is present, the transaction creates a sell offer as described in parent [§3.6.5 State Changes](../README.md#365-state-changes). The reserve check counts the new offer.

### 3.3. Transaction: `NFTokenCreateOffer`

The amendment changes this parent section:

- [§3.6.4.2 Protocol-Level Failures](../README.md#3642-protocol-level-failures): check 4 does not apply when the issuer of the NFT is the issuer of the `Amount`. The change also applies to `NFTokenMint` with an offer.

## 4. Rationale

The offer checks of `NFTokenMint` and `NFTokenCreateOffer` are the same, so that a mint with an offer gives the same result as a mint followed by `NFTokenCreateOffer`.

## 5. Security Considerations

See [XLS-52 §5](../../XLS-0052-NFTokenMintOffer/README.md#5-security-considerations).
