<pre>
  xls: 46
  title: Dynamic Non Fungible Tokens (dNFTs)
  description: Support for XLS-20 NFTs to modify and upgrade token properties as mutable NFTs
  implementation: https://github.com/XRPLF/rippled/pull/5048
  author: Vet (@xVet), Mayukha Vadari (@mvadari), TeQu (@tequdev)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/130
  requires: XLS-20
  created: 2023-08-18
  updated: 2026-12-07
</pre>

# Dynamic Non Fungible Tokens (dNFTs)

## 1. Abstract

This proposal aims to provide support for XLS-20 NFTs to modify/upgrade token properties. It adds a new `tfMutable` flag to `NFTokenMint` and a new `NFTokenModify` transaction, which the issuer (or an entity authorized by the issuer) uses to modify the `URI` of an NFT minted with `tfMutable`.

## 2. Motivation

[XLS-20](../XLS-0020-non-fungible-tokens/README.md) provides [Non-Fungible Token](https://xrpl.org/docs/concepts/tokens/nfts) support, these tokens are immutable and don’t allow any changes. Currently NFTs can’t be modified, resulting often in new mints, which leads to ledger bloat that eat valuable resources as well as experimental approaches to use website endpoints to mimic dynamic abilities.

Apart from the use of immutable NFTs, there is a wide range of use cases around dNFTs (Dynamic Non-Fungible Tokens) which are considered mutable NFTs. The goal is to provide both options to developers and users to cover all aspects of non fungibility, while choosing the least invasive approach to achieve this functionality.

Usually, NFTs are typically static in nature. A static NFT refers to an NFT that possesses unchanging and immutable characteristics stored on the blockchain, rendering them unmodifiable. These static NFTs encompass various forms like images, videos, GIF files, music, and unlockable components. For instance, an illustration of a basketball player making a shot into a hoop serves as an example of a static NFT.

On the other hand, `dynamic NFTs`, often abbreviated as dNFTs, represent the next phase in the evolution of the NFT landscape. These `dynamic NFTs` seamlessly integrate the inherent uniqueness of NFTs with the inclusion of dynamic data inputs. These inputs can arise from calculations conducted either on the blockchain or off-chain.

Oracles could supply dynamic real-world data to NFTs. To illustrate, a `dynamic NFT` might showcase real-time updates of a basketball player's performance statistics as they actively play.

### 2.1. Amendments

- `DynamicNFT`: the amendment for this specification. It adds the `tfMutable` flag of `NFTokenMint` and the `NFTokenModify` transaction. [XLS-20.6](../XLS-0020-non-fungible-tokens/20.6-dynamic-nft/README.md) lists the [XLS-20](../XLS-0020-non-fungible-tokens/README.md#21-amendments) sections that this amendment changes.

No later amendment changes the behavior in this specification.

## 3. Specification

This specification adds a new transaction, `NFTokenModify`, and a new flag for `NFTokenMint`, `tfMutable`.

### 3.1. Transaction: `NFTokenMint`

#### 3.1.1. Fields

The fields of this transaction do not change.

#### 3.1.2. Flags

New flags for `NFTokenMint`:

| Flag Name   | Flag Value   | Description                                                           |
| ----------- | ------------ | --------------------------------------------------------------------- |
| `tfMutable` | `0x00000010` | Allow issuer (or an entity authorized by the issuer) to modify `URI`. |

The low 16 bits of the transaction `Flags` become the flags of the new `NFToken`, and these flags are part of the `NFTokenID` (see [XLS-20 `NFToken` Flags](../XLS-0020-non-fungible-tokens/README.md#31212-nftoken-flags)). Thus `tfMutable` sets the `lsfMutable` flag (`0x0010`) of the `NFToken`. The flags of an `NFToken`, including `lsfMutable`, cannot change after the mint.

#### 3.1.3. Transaction Fee

The fee for this transaction does not change.

#### 3.1.4. Failure Conditions

The failure conditions of [XLS-20 `NFTokenMint`](../XLS-0020-non-fungible-tokens/README.md#344-failure-conditions) apply. This specification changes one of them:

1. The `Flags` field has an invalid flag set. (`temINVALID_FLAG`) With `DynamicNFT`, `tfMutable` is a valid flag. Without `DynamicNFT`, `tfMutable` is an invalid flag.

#### 3.1.5. State Changes

The state changes of [XLS-20 `NFTokenMint`](../XLS-0020-non-fungible-tokens/README.md#345-state-changes) apply. If `tfMutable` is set, the new `NFToken` has the `lsfMutable` flag in its `NFTokenID`.

#### 3.1.6. Example JSON

The JSON format of this transaction does not change.

### 3.2. Transaction: `NFTokenModify`

`NFTokenModify` is used to modify the URI property of a NFT. The transaction type value is `61`.

`NFTokenModify` can be delegated as a whole with `PermissionDelegationV1_1` (see [XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks)). No granular permission applies to it. A `Batch` can hold it (see [XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)). Reserve sponsorship (`spfSponsorReserve`) is not allowed for it (`temINVALID_FLAG`, see [XLS-68 §3.6.3.4](../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)).

#### 3.2.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value   | Description                                                                                                                                                                                                     |
| --------------- | -------- | --------- | ------------- | --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `NFTokenModify` | Identifies this as an `NFTokenModify` transaction.                                                                                                                                                              |
| Owner           | No       | string    | ACCOUNT       | N/A             | Indicates the `account` which is owning the NFT, in case of `Owner` not specified, it's implied that the submitting `account` is also the `Owner` of the NFT. If present, it must not be the same as `Account`. |
| NFTokenID       | Yes      | string    | UINT256       | N/A             | Indicates the `NFToken` object to be modified.                                                                                                                                                                  |
| URI             | No       | string    | BLOB          | N/A             | The new `URI` that points to data and/or metadata associated with the NFT. If present, it must be 1 to 256 bytes long. If absent, the `URI` of the NFT is removed.                                              |

#### 3.2.2. Flags

This transaction has no transaction-specific flags. Only the universal transaction flags are valid.

#### 3.2.3. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.2.4. Failure Conditions

##### 3.2.4.1. Data Verification

1. The `DynamicNFT` amendment is not enabled. (`temDISABLED`)
2. The `Flags` field has a flag set that is not a universal transaction flag. (`temINVALID_FLAG`)
3. The `Owner` field is present and is the same as `Account`. (`temMALFORMED`)
4. The `URI` field is present and is empty or longer than 256 bytes. (`temMALFORMED`)

##### 3.2.4.2. Protocol-Level Failures

The owner of the NFT is `Owner` if it is present, and otherwise `Account`.

1. The owner does not hold the NFT that `NFTokenID` identifies. (`tecNO_ENTRY`)
2. The `NFTokenID` does not have the `lsfMutable` flag (the NFT was not minted with `tfMutable`). (`tecNO_PERMISSION`)
3. `Account` is not the issuer of the NFT (encoded in the `NFTokenID`), and the `AccountRoot` of the issuer does not exist. (`tecINTERNAL`)
4. `Account` is not the issuer of the NFT, and the `NFTokenMinter` field of the issuer's `AccountRoot` is absent or is not `Account`. (`tecNO_PERMISSION`)

The owner of the NFT cannot modify it unless the owner is also the issuer or the `NFTokenMinter` of the issuer.

If the transaction cannot find the `NFTokenPage` or the NFT when it applies the change, it fails with `tecINTERNAL`. Check 1 prevents this case.

#### 3.2.5. State Changes

**On Success (`tesSUCCESS`):**

1. The `URI` of the NFT is set to the new `URI`.
2. If a `URI` is omitted then the corresponding `URI` record in the XRP ledger, if present, is removed.
3. The `NFTokenPage` of the owner that holds the NFT is modified. The NFT stays in the same page. The `NFTokenID`, the owner count, and the `MintedNFTokens` and `BurnedNFTokens` fields of the issuer do not change. The transaction does not change any `NFTokenOffer`.

No invariant checker is specific to `NFTokenModify`. The general [XLS-20 `NFTokenPage` invariants](../XLS-0020-non-fungible-tokens/README.md#316-invariants) apply to it, with no amendment gate:

- The `ValidNFTokenPage` checker fails the transaction if an `NFToken` has a `URI` that is present and empty. The checks in [Data Verification](#3241-data-verification) prevent this case.
- The `NFTokenCountTracking` checker fails the transaction if the sum of `MintedNFTokens` or `BurnedNFTokens` changes, because `NFTokenModify` does not have the `ChangeNftCounts` privilege.

#### 3.2.6. Example JSON

Example (modify URI). This is an example; it is not taken from a ledger. The `NFTokenID` has the `lsfMutable` and `lsfTransferable` flags (`0x0018`), and its issuer is `Account`.

```json
{
  "TransactionType": "NFTokenModify",
  "Account": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "Owner": "rogue5HnPRSszD9CWGSUz8UGHMVwSSKF6",
  "Fee": "10",
  "Sequence": 33,
  "NFTokenID": "00180000B5F762798A53D543A014CAF8B297CFF8F2F937E8A048C0A300000007",
  "URI": "697066733A2F2F62616679626569636D6E73347A736F6C686C6976346C746D6E356B697062776373637134616C70736D6C6179696970666B73746B736D3472746B652F5665742E706E67"
}
```

## 4. Rationale

This approach takes into consideration that `NFToken Flags` are part of the `NFTokenID`, mutating anything that is part of the `NFTokenID` must be avoided.

## 5. Security Considerations

Only the issuer of the NFT, or the account that is the issuer's `NFTokenMinter`, can change the `URI`. The owner of the NFT cannot change it, unless the owner is also the issuer or the `NFTokenMinter`. If the issuer sets a new `NFTokenMinter`, the old minter can no longer change the `URI` of the issuer's NFTs, and the new minter can.

The issuer can change the data of an NFT after a sale. A buyer can see this risk before it buys the NFT: the `lsfMutable` flag is part of the `NFTokenID`, and it cannot be set or cleared after the mint. An NFT without `lsfMutable` keeps the `URI` that it had when it was minted.

The `URI` is not checked for validity. A modified `URI` can point to any data.
