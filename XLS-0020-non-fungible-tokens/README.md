<pre>
  xls: 20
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

# Non-Fungible Token Support

## 1. Abstract

This proposal introduces extensions to the XRP Ledger that would support a native non-fungible token type, along with operations to enumerate, purchase, sell and hold such tokens.

The non-fungible tokens proposed are:

- **Indivisible**;
- **Unique**; and
- **Not used for payments**.

## 2. Motivation

The XRP Ledger offers support for tokens (a.k.a. IOUs or issued assets). Such assets are, primarily, fungible. They can be easily traded between users for XRP or other issued assets on the XRP Ledger's decentralized exchange. This makes them ideal for payments.

Such objects can also be used to implement non-fungible tokens (NFTokens), as seen in an example implementation by the **XRPL Labs** team.

Non-fungible tokens serve to encode ownership of physical, non-physical or purely digital goods, such as works of art and in-game items.

### 2.1. Amendments

- `NonFungibleTokensV1_1`: the live base amendment. It enables the ledger entries and transactions in this specification. It replaced `NonFungibleTokensV1`, and it includes the behavior of `fixNFTokenDirV1` and `fixNFTokenNegOffer`. The code no longer contains `NonFungibleTokensV1`, `fixNFTokenDirV1` or `fixNFTokenNegOffer`. `NonFungibleTokensV1_1` is retired, so the behavior in this specification applies on every ledger.
- Retired fixes that are part of the base behavior in this specification: `fixNonFungibleTokensV1_2` (offer and brokered-mode checks, and burning an NFT that has more than 500 offers), `fixNFTokenRemint` (`FirstNFTokenSequence` and the `AccountDelete` sequence check), `fixNFTokenReserve` (the reserve check when the owner count increases), and `fixDisallowIncomingV1` with the retired `DisallowIncoming` amendment (`lsfDisallowIncomingNFTokenOffer`).
- `fixRemoveNFTokenAutoTrustLine`, as described in [XLS-20.1](./20.1-fix-remove-nftoken-auto-trust-line/README.md):
  - `NFTokenMint` rejects the `tfTrustLine` flag.
- `fixPreviousTxnID`, as described in [XLS-20.2](./20.2-fix-previous-txn-id/README.md):
  - adds `PreviousTxnID` and `PreviousTxnLgrSeq` to the buy and sell offer directories of an `NFToken`.
- `fixEnforceNFTokenTrustline`, as described in [XLS-20.3](./20.3-fix-enforce-nftoken-trustline/README.md):
  - `NFTokenAcceptOffer` fails with `tecNO_LINE` when the NFT has a transfer fee and its issuer has no trust line for the IOU of the offer.
- `fixNFTokenPageLinks`, as described in [XLS-20.4](./20.4-fix-nftoken-page-links/README.md):
  - keeps the last `NFTokenPage` of an owner when the page before it is removed, adds two `NFTokenPage` invariants, and adds the `LedgerStateFix` transaction to repair page links.
- `NFTokenMintOffer`, as described in [XLS-20.5](./20.5-nftoken-mint-offer/README.md) and [XLS-52](../XLS-0052-NFTokenMintOffer/README.md):
  - adds the `Amount`, `Destination` and `Expiration` fields to `NFTokenMint`, which create a sell offer for the new NFT, and lets the NFT issuer receive a transfer fee in its own IOU without a trust line.
- `DynamicNFT`, as described in [XLS-20.6](./20.6-dynamic-nft/README.md) and [XLS-46](../XLS-0046-dynamic-non-fungible-tokens/README.md):
  - adds the `tfMutable` flag of `NFTokenMint` and the `NFTokenModify` transaction.
- `DeepFreeze`, as described in [XLS-20.7](./20.7-deep-freeze/README.md) and [XLS-77](../XLS-0077-deep-freeze/README.md):
  - `NFTokenAcceptOffer` fails with `tecFROZEN` when the trust line of the seller for the IOU of a sell offer is deep frozen.
- `fixEnforceNFTokenTrustlineV2`, as described in [XLS-20.8](./20.8-fix-enforce-nftoken-trustline-v2/README.md):
  - the NFT offer transactions check trust-line authorization (`tecNO_LINE`, `tecNO_AUTH`, `tecNO_ISSUER`) and deep freeze (`tecFROZEN`) for each account that pays or receives an IOU.
- `fixCleanup3_1_3`, as described in [XLS-20.9](./20.9-fix-cleanup-3_1_3/README.md):
  - `NFTokenAcceptOffer` deletes an expired offer that it names, and fails with `tecEXPIRED`.
- `fixCleanup3_2_0`, as described in [XLS-20.10](./20.10-fix-cleanup-3_2_0/README.md):
  - `NFTokenCancelOffer` rejects a zero offer ID.
- `fixCleanup3_4_0`, as described in [XLS-20.11](./20.11-fix-cleanup-3_4_0/README.md):
  - rejects the non-native currency code `XRP` in an offer `Amount` and in `NFTokenBrokerFee`, and exempts the IOU issuer from its own freeze check in `NFTokenCreateOffer`.
- `fixCleanup3_5_0`, as described in [XLS-20.12](./20.12-fix-cleanup-3_5_0/README.md):
  - the trust-line authorization check of `fixEnforceNFTokenTrustlineV2` also checks authorization for the two pool assets of an AMM LP token, and the `LedgerStateFix` page-link repair also finds a page whose ID is one more than the ID of the current page.

`NFTokenMint` always builds each `NFToken` object from the `NFToken` inner object template, so `fixInnerObjTemplate2` does not change `NFToken` objects. No patch describes it here.

## 3. Specification

We propose two new objects and one new ledger structure:

1. An **`NFToken`** is a new object that describes a single NFT.
2. An **`NFTokenOffer`** is a new object that describes an offer to buy or sell a single `NFToken`.
3. An **`NFTokenPage`** is a ledger structure that contains a set of **`NFToken`** objects owned by the same account.

This proposal introduces several new transactions to allow for the minting, burning and trading of NFTs: **`NFTokenMint`** and **`NFTokenBurn`** for minting and burning NFTs respectively on XRPL, and **`NFTokenCreateOffer`**, **`NFTokenCancelOffer`** and **`NFTokenAcceptOffer`** for trading them. All transactions introduced by this proposal incorporate the [common transaction fields](https://xrpl.org/transaction-common-fields.html)
that are shared by all transactions. Common fields are not documented in this proposal unless needed, because this proposal introduces new possible values for such fields.

Each `NFToken*` transaction in this specification can be delegated as a whole with `PermissionDelegationV1_1` (see [XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks)). No granular permission applies to them. A `Batch` (see [XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)) can hold each of them. Reserve sponsorship (`spfSponsorReserve`, see [XLS-68 §3.6.3.4](../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)) is not allowed for them (`temINVALID_FLAG`). With `Sponsor`, the reserve checks in this specification use the reserve rules of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation).

### 3.1. Ledger Entry: `NFTokenPage`

This object represents a collection of **`NFToken`** objects owned by the same account. It is important to note that the **`NFToken`** objects themselves reside within this page, instead of in a dedicated object entry in the `SHAMap`. An account can have multiple **`NFTokenPage`** ledger objects, which form a doubly linked list (DLL).

#### 3.1.1. Object Identifier

Unlike other object identifiers on the XRP Ledger, which are derived by hashing a collection of data using `SHA512-Half`, **`NFTokenPage`** identifiers are constructed so as to specifically allow for the adoption of a more efficient paging structure, ideally suited for NFTs.

The identifier of an **`NFTokenPage`** is derived by concatenating the 160-bit `AccountID` of the owner of the page, followed by a 96 bit value that indicates whether a particular **`NFTokenID`** may be contained in this page.

More specifically, and assuming that the function `low96(x)` returns the low 96 bits of a 256-bit value, an NFT with **`NFTokenID`** `A` is stored in the page `B` of its owner with the lowest **`NFTokenPageID`** such that `low96(A) < low96(B)`. The last page of an owner has all 96 low bits set to 1. When a page is split, the new page gets the low 96 bits of the smallest **`NFTokenID`** that stays in the old page, or one more than the low 96 bits of the largest **`NFTokenID`** in the new page if the new page is full.

For example, for the NFT in [`NFTokenID` Example](#31215-nftokenid-example), which has the ID `000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65`, the function `low96` returns `42540EE2BC8B858E00000D65`.

#### 3.1.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                                                                                                                    |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `0x0050`      | Identifies the type of ledger object. The value is `0x0050`.                                                                                                                                                                   |
| Flags             | No       | Yes      | UINT32        | `0`           | No flags are defined for this ledger entry. The value is `0`.                                                                                                                                                                  |
| PreviousPageMin   | No       | No       | UINT256       | N/A           | The locator of the previous page, if any. Details about this field and how it should be used are outlined in [Appendix D](#appendix-d-nftokenpage-operations), after the construction of the **`NFTokenPageID`** is explained. |
| NextPageMin       | No       | No       | UINT256       | N/A           | The locator of the next page, if any. Details about this field and how it should be used are outlined in [Appendix D](#appendix-d-nftokenpage-operations), after the construction of the **`NFTokenPageID`** is explained.     |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | Identifies the transaction ID of the transaction that most recently modified this **`NFTokenPage`** object.                                                                                                                    |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | The sequence of the ledger that contains the transaction that most recently modified this **`NFTokenPage`** object.                                                                                                            |
| NFTokens          | No       | Yes      | ARRAY         | N/A           | The collection of **`NFToken`** objects contained in this **`NFTokenPage`** object. See [`NFTokens`](#3121-nftokens).                                                                                                          |

##### 3.1.2.1. `NFTokens`

The collection of **`NFToken`** objects contained in this **`NFTokenPage`** object. A page holds at least 1 and at most 32 **`NFToken`** objects. Objects are stored in sorted order, from low to high. The first sorting key is the low 96 bits of the `NFTokenID`, and the second sorting key is the full `NFTokenID`.

Each entry is an **`NFToken`** object. The **`NFToken`** object represents a single NFT and holds data associated with the NFT itself. NFTs are created using the **`NFTokenMint`** transaction and can, optionally, be destroyed by the **`NFTokenBurn`** transaction.

An **`NFToken`** object can have the following required and optional fields. Notice that, unlike other objects, no field is needed to identify the object type or current owner of the object, because NFTs are grouped into pages that implicitly define the object type and identify the owner.

| Field Name  | Required | JSON Type | Internal Type | Description                                                                                     |
| ----------- | -------- | --------- | ------------- | ----------------------------------------------------------------------------------------------- |
| `NFTokenID` | Yes      | `string`  | `UINT256`     | This composite field uniquely identifies a token. See [`NFTokenID`](#31211-nftokenid).          |
| `URI`       | No       | `string`  | `BLOB`        | A URI that points to the data and/or metadata associated with the NFT. See [`URI`](#31216-uri). |

###### 3.1.2.1.1. `NFTokenID`

This composite field uniquely identifies a token; it contains:

- a set of 16 bits that identify flags or settings specific to the NFT
- 16 bits that encode the transfer fee associated with this token,
  if any
- the 160-bit account identifier of the issuer
- a 32-bit issuer-specified [taxon](https://www.merriam-webster.com/dictionary/taxon)
- an automatically generated monotonically increasing 32-bit sequence number.

The 16-bit flags and transfer fee fields, and the 32-bit taxon and sequence number fields, are stored in big-endian format. The taxon is stored in its scrambled form (see [Taxon Scrambling](#31214-taxon-scrambling)).

###### 3.1.2.1.2. `NFToken` Flags

A set of flags indicating properties or other options associated with this **`NFToken`** object. The type-specific flags proposed at this are:

| Flag Name         | Flag Value | Description                                                                                                                                                                |
| ----------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsfBurnable`     | `0x0001`   | If set, indicates that the issuer (or an entity authorized by the issuer) can destroy the object. The object's owner can _always_ do so.                                   |
| `lsfOnlyXRP`      | `0x0002`   | If set, indicates that the tokens can only be offered or sold for XRP.                                                                                                     |
| `lsfTrustLine`    | `0x0004`   | (**DEPRECATED**) If set, indicates that the issuer wants a trustline to be automatically created.                                                                          |
| `lsfTransferable` | `0x0008`   | If set, indicates that this NFT can be transferred. If not set, only the issuer or its `NFTokenMinter` can create an offer for the NFT (`tefNFTOKEN_IS_NOT_TRANSFERABLE`). |

These flags are **immutable**: they can only be set during the **`NFTokenMint`** transaction and cannot be changed later. The `DynamicNFT` amendment adds the `lsfMutable` flag (`0x0010`), see [XLS-20.6](./20.6-dynamic-nft/README.md). `NFTokenMint` rejects all other flag values (`temINVALID_FLAG`), see [`NFTokenMint` Flags](#342-flags).

:memo: (**DEPRECATED**) The `lsfTrustLine` flag is useful when the token can be offered for sale for assets other than **XRP** and the issuer charges a `TransferFee`. If this flag is set, then a trust line will be automatically created, when needed, to allow the issuer to receive the appropriate transfer fee. If this flag is not set, then an attempt to create an offer for the token in an asset that the issuer does not have a trustline for will fail. With `fixRemoveNFTokenAutoTrustLine`, `NFTokenMint` cannot set this flag, see [XLS-20.1](./20.1-fix-remove-nftoken-auto-trust-line/README.md).

###### 3.1.2.1.3. `TransferFee`

The value specifies the fee, in tenths of a [basis point](https://en.wikipedia.org/wiki/Basis_point), charged by the issuer for secondary sales of the token, if such sales are allowed at all. Valid values for this field are between 0 and 50,000 inclusive. A value of 1 is equivalent to 1/10 of a basis point or 0.001%, allowing transfer rates between 0% and 50%. A `TransferFee` of 50,000 corresponds to 50%.

###### 3.1.2.1.4. Taxon Scrambling

An issuer may issue several NFTs with the same taxon. To ensure that NFTs are spread across multiple pages, we lightly mix the taxon up by using the sequence (which is not under the issuer's direct control) as the seed for a simple linear congruential generator.

From the [Hull-Dobell theorem](https://en.wikipedia.org/wiki/Linear_congruential_generator) we know that **`f(x)=(m*x+c) mod n`** yields a permutation of **`[0, n)`** when **`n`** is a power of 2 if **`m`** is congruent to **`1 mod 4`** and **`c`** is odd.

This proposal fixes **`m = 384160001`**, **`c = 2459`** and **`n = 2^32`**. The stored taxon is `taxon XOR f(sequence)`, where `sequence` is the 32-bit sequence number of the token. Because the operation is an XOR, the same operation on the stored value gives the taxon that the issuer specified. **Changing these numbers after this proposal is implemented and deployed would be a breaking change requiring, at a minimum, an amendment and a way to distinguish token IDs that were generated with the old code.**

###### 3.1.2.1.5. `NFTokenID` Example

For example, the `NFTokenID` `000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65` would uniquely identify the token with `Taxon` **146,999,694** and `Sequence` **3,429**, issued by `rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2`. The `TransferFee` is **0.314%** and the `Flags` associated with the token are: **`lsfBurnable`**, **`lsfOnlyXRP`** and **`lsfTransferable`**:

```
000B 013A 95F14B0E44F78A264E41713C64B5F89242540EE2 BC8B858E 00000D65
+--- +--- +--------------------------------------- +------- +-------
|    |    |                                        |        |
|    |    |                                        |        `---> Sequence: 3,429
|    |    |                                        |
|    |    |                                        `---> Taxon: 146,999,694
|    |    |
|    |    `---> Issuer: rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2
|    |
|    `---> TransferFee: 314 (31.4 bps or 0.314%)
|
`---> Flags: 11 -> lsfBurnable, lsfOnlyXRP and lsfTransferable
```

:information*source: The stored value of the taxon is `0xBC8B858E`, the scrambled version of the taxon that the issuer specified. The \_actual* value of the taxon is the unscrambled value.

###### 3.1.2.1.6. `URI`

A URI that points to the data and/or metadata associated with the NFT. This field need not be an HTTP or HTTPS URL; it could be an IPFS URI, a magnet link, immediate data encoded as an RFC 2397 ["data" URL](https://datatracker.ietf.org/doc/html/rfc2397), or even an opaque issuer-specific encoding. The URI is **NOT** checked for validity, but the field must be 1 to 256 bytes long.

:memo: In the interest of reducing the size of NFT objects and their impact on the ledger as a whole as well as maximizing flexibility, this implementation recommends (but does not require) that this field be avoided. Not only does this field increase the amount of data that must be stored on ledger, but it is also immutable (unless the NFT has `lsfMutable`, see [XLS-20.6](./20.6-dynamic-nft/README.md)), which means that, if specified, it commits the issuer to hosting the data and/or metadata associated with the NFT at the specified location. See [Appendix B: Retrieving NFToken Data and Metadata](#appendix-b-retrieving-nftoken-data-and-metadata) for details on alternatives.

###### 3.1.2.1.7. Example `NFToken` JSON

```json
{
  "NFToken": {
    "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
    "URI": "697066733A2F2F62616679626569676479727A74357366703775646D37687537367568377932366E6634646675796C71616266336F636C67747179353566627A6469"
  }
}
```

The `URI` is a hex-encoded byte string. The value above encodes `ipfs://bafybeigdyrzt5sfp7udm7hu76uh7y26nf4dfuylqabf3oclgtqy55fbzdi`.

#### 3.1.3. Ownership

**Owner:** The account whose 160-bit `AccountID` begins the page identifier (see [Object Identifier](#311-object-identifier)).

**Directory Registration:** None. An **`NFTokenPage`** is not added to the owner directory. In the interest of minimizing the size of a page and optimizing storage, the `Owner` field is not present, since it is encoded as part of the object's ledger identifier (more details in the **`NFTokenPageID`** discussion).

#### 3.1.4. Reserves

**Reserve Requirement:** Standard

Each **`NFTokenPage`** costs an incremental reserve to the owner account: the owner count of the account increases by one for each page. This specification allows up to 32 **`NFToken`** entries per page, which means that for accounts that hold multiple NFTs the _effective_ reserve cost per NFT can be as low as <sup>_R_</sup>/<sub>32</sub> where _R_ is the incremental reserve. See [Appendix C](#appendix-c-the-reserve-in-practice) for examples.

#### 3.1.5. Deletion

**Deletion Transactions:** `NFTokenBurn` and `NFTokenAcceptOffer` (which removes the **`NFToken`** from the page of the seller).

**Deletion Conditions:**

1. The removal of an **`NFToken`** empties the **`NFTokenPage`** (see [`NFTokenBurn` State Changes](#354-state-changes)).
2. After the removal of an **`NFToken`**, the page and an adjacent page together hold 32 or fewer **`NFToken`** objects. The two pages are merged into the page with the higher ID, and the page with the lower ID is deleted (see [Appendix D.4](#d4-removing-an-nftoken-object)).

**Account Deletion Blocker:** Yes. `AccountDelete` fails with `tecHAS_OBLIGATIONS` while the account owns an **`NFTokenPage`**.

#### 3.1.6. Invariants

After each transaction, for each **`NFTokenPage`** that the transaction modifies or deletes, before and after the transaction:

1. `PreviousPageMin`, if present, has the same high 160 bits (the owner) as the page ID, and its low 96 bits are less than the low 96 bits of the page ID.
2. `NextPageMin`, if present, has the same high 160 bits as the page ID, and its low 96 bits are greater than the low 96 bits of the page ID.
3. A page that is not deleted holds at least 1 **`NFToken`**, and no page holds more than 32.
4. The **`NFToken`** objects of a page are in strictly increasing sorted order, with no duplicate (see [`NFTokens`](#3121-nftokens)).
5. For each **`NFToken`** in a page, the low 96 bits of its `NFTokenID` are greater than or equal to the low 96 bits of `PreviousPageMin` (or 0 if `PreviousPageMin` is absent), and less than the low 96 bits of the page ID.
6. No **`NFToken`** has a `URI` that is present and empty.

Also, after each transaction, over all `AccountRoot` entries that the transaction modifies:

7. The sum of `MintedNFTokens` and the sum of `BurnedNFTokens` do not change, unless the transaction is `NFTokenMint` or `NFTokenBurn`.
8. A successful `NFTokenMint` increases the sum of `MintedNFTokens`. A failed `NFTokenMint` does not change it. `NFTokenMint` does not change the sum of `BurnedNFTokens`.
9. A successful `NFTokenBurn` increases the sum of `BurnedNFTokens`. A failed `NFTokenBurn` does not change it. `NFTokenBurn` does not change the sum of `MintedNFTokens`.

The `ValidNFTokenPage` invariant checker enforces invariants 1 to 6 on every ledger, with no amendment gate. The `NFTokenCountTracking` invariant checker enforces invariants 7 to 9 on every ledger, with no amendment gate. `NFTokenMint` and `NFTokenBurn` are the only transactions with the `ChangeNftCounts` privilege.

With `fixNFTokenPageLinks`, two more invariants apply, see [XLS-20.4](./20.4-fix-nftoken-page-links/README.md).

The general `AccountRootsDeletedClean` invariant checker also checks that a deleted `AccountRoot` leaves no **`NFTokenPage`** behind. It logs a failure on every ledger, and it fails the invariant check only when `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault` or `LendingProtocol` is enabled. The `AccountDelete` checks in [Transaction: `AccountDelete`](#310-transaction-accountdelete) prevent this case.

#### 3.1.7. RPC Name

**RPC Type Name:** `nft_page`

`ledger_entry` returns a page when `nft_page` is the page ID as a hex string. `account_objects` lists the **`NFTokenPage`** entries of an account first, in `NextPageMin` order, and then the entries of its owner directory. With `deletion_blockers_only`, `account_objects` includes **`NFTokenPage`** entries.

#### 3.1.8. Example JSON

```json
{
  "LedgerEntryType": "NFTokenPage",
  "Flags": 0,
  "PreviousPageMin": "95F14B0E44F78A264E41713C64B5F89242540EE200000000000000000000A001",
  "NextPageMin": "95F14B0E44F78A264E41713C64B5F89242540EE2FFFFFFFFFFFFFFFFFFFFFFFF",
  "PreviousTxnID": "95C8761B22894E328646F7A70035E9DFBECC90EDD83E43B7B973F626D21A0822",
  "PreviousTxnLgrSeq": 42891441,
  "NFTokens": [
    {
      "NFToken": {
        "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
        "URI": "697066733A2F2F62616679626569676479727A74357366703775646D37687537367568377932366E6634646675796C71616266336F636C67747179353566627A6469"
      }
    }
  ]
}
```

### 3.2. Ledger Entry: `NFTokenOffer`

The **`NFTokenOffer`** ledger entry represents an offer to buy, sell or transfer an **`NFToken`** object. An **`NFTokenOffer`** object is created as a result of an **`NFTokenCreateOffer`** transaction. The owner of the **`NFToken`** creates a sell offer, and any other account can create a buy offer. With `NFTokenMintOffer`, `NFTokenMint` can also create a sell offer (see [XLS-20.5](./20.5-nftoken-mint-offer/README.md)).

Tokens which have the `lsfTransferable` flag set can be transferred among users. This is achieved by way of offers.

Unlike regular offers on XRPL, which are stored sorted by quality in an order book and are automatically matched by an on-ledger mechanism, an **`NFTokenOffer`** is not stored in an order book and will never be automatically matched or executed.

A buyer must _explicitly_ choose to accept an **`NFTokenOffer`** that offers to sell an **`NFToken`**. Similarly, a seller must _explicitly_ choose to accept a specific **`NFTokenOffer`** that offers to buy an **`NFToken`** object that they own.

> **Note**: An **`NFTokenOffer`** for an **`NFToken`** _may_ be implicitly deleted during an **`NFTokenBurn`** transaction of the **`NFToken`**.

An **`NFTokenOffer`** is not removed when the **`NFToken`** changes owner. A sell offer whose owner no longer holds the **`NFToken`** cannot be accepted (`tecNO_PERMISSION`).

#### 3.2.1. Object Identifier

**Key Space:** `0x0071`

**ID Calculation Algorithm:** The unique ID, a.k.a **`NFTokenOfferID`**, of the **`NFTokenOffer`** object is the result of **`SHA512-Half`** of the following values concatenated in order:

- The **`NFTokenOffer`** space key, `0x0071` (the character `q`), as a 16-bit value;
- The `AccountID` of the account placing the offer; and
- The `Sequence` (or `TicketSequence`) of the transaction that creates the **`NFTokenOffer`**, as a 32-bit value.

Each **`NFToken`** also has two offer directories. They are `DirectoryNode` entries that hold the **`NFTokenID`** in their `NFTokenID` field:

- The buy offer directory. Its ID is the **`SHA512-Half`** of the space key `0x0068` (the character `h`) and the **`NFTokenID`**. Its `Flags` field is `lsfNFTokenBuyOffers` (`0x00000001`).
- The sell offer directory. Its ID is the **`SHA512-Half`** of the space key `0x0069` (the character `i`) and the **`NFTokenID`**. Its `Flags` field is `lsfNFTokenSellOffers` (`0x00000002`).

#### 3.2.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                                                                                       |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `0x0037`      | Indicates the type of ledger object. The value is `0x0037`.                                                                                                                                       |
| Owner             | Yes      | Yes      | ACCOUNT       | N/A           | Indicates the `Owner` of the account that is creating and owns the offer. See [`Owner`](#3221-owner).                                                                                             |
| Flags             | Yes      | Yes      | UINT32        | `0`           | A set of flags associated with this object, used to specify various options or settings. See [Flags](#323-flags).                                                                                 |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | Indicates the identifying hash of the transaction that most recently modified this object.                                                                                                        |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | Indicates the index of the ledger that contains the transaction that most recently modified this object.                                                                                          |
| NFTokenID         | Yes      | Yes      | UINT256       | N/A           | Specifies the **`NFTokenID`** of the **`NFToken`** object being referenced by this offer.                                                                                                         |
| Amount            | Yes      | Yes      | AMOUNT        | N/A           | Indicates the amount expected or offered for the **`NFToken`**. See [`Amount`](#3222-amount).                                                                                                     |
| Expiration        | Yes      | No       | UINT32        | N/A           | Indicates the time after which the offer is no longer active. The value is the number of seconds since the [Ripple Epoch](https://xrpl.org/basic-data-types.html#specifying-time).                |
| Destination       | Yes      | No       | ACCOUNT       | N/A           | Indicates the `AccountID` that this offer is intended for. If present, only that account can accept the offer. See [`Destination`](#3223-destination).                                            |
| OwnerNode         | No       | Yes      | UINT64        | N/A           | Internal bookkeeping, indicating the page inside the owner directory where this token is being tracked. This field allows of the efficient deletion of offers.                                    |
| NFTokenOfferNode  | No       | Yes      | UINT64        | N/A           | Internal bookkeeping, indicating the page inside the token buy or sell offer directory, as appropriate, where this token is being tracked. This field allows of the efficient deletion of offers. |

##### 3.2.2.1. `Owner`

Indicates the `Owner` of the account that is creating and owns the offer. Only the current `Owner` of an **`NFToken`** can create an offer to **sell** an **`NFToken`**, but any account can create an offer to **buy** an **`NFToken`**.

##### 3.2.2.2. `Amount`

Indicates the amount expected or offered for the **`NFToken`**. If the token has the `lsfOnlyXRP` flag set, the amount **MUST** be specified in XRP. The amount is XRP or an IOU, and it is never negative. The amount cannot be an MPT: a transaction with an MPT `Amount` or `NFTokenBrokerFee` fails the local checks ("Amount can not be MPT.") and is not applied to a ledger.

Buy offers, and sell offers that specify assets other than XRP, must specify a non-zero amount. Sell offers which specify XRP can be 'free' (i.e., the `Amount` field may be equal to `"0"`).

##### 3.2.2.3. `Destination`

If present, only the `Destination` account can accept the offer. For a sell offer, the `Destination` is a buyer or a broker. For a buy offer, the `Destination` is the account that accepts the buy offer: in direct mode, the owner of the **`NFToken`**; in brokered mode, the broker. The `Destination` can also cancel the offer.

#### 3.2.3. Flags

This proposal only defines one flag at this time, used to determine if this is a `Buy`
or `Sell` offer:

| Flag Name        | Flag Value   | Description                                                                            |
| ---------------- | ------------ | -------------------------------------------------------------------------------------- |
| `lsfSellNFToken` | `0x00000001` | If set, indicates that the offer is a sell offer. Otherwise, the offer is a buy offer. |

#### 3.2.4. Ownership

**Owner:** `Owner`

**Directory Registration:** The offer is tracked in the owner directory (see `OwnerNode`). Each token has two directories, one containing offers to buy the token and the other containing offers to sell the token (see `NFTokenOfferNode`). This makes it easy to find **`NFTokenOffer`** for a particular token. It is expected that off-ledger systems will be used to retrieve, present, communicate and effectuate the creation, enumeration, acceptance or cancelation of offers. For example, a marketplace may offer intuitive web- or app-based interfaces for users.

#### 3.2.5. Reserves

**Reserve Requirement:** Standard

Each **`NFTokenOffer`** object costs the account placing the offer one incremental reserve. The reserve can be recovered by canceling the offer. The reserve is also recovered if the offer is accepted, which removes the offer from the XRP Ledger.

#### 3.2.6. Deletion

**Deletion Transactions:** `NFTokenCancelOffer`, `NFTokenAcceptOffer`, `NFTokenBurn`, `AccountDelete`

**Deletion Conditions:**

1. An `NFTokenCancelOffer` transaction lists the offer, and its account may cancel the offer (see [`NFTokenCancelOffer` Protocol-Level Failures](#3732-protocol-level-failures)).
2. The offer is accepted by an `NFTokenAcceptOffer` transaction.
3. An `NFTokenBurn` transaction burns the **`NFToken`** of the offer. The transaction deletes up to a maximum of 500 `buy`/`sell` **`NFTokenOffer`** objects for the burnt **`NFToken`** (see [`NFTokenBurn` State Changes](#354-state-changes)).
4. An `AccountDelete` transaction deletes the account that owns the offer.

When an offer is deleted, it is removed from the owner directory and from the buy or sell offer directory of the **`NFToken`**, and the owner count of the offer owner decreases by one.

**Account Deletion Blocker:** No. `AccountDelete` deletes the **`NFTokenOffer`** entries of the account.

#### 3.2.7. Invariants

No invariant checker is specific to the **`NFTokenOffer`** entry. The rules in this section are enforced by the transactor checks. The invariant checkers that apply to all ledger entries also check **`NFTokenOffer`** entries. For example, the general `ValidAmounts` checker logs a failure for a non-canonical XRP or MPT amount in any entry, and fails the invariant check only with `fixCleanup3_2_0`.

#### 3.2.8. RPC Name

**RPC Type Name:** `nft_offer`

`ledger_entry` returns an offer when `nft_offer` is the offer ID as a hex string, or an object with `owner` (the offer owner) and `seq` (the `Sequence` or `TicketSequence` of the transaction that created the offer). If `owner` or `seq` is absent, or `seq` is not a number, the result is `malformedRequest`. If `owner` is not a valid account, the result is `malformedOwner`.

#### 3.2.9. Example JSON

```json
{
  "LedgerEntryType": "NFTokenOffer",
  "Flags": 1,
  "Owner": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
  "Amount": "1000000",
  "Destination": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Expiration": 760000000,
  "OwnerNode": "0",
  "NFTokenOfferNode": "0",
  "PreviousTxnID": "95C8761B22894E328646F7A70035E9DFBECC90EDD83E43B7B973F626D21A0822",
  "PreviousTxnLgrSeq": 42891441
}
```

### 3.3. Ledger Entry: `AccountRoot`

This proposal introduces 4 additional fields and 1 flag in an `AccountRoot`.

#### 3.3.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.3.2. Fields

| Field Name           | Constant | Required | Internal Type | Default Value | Description                                                                                                                                         |
| -------------------- | -------- | -------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFTokenMinter        | No       | No       | ACCOUNT       | N/A           | If set, specifies an alternate account which is allowed to execute the **`NFTokenMint`** and **`NFTokenBurn`** operations on behalf of the account. |
| MintedNFTokens       | No       | No       | UINT32        | `0`           | Used during the **`NFTokenMint`** transaction to form the `NFTokenID` of the new object.                                                            |
| BurnedNFTokens       | No       | No       | UINT32        | `0`           | Incremented whenever a token issued by this account is burned.                                                                                      |
| FirstNFTokenSequence | Yes      | No       | UINT32        | N/A           | Set when the first `NFToken` of the issuer is minted. See [`FirstNFTokenSequence`](#3324-firstnftokensequence).                                     |

##### 3.3.2.1. `NFTokenMinter`

It is likely that issuers may want to issue NFTs from their well known account, while, at the same time, wanting to delegate the issuance of such NFTs to a mint or other third party. To enable this use case, this specification introduces a new, optional field in the `AccountRoot` object.

The `NFTokenMinter` field, if set, specifies an alternate account which is allowed to execute the **`NFTokenMint`** and **`NFTokenBurn`** operations on behalf of the account. See [Transaction: `AccountSet`](#39-transaction-accountset) for how it is set.

**Note:** Previous versions of this spec used the term `MintAccount` for this field.

##### 3.3.2.2. `MintedNFTokens`

To ensure the uniqueness of **`NFToken`** objects, this proposal introduces the `MintedNFTokens` field. This field is used during the **`NFTokenMint`** transaction and used to form the `NFTokenID` of the new object. If this field is not present, the value 0 is assumed.

##### 3.3.2.3. `BurnedNFTokens`

To provide a convenient way to determine how many **`NFToken`** objects issued by an account are still active (i.e., not burned), this proposal introduces the `BurnedNFTokens` field. If this field is not present, the value 0 is assumed. The field is incremented whenever a token issued by this account is burned. So this field will be present and non-zero for any account that has issued at least one token and one or more of those tokens have been burned.

##### 3.3.2.4. `FirstNFTokenSequence`

To ensure the `NFTokenID` cannot be reproduced by the issuer in any way, this proposal introduces the `FirstNFTokenSequence` field. When the first `NFToken` of the issuer is minted, this field is set and never changes. Its value is the `Sequence` of the issuer's account before the transaction:

- If the issuer submits the `NFTokenMint` with a `Sequence`, the value is that `Sequence`.
- If the issuer submits the `NFTokenMint` with a `TicketSequence`, or an authorized minter submits it, the value is the current `Sequence` of the issuer's account.

This field is used during the `Sequence` number construct of a `NFTokenID`.

#### 3.3.3. Flags

| Flag Name                         | Flag Value   | Description                                                                                                       |
| --------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------- |
| `lsfDisallowIncomingNFTokenOffer` | `0x04000000` | If set, `NFTokenCreateOffer` fails with `tecNO_PERMISSION` when this account is the `Owner` or the `Destination`. |

The account sets and clears this flag with the `AccountSet` flag `asfDisallowIncomingNFTokenOffer` (`12`). With `NFTokenMintOffer`, `NFTokenMint` with an offer also fails with `tecNO_PERMISSION` when its `Destination` has this flag. `account_info` shows the flag as `account_flags.disallowIncomingNFTokenOffer`.

#### 3.3.4. Ownership

The ownership of this ledger entry does not change.

#### 3.3.5. Reserves

The reserves of this ledger entry do not change.

#### 3.3.6. Deletion

See [Transaction: `AccountDelete`](#310-transaction-accountdelete) for the added conditions.

#### 3.3.7. Invariants

The `MintedNFTokens` and `BurnedNFTokens` invariants are in [`NFTokenPage` Invariants](#316-invariants).

#### 3.3.8. RPC Name

The RPC name of this ledger entry does not change.

#### 3.3.9. Example JSON

```json
{
  "LedgerEntryType": "AccountRoot",
  "Account": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "Balance": "100000000",
  "Flags": 0,
  "OwnerCount": 1,
  "Sequence": 3500,
  "NFTokenMinter": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "FirstNFTokenSequence": 3000,
  "MintedNFTokens": 430,
  "BurnedNFTokens": 2,
  "PreviousTxnID": "95C8761B22894E328646F7A70035E9DFBECC90EDD83E43B7B973F626D21A0822",
  "PreviousTxnLgrSeq": 42891441
}
```

### 3.4. Transaction: `NFTokenMint`

The **`NFTokenMint`** transaction creates an **`NFToken`** object and adds it to the relevant **`NFTokenPage`** object of the account that submits the transaction. This transaction is the only opportunity to specify any token fields that are defined as immutable (e.g., the flags, the `TransferFee` and the `URI`).

#### 3.4.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                             |
| --------------- | -------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `NFTokenMint` | Indicates the new transaction type **`NFTokenMint`**. The integer value is `25`.                        |
| Account         | Yes      | string    | ACCOUNT       | N/A           | Indicates the account which is minting the token. See [`Account`](#3411-account).                       |
| Issuer          | No       | string    | ACCOUNT       | N/A           | Indicates the account that should be the issuer of this token. See [`Issuer`](#3412-issuer).            |
| NFTokenTaxon    | Yes      | number    | UINT32        | N/A           | Indicates the taxon associated with this token. See [`NFTokenTaxon`](#3413-nftokentaxon).               |
| TransferFee     | No       | number    | UINT16        | `0`           | The fee charged by the issuer for secondary sales of the Token. See [`TransferFee`](#3414-transferfee). |
| URI             | No       | string    | BLOB          | N/A           | A URI that points to the data and/or metadata associated with the NFT. See [`URI`](#31216-uri).         |

With `NFTokenMintOffer`, the transaction also has the optional `Amount`, `Destination` and `Expiration` fields, see [XLS-20.5](./20.5-nftoken-mint-offer/README.md).

##### 3.4.1.1. `Account`

Indicates the account which is minting the token. The account MUST _either_:

- be the issuer of the **`NFToken`**, when the `Issuer` field is absent; or
- match the `NFTokenMinter` field in the `AccountRoot` of the `Issuer` field of the transaction.

##### 3.4.1.2. `Issuer`

Indicates the account that should be the issuer of this token. This value is _optional_ and must only be specified if the account executing the transaction is not the issuer of the **`NFToken`** object. It must not be the same as `Account`.

##### 3.4.1.3. `NFTokenTaxon`

Indicates the taxon associated with this token. The taxon is generally a value chosen by the minter of the token and a given taxon may be used for multiple tokens. Taxons have a valid range from 0x0 to 0xFFFFFFFF.

##### 3.4.1.4. `TransferFee`

The value specifies the fee charged by the issuer for secondary sales of the Token, if such sales are allowed. Valid values for this field are between 0 and 50,000 inclusive, allowing transfer rates of between 0.000% and 50.000% in increments of 0.001%. A non-zero value requires the `tfTransferable` flag.

#### 3.4.2. Flags

In addition to the universal transaction flags that are applicable to all transactions (e.g., `tfFullyCanonicalSig`), the following transaction-specific flags are defined and used to set the appropriate fields in the NFT:

| Flag Name        | Flag Value   | Description                                                                    |
| ---------------- | ------------ | ------------------------------------------------------------------------------ |
| `tfBurnable`     | `0x00000001` | If set, indicates that the `lsfBurnable` flag should be set.                   |
| `tfOnlyXRP`      | `0x00000002` | If set, indicates that the `lsfOnlyXRP` flag should be set.                    |
| `tfTrustLine`    | `0x00000004` | (**DEPRECATED**) If set, indicates that the `lsfTrustLine` flag should be set. |
| `tfTransferable` | `0x00000008` | If set, indicates that the `lsfTransferable` flag should be set.               |

The low 16 bits of the transaction `Flags` become the flags of the **`NFToken`**. All other transaction-specific flag values are invalid. With `fixRemoveNFTokenAutoTrustLine`, `tfTrustLine` is also invalid, see [XLS-20.1](./20.1-fix-remove-nftoken-auto-trust-line/README.md). With `DynamicNFT`, `tfMutable` (`0x00000010`) is valid, see [XLS-20.6](./20.6-dynamic-nft/README.md).

#### 3.4.3. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.4.4. Failure Conditions

##### 3.4.4.1. Data Verification

1. The `Flags` field has an invalid flag set (see [Flags](#342-flags)). (`temINVALID_FLAG`)
2. The `TransferFee` is greater than 50,000. (`temBAD_NFTOKEN_TRANSFER_FEE`)
3. The `TransferFee` is greater than 0 and the `tfTransferable` flag is not set. (`temMALFORMED`)
4. The `Issuer` field is present and is the same as `Account`. (`temMALFORMED`)
5. The `URI` field is present and is empty or longer than 256 bytes. (`temMALFORMED`)

##### 3.4.4.2. Protocol-Level Failures

1. The `Issuer` field is present and the `Issuer` account does not exist. (`tecNO_ISSUER`)
2. The `Issuer` field is present and the `NFTokenMinter` field in the `AccountRoot` of the `Issuer` does not match the `Account`. (`tecNO_PERMISSION`)
3. `MintedNFTokens` of the issuer would overflow, or the token sequence (`FirstNFTokenSequence + MintedNFTokens`) would overflow or reach `0xFFFFFFFF`. (`tecMAX_SEQUENCE_REACHED`)
4. The **`NFToken`** cannot be stored, because the page it belongs in is full of tokens with the same low 96 bits. (`tecNO_SUITABLE_NFTOKEN_PAGE`)
5. The transaction increases the owner count of `Account`, and the XRP balance of `Account` before the fee is less than the reserve for the new owner count. (`tecINSUFFICIENT_RESERVE`)

#### 3.4.5. State Changes

If the transaction is successful:

1. The newly minted NFToken will be owned by the account which executed the transaction. If needed, a new **`NFTokenPage`** is created for this account and a reserve is charged as described in [Reserves](#314-reserves).
2. This transaction examines the `FirstNFTokenSequence` and `MintedNFTokens` fields in the account root of the issuer, and uses them to construct the `NFTokenID` for the token being minted. If `FirstNFTokenSequence` does not exist, it is set as described in [`FirstNFTokenSequence`](#3324-firstnftokensequence). If `MintedNFTokens` does not exist, this field is assumed to have the value 0; the value of the field is incremented by exactly 1.
3. The `Sequence` of an NFT is the lowest 32 bits of its `NFTokenID`. It is computed by adding `FirstNFTokenSequence` and the value of `MintedNFTokens` before the increment, to produce a monotonically increasing number.

The token is added to its page as described in [Appendix D](#appendix-d-nftokenpage-operations).

#### 3.4.6. Metadata Fields

The JSON metadata of a successful transaction has these synthetic fields. They are not in the binary metadata. The `tx`, `account_tx`, `ledger`, `simulate` and `subscribe` outputs include them.

| Field Name   | Validated | Always Present? | Type   | Description                                                                                                              |
| ------------ | --------- | --------------- | ------ | ------------------------------------------------------------------------------------------------------------------------ |
| `nftoken_id` | No        | Yes             | string | The `NFTokenID` of the new **`NFToken`**, found by a comparison of the `NFTokens` of the changed pages before and after. |
| `offer_id`   | No        | Conditional     | string | With `NFTokenMintOffer`, present when the transaction has `Amount`: the ID of the new **`NFTokenOffer`**.                |

#### 3.4.7. Example JSON

```json
{
  "TransactionType": "NFTokenMint",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Issuer": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "NFTokenTaxon": 146999694,
  "TransferFee": 314,
  "Flags": 11,
  "Fee": "10",
  "URI": "697066733A2F2F62616679626569676479727A74357366703775646D37687537367568377932366E6634646675796C71616266336F636C67747179353566627A6469",
  "Memos": [
    {
      "Memo": {
        "MemoType": "687474703A2F2F6578616D706C652E636F6D2F6D656D6F2F67656E65726963",
        "MemoData": "72656E74"
      }
    }
  ]
}
```

This transaction assumes that the issuer, `rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2`, has set the `NFTokenMinter` field in its `AccountRoot` to `rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B`, thereby authorizing that account to mint tokens on its behalf.

### 3.5. Transaction: `NFTokenBurn`

The **`NFTokenBurn`** transaction is used to remove an **`NFToken`** object from the **`NFTokenPage`** in which it is being held, effectively removing the token from the ledger ("burning" it).

#### 3.5.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                            |
| --------------- | -------- | --------- | ------------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `NFTokenBurn` | Indicates the new transaction type **`NFTokenBurn`**. The integer value is `26`.                                                       |
| Account         | Yes      | string    | ACCOUNT       | N/A           | Indicates the `AccountID` that submitted this transaction.                                                                             |
| NFTokenID       | Yes      | string    | UINT256       | N/A           | Identifies the **`NFToken`** object to be removed by the transaction.                                                                  |
| Owner           | No       | string    | ACCOUNT       | `Account`     | The account that holds the **`NFToken`**. Only needed when the issuer or its `NFTokenMinter` burns a token that another account holds. |

#### 3.5.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

There are no transaction-specific data verification failures.

##### 3.5.3.2. Protocol-Level Failures

1. The `Owner` (or `Account`, if `Owner` is absent) does not hold the **`NFToken`**. (`tecNO_ENTRY`)
2. The `Account` is not the holder of the **`NFToken`**, and the **`NFToken`** does not have the **`lsfBurnable`** flag. (`tecNO_PERMISSION`)
3. The `Account` is not the holder of the **`NFToken`**, the **`NFToken`** has the **`lsfBurnable`** flag, the issuer account exists, and the `Account` is neither the issuer nor the `NFTokenMinter` of the issuer. (`tecNO_PERMISSION`)

#### 3.5.4. State Changes

If this operation succeeds:

1. The corresponding **`NFToken`** is removed.
2. If this operation empties the **`NFTokenPage`** holding the **`NFToken`** or results in the consolidation, thus removing an **`NFTokenPage`**, the owner’s reserve requirement is reduced by one. Page consolidation is described in [Appendix D](#appendix-d-nftokenpage-operations).
3. If the issuer account exists, its `BurnedNFTokens` field is incremented by 1 (or set to 1 if absent).
4. This operation also deletes up to a maximum of 500 `buy`/`sell` **`NFTokenOffer`** objects for the burnt **`NFToken`**. Sell offers are deleted first. Any remaining **`NFTokenOffer`** stays on the ledger.

#### 3.5.5. Example JSON

```json
{
  "TransactionType": "NFTokenBurn",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Fee": "10",
  "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65"
}
```

### 3.6. Transaction: `NFTokenCreateOffer`

The **`NFTokenCreateOffer`** transaction creates either a new `Sell` offer for an **`NFToken`** owned by the account executing the transaction, or a new `Buy` offer for **`NFToken`** owned by another account.

#### 3.6.1. Fields

| Field Name      | Required    | JSON Type       | Internal Type | Default Value        | Description                                                                                                                                                                                 |
| --------------- | ----------- | --------------- | ------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes         | string          | UINT16        | `NFTokenCreateOffer` | Indicates the new transaction type **`NFTokenCreateOffer`**. The integer identifier is `27`.                                                                                                |
| Account         | Yes         | string          | ACCOUNT       | N/A                  | Indicates the `AccountID` of the account that initiated the transaction.                                                                                                                    |
| Owner           | Conditional | string          | ACCOUNT       | N/A                  | Indicates the `AccountID` of the account that owns the corresponding **`NFToken`**. Required for a buy offer; not allowed for a sell offer.                                                 |
| NFTokenID       | Yes         | string          | UINT256       | N/A                  | Identifies the **`NFTokenID`** of the **`NFToken`** object that the offer references.                                                                                                       |
| Amount          | Yes         | Currency Amount | AMOUNT        | N/A                  | Indicates the amount expected or offered for the **`Token`**. See [`Amount`](#3611-amount).                                                                                                 |
| Expiration      | No          | number          | UINT32        | N/A                  | Indicates the time after which the offer will no longer be valid. The value is the number of seconds since the [Ripple Epoch](https://xrpl.org/basic-data-types.html#specifying-time).      |
| Destination     | No          | string          | ACCOUNT       | N/A                  | If present, indicates that this offer may only be accepted by the specified account. See [`Destination`](#3223-destination). Attempts by other accounts to accept this offer **MUST** fail. |

##### 3.6.1.1. `Amount`

Indicates the amount expected or offered for the **`Token`**. It is legal to specify an amount of zero for an offer to sell where the asset is XRP, which means that the current owner of the token is giving it away, gratis, either to anyone at all, or to the account identified by the `Destination` field.

#### 3.6.2. Flags

A set of flags that specifies options or controls the behavior of the transaction. This proposal only defines one flag at this time:

| Flag Name       | Flag Value   | Description                                                                     |
| --------------- | ------------ | ------------------------------------------------------------------------------- |
| `tfSellNFToken` | `0x00000001` | If set, indicates that the offer is a sell offer. Otherwise, it is a buy offer. |

Note that the `Flags` field includes both transaction-specific and generic flags. This proposal only specifies the transaction-specific flags; all currently valid generic flags (e.g., `tfFullyCanonicalSig`) are applicable, but not listed here.

The transaction fails if an unknown flag is set (`temINVALID_FLAG`).

#### 3.6.3. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.6.4. Failure Conditions

##### 3.6.4.1. Data Verification

1. The `Flags` field has an unknown flag set. (`temINVALID_FLAG`)
2. The `Amount` is negative. (`temBAD_AMOUNT`)
3. The `Amount` is not XRP and the **`NFToken`** has the `lsfOnlyXRP` flag. (`temBAD_AMOUNT`)
4. The `Amount` is not XRP and is zero. (`temBAD_AMOUNT`)
5. The offer is to buy a token and the `Amount` is zero. (`temBAD_AMOUNT`)
6. The `Expiration` field is present and is 0. (`temBAD_EXPIRATION`)
7. The offer is to buy a token and the `Owner` field is not present. (`temMALFORMED`)
8. The offer is to sell a token and the `Owner` field is present, as the owner is, implicitly, the same as `Account`. (`temMALFORMED`)
9. The offer is to buy a token and `Owner` is the same as `Account` (since an offer to buy a token one already holds is meaningless). (`temMALFORMED`)
10. The `Destination` field is present and is the same as `Account`. (`temMALFORMED`)

##### 3.6.4.2. Protocol-Level Failures

1. The `Expiration` time has passed: the close time of the parent ledger is greater than or equal to `Expiration`. (`tecEXPIRED`)
2. The offer is to sell a token and `Account` does not hold the **`NFToken`**, or the offer is to buy a token and `Owner` does not hold the **`NFToken`**. Only the current owner of an **`NFToken`** can create an offer to sell it (see [`Owner`](#3221-owner)). (`tecNO_ENTRY`)
3. The **`NFToken`** has a non-zero transfer fee and does not have `lsfTrustLine`, the `Amount` is not XRP, and the issuer of the **`NFToken`** does not exist. (`tecNO_ISSUER`)
4. The **`NFToken`** has a non-zero transfer fee and does not have `lsfTrustLine`, the `Amount` is not XRP, and the issuer of the **`NFToken`** has no trust line for the `Amount` currency and issuer. With `NFTokenMintOffer`, this check does not apply when the issuer of the **`NFToken`** is the issuer of the `Amount`. (`tecNO_LINE`)
5. The **`NFToken`** has a non-zero transfer fee and does not have `lsfTrustLine`, the `Amount` is not XRP, and the `Amount` is frozen for the issuer of the **`NFToken`** (a global freeze of the IOU issuer, or a freeze by the IOU issuer of the trust line of the **`NFToken`** issuer). This check has no exemption for the IOU issuer: a global freeze fails it even when the **`NFToken`** issuer is the issuer of the `Amount`. (`tecFROZEN`)
6. `Account` is not the issuer of the **`NFToken`** or its `NFTokenMinter`, and the **`NFToken`** does not have `lsfTransferable`. (`tefNFTOKEN_IS_NOT_TRANSFERABLE`)
7. The `Amount` asset is frozen for `Account` (a global freeze of the IOU issuer, or a freeze by the IOU issuer of the trust line of `Account`). With `fixCleanup3_4_0`, this check does not apply if `Account` is the issuer of the `Amount`, see [XLS-20.11](./20.11-fix-cleanup-3_4_0/README.md). (`tecFROZEN`)
8. The offer is to buy a token and `Account` has no funds of the `Amount` asset (see [§3.6.4.2](#3642-protocol-level-failures)). (`tecUNFUNDED_OFFER`)
9. The `Destination` account does not exist. (`tecNO_DST`)
10. The `Destination` account has `lsfDisallowIncomingNFTokenOffer`. (`tecNO_PERMISSION`)
11. The offer is to buy a token and the `Owner` account does not exist. (`tecNO_TARGET`)
12. The offer is to buy a token and the `Owner` account has `lsfDisallowIncomingNFTokenOffer`. (`tecNO_PERMISSION`)
13. The XRP balance of `Account` before the fee is less than the reserve for one more owned entry. (`tecINSUFFICIENT_RESERVE`)
14. The owner directory of `Account`, or the buy or sell offer directory of the **`NFToken`**, cannot take another entry. (`tecDIR_FULL`)

With `fixEnforceNFTokenTrustlineV2`, `fixCleanup3_4_0` and `fixCleanup3_5_0`, more checks apply, see [XLS-20.8](./20.8-fix-enforce-nftoken-trustline-v2/README.md), [XLS-20.11](./20.11-fix-cleanup-3_4_0/README.md) and [XLS-20.12](./20.12-fix-cleanup-3_5_0/README.md).

In the funds checks of this section and of §3.8.3.2, the funds of an account for an asset are: for XRP, the balance above the reserve of the account (a pseudo-account has no reserve); for an IOU, the balance of the trust line, or zero if the account has no trust line, if the IOU is frozen or deep frozen for the account, or if the IOU is an LP token and, with `fixFrozenLPTokenTransfer`, its pool assets are frozen for the account, or an MPT pool asset forbids the transfer; and, if the account is the IOU issuer, always enough for the offer `Amount`.

#### 3.6.5. State Changes

If successful:

1. The **`NFTokenCreateOffer`** transaction creates an **`NFTokenOffer`** object. Each offer costs one incremental reserve: the owner count of `Account` increases by one.
2. The offer is added to the owner directory of `Account`, and to the buy or sell offer directory of the **`NFToken`**. The transaction creates the offer directory if it does not exist.

The funds of a buy offer are not held. The offer can become unfunded after it is created.

#### 3.6.6. Metadata Fields

| Field Name | Validated | Always Present? | Type   | Description                                                                                                                                             |
| ---------- | --------- | --------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `offer_id` | No        | Yes             | string | The ID of the new **`NFTokenOffer`**. A synthetic field in the JSON metadata of a successful transaction, as for [`NFTokenMint`](#346-metadata-fields). |

#### 3.6.7. Example JSON

```json
{
  "TransactionType": "NFTokenCreateOffer",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Owner": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
  "Amount": "1000000",
  "Expiration": 760000000,
  "Flags": 0,
  "Fee": "10"
}
```

### 3.7. Transaction: `NFTokenCancelOffer`

The **`NFTokenCancelOffer`** transaction can be used to cancel existing token offers created using **`NFTokenCreateOffer`**.

#### 3.7.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value        | Description                                                                                                                                                                                                                   |
| --------------- | -------- | --------- | ------------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `NFTokenCancelOffer` | Indicates the new transaction type **`NFTokenCancelOffer`**. The integer identifier is `28`.                                                                                                                                  |
| NFTokenOffers   | Yes      | array     | VECTOR256     | N/A                  | An array of 1 to 500 unique ledger entry IDs, each identifying an **`NFTokenOffer`** object that should be canceled by this transaction. It is not an error if an entry in this list points to an object that does not exist. |

#### 3.7.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.7.3. Failure Conditions

##### 3.7.3.1. Data Verification

1. `NFTokenOffers` is empty or has more than 500 entries. (`temMALFORMED`)
2. `NFTokenOffers` has a duplicate entry. (`temMALFORMED`)

With `fixCleanup3_2_0`, one more check applies, see [XLS-20.10](./20.10-fix-cleanup-3_2_0/README.md).

##### 3.7.3.2. Protocol-Level Failures

1. An entry in `NFTokenOffers` points to an object that is not an **`NFTokenOffer`** object. (`tecNO_PERMISSION`)
2. The account executing the transaction may not cancel a listed **`NFTokenOffer`**. An existing offer, represented by an **`NFTokenOffer`** object, can be canceled by: (`tecNO_PERMISSION`)
   1. The account that originally created the **`NFTokenOffer`**;
   2. The account in the `Destination` field of the **`NFTokenOffer`**, if one is present; or
   3. Any account if the **`NFTokenOffer`** specifies an expiration time and the close time of the parent ledger in which the **`NFTokenCancelOffer`** is included is greater than or equal to the expiration time.

#### 3.7.4. State Changes

If successful:

1. This transaction removes each listed **`NFTokenOffer`** object from the ledger, if present, and adjusts the reserve requirements accordingly (see [`NFTokenOffer` Deletion](#326-deletion)).

It is not an error if the **`NFTokenOffer`** cannot be found, and the transaction completes successfully if that is the case.

#### 3.7.5. Metadata Fields

| Field Name    | Validated | Always Present? | Type  | Description                                                                                                                                                                                                 |
| ------------- | --------- | --------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nftoken_ids` | No        | Yes             | array | The unique `NFTokenID` values of the deleted **`NFTokenOffer`** entries, in sorted order. A synthetic field in the JSON metadata of a successful transaction, as for [`NFTokenMint`](#346-metadata-fields). |

#### 3.7.6. Example JSON

```json
{
  "TransactionType": "NFTokenCancelOffer",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "NFTokenOffers": [
    "9C92E061381C1EF37A8CDE0E8FC35188BFC30B1883825042A64309AC09F4C36D"
  ],
  "Fee": "10"
}
```

### 3.8. Transaction: `NFTokenAcceptOffer`

The **`NFTokenAcceptOffer`** transaction is used to accept offers to `buy` or `sell` an **`NFToken`**. It can either:

1. Allow **one** offer to be accepted. This is called `direct` mode.
2. Allow **two** distinct offers, one offering to buy a given **`NFToken`** and the other offering to sell the same **`NFToken`**, to be accepted in an atomic fashion. This is called `brokered` mode.

#### 3.8.1. Fields

| Field Name       | Required    | JSON Type        | Internal Type | Default Value        | Description                                                                                                                             |
| ---------------- | ----------- | ---------------- | ------------- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType  | Yes         | string           | UINT16        | `NFTokenAcceptOffer` | Indicates the transaction type **`NFTokenAcceptOffer`**. The integer identifier is `29`.                                                |
| NFTokenSellOffer | Conditional | string           | UINT256       | N/A                  | Identifies the **`NFTokenOffer`** that offers to sell the **`NFToken`**. See [Brokered vs. Direct Mode](#3811-brokered-vs-direct-mode). |
| NFTokenBuyOffer  | Conditional | string           | UINT256       | N/A                  | Identifies the **`NFTokenOffer`** that offers to buy the **`NFToken`**. See [Brokered vs. Direct Mode](#3811-brokered-vs-direct-mode).  |
| NFTokenBrokerFee | No          | object or string | AMOUNT        | N/A                  | This field is only valid in brokered mode. See [`NFTokenBrokerFee`](#3812-nftokenbrokerfee).                                            |

##### 3.8.1.1. Brokered vs. Direct Mode

The mode in which the transaction operates depends on the presence of the `NFTokenSellOffer` and `NFTokenBuyOffer` fields of the transaction:

| `NFTokenSellOffer` | `NFTokenBuyOffer` | Mode     |
| ------------------ | ----------------- | -------- |
| Yes                | Yes               | Brokered |
| Yes                | No                | Direct   |
| No                 | Yes               | Direct   |

:memo: In direct mode each of these fields is optional, but either `NFTokenSellOffer` or `NFTokenBuyOffer` must be specified. In brokered mode, both `NFTokenSellOffer` and `NFTokenBuyOffer` MUST be specified.

The semantics of `brokered` mode are slightly different than one in `direct` mode: the account executing the transaction functions as a broker, bringing the two offers together and causing them to be matched, but does not acquire ownership of the involved NFT, which will, if the transaction is successful, be transferred directly from the seller to the buyer.

##### 3.8.1.2. `NFTokenBrokerFee`

This field is only valid in brokered mode. It specifies the amount that the broker will keep as part of their fee for bringing the two offers together; the remaining amount will be sent to the seller of the **`NFToken`** being bought. The value must be greater than zero, and it must be in the same asset as the buy offer.

This functionality is intended to allow the `owner` of an **`NFToken`** to offer their token for sale to a third party broker, who may then attempt to sell the **`NFToken`** for a larger amount, without the broker having to own the **`NFToken`** or custody funds.

#### 3.8.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.8.3. Failure Conditions

##### 3.8.3.1. Data Verification

1. Neither `NFTokenSellOffer` nor `NFTokenBuyOffer` is specified. (`temMALFORMED`)
2. `NFTokenBrokerFee` is present and the transaction is not in brokered mode. (`temMALFORMED`)
3. `NFTokenBrokerFee` is zero or negative. (`temMALFORMED`)

##### 3.8.3.2. Protocol-Level Failures

These checks apply in both modes, to each offer that the transaction names (the buy offer first, then the sell offer), in this order:

1. The offer ID is zero, or no **`NFTokenOffer`** has that ID. (`tecOBJECT_NOT_FOUND`)
2. The offer has an `Expiration`, and the close time of the parent ledger is greater than or equal to it. (`tecEXPIRED`) With `fixCleanup3_1_3`, see [XLS-20.9](./20.9-fix-cleanup-3_1_3/README.md).
3. The offer `Amount` is negative. (`temBAD_OFFER`)

###### 3.8.3.2.1. Direct Mode

In `direct` mode, an **`NFTokenAcceptOffer`** transaction **MUST** fail if:

1. `NFTokenBuyOffer` names an offer that has `lsfSellNFToken`, or `NFTokenSellOffer` names an offer that does not have `lsfSellNFToken`. (`tecNFTOKEN_OFFER_TYPE_MISMATCH`)
2. The **`NFTokenOffer`** against which **`NFTokenAcceptOffer`** transaction is placed to buy or sell the **`NFToken`**
   is owned by the account executing the **`NFTokenAcceptOffer`**. (`tecCANT_ACCEPT_OWN_NFTOKEN_OFFER`)
3. The **`NFTokenOffer`** against which **`NFTokenAcceptOffer`** transaction is placed is an offer to `buy`
   the **`NFToken`** and the account executing the **`NFTokenAcceptOffer`** is not, at the time of execution, the current owner of the corresponding **`NFToken`**. (`tecNO_PERMISSION`)
4. The **`NFTokenOffer`** against which **`NFTokenAcceptOffer`** transaction is placed is an offer to `sell`
   the **`NFToken`** and was placed by an account which is not, at the time of execution, the current owner of the **`NFToken`**. (`tecNO_PERMISSION`)
5. The **`NFTokenOffer`** has a `Destination`, and the account executing the **`NFTokenAcceptOffer`** is not that `Destination`. (`tecNO_PERMISSION`)
6. The buyer does not have funds for the offer `Amount` (see [§3.6.4.2](#3642-protocol-level-failures)). The buyer is the owner of a buy offer, or the account executing the transaction for a sell offer. (`tecINSUFFICIENT_FUNDS`)
7. `fixEnforceNFTokenTrustline`: The **`NFToken`** has a non-zero transfer fee, the `Amount` is not XRP, the **`NFToken`** does not have `lsfTrustLine`, the issuer of the **`NFToken`** is not the issuer of the `Amount`, and the issuer of the **`NFToken`** has no trust line for the `Amount`, as described in [XLS-20.3](./20.3-fix-enforce-nftoken-trustline/README.md). (`tecNO_LINE`)

###### 3.8.3.2.2. Brokered Mode

In `brokered` mode, **`NFTokenAcceptOffer`** transaction **MUST** fail if:

1. The offers referenced by `NFTokenBuyOffer` and `NFTokenSellOffer` do not both specify the same `NFTokenID`; that is, both must be for the same **`NFToken`**. (`tecNFTOKEN_BUY_SELL_MISMATCH`)
2. The two offers do not have the same `Amount` asset. (`tecNFTOKEN_BUY_SELL_MISMATCH`)
3. The `owner` of the `sell` **`NFTokenOffer`** is the same account as the `owner` of the `buy` **`NFTokenOffer`**. In other words, the **`NFToken`** cannot be sold to the account that currently owns it. (`tecCANT_ACCEPT_OWN_NFTOKEN_OFFER`)
4. The `Amount` of the sell offer is greater than the `Amount` of the buy offer. (`tecINSUFFICIENT_PAYMENT`)
5. The `buy` **`NFTokenOffer`** has a `Destination`, and the account that submitted the **`NFTokenAcceptOffer`** transaction is not that `Destination`. (`tecNO_PERMISSION`)
6. The `sell` **`NFTokenOffer`** has a `Destination`, and the account that submitted the **`NFTokenAcceptOffer`** transaction is not that `Destination`. (`tecNO_PERMISSION`)
7. `NFTokenBrokerFee` is not in the same asset as the buy offer `Amount`. (`tecNFTOKEN_BUY_SELL_MISMATCH`)
8. `NFTokenBrokerFee` is greater than or equal to the buy offer `Amount`. (`tecINSUFFICIENT_PAYMENT`)
9. `NFTokenBrokerFee` is specified and the fee is not such that, prior to accounting for the transfer fee charged by the issuer, the amount that the seller would receive is at least as much as the amount indicated in the sell offer. (`tecINSUFFICIENT_PAYMENT`)
10. The `NFTokenBuyOffer` offer has `lsfSellNFToken`. (`tecNFTOKEN_OFFER_TYPE_MISMATCH`)
11. The `buy` **`NFTokenOffer`** against which **`NFTokenAcceptOffer`** transaction is placed is owned by the account executing the transaction. (`tecCANT_ACCEPT_OWN_NFTOKEN_OFFER`)
12. The owner of the buy offer does not have funds for the buy offer `Amount` (see [§3.6.4.2](#3642-protocol-level-failures)). (`tecINSUFFICIENT_FUNDS`)
13. The `NFTokenSellOffer` offer does not have `lsfSellNFToken`. (`tecNFTOKEN_OFFER_TYPE_MISMATCH`)
14. The `sell` **`NFTokenOffer`** against which **`NFTokenAcceptOffer`** transaction is placed is owned by the account executing the transaction. (`tecCANT_ACCEPT_OWN_NFTOKEN_OFFER`)
15. The account which placed the offer to sell the **`NFToken`** is not, at the time of execution, the current owner of the corresponding **`NFToken`**. (`tecNO_PERMISSION`)
16. With `fixEnforceNFTokenTrustline`, the transfer fee check of [Direct Mode](#38321-direct-mode) check 7 applies to the buy offer `Amount`. (`tecNO_LINE`)

With `fixEnforceNFTokenTrustlineV2`, more checks apply in both modes, see [XLS-20.8](./20.8-fix-enforce-nftoken-trustline-v2/README.md). With `fixCleanup3_4_0`, `NFTokenBrokerFee` has one more check, see [XLS-20.11](./20.11-fix-cleanup-3_4_0/README.md).

###### 3.8.3.2.3. Both Modes

These checks apply in both modes, during the payments and the transfer of the **`NFToken`**:

1. After a payment, the sender or the receiver has a negative balance of the asset. (`tecINSUFFICIENT_FUNDS`)
2. The **`NFToken`** cannot be stored, because the page it belongs in is full of tokens with the same low 96 bits. (`tecNO_SUITABLE_NFTOKEN_PAGE`)
3. Adding the **`NFToken`** increases the owner count of the buyer, and the XRP balance of the buyer after the payments is less than the reserve for the new owner count. (`tecINSUFFICIENT_RESERVE`)

#### 3.8.4. State Changes

##### 3.8.4.1. Direct Mode

If the transaction is executed successfully then:

1. The accepted **`NFTokenOffer`** is deleted (see [`NFTokenOffer` Deletion](#326-deletion)).
2. If the offer `Amount` is not zero, funds are transferred from the buyer to the seller, as specified in the **`NFTokenOffer`**. If the **`NFToken`** has a `TransferFee`, and neither the buyer nor the seller is the issuer of the **`NFToken`**, then the issuer receives `Amount * TransferFee / 100000` first, and the seller receives the remainder.
3. The relevant **`NFToken`** will change ownership, meaning that the token will be removed from the **`NFTokenPage`** of the existing `owner` and be added to the **`NFTokenPage`** of the new `owner`.

##### 3.8.4.2. Brokered Mode

If both offers are for the same asset, it is possible that the order in which funds are transferred might cause a transaction that would succeed to fail due to an apparent lack of funds. To ensure deterministic transaction execution and maximize the chances of successful execution, this proposal requires that, after both offers are deleted:

1. The buyer pays the full `Amount` of the buy offer, split into the payments below (see [IOU Payments](#3843-iou-payments)). Funds due to the broker are paid _before_ crediting the seller or issuer: the buyer pays `NFTokenBrokerFee` to the broker, if present and not zero.
2. If the **`NFToken`** has a `TransferFee`, the remaining amount is not zero, and neither the buyer nor the seller is the issuer of the **`NFToken`**, the buyer pays `remaining * TransferFee / 100000` to the issuer. The issuer fee is computed after the broker fee is removed.
3. The buyer pays what remains to the seller, if it is greater than zero.
4. The **`NFToken`** moves from the seller to the buyer.

The broker does not hold the **`NFToken`** or the funds at any point.

##### 3.8.4.3. IOU Payments

Each payment in [Direct Mode](#3841-direct-mode) and [Brokered Mode](#3842-brokered-mode) goes from the buyer to the receiver. The amounts in those sections are the amounts that the receivers get. If the `Amount` is an IOU and neither the buyer nor the receiver is the IOU issuer, the `TransferRate` of the IOU issuer applies to the payment: the receiver gets the stated amount, and the buyer pays that amount multiplied by the rate. The amounts that the receivers get add up to the `Amount` of the buyer offer, so the buyer pays more than the `Amount` in total when the rate is more than 1. The funds check of the buyer uses the `Amount` only. If the payments make the balance of the buyer negative, the transaction fails (see [Both Modes](#38323-both-modes) check 1). If the receiver has no trust line for the IOU (for example, the **`NFToken`** issuer of an NFT with `lsfTrustLine`), the payment creates one, and the owner count of the receiver increases by one.

#### 3.8.5. Metadata Fields

| Field Name   | Validated | Always Present? | Type   | Description                                                                                                                                              |
| ------------ | --------- | --------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nftoken_id` | No        | Yes             | string | The `NFTokenID` of the deleted offers. A synthetic field in the JSON metadata of a successful transaction, as for [`NFTokenMint`](#346-metadata-fields). |

#### 3.8.6. Example JSON

```json
{
  "TransactionType": "NFTokenAcceptOffer",
  "Account": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "NFTokenSellOffer": "9C92E061381C1EF37A8CDE0E8FC35188BFC30B1883825042A64309AC09F4C36D",
  "NFTokenBuyOffer": "4D2A8A7CB0E1B7E07FD96E20D53B5E56A8C40B4D29D2B1E10F2CD93F0C46EBD1",
  "NFTokenBrokerFee": "10000",
  "Fee": "10"
}
```

### 3.9. Transaction: `AccountSet`

#### 3.9.1. Fields

The **`AccountSet`** transaction is augmented to allow the `NFTokenMinter` field to be set or cleared.

| Field Name    | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                                                              |
| ------------- | ----------- | --------- | ------------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFTokenMinter | Conditional | string    | ACCOUNT       | N/A           | The account to authorize as the minter. Required with `SetFlag` `asfAuthorizedNFTokenMinter`; not allowed with `ClearFlag` `asfAuthorizedNFTokenMinter`. |

Two `AccountSet` flags (`SetFlag` and `ClearFlag` values) are added:

| Flag Name                         | Flag Value | Description                                                               |
| --------------------------------- | ---------- | ------------------------------------------------------------------------- |
| `asfAuthorizedNFTokenMinter`      | `10`       | Sets or clears the `NFTokenMinter` field of the account.                  |
| `asfDisallowIncomingNFTokenOffer` | `12`       | Sets or clears the `lsfDisallowIncomingNFTokenOffer` flag of the account. |

#### 3.9.2. Transaction Fee

The fee for this transaction does not change.

#### 3.9.3. Failure Conditions

1. `SetFlag` is `asfAuthorizedNFTokenMinter` and `NFTokenMinter` is absent. (`temMALFORMED`)
2. `ClearFlag` is `asfAuthorizedNFTokenMinter` and `NFTokenMinter` is present. (`temMALFORMED`)

#### 3.9.4. State Changes

1. `SetFlag` is `asfAuthorizedNFTokenMinter`: the `NFTokenMinter` field of the account is set to the `NFTokenMinter` of the transaction.
2. `ClearFlag` is `asfAuthorizedNFTokenMinter`: the `NFTokenMinter` field of the account is removed, if present.
3. `SetFlag` is `asfDisallowIncomingNFTokenOffer`: `lsfDisallowIncomingNFTokenOffer` is set. `ClearFlag` is `asfDisallowIncomingNFTokenOffer`: it is cleared.

#### 3.9.5. Example JSON

```json
{
  "TransactionType": "AccountSet",
  "Account": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "SetFlag": 10,
  "NFTokenMinter": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Fee": "10"
}
```

### 3.10. Transaction: `AccountDelete`

#### 3.10.1. Fields

The fields of this transaction do not change.

#### 3.10.2. Transaction Fee

The fee for this transaction does not change.

#### 3.10.3. Failure Conditions

##### 3.10.3.1. Data Verification

The data verification failures of this transaction do not change.

##### 3.10.3.2. Protocol-Level Failures

1. The `MintedNFTokens` and `BurnedNFTokens` fields of the account are not equal. Such an account has issued NFTs that are still on the ledger, and it cannot be deleted. (`tecHAS_OBLIGATIONS`)
2. The account owns an **`NFTokenPage`**. (`tecHAS_OBLIGATIONS`)
3. `FirstNFTokenSequence + MintedNFTokens + 255` (absent fields count as 0) is greater than the current ledger sequence. (`tecTOO_SOON`)

#### 3.10.4. State Changes

1. Each **`NFTokenOffer`** that the account owns is deleted (see [`NFTokenOffer` Deletion](#326-deletion)).

#### 3.10.5. Example JSON

The JSON format of this transaction does not change.

### 3.11. RPC: `account_nfts`

`account_nfts` returns the **`NFToken`** objects that an account holds. It walks the pages of the account from the lowest page ID, in `NextPageMin` order.

#### 3.11.1. Request Fields

| Field Name   | Required | JSON Type        | Description                                                                                                                                           |
| ------------ | -------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| command      | Yes      | string           | Must be `"account_nfts"`.                                                                                                                             |
| account      | Yes      | string           | The account that holds the NFTs.                                                                                                                      |
| ledger_hash  | No       | string           | The ledger to use.                                                                                                                                    |
| ledger_index | No       | string or number | The ledger to use.                                                                                                                                    |
| limit        | No       | number           | The maximum number of NFTs to return. The default is 100. The server clamps the value to the range 20 to 400, unless the client has unlimited access. |
| marker       | No       | string           | The `NFTokenID` from the `marker` of a previous response. The response starts after that NFT.                                                         |

#### 3.11.2. Response Fields

| Field Name           | Always Present? | JSON Type | Description                                                                                                                 |
| -------------------- | --------------- | --------- | --------------------------------------------------------------------------------------------------------------------------- |
| account_nfts         | Yes             | array     | The NFTs, in page order. See the table below.                                                                               |
| account              | Conditional     | string    | The account. Present only when the response has no `marker`.                                                                |
| limit                | Conditional     | number    | The limit that the server used. Present only with `marker`.                                                                 |
| marker               | Conditional     | string    | The `NFTokenID` of the last NFT in the response. Present when the response holds `limit` NFTs, even if no more NFTs follow. |
| ledger_hash          | Conditional     | string    | The hash of the ledger, if it is closed.                                                                                    |
| ledger_index         | Conditional     | number    | The sequence of the ledger, if it is closed.                                                                                |
| ledger_current_index | Conditional     | number    | The sequence of the ledger, if it is open.                                                                                  |
| validated            | Yes             | boolean   | `true` if the ledger is validated.                                                                                          |

Each entry of `account_nfts` has the fields of the **`NFToken`** object (`NFTokenID` and, if present, `URI`) and these fields, which the server takes from the `NFTokenID`:

| Field Name   | Always Present? | JSON Type | Description                                       |
| ------------ | --------------- | --------- | ------------------------------------------------- |
| Flags        | Yes             | number    | The 16-bit flags of the NFT.                      |
| Issuer       | Yes             | string    | The issuer of the NFT.                            |
| NFTokenTaxon | Yes             | number    | The unscrambled taxon.                            |
| nft_serial   | Yes             | number    | The 32-bit sequence number of the NFT.            |
| TransferFee  | Conditional     | number    | The transfer fee. Present only if it is not zero. |

#### 3.11.3. Failure Conditions

1. The `account` does not exist in the ledger. (`actNotFound`)
2. `marker` is present and the account does not hold an NFT with that `NFTokenID`. (`invalidParams`)
3. The ledger cannot be found, or both `ledger_hash` and `ledger_index` are present. (the standard ledger lookup errors, for example `lgrNotFound` and `invalidParams`)

#### 3.11.4. Example Request

```json
{
  "command": "account_nfts",
  "account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "ledger_index": "validated"
}
```

#### 3.11.5. Example Response

This example response is not generated from a ledger.

```json
{
  "result": {
    "account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
    "account_nfts": [
      {
        "Flags": 11,
        "Issuer": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
        "NFTokenID": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
        "NFTokenTaxon": 146999694,
        "TransferFee": 314,
        "URI": "697066733A2F2F62616679626569676479727A74357366703775646D37687537367568377932366E6634646675796C71616266336F636C67747179353566627A6469",
        "nft_serial": 3429
      }
    ],
    "ledger_hash": "95C8761B22894E328646F7A70035E9DFBECC90EDD83E43B7B973F626D21A0822",
    "ledger_index": 42891441,
    "status": "success",
    "validated": true
  }
}
```

### 3.12. RPC: `nft_buy_offers` and `nft_sell_offers`

`nft_buy_offers` returns the entries of the buy offer directory of an **`NFToken`**. `nft_sell_offers` returns the entries of the sell offer directory. The two methods have the same fields and failure conditions.

#### 3.12.1. Request Fields

| Field Name   | Required | JSON Type        | Description                                                                                                                                             |
| ------------ | -------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| command      | Yes      | string           | Must be `"nft_buy_offers"` or `"nft_sell_offers"`.                                                                                                      |
| nft_id       | Yes      | string           | The `NFTokenID` of the NFT.                                                                                                                             |
| ledger_hash  | No       | string           | The ledger to use.                                                                                                                                      |
| ledger_index | No       | string or number | The ledger to use.                                                                                                                                      |
| limit        | No       | number           | The maximum number of offers to return. The default is 250. The server clamps the value to the range 50 to 500, unless the client has unlimited access. |
| marker       | No       | string           | The offer ID from the `marker` of a previous response. The response starts with that offer.                                                             |

#### 3.12.2. Response Fields

| Field Name | Always Present? | JSON Type | Description                                                                               |
| ---------- | --------------- | --------- | ----------------------------------------------------------------------------------------- |
| nft_id     | Yes             | string    | The `NFTokenID` of the NFT.                                                               |
| offers     | Yes             | array     | The offers. See the table below.                                                          |
| limit      | Conditional     | number    | The limit that the server used. Present only with `marker`.                               |
| marker     | Conditional     | string    | The ID of the first offer of the next response. Present only when more offers can follow. |

Each entry of `offers` has these fields:

| Field Name      | Always Present? | JSON Type        | Description                                 |
| --------------- | --------------- | ---------------- | ------------------------------------------- |
| nft_offer_index | Yes             | string           | The ID of the **`NFTokenOffer`**.           |
| flags           | Yes             | number           | The `Flags` of the offer.                   |
| owner           | Yes             | string           | The `Owner` of the offer.                   |
| amount          | Yes             | string or object | The `Amount` of the offer.                  |
| destination     | Conditional     | string           | The `Destination` of the offer, if present. |
| expiration      | Conditional     | number           | The `Expiration` of the offer, if present.  |

#### 3.12.3. Failure Conditions

1. `nft_id` is absent. (`invalidParams`)
2. `nft_id` is not a 256-bit hex string. (`invalidParams`)
3. `limit` is not a positive integer. (`invalidParams`)
4. The ledger cannot be found. (the standard ledger lookup errors, for example `lgrNotFound`)
5. The offer directory of the NFT does not exist. (`objectNotFound`)
6. `marker` is not a string, is not a 256-bit hex string, is not an **`NFTokenOffer`** for this NFT, or is an offer in the other directory. (`invalidParams`)

#### 3.12.4. Example Request

```json
{
  "command": "nft_sell_offers",
  "nft_id": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
  "ledger_index": "validated"
}
```

#### 3.12.5. Example Response

This example response is not generated from a ledger.

```json
{
  "result": {
    "nft_id": "000B013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
    "offers": [
      {
        "amount": "1000000",
        "destination": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
        "flags": 1,
        "nft_offer_index": "9C92E061381C1EF37A8CDE0E8FC35188BFC30B1883825042A64309AC09F4C36D",
        "owner": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2"
      }
    ],
    "status": "success"
  }
}
```

## 4. Rationale

While other proposals (some of which are _extremely_ interesting) have been made, the authors believe that this proposal represents a strong commitment to supporting NFTs on the XRP Ledger, and adds a rich set of flexible primitives that can be used by token issuers.

### 4.1. Advantages and Disadvantages

**Advantages**

- NFT-specific configurations and options such as transfer fees and burnable/non-burnable tokens allow for flexibility.
- An efficient storage mechanism, capable of storing a large number of NFTs.

**Disadvantages**

- Requires an amendment to the XRP Ledger protocol, which increases complexity and adds more types of data that must be tracked and maintained as part of the ledger indefinitely.
- New transaction and data types require new implementation code from client libraries and wallets to read, display, and transact with NFTs.

### 4.2. `NFTokenPage` Identifiers

The [`NFTokenPage` identifier](#311-object-identifier) is a curious construct. It exploits the structure of the SHAMap to allow for efficient lookups of individual **`NFToken`** objects without requiring iteration of the doubly linked list of **`NFTokenPages`**.

### 4.3. No Arbitrary Data in an `NFToken`

In the interest of (a) minimizing the footprint of an NFT but without sacrificing utility or functionality, and (b) imposing as few restrictions as possible, this specification does not allow an NFT to hold arbitrary data fields. Instead, such data, whether structured or unstructured, is maintained separately and referenced by the NFT. [Appendix B](#appendix-b-retrieving-nftoken-data-and-metadata) describes the recommended approaches.

### 4.4. Embedding Additional Information

If `NFTokenMinters` need to specify additional information during minting (for example, details identifying a property by referencing a particular [plat](https://en.wikipedia.org/wiki/Plat), a vehicle by specifying a [VIN](https://en.wikipedia.org/wiki/Vehicle_identification_number), or other object-specific descriptions) they should use the [`memo`](https://xrpl.org/transaction-common-fields.html#memos-field) functionality that is already available on the XRP Ledger as a common field. Memos are a part of the signed transaction and are available from historical archives, but are not stored in the ledger.

### 4.5. Uniqueness Property of the `NFTokenID`

The `NFTokenID` is ensured to be unique by using its `Sequence` number structure (see [`NFTokenMint` State Changes](#345-state-changes)), and by imposing a restriction on deleting accounts (see [Transaction: `AccountDelete`](#310-transaction-accountdelete)).

Adding the `FirstNFTokenSequence` offset prevents the NFT `Sequence` from starting at 0 whenever the issuer recreates their account. This helps to ensure that the `NFTokenID` remains unique.

The value 255 in the account deletion restriction (`FirstNFTokenSequence + MintedNFTokens + 255`) is the same value as the existing account deletion restriction on the account `Sequence`.

The proposal adds a restriction because simply having the `NFTokenID` is not enough to prevent the issuer from making a duplicate `NFTokenID`. There are rare cases where the authorized minting feature could still allow a duplicate to be made.

Without this restriction, the following example demonstrates how a duplicate NFTokenID can be reproduced through authorized minting:

1. Alice's account sequence is at 1.
2. Bob is Alice's authorized minter.
3. Bob mints 500 NFTs for Alice. The NFTs will have sequences 1-500, as
   NFT sequence is computed by `FirstNFTokenSequence + MintedNFTokens`).
4. Alice deletes her account at ledger 257 (as required by the existing
   `AccountDelete` amendment).
5. Alice re-creates her account at ledger 258.
6. Alice mints an NFT. `FirstNFTokenSequence` initializes to her account
   sequence (258), and `MintedNFTokens` initializes as 0. This
   newly minted NFT would have a sequence number of 258, which is a
   duplicate of what she issued through authorized minting before she
   deleted her account.

## 5. Security Considerations

### 5.1. Dangling Offers

It is important for an account to cancel all of their outstanding offers for a burnt **`NFToken`** to reclaim the reserves. Otherwise, these offers will be left dangling on the ledger. `NFTokenBurn` deletes at most 500 offers for the burnt **`NFToken`**, and any account can cancel an expired offer.

### 5.2. Unfunded Buy Offers

A buy offer does not hold funds. The funds of the buyer are checked when the offer is created and again when it is accepted. A buy offer can be unfunded between these two times.

### 5.3. Issuer Trust Lines

Before `fixRemoveNFTokenAutoTrustLine`, an NFT minted with `tfTrustLine` lets each sale create a trust line for the issuer to receive the transfer fee. Two accounts can trade such an NFT to add trust lines to the issuer without its consent, and so increase the reserve of the issuer. [XLS-20.1](./20.1-fix-remove-nftoken-auto-trust-line/README.md) removes this flag for new NFTs.

# Appendix

## Appendix A: History

This spec describes XLS-20 as implemented in rippled 3.5.0. The retired amendments listed in [Amendments](#21-amendments) are part of the base behavior. For earlier versions of this spec, please see [the commit history](https://github.com/XRPLF/XRPL-Standards/commits/master/XLS-0020-non-fungible-tokens/README.md).

Subsequent amendments:

- [XLS-20.1](./20.1-fix-remove-nftoken-auto-trust-line/README.md): `fixRemoveNFTokenAutoTrustLine`. `NFTokenMint` rejects `tfTrustLine`.
- [XLS-20.2](./20.2-fix-previous-txn-id/README.md): `fixPreviousTxnID`. Threading fields on NFT offer directories.
- [XLS-20.3](./20.3-fix-enforce-nftoken-trustline/README.md): `fixEnforceNFTokenTrustline`. The issuer of an NFT with a transfer fee must have a trust line for the IOU of a sale.
- [XLS-20.4](./20.4-fix-nftoken-page-links/README.md): `fixNFTokenPageLinks`. Keeps the last `NFTokenPage`, adds two page-link invariants, and adds `LedgerStateFix`.
- [XLS-20.5](./20.5-nftoken-mint-offer/README.md): `NFTokenMintOffer`, specified in [XLS-52](../XLS-0052-NFTokenMintOffer/README.md).
- [XLS-20.6](./20.6-dynamic-nft/README.md): `DynamicNFT`, specified in [XLS-46](../XLS-0046-dynamic-non-fungible-tokens/README.md).
- [XLS-20.7](./20.7-deep-freeze/README.md): `DeepFreeze`, specified in [XLS-77](../XLS-0077-deep-freeze/README.md).
- [XLS-20.8](./20.8-fix-enforce-nftoken-trustline-v2/README.md): `fixEnforceNFTokenTrustlineV2`. Trust-line authorization and deep-freeze checks in the offer transactions.
- [XLS-20.9](./20.9-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. `NFTokenAcceptOffer` deletes expired offers.
- [XLS-20.10](./20.10-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. `NFTokenCancelOffer` rejects a zero offer ID.
- [XLS-20.11](./20.11-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Rejects the currency code `XRP` for an IOU, and exempts the IOU issuer from its own freeze check.
- [XLS-20.12](./20.12-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. LP token authorization checks, and the `LedgerStateFix` page walk.

## Appendix B: Retrieving NFToken Data and Metadata

This proposal recommends using one of the following two approaches to provide external references to obtain **`NFToken`** data and/or metadata.

- `URI` field: We propose an optional `URI` field in the **`NFToken`** object. Implementations MAY choose to use this field to provide an external reference to:
  - The immutable content for `Hash`.
  - Mutable metadata, if any, for the **`NFToken`** object.

The `URI` field is especially useful for referring to non-traditional Peer-to-Peer (P2P) URLs. For example, a `NFTokenMinter` wishing to store **`NFToken`** data and/or metadata using the Inter Planetary File System (IPFS) MAY use `URI` field to refer to data on IPFS in different ways, each of which is suited to different use-cases. For more context on types of IPFS links that can be used to store NFT data, see [Best Practices for NFT Data](https://docs.ipfs.io/how-to/best-practices-for-nft-data/#types-of-ipfs-links-and-when-to-use-them).

- `Domain` field: Alternative to the above approach, issuers of **`NFToken`** objects can set the `Domain` field of their issuing account to the correct domain and offer an API for clients that want to lookup the data and/or metadata associated with a particular NFT. This proposal recommends the use of DNS `TXT` records as a customization point, allowing the issuer to specify the URL to be used by providing a properly formatted TXT record.

Note that using this mechanism _requires_ the `NFTokenMinter` to acquire a domain name and set the domain name for their minting account, but does **not** require the `NFTokenMinter` to necessarily operate a server
or other service to provide the ability to query this data; instead, a `NFTokenMinter` can easily "redirect" queries to a data provider (e.g., to a marketplace, registry or other service).

Implementations should check for the presence of `URI` field first to retrieve the associated data and/or metadata. If the `URI` field does not exist, implementations should check for the presence of `Domain` field. Nothing happens, if neither of the fields exist. Implementations should be prepared to handle HTTP redirections (e.g., using HTTP responses 301, 302, 307 and 308) from the URI.

### B.1. TXT Record Format

```
xrpl-nft-data-token-info-v1 IN TXT "https://host.example.com/api/token-info/{:NFTokenID:}"
```

Replace the string `{:NFTokenID:}` with the requested tokens' **`NFTokenID`**, as a 64 byte hex string when attempting to query information.

Implementations should check for the presence of `TXT` records and use those query strings, if present. If no string is present, attempt to use the default URL. Assuming the domain was **example.com**, the default URL this proposal recommends would be:

`https://example.com/.well-known/xrpl-nft/{:nft_id:}`

## Appendix C: The Reserve in Practice

The incremental reserve is set by fee voting. The table below shows what the _effective_ reserve per token is, if a given page contains 1, 8, 16 and 32 NFTs (the maximum per page), for three example values of the incremental reserve:

| Incremental Reserve |  1 NFT  |  8 NFTs   |  16 NFTs   |   32 NFTs   |
| :-----------------: | :-----: | :-------: | :--------: | :---------: |
|        5 XRP        |  5 XRP  | 0.625 XRP | 0.3125 XRP | 0.15625 XRP |
|        2 XRP        |  2 XRP  | 0.25 XRP  | 0.125 XRP  | 0.0625 XRP  |
|       0.2 XRP       | 0.2 XRP | 0.025 XRP | 0.0125 XRP | 0.00625 XRP |

## Appendix D: `NFTokenPage` Operations

### D.1. How do `NFTokenPage` objects work?

The page within which an **`NFToken`** entry is stored is formed as described in [Object Identifier](#311-object-identifier). This is needed to find the correct starting point in the doubly linked list of **`NFTokenPage`** objects if that list is large. This is because it is inefficient to have to traverse the list from the beginning if an account holds thousands of **`NFToken`** objects in hundreds of **`NFTokenPage`** objects.

### D.2. Searching an `NFToken` object

To search for a specific **`NFToken`**, the first step is to locate the **`NFTokenPage`**, if any, that should contain that **`NFToken`**. For that do the following:

Compute the **`NFTokenPageID`** using the account of the owner and the **`NFTokenID`** of the token, as described above. Then search for the first ledger entry whose identifier is strictly greater than that value and less than or equal to the last page ID of the owner (the 160-bit account followed by 96 bits of 1). If that entry does not exist, or the **`NFToken`** is not in it, the **`NFToken`** is not held by the given account.

### D.3. Adding an `NFToken` object

An **`NFToken`** object can be added by using the same approach to find the **`NFTokenPage`** it should be in and adding it to that page. If no page is found, a new page is created with the last page ID of the owner. If the page already holds 32 **`NFToken`** objects, it is split in two:

1. The split point is the middle of the page. If tokens with the same low 96 bits are on both sides of the split point, the split point moves up until the first token with different low 96 bits. If it reaches the end of the page, the split point moves to the first token with the same low 96 bits as the token before the middle.
2. If all 32 tokens have the same low 96 bits, the split point of step 1 is the start of the page. Then:
   - If the new token also has these low 96 bits, the transaction fails (`tecNO_SUITABLE_NFTOKEN_PAGE`).
   - If the low 96 bits of the new token are greater, the split point moves to the end of the page.
   - If the low 96 bits of the new token are smaller, the split point stays at the start of the page.
3. The tokens below the split point move to a new page, which is linked before the old page. In both cases of step 2, one page holds the 32 tokens and the other page holds only the new token. The ID of the new page is described in [Object Identifier](#311-object-identifier). The owner count of the owner increases by one.
4. The new token is added to the page that it belongs in.

### D.4. Removing an `NFToken` object

An **`NFToken`** can be removed by using the same approach. Then:

1. If the page is not empty, it is merged with the previous page if the two pages together hold 32 or fewer tokens, and then with the next page under the same condition. In each merge, the tokens move to the page with the higher ID, the page with the lower ID is deleted, and the owner count decreases by one.
2. If the page is empty, it is deleted, the previous and next pages are linked to each other, and the owner count decreases by one. Then, if the previous and next pages together hold 32 or fewer tokens, they are merged, and the owner count decreases by one more. With `fixNFTokenPageLinks`, the last page of the owner is not deleted, see [XLS-20.4](./20.4-fix-nftoken-page-links/README.md).
