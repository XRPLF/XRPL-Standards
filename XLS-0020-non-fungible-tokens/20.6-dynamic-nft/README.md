<pre>
  xls: 20.6
  title: Dynamic Non Fungible Tokens (dNFTs)
  description: Support for XLS-20 NFTs to modify and upgrade token properties as mutable NFTs
  implementation: https://github.com/XRPLF/rippled/pull/5048
  author: Vet (@xVet), Mayukha Vadari (@mvadari), TeQu (@tequdev)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/130
  created: 2023-08-18
  updated: 2026-12-06
</pre>

# 20.6 Dynamic Non Fungible Tokens (dNFTs)

## 1. Abstract

The `DynamicNFT` amendment, specified in [XLS-46](../../XLS-0046-dynamic-non-fungible-tokens/README.md), adds the `tfMutable` flag to `NFTokenMint` and the `NFTokenModify` transaction. The issuer, or its `NFTokenMinter`, can change or remove the `URI` of an NFT that was minted with `tfMutable`.

XLS-46 holds the full specification. This patch lists the parent [XLS-20](../README.md) sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

The parent makes the `URI` of an NFT immutable. Some uses need NFT data that changes after minting, without a new NFT.

## 3. Specification

### 3.1. Ledger Entry: `NFTokenPage`

The amendment changes these parent sections:

- [§3.1.2.1.2 `NFToken` Flags](../README.md#31212-nftoken-flags): adds `lsfMutable` (`0x0010`). The flags of an NFT, including `lsfMutable`, are still part of the `NFTokenID` and cannot change.
- [§3.1.2.1.6 `URI`](../README.md#31216-uri): the `URI` of an NFT with `lsfMutable` can change after minting.

### 3.2. Transaction: `NFTokenMint`

The amendment changes this parent section:

- [§3.4.2 Flags](../README.md#342-flags): `tfMutable` (`0x00000010`) is a valid flag. It sets `lsfMutable` in the new NFT. Without the amendment, `tfMutable` fails with `temINVALID_FLAG`.

### 3.3. Transaction: `NFTokenModify`

The amendment adds the `NFTokenModify` transaction. See [XLS-46 §3.2](../../XLS-0046-dynamic-non-fungible-tokens/README.md#32-transaction-nftokenmodify).

## 4. Rationale

A mutable `URI` lets the data of an NFT change without a new `NFTokenID`. The flags stay in the `NFTokenID`, so `lsfMutable` must be set when the NFT is minted.

## 5. Security Considerations

See [XLS-46 §5](../../XLS-0046-dynamic-non-fungible-tokens/README.md#5-security-considerations).
