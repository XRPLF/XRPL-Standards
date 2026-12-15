<pre>
  xls: 52
  title: NFTokenMintOffer
  description: Extension to NFTokenMint transaction to allow NFToken Sell Offer creation at the same time as minting
  implementation: https://github.com/XRPLF/rippled/pull/4845
  author: tequ (@tequdev)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/147
  requires: XLS-20
  created: 2023-11-21
  updated: 2026-12-07
</pre>

# NFTokenMintOffer

## 1. Abstract

This proposal extends the minting capabilities of NFToken ([XLS-20](../XLS-0020-non-fungible-tokens/README.md)).

The `NFTokenMintOffer` amendment extends the existing `NFTokenMint` transaction to allow an **NFToken Sell Offer** to be created at the same time as the NFToken is minted.

The amendment also changes one check that `NFTokenMint` and `NFTokenCreateOffer` share: the issuer of an NFT does not need a trust line to receive a transfer fee in its own IOU.

## 2. Motivation

NFToken are not only held by the issuer, but are often distributed or sold by the issuer to others.

XRPL NFToken requires two transactions (`NFTokenMint` and `NFTokenCreateOffer`) to be sent by the issuer before the NFToken can be minted and distributed (or sold).

NFTokenMintOffer is expected to significantly improve the experience of NFT projects and users.

### 2.1. Amendments

- `NFTokenMintOffer`: the base amendment. It enables the behavior in this specification. [XLS-20.5](../XLS-0020-non-fungible-tokens/20.5-nftoken-mint-offer/README.md) lists the XLS-20 sections that it changes.
- `fixPreviousTxnID`, as described in [XLS-52.1](./52.1-fix-previous-txn-id/README.md):
  - adds `PreviousTxnID` and `PreviousTxnLgrSeq` to each `DirectoryNode` page that the transaction creates or modifies, including the pages of the owner directory of `Account` and of the sell offer directory of the new NFT.
- `fixEnforceNFTokenTrustlineV2`, as described in [XLS-52.2](./52.2-fix-enforce-nftoken-trustline-v2/README.md):
  - `NFTokenMint` with an offer checks that `Account` is authorized to hold the IOU of the `Amount`.
- `fixCleanup3_4_0`, as described in [XLS-52.3](./52.3-fix-cleanup-3_4_0/README.md):
  - rejects an IOU `Amount` with the reserved currency code `0000000000000000000000005852500000000000` (the standard-format encoding of `XRP`; the JSON currency `"XRP"` means native XRP and is not this code), and exempts `Account` from its own freeze check when it is the issuer of the `Amount`.
- `fixCleanup3_5_0`, as described in [XLS-52.4](./52.4-fix-cleanup-3_5_0/README.md):
  - the authorization check of `fixEnforceNFTokenTrustlineV2` also checks the two pool assets when the `Amount` is an AMM LP token.

The flags of the new NFT come from the `Flags` of the transaction. The flags that `NFTokenMint` accepts depend on `fixRemoveNFTokenAutoTrustLine` and `DynamicNFT`, see [XLS-20 §3.4.2](../XLS-0020-non-fungible-tokens/README.md#342-flags). This specification does not change them.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

Delegation, `Batch` and sponsorship rules for `NFTokenMint` do not change, see [XLS-20 §3](../XLS-0020-non-fungible-tokens/README.md#3-specification).

#### 3.1.1. Fields

Add 3 new fields to the `NFTokenMint` transaction.

| Field Name  | Required    | JSON Type       | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                      |
| ----------- | ----------- | --------------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Amount      | Conditional | Currency Amount | AMOUNT        | N/A           | The amount that the sell offer asks for the new NFT. XRP or an IOU. Required if `Destination` or `Expiration` is present, optional otherwise. If present, the transaction creates a sell offer. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction. |
| Destination | No          | string          | ACCOUNT       | N/A           | The only account that can accept the sell offer. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction.                                                                                                                                                |
| Expiration  | No          | number          | UINT32        | N/A           | The time after which the sell offer is no longer active, in seconds since the Ripple Epoch. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction.                                                                                                     |

If the `Amount` field (and the other 2 fields) are not specified, `NFTokenMint` transaction behaves exactly like a previous `NFTokenMint` transaction.

The `Amount` cannot be an MPT. A transaction with an MPT `Amount` fails the local checks of the server ("Amount can not be MPT.") and is not applied.

#### 3.1.2. Transaction Fee

The fee for this transaction does not change. It uses the standard transaction fee.

#### 3.1.3. Failure Conditions

These checks are in addition to the `NFTokenMint` checks of [XLS-20 §3.4.4](../XLS-0020-non-fungible-tokens/README.md#344-failure-conditions). They run in this order.

##### 3.1.3.1. Data Verification

1. One or more of `Amount`, `Destination` and `Expiration` is present, and the `NFTokenMintOffer` amendment is not enabled. This check runs before the flag check of [XLS-20 §3.4.4.1](../XLS-0020-non-fungible-tokens/README.md#3441-data-verification). (`temDISABLED`)

The checks below run after the `TransferFee`, `Issuer` and `URI` checks of [XLS-20 §3.4.4.1](../XLS-0020-non-fungible-tokens/README.md#3441-data-verification), and only if one or more of `Amount`, `Destination` and `Expiration` is present:

2. One or both of `Destination` and `Expiration` fields are specified, but the `Amount` field is not. (`temMALFORMED`)
3. The `Amount` is negative. (`temBAD_AMOUNT`)
4. The `Amount` is an IOU, and the transaction has the `tfOnlyXRP` flag. (`temBAD_AMOUNT`)
5. The `Amount` is an IOU, and it is zero. (`temBAD_AMOUNT`)
6. The `Expiration` field is present and is 0. (`temBAD_EXPIRATION`)
7. The `Destination` field is present and is the same as `Account`. (`temMALFORMED`)

An `Amount` of zero XRP is valid. The NFT is then offered for free.

With `fixCleanup3_4_0`, another check applies, see [XLS-52.3](./52.3-fix-cleanup-3_4_0/README.md).

##### 3.1.3.2. Protocol-Level Failures

The checks below run after the `Issuer` checks ([XLS-20 §3.4.4.2](../XLS-0020-non-fungible-tokens/README.md#3442-protocol-level-failures) checks 1 and 2), and only if `Amount` is present. The issuer of the NFT is `Issuer` if it is present, and `Account` if not.

1. The `Expiration` time has passed: the close time of the parent ledger is greater than or equal to `Expiration`. (`tecEXPIRED`)
2. The `TransferFee` is not zero, the transaction does not have the `tfTrustLine` flag, the `Amount` is an IOU, and the issuer of the NFT does not exist. This check cannot fail, because the `Issuer` checks of [XLS-20 §3.4.4.2](../XLS-0020-non-fungible-tokens/README.md#3442-protocol-level-failures) already passed. (`tecNO_ISSUER`)
3. The `TransferFee` is not zero, the transaction does not have the `tfTrustLine` flag, the `Amount` is an IOU, the issuer of the NFT is not the issuer of the `Amount`, and the issuer of the NFT has no trust line for the `Amount`. (`tecNO_LINE`)
4. The `TransferFee` is not zero, the transaction does not have the `tfTrustLine` flag, the `Amount` is an IOU, and the `Amount` is frozen for the issuer of the NFT: the issuer of the `Amount` has `lsfGlobalFreeze`, or it has frozen the trust line of the issuer of the NFT. (`tecFROZEN`)
5. `Account` is not the issuer of the NFT, `Account` is not the `NFTokenMinter` of the issuer, and the transaction does not have the `tfTransferable` flag. This check cannot fail, because the `Issuer` checks of [XLS-20 §3.4.4.2](../XLS-0020-non-fungible-tokens/README.md#3442-protocol-level-failures) already passed. (`tefNFTOKEN_IS_NOT_TRANSFERABLE`)
6. The `Amount` is an IOU, and it is frozen for `Account`: the issuer of the `Amount` has `lsfGlobalFreeze`, or it has frozen the trust line of `Account`. (`tecFROZEN`)
7. `Destination` is present and the `Destination` account does not exist. (`tecNO_DST`)
8. `Destination` is present and the `Destination` account has `lsfDisallowIncomingNFTokenOffer`. (`tecNO_PERMISSION`)

The transaction does not check that `Account` holds the `Amount`, because the offer is a sell offer.

With `fixEnforceNFTokenTrustlineV2`, `fixCleanup3_4_0` and `fixCleanup3_5_0`, more checks apply, see [XLS-52.2](./52.2-fix-enforce-nftoken-trustline-v2/README.md), [XLS-52.3](./52.3-fix-cleanup-3_4_0/README.md) and [XLS-52.4](./52.4-fix-cleanup-3_5_0/README.md).

These checks run when the transaction is applied, after the NFT is added to its page (checks 3 and 4 of [XLS-20 §3.4.4.2](../XLS-0020-non-fungible-tokens/README.md#3442-protocol-level-failures) run before them):

9. The XRP balance of `Account` before the fee is less than the account reserve of `Account` plus one owner reserve increment for the offer. The account reserve counts a new `NFTokenPage`, if the mint created one. With `Sponsor`, the account reserve uses the rules of [XLS-68 §3.4.5](../XLS-0068-sponsored-fees-and-reserves/README.md#345-account-reserve-calculation). (`tecINSUFFICIENT_RESERVE`)
10. The owner directory of `Account`, or the sell offer directory of the new NFT, cannot take another entry. (`tecDIR_FULL`)

The XLS-20 reserve check ([XLS-20 §3.4.4.2](../XLS-0020-non-fungible-tokens/README.md#3442-protocol-level-failures) check 5) runs after these checks. When the mint creates an offer, check 9 already covers it.

#### 3.1.4. State Changes

**On Success (`tesSUCCESS`):**

1. In an extended `NFTokenMint` transaction, an `NFTokenOffer` is created when `Amount` field is specified.
2. Since NFToken issuers can only create a sell offer for their NFToken, the `NFTokenOffer` created in an `NFTokenMint` transaction always has the `lsfSellNFToken` flag. Its `Owner` is `Account`, which owns the new NFT. Its `NFTokenID` is the ID of the new NFT. It has the `Amount` of the transaction, and the `Destination` and `Expiration` of the transaction if they are present.
3. The ID of the offer is computed from `Account` and the `Sequence` (or `TicketSequence`) of the transaction, as for `NFTokenCreateOffer`.
4. The offer is added to the owner directory of `Account` and to the sell offer directory of the new NFT. The transaction creates the sell offer directory. The `Flags` of the sell offer directory is `lsfNFTokenSellOffers` (`0x00000002`), and its `NFTokenID` is the ID of the new NFT. The `OwnerNode` and `NFTokenOfferNode` fields of the offer hold the directory pages.
5. If the transaction creates an offer, the owner count of `Account` increases by one for the offer. If the mint creates an `NFTokenPage`, the owner count increases by one more. The `NFTokenPage` and `NFTokenOffer` reserves do not change, but an `NFTokenMint` transaction can add up to 2 owner reserves (NFTokenPage, NFTokenOffer).

#### 3.1.5. Metadata Fields

With an `Amount`, the JSON metadata of a successful transaction has the synthetic `offer_id` field: the ID of the new `NFTokenOffer`. It is not in the binary metadata. See [XLS-20 §3.4.6](../XLS-0020-non-fungible-tokens/README.md#346-metadata-fields).

#### 3.1.6. Invariants

No invariant checker tests the offer that `NFTokenMint` creates. The transactor checks above enforce the rules in this specification. The `NFTokenCountTracking` invariant checker of [XLS-20 §3.1.6](../XLS-0020-non-fungible-tokens/README.md#316-invariants) applies to every `NFTokenMint`, with or without an offer: if one offer check fails, the transaction fails with a `tec` code, and the sum of `MintedNFTokens` does not change. The `ValidNFTokenPage` invariant checker of the same section applies to the page that holds the new NFT. The general `ValidAmounts` invariant checker tests the `Amount` of the new offer, as for every ledger entry: an XRP or MPT amount that is not canonical fails the transaction with `fixCleanup3_2_0`, and only logs an error before it.

#### 3.1.7. Example JSON

```json
{
  "TransactionType": "NFTokenMint",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "NFTokenTaxon": 0,
  "TransferFee": 314,
  "Flags": 8,
  "Fee": "10",
  "Amount": "1000000",
  "Destination": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
  "Expiration": 915235200
}
```

This transaction mints a transferable NFT and creates a sell offer for 1 XRP that only `rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2` can accept. The offer expires at 2029-01-01T00:00:00Z (`915235200`).

### 3.2. Transaction: `NFTokenCreateOffer`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Failure Conditions

##### 3.2.2.1. Protocol-Level Failures

This changes check 4 of `NFTokenCreateOffer` in [XLS-20 §3.6.4.2](../XLS-0020-non-fungible-tokens/README.md#3642-protocol-level-failures). With `NFTokenMintOffer`, the check does not apply when the issuer of the NFT is the issuer of the `Amount`:

1. The NFT has a non-zero transfer fee and does not have `lsfTrustLine`, the `Amount` is an IOU, the issuer of the NFT is not the issuer of the `Amount`, and the issuer of the NFT has no trust line for the `Amount`. (`tecNO_LINE`)

Without the amendment, the check applies also when the issuer of the NFT is the issuer of the `Amount`. The `NFTokenMint` check 3 in [§3.1.3.2](#3132-protocol-level-failures) uses the same rule.

#### 3.2.3. State Changes

The state changes of `NFTokenCreateOffer` do not change.

#### 3.2.4. Example JSON

```json
{
  "TransactionType": "NFTokenCreateOffer",
  "Account": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "NFTokenID": "0009013A95F14B0E44F78A264E41713C64B5F89242540EE2BC8B858E00000D65",
  "Amount": {
    "currency": "USD",
    "issuer": "rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2",
    "value": "100"
  },
  "Flags": 1,
  "Fee": "10"
}
```

With `NFTokenMintOffer`, this sell offer passes the `tecNO_LINE` check if `rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2` is the issuer of the NFT, even though it has no trust line for its own `USD`.

## 4. Rationale

`NFTokenMint` and `NFTokenCreateOffer` use the same offer checks and create the same offer as a mint followed by `NFTokenCreateOffer`. In the combined form, a failed offer check also stops the mint. The offer is always a sell offer, because the minter owns the new NFT.

An account cannot have a trust line for its own IOU. Thus the issuer of an NFT that is also the issuer of the `Amount` does not need a trust line to receive the transfer fee.

## 5. Security Considerations

The offer that `NFTokenMint` creates passes the same freeze, destination and reserve checks as an offer from `NFTokenCreateOffer`. If one check fails, the transaction fails, and the NFT is not minted.

The reserve check counts the new `NFTokenPage` and the new offer, so a mint with an offer cannot take `Account` below its reserve, except by the transaction fee. The check uses the balance before the fee.
