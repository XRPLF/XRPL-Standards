<pre>
  xls: 7.1
  title: Non-Fungible Token Support
  description: Extensions to the XRP Ledger that support a native non-fungible token type with operations to enumerate, purchase, sell and hold such tokens
  implementation: https://github.com/XRPLF/rippled/commit/70779f6850b5f33cdbb9cf4129bc1c259af0013e; https://github.com/XRPLF/rippled/commit/59326bbbc552287e44b3a0d7b8afbb1ddddb3e3b
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2021-05-24
  updated: 2026-12-07
</pre>

# 7.1 Non-Fungible Token Support

## 1. Abstract

The `NonFungibleTokensV1_1` amendment adds non-fungible tokens ([XLS-20](../../XLS-0020-non-fungible-tokens/README.md)). XLS-20 holds the full specification. This patch lists the parts of [XLS-7](../README.md) that it changes:

- `AccountDelete` deletes the `NFTokenOffer` entries of the account.
- An account that owns an `NFToken`, or that issued an `NFToken` that is still in the ledger, cannot be deleted.
- An account cannot be deleted until 256 ledgers after its last `NFToken` sequence.

`NonFungibleTokensV1_1` and the fixes that apply to these rules (`fixNFTokenRemint`) are retired, so these rules apply to every ledger.

## 2. Motivation

An `NFToken` that an account owns is stored in `NFTokenPage` entries, which are not in the owner directory. The deletion checks must find them in a different way.

An issuer that is deleted and created again starts with a new `Sequence`. If its `NFToken` sequence can repeat, a new `NFToken` can have the same `NFTokenID` as an old one. The gap check prevents this.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Deletion

Adds these conditions to [XLS-7 §3.1.5](../README.md#315-deletion):

- `MintedNFTokens` is equal to `BurnedNFTokens`. A missing field counts as `0`.
- No `NFTokenPage` of the account is in the ledger. The check reads the key range of the `NFTokenPage` entries of the account.
- `FirstNFTokenSequence + MintedNFTokens + 255` is not greater than the `LedgerSequence`. A missing field counts as `0`.

`NFTokenOffer` is a type that `AccountDelete` deletes. `AccountDelete` also removes the offer from the buy or sell offer directory of its `NFToken`.

### 3.2. Transaction: `AccountDelete`

#### 3.2.1. Failure Conditions

##### 3.2.1.1. Protocol-Level Failures

Adds to [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures), after the deposit authorization check:

- `MintedNFTokens` of `Account` is not equal to `BurnedNFTokens`, or `Account` owns an `NFTokenPage`. (`tecHAS_OBLIGATIONS`)

Adds after the `Sequence` gap check:

- `FirstNFTokenSequence + MintedNFTokens + 255` of `Account` is greater than the `LedgerSequence`. (`tecTOO_SOON`)

#### 3.2.2. State Changes

Adds to [XLS-7 §3.2.4](../README.md#324-state-changes) rule 1: each `NFTokenOffer` in the owner directory is deleted.

### 3.3. RPC: `account_objects`

With `deletion_blockers_only`, the response includes the `NFTokenPage` entries of the account (type `nft_page`).

## 4. Rationale

See [XLS-20 §4.5](../../XLS-0020-non-fungible-tokens/README.md#45-uniqueness-property-of-the-nftokenid).

## 5. Security Considerations

The gap check stops a deleted issuer from creating an `NFTokenID` that already exists. See [XLS-20 §4.5](../../XLS-0020-non-fungible-tokens/README.md#45-uniqueness-property-of-the-nftokenid).
