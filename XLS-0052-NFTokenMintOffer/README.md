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
  updated: 2026-12-04
</pre>

# NFTokenMintOffer

## 1. Abstract

This proposal extends the minting capabilities of NFToken (XLS-20).

The `NFTokenMintOffer` amendment extends the existing `NFTokenMint` transaction to allow an **NFToken Sell Offer** to be created at the same time as the NFToken is minted.

The amendment also changes one check that `NFTokenMint` and `NFTokenCreateOffer` share: the issuer of an NFT does not need a trust line to receive a transfer fee in its own IOU.

## 2. Motivation

NFToken are not only held by the issuer, but are often distributed or sold by the issuer to others.

XRPL NFToken requires two transactions (`NFTokenMint` and `NFTokenCreateOffer`) to be sent by the issuer before the NFToken can be minted and distributed (or sold).

NFTokenMintOffer is expected to significantly improve the experience of NFT projects and users.

### 2.1. Amendments

- `NFTokenMintOffer`: the base amendment. It enables the behavior in this specification.
- `fixEnforceNFTokenTrustlineV2`, as described in [XLS-52.1](./52.1-fix-enforce-nftoken-trustline-v2/README.md):
  - `NFTokenMint` with an offer checks that `Account` is authorized to hold the IOU of the `Amount`.
- `fixCleanup3_4_0`, as described in [XLS-52.2](./52.2-fix-cleanup-3_4_0/README.md):
  - rejects the currency code `XRP` for an IOU `Amount`, and exempts `Account` from its own freeze check when it is the issuer of the `Amount`.
- `fixCleanup3_5_0`, as described in [XLS-52.3](./52.3-fix-cleanup-3_5_0/README.md):
  - the authorization check of `fixEnforceNFTokenTrustlineV2` also checks the two pool assets when the `Amount` is an AMM LP token.
- `fixDirectoryLimit`, as described in [XLS-52.4](./52.4-fix-directory-limit/README.md):
  - removes the limit of 262,144 pages on the owner directory and on the sell offer directory.
- `fixPreviousTxnID`, as described in [XLS-52.5](./52.5-fix-previous-txn-id/README.md):
  - adds `PreviousTxnID` and `PreviousTxnLgrSeq` to the sell offer directory of the new NFT.

The flags of the new NFT come from the `Flags` of the transaction. The flags that `NFTokenMint` accepts depend on `fixRemoveNFTokenAutoTrustLine` and `DynamicNFT`, see [XLS-20](../XLS-0020-non-fungible-tokens/README.md). This specification does not change them.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

#### 3.1.1. Fields

Add 3 new fields to the `NFTokenMint` transaction.

| Field Name  | Required | JSON Type       | Internal Type | Default Value | Description                                                                                                                                                                                                            |
| ----------- | -------- | --------------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Amount      | No       | Currency Amount | AMOUNT        | N/A           | The amount that the sell offer asks for the new NFT. XRP or an IOU. If present, the transaction creates a sell offer. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction. |
| Destination | No       | string          | ACCOUNT       | N/A           | The only account that can accept the sell offer. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction.                                                                      |
| Expiration  | No       | number          | UINT32        | N/A           | The time after which the sell offer is no longer active, in seconds since the Ripple Epoch. Has the same meaning as the field of the same name used in the `NFTokenCreateOffer` transaction.                           |

If the `Amount` field (and the other 2 fields) are not specified, `NFTokenMint` transaction behaves exactly like a previous `NFTokenMint` transaction.

A transaction with an MPT `Amount` fails the local checks of the server ("Amount can not be MPT.") and is not applied.

#### 3.1.2. Transaction Fee

The fee for this transaction does not change. It uses the standard transaction fee.

#### 3.1.3. Failure Conditions

These checks are in addition to the `NFTokenMint` checks of [XLS-20](../XLS-0020-non-fungible-tokens/README.md). They run in this order.

##### 3.1.3.1. Data Verification

1. One or more of `Amount`, `Destination` and `Expiration` is present, and the `NFTokenMintOffer` amendment is not enabled. (`temDISABLED`)

The checks below run after the XLS-20 `TransferFee`, `Issuer` and `URI` checks, and only if one or more of `Amount`, `Destination` and `Expiration` is present:

2. One or both of `Destination` and `Expiration` fields are specified, but the `Amount` field is not. (`temMALFORMED`)
3. The `Amount` is negative. (`temBAD_AMOUNT`)
4. The `Amount` is an IOU, and the transaction has the `tfOnlyXRP` flag. (`temBAD_AMOUNT`)
5. The `Amount` is an IOU, and it is zero. (`temBAD_AMOUNT`)
6. The `Expiration` field is present and is 0. (`temBAD_EXPIRATION`)
7. The `Destination` field is present and is the same as `Account`. (`temMALFORMED`)

An `Amount` of zero XRP is valid. The NFT is then offered for free.

With `fixCleanup3_4_0`, another check applies, see [XLS-52.2](./52.2-fix-cleanup-3_4_0/README.md).

##### 3.1.3.2. Protocol-Level Failures

The checks below run after the XLS-20 `Issuer` checks, and only if `Amount` is present. The issuer of the NFT is `Issuer` if it is present, and `Account` if not.

1. The `Expiration` time has passed: the close time of the parent ledger is greater than or equal to `Expiration`. (`tecEXPIRED`)
2. The `TransferFee` is not zero, the transaction does not have the `tfTrustLine` flag, the `Amount` is an IOU, the issuer of the NFT is not the issuer of the `Amount`, and the issuer of the NFT has no trust line for the `Amount`. (`tecNO_LINE`)
3. The `TransferFee` is not zero, the transaction does not have the `tfTrustLine` flag, the `Amount` is an IOU, and the `Amount` is frozen for the issuer of the NFT: the issuer of the `Amount` has `lsfGlobalFreeze`, or it has frozen the trust line of the issuer of the NFT. (`tecFROZEN`)
4. The `Amount` is an IOU, and it is frozen for `Account`: the issuer of the `Amount` has `lsfGlobalFreeze`, or it has frozen the trust line of `Account`. (`tecFROZEN`)
5. The `Destination` account does not exist. (`tecNO_DST`)
6. The `Destination` account has `lsfDisallowIncomingNFTokenOffer`. (`tecNO_PERMISSION`)

The transaction does not check that `Account` holds the `Amount`, because the offer is a sell offer.

With `fixEnforceNFTokenTrustlineV2`, `fixCleanup3_4_0` and `fixCleanup3_5_0`, more checks apply, see [XLS-52.1](./52.1-fix-enforce-nftoken-trustline-v2/README.md), [XLS-52.2](./52.2-fix-cleanup-3_4_0/README.md) and [XLS-52.3](./52.3-fix-cleanup-3_5_0/README.md).

These checks run when the transaction is applied, after the NFT is added to its page:

7. The XRP balance of `Account` before the fee is less than the reserve for its owner count plus one. The owner count includes a new `NFTokenPage`, if the mint created one. (`tecINSUFFICIENT_RESERVE`)
8. The owner directory of `Account`, or the sell offer directory of the new NFT, cannot take another page. Before `fixDirectoryLimit`, a directory has at most 262,144 pages, see [XLS-52.4](./52.4-fix-directory-limit/README.md). (`tecDIR_FULL`)

#### 3.1.4. State Changes

**On Success (`tesSUCCESS`):**

1. In an extended `NFTokenMint` transaction, an `NFTokenOffer` is created when `Amount` field is specified.
2. Since NFToken issuers can only create a sell offer for their NFToken, the `NFTokenOffer` created in an `NFTokenMint` transaction always has the `lsfSellNFToken` flag. Its `Owner` is `Account`, which owns the new NFT. Its `NFTokenID` is the ID of the new NFT. It has the `Amount` of the transaction, and the `Destination` and `Expiration` of the transaction if they are present.
3. The ID of the offer is computed from `Account` and the `Sequence` (or `TicketSequence`) of the transaction, as for `NFTokenCreateOffer`.
4. The offer is added to the owner directory of `Account` and to the sell offer directory of the new NFT. The transaction creates the sell offer directory.
5. The owner count of `Account` increases by one for the offer, and by one more if the mint created an `NFTokenPage`. The `NFTokenPage` and `NFTokenOffer` reserves do not change, but an `NFTokenMint` transaction can add up to 2 owner reserves (NFTokenPage, NFTokenOffer).

#### 3.1.5. Example JSON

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
  "Expiration": 820000000
}
```

This transaction mints a transferable NFT and creates a sell offer for 1 XRP that only `rNCFjv8Ek5oDrNiMJ3pw6eLLFtMjZLJnf2` can accept.

### 3.2. Transaction: `NFTokenCreateOffer`

#### 3.2.1. Fields

No fields are added or removed.

#### 3.2.2. Failure Conditions

##### 3.2.2.1. Protocol-Level Failures

This changes the `tecNO_LINE` check of `NFTokenCreateOffer` in [XLS-20](../XLS-0020-non-fungible-tokens/README.md). With `NFTokenMintOffer`, the check does not apply when the issuer of the NFT is the issuer of the `Amount`:

1. The NFT has a non-zero transfer fee and does not have `lsfTrustLine`, the `Amount` is an IOU, the issuer of the NFT is not the issuer of the `Amount`, and the issuer of the NFT has no trust line for the `Amount`. (`tecNO_LINE`)

Without the amendment, the check applies also when the issuer of the NFT is the issuer of the `Amount`. The `NFTokenMint` check 2 in [§3.1.3.2](#3132-protocol-level-failures) uses the same rule.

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

`NFTokenMint` and `NFTokenCreateOffer` use the same offer checks and the same offer creation, so that a mint with an offer gives the same result as a mint followed by `NFTokenCreateOffer`. The offer is always a sell offer, because the minter owns the new NFT.

An account cannot have a trust line for its own IOU. Thus the issuer of an NFT that is also the issuer of the `Amount` does not need a trust line to receive the transfer fee.

## 5. Security Considerations

The offer that `NFTokenMint` creates passes the same freeze, destination and reserve checks as an offer from `NFTokenCreateOffer`. If one check fails, the transaction fails, and the NFT is not minted.

The reserve check counts the new `NFTokenPage` and the new offer, so a mint with an offer cannot take `Account` below its reserve.
