<pre>
  xls: 82
  title: MPT Integration into DEX
  description: Adds Multi-Purpose Token (MPT) support for XRPL DEX
  implementation: https://github.com/XRPLF/rippled/pull/5285
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/231
  requires: XLS-33, XLS-30
  created: 2024-09-19
  updated: 2026-12-18
</pre>

# MPT Integration into DEX

## 1. Abstract

This proposal introduces a new amendment `MPTokensV2` as an extension to [XLS-33 Multi-Purpose Tokens](../XLS-0033-multi-purpose-tokens/README.md). `MPTokensV2` amendment enables Multi-purpose token (MPT) support on the XRPL DEX, including offers, cross-currency payments, checks, and AMM.

## 2. Specification

### 2.1. Overview

The integration of Multi-Purpose Tokens (MPT) into the XRP Ledger Decentralized Exchange (DEX) focuses on extending the functional reach of existing trading mechanisms without introducing new on-ledger objects or modifying core state structures. By leveraging the existing ledger primitives, this update enables standard DEX transactions to natively support MPTs as a valid asset class. This specification outlines the necessary schema updates for transaction requests and provides comprehensive JSON examples to illustrate the interoperability between MPTs, XRP, and standard IOUs. Furthermore, this document details the expanded set of failure scenarios and transaction result codes specific to MPT trading, ensuring robust error handling for cross-asset liquidity paths and order-matching logic. For a comprehensive description of all transactions refer to [XRPL documentation](https://xrpl.org/docs/references/protocol/transactions)

Current transactions, which interact with XRPL DEX are:

- `AMMCreate`: Create a new Automated Market Maker (AMM) instance for trading a pair of assets (fungible tokens or XRP).
- `AMMDeposit`: Deposit funds into an AMM instance and receive the AMM's liquidity provider tokens (LP Tokens) in exchange.
- `AMMWithdraw`: Withdraw assets from an AMM instance by returning the AMM's liquidity provider tokens (LP Tokens).
- `AMMClawback`: Enable token issuers to claw back tokens from wallets that have deposited into AMM pools.
- `AMMDelete`: Delete an empty AMM instance that could not be fully deleted automatically.
- `CheckCreate`: Create a Check object in the ledger, which is a deferred payment that can be cashed by its intended destination.
- `CheckCash`: Attempts to redeem a Check object in the ledger to receive up to the amount authorized by the corresponding CheckCreate transaction.
- `OfferCreate`: An OfferCreate transaction places an Offer in the decentralized exchange.
- `Payment`: A Payment transaction represents a transfer of value from one account to another.

MPT supports all of the above transactions. MPT can be combined with IOU and XRP tokens in the transactions. For instance, a Payment could be a cross-token payment from MPT token to IOU token; AMM can be created for XRP and MPT token-pair; an order book offer can be created to buy some MPT token and to sell another MPT token. MPT doesn't modify the transactions fields, flags, and functionality. However, the JSON of the MPT amount field differs from the JSON of the IOU amount field. Instead of `currency` and `issuer`, MPT is identified by `mpt_issuance_id`. MPT amount `value` is INT or UINT, which must be less or equal to $2^{63} - 1$. Below are the examples of JSON MPT amount and JSON MPT asset:

```json
{
  "Amount": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "110"
  },
  "Asset": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308"
  }
}
```

Any transaction with MPT `Amount` or `Asset` have to use JSON format as described above. For any transaction, which uses MPT token, the token has to be created first by an issuer with `MPTokenIssuanceCreate` transaction and in most cases, except for `AMMCreate`, `AMMWithdraw`, `AMMClawback`, `CheckCash`, and `OfferCreate`, the token has to be authorized by the holder account with `MPTokenAuthorize` transaction as described in [XLS-33 §3.7](../XLS-0033-multi-purpose-tokens/README.md#37-transaction-mptokenauthorize). `MPTokenAuthorize` creates `MPToken` object, owned by a holder account. In addition, `MPTokenIssuanceCreate` must have the following flags set:

- `lsfMPTCanTrade`, in order for individual holders to trade their balances using the XRP Ledger DEX or AMM.
- `lsfMPTCanTransfer`, in order for the tokens held by non-issuers to be transferred to other accounts.

These rules apply to all of the AMM transactions:

- `AMMBid` and `AMMVote` also accept an MPT in `Asset` or `Asset2`. If `featureMPTokensV2` is not enabled, an `AMMBid` or `AMMVote` with an MPT in `Asset` or `Asset2` fails with `temDISABLED`.
- In `AMMCreate`, `AMMDeposit`, `AMMWithdraw`, `AMMBid`, and `AMMVote`, an MPT in an asset or amount field whose `mpt_issuance_id` has a zero issuer account fails with `temBAD_MPT`.
- The AMM account holds each MPT pool asset in an `MPToken`. The `OwnerCount` of the AMM account does not change for it. When the AMM is deleted, its `MPToken` entries are deleted after all of its trust lines.
- If a pool asset is an MPT without `lsfMPTCanTransfer`, the LP token cannot move between two accounts that are not the issuer of that MPT. The payment engine does not use such an LP token, and the LP token balance that an account can spend is zero.

#### 2.1.1. Amendments

This specification describes the `MPTokensV2` amendment. The changes that the amendment makes to other specifications are in [XLS-33.9](../XLS-0033-multi-purpose-tokens/33.9-mptokens-v2/README.md) and [XLS-65.8](../XLS-0065-single-asset-vault/65.8-mptokens-v2/README.md).

These later amendments change the behavior in this specification:

- `fixAMMv1_2`, as described in [XLS-82.1](./82.1-fix-amm-v1_2/README.md):
  - `AMMWithdraw` checks the reserve for an `MPToken` that the withdrawal must create.
- `fixCleanup3_2_0`, as described in [XLS-82.2](./82.2-fix-cleanup-3_2_0/README.md):
  - `CheckCash` fails with `tefBAD_LEDGER` if the `SendMax` of the `Check` is not a valid MPT amount.
- `fixCleanup3_5_0`, as described in [XLS-82.3](./82.3-fix-cleanup-3_5_0/README.md):
  - the AMM account may own the `MPToken` of each MPT pool asset; an account must be authorized for each MPT pool asset to bid with, buy, or get the LP token.

Other amendments change behavior that this document uses, but their own specifications hold the rules:

- `SingleAssetVault` ([XLS-65 §3.1.10](../XLS-0065-single-asset-vault/README.md#3110-vault-shares)) and `fixCleanup3_2_0` ([XLS-65.2 §3.2.2](../XLS-0065-single-asset-vault/65.2-fix-cleanup-3_2_0/README.md#322-share-transferability-and-tradability)): a vault share inherits the freeze, transfer, and trade checks of the vault's asset.
- `AMMClawback` ([XLS-73 §3.3](../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback)): the issuer of an MPT pool asset can claw it back from the AMM.
- `fixCleanup3_4_0` ([XLS-33.7 §3.1.3](../XLS-0033-multi-purpose-tokens/33.7-fix-cleanup-3_4_0/README.md#313-invariants)): the MPT invariants fail the transaction on a violation.

### 2.2. Transaction: `AMMCreate`

Any token or both tokens in `AMMCreate` transaction can be MPT. I.e., in addition to the current combination of XRP/IOU and IOU/IOU token pair, `AMMCreate` can have XRP/MPT, IOU/MPT, and MPT/MPT token pair. Each MPT in the pair is identified by `mpt_issuance_id`. If both tokens are MPT then each token must have a unique `mpt_issuance_id`. In case of `AMMCreate` the token pair is identified by `Amount` and `Amount2`.

#### 2.2.1. Fields

We do not introduce new fields.

#### 2.2.2. Transaction Fee

The fee for this transaction does not change.

#### 2.2.3. Failure Conditions

We extend the `AMMCreate` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount` or `Amount2` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `Amount` or `Amount2` hold MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
2. `MPTokenIssuance` object doesn't exist, fail with `tecOBJECT_NOT_FOUND`.
3. `MPToken` object doesn't exist and AMM creator is not the issuer of MPT, fail with `tecNO_AUTH`.
4. `MPTLock` flag is set on `MPTokenIssuance`, fail for issuer and holder with `tecLOCKED`.
5. `MPTLock` flag is set on `MPToken`, fail for holder with `tecLOCKED`.
6. `MPTRequireAuth` flag is set and AMM creator is not authorized, fail with `tecNO_AUTH`.
7. `MPTCanTransfer` flag is not set and AMM creator is not the issuer of MPT, fail with `tecNO_AUTH`.
8. `MPTCanTrade` flag is not set, fail with `tecNO_PERMISSION`.
9. `Amount` or `Amount2` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_MPT`.
10. `SingleAssetVault`: the issuer of an MPT in `Amount` or `Amount2` is a _pseudo-account_ (the MPT is a vault share), fail with `tecWRONG_ASSET`.
11. Without `AMMClawback`: `lsfMPTCanClawback` flag is set, fail with `tecNO_PERMISSION`. With `AMMClawback`, this check does not apply.

#### 2.2.4. State Changes

On success `AMMCreate` creates and authorizes an `MPToken` object for each MPT token for the AMM pseudo-account.

#### 2.2.5. MPToken Ledger Object

`MPToken` object is created for each asset representing `MPToken` as follows:

| Field Name  | JSON Type | Internal Type | Description                                                              |
| ----------- | --------- | ------------- | ------------------------------------------------------------------------ |
| `Account`   | String    | ACCOUNTID     | _(Required)_ AMM Pseudo-account.                                         |
| `MPTAmount` | String    | UINT64        | _(Required)_ AMM pool amount.                                            |
| `Flags`     | String    | UINT32        | _(Required)_ `lsfMPTAMM`(0x00000004) and `lsfMPTAuthorized`(0x00000002). |

#### 2.2.6. Example JSON

```json
{
  "Account": "rffMEZLzDQPNU6VYbWNkgQBtMz6gCYnMAG",
  "Amount": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308",
    "value": "1000"
  },
  "Amount2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "1000"
  },
  "Fee": "2000000",
  "Flags": 0,
  "TradingFee": "0",
  "TransactionType": "AMMCreate"
}
```

### 2.3. Transaction: `AMMDeposit`

`AMMDeposit` is identified by `Asset` and `Asset2` with the token type corresponding to `Amount` and `Amount2` of `AMMCreate`. `Asset` and `Asset2` are `STIssue` type, which represents a token by `currency` and `issuer`. If `STIssue` type represents MPT then `mpt_issuance_id` must be used instead. `AMMDeposit` has optional fields `Amount` and `Amount2`, which if present must match the type of `Asset` and `Asset2` respectively.

#### 2.3.1. Fields

We do not introduce new fields.

#### 2.3.2. Transaction Fee

The fee for this transaction does not change.

#### 2.3.3. Failure Conditions

We extend the `AMMDeposit` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount` or `Amount2` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `Asset`, `Asset2`, `Amount`, or `Amount2` hold MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
2. `MPTokenIssuance` object doesn't exist, fail with `terNO_AMM`.
3. `MPToken` object doesn't exist and the account is not the issuer of MPT, fail with `tecNO_AUTH`.
4. `MPTLock` flag is set on `MPTokenIssuance`, fail for issuer and holder with `tecLOCKED`.
5. `MPTLock` flag is set on `MPToken`, fail for holder with `tecLOCKED`.
6. `MPTRequireAuth` flag is set and the account is not authorized, fail with `tecNO_AUTH`.
7. `MPTCanTransfer` flag is not set and the account is not the issuer of MPT, fail with `tecNO_AUTH`.
8. `MPTCanTrade` flag is not set, fail with `tecNO_PERMISSION`.
9. `Asset`, `Asset2`, `Amount`, or `Amount2` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_MPT`.

When `featureMPTokensV2` is enabled, the asset of `EPrice` is not checked against the asset of `Amount`. When it is not enabled, an `EPrice` in a different asset than `Amount` fails with `temBAD_AMM_TOKENS`.

#### 2.3.4. State Changes

We do not introduce new state changes.

#### 2.3.5. Example JSON

```json
{
  "Account": "rffMEZLzDQPNU6VYbWNkgQBtMz6gCYnMAG",
  "Amount": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "Amount2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "Asset": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Asset2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Fee": "10",
  "Flags": 524288,
  "TransactionType": "AMMDeposit"
}
```

### 2.4. Transaction: `AMMWithdraw`

`AMMWithdraw` is identified by `Asset` and `Asset2` with the token type corresponding to `Amount` and `Amount2` of `AMMCreate`. `Asset` and `Asset2` are `STIssue` type, which represents a token by `currency` and `issuer`. If `STIssue` type represents MPT then `mpt_issuance_id` must be used instead. `AMMWithdraw` has optional fields `Amount` and `Amount2`, which if present must match the type of `Asset` and `Asset2` respectively.

#### 2.4.1. Fields

We do not introduce new fields.

#### 2.4.2. Transaction Fee

The fee for this transaction does not change.

#### 2.4.3. Failure Conditions

We extend the `AMMWithdraw` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount` or `Amount2` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `Asset`, `Asset2`, `Amount`, or `Amount2` hold MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
2. `MPTokenIssuance` object doesn't exist, fail with `terNO_AMM`.
3. `MPTLock` flag is set on `MPTokenIssuance`, fail for issuer and holder with `tecLOCKED`. Can withdraw another asset.
4. `MPTLock` flag is set on `MPToken`, fail for holder with `tecLOCKED`. Can withdraw another asset.
5. `MPTRequireAuth` flag is set and the account is not authorized, fail with `tecNO_AUTH`. Can withdraw another asset.
6. `Asset`, `Asset2`, `Amount`, or `Amount2` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_MPT`.
7. After the withdrawal, a pool balance or the `LPTokenBalance` is zero and another one is not zero, fail with `tecAMM_BALANCE`. For a withdrawal of one asset, only the balance of that asset and the `LPTokenBalance` are compared.

#### 2.4.4. State Changes

On success `AMMWithdraw` creates and authorizes `MPToken` object if Liquidity Provider doesn't own `MPToken` object for a withdrawn token.

The new `MPToken` increases the `OwnerCount` of the Liquidity Provider by 1. The withdrawal creates the `MPToken`, and first checks the reserve for it, only with `fixAMMv1_2` ([XLS-82.1](./82.1-fix-amm-v1_2/README.md)).

#### 2.4.5. MPToken Ledger Object

`MPToken` object is created as follows:

| Field Name  | JSON Type | Internal Type | Description                              |
| ----------- | --------- | ------------- | ---------------------------------------- |
| `Account`   | String    | ACCOUNTID     | _(Required)_ Liquidity Provider account. |
| `MPTAmount` | String    | UINT64        | _(Required)_ Withdrawn amount.           |
| `Flags`     | String    | UINT32        | _(Required)_ 0.                          |

#### 2.4.6. Example JSON

```json
{
  "Account": "rffMEZLzDQPNU6VYbWNkgQBtMz6gCYnMAG",
  "Amount": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "Amount2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "Asset": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Asset2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Fee": "10",
  "Flags": 1048576,
  "TransactionType": "AMMWithdraw"
}
```

### 2.5. Transaction: `AMMDelete`

`AMMDelete` is identified by `Asset` and `Asset2` with the token type corresponding to `Amount` and `Amount2` of `AMMCreate`. `Asset` and `Asset2` are `STIssue` type, which represents a token by `currency` and `issuer`. If `STIssue` type represents MPT then `mpt_issuance_id` must be used instead.

#### 2.5.1. Fields

We do not introduce new fields.

#### 2.5.2. Transaction Fee

The fee for this transaction does not change.

#### 2.5.3. Failure Conditions

We extend the `AMMDelete` transaction with the following failure conditions:

- `Asset` or `Asset2` hold MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.

#### 2.5.4. State Changes

We do not introduce new state changes.

#### 2.5.5. Example JSON

```json
{
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Asset2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Fee": "10",
  "Flags": 0,
  "Sequence": 9,
  "TransactionType": "AMMDelete"
}
```

### 2.6. Transaction: `AMMClawback`

`AMMClawback` is identified by `Asset` and `Asset2` with the token type corresponding to `Amount` and `Amount2` of `AMMCreate`. `Asset` and `Asset2` are `STIssue` type, which represents a token by `currency` and `issuer`. If `STIssue` type represents MPT then `mpt_issuance_id` must be used instead. `AMMClawback` has optional field `Amount`, which if present must match the type of `Asset`.

#### 2.6.1. Fields

We do not introduce new fields.

#### 2.6.2. Transaction Fee

The fee for this transaction does not change.

#### 2.6.3. Failure Conditions

We extend the `AMMClawback` transaction with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount`:

1. `Asset`, `Asset2`, or `Amount` hold MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
2. `MPTokenIssuance` object doesn't exist, fail with `terNO_AMM`.
3. `lsfMPTCanClawback` flag is not set on `MPTokenIssuance`, fail with `tecNO_PERMISSION`.
4. `tfClawTwoAssets` is set, `Asset2` is an MPT, and `lsfMPTCanClawback` is not set on its `MPTokenIssuance`, fail with `tecNO_PERMISSION`.

For an MPT asset, the `lsfAllowTrustLineClawback` and `lsfNoFreeze` flags of the issuer's `AccountRoot` are not checked.

#### 2.6.4. State Changes

On success `AMMClawback` creates and authorizes `MPToken` object if Liquidity Provider doesn't own `MPToken` object for a clawbacked token.

The new `MPToken` increases the `OwnerCount` of the Liquidity Provider by 1. The clawback creates the `MPToken` only with `fixAMMv1_2` ([XLS-82.1](./82.1-fix-amm-v1_2/README.md)). With `fixCleanup3_4_0`, the clawback does not check the reserve for it.

`AMMClawback` does not check the authorization of the holder. If the other pool asset is an MPT of a different issuer and the holder has no `MPToken` for it, the new `MPToken` for that asset does not have `lsfMPTAuthorized`.

#### 2.6.5. MPToken Ledger Object

`MPToken` object is created as follows:

| Field Name  | JSON Type | Internal Type | Description                              |
| ----------- | --------- | ------------- | ---------------------------------------- |
| `Account`   | String    | ACCOUNTID     | _(Required)_ Liquidity Provider account. |
| `MPTAmount` | String    | UINT64        | _(Required)_ Clawbacked amount.          |
| `Flags`     | String    | UINT32        | _(Required)_ 0.                          |

#### 2.6.6. Example JSON

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Asset2": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308"
  },
  "Amount": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308",
    "value": "1000"
  },
  "Flags": 1
}
```

### 2.7. Transaction: `CheckCreate`

If `SendMax` field is MPT then it is identified by `mpt_issuance_id`.

#### 2.7.1. Fields

We do not introduce new fields.

#### 2.7.2. Transaction Fee

The fee for this transaction does not change.

#### 2.7.3. Failure Conditions

We extend the `CheckCreate` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `SendMax`; and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `SendMax` holds MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
2. `MPTokenIssuance` object doesn't exist, fail with `tecOBJECT_NOT_FOUND`.
3. `MPTLock` flag is set on `MPTokenIssuance`, fail for issuer and holder with `tecLOCKED`.
4. `MPTLock` flag is set on `MPToken`, fail for holder as source and destination with `tecLOCKED`.
5. `MPTCanTransfer` flag is not set and neither the source nor the destination is the issuer of MPT, fail with `tecNO_AUTH`.
6. `SendMax` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_CURRENCY`.

#### 2.7.4. State Changes

We do not introduce new state changes.

#### 2.7.5. Example JSON

```json
{
  "TransactionType": "CheckCreate",
  "Account": "rUn84CUYbNjRoTQ6mSW7BVJPSVJNLb1QLo",
  "Destination": "rfkE1aSy9G8Upk4JssnwBxhEv5p4mn2KTy",
  "SendMax": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "Expiration": 570113521,
  "InvoiceID": "6F1DFD1D0FE8A32E40E1F2C05CF1C15545BAB56B617F9C6C2D63A6B704BEF59B",
  "DestinationTag": 1,
  "Fee": "12"
}
```

### 2.8. Transaction: `CheckCash`

If `Amount` or `DeliverMin` fields are MPT then they are identified by `mpt_issuance_id`. `mpt_issuance_id` of `DeliverMin` and `Amount` must match.

#### 2.8.1. Fields

We do not introduce new fields.

#### 2.8.2. Transaction Fee

The fee for this transaction does not change.

#### 2.8.3. Failure Conditions

We extend the `CheckCash` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount` or `DeliverMin` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `MPTokenIssuance` object doesn't exist, fail with `tecOBJECT_NOT_FOUND`. A `Check` that doesn't exist fails with `tecNO_ENTRY`.
2. The source is not the issuer of MPT and has no `MPToken` object, fail with `tecPATH_PARTIAL`. A destination without an `MPToken` object does not fail, unless `MPTRequireAuth` is set (see items 5 and 9).
3. `MPTLock` flag is set on `MPTokenIssuance`, fail with `tecLOCKED` if the source is the issuer. Otherwise the source is a holder with no unlocked funds, and the transaction fails with `tecPATH_PARTIAL`.
4. `MPTLock` flag is set on `MPToken`, fail with `tecLOCKED` if the destination is the locked holder. If the source is the locked holder, it has no unlocked funds, and the transaction fails with `tecPATH_PARTIAL`.
5. `MPTRequireAuth` flag is set and the account is not authorized, fail with `tecNO_AUTH`.
6. `MPTCanTransfer` flag is not set and neither the source nor the destination is the issuer of MPT, fail with `tecNO_AUTH`.
7. `Amount` or `DeliverMin` holds MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
8. The account is not the issuer of MPT and the issuer account does not exist, fail with `tecNO_ISSUER`.
9. The account must get a new `MPToken` and does not have the reserve for one more object, fail with `tecINSUFFICIENT_RESERVE`.
10. `Amount` or `DeliverMin` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_CURRENCY`.

The check that the source has the requested funds runs before items 1 and 3 to 6 are checked for the destination. If the source has no funds, the transaction fails with `tecPATH_PARTIAL`. This includes a source that has no `MPToken` or whose `MPTokenIssuance` does not exist.

#### 2.8.4. State Changes

On success `CheckCash` creates and authorizes `MPToken` object if the account doesn't own `MPToken` object.

The new `MPToken` increases the `OwnerCount` of the account by 1.

With `DeliverMin` in an MPT, `CheckCash` delivers up to the `SendMax` of the `Check`. If neither the source nor the destination is the issuer of the MPT, it delivers at most `SendMax` divided by the transfer rate, rounded down, so that the source does not pay more than `SendMax`.

#### 2.8.5. MPToken Ledger Object

`MPToken` object is created as follows:

| Field Name  | JSON Type | Internal Type | Description                       |
| ----------- | --------- | ------------- | --------------------------------- |
| `Account`   | String    | ACCOUNTID     | _(Required)_ Destination account. |
| `MPTAmount` | String    | UINT64        | _(Required)_ Cashed amount.       |
| `Flags`     | String    | UINT32        | _(Required)_ 0.                   |

#### 2.8.6. Example JSON

```json
{
  "Account": "rfkE1aSy9G8Upk4JssnwBxhEv5p4mn2KTy",
  "TransactionType": "CheckCash",
  "Amount": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "CheckID": "838766BA2B995C00744175F69A1B11E32C3DBC40E64801A4056FCBD657F57334",
  "Fee": "12"
}
```

### 2.9. Transaction: `OfferCreate`

`OfferCreate` can have any token combination of `TakerGets` and `TakerPays`. I.e., in addition to the current combination of XRP/IOU and IOU/IOU tokens, `OfferCreate` can have XRP/MPT, IOU/MPT, and MPT/MPT tokens. If `TakerPays` or `TakerGets` fields are MPT then they are identified by mpt_issuance_id.

To ensure asset transfer consistency on offer crossing, the following logic is applied to the offer's assets transfer between the accounts.

`TakerGets` asset is transferred if:

- `MPTCanTransfer` is set
- The offer's owner is the issuer
- The asset is the delivered asset and the destination account is the issuer

`TakerPays` is transferred if:

- `MPTCanTransfer` is set
- The offer's owner is the issuer
- The asset is the source asset and the source account is the issuer
- The offer's `TakerPays` and `TakerGets` are not the source and destination assets

MPT tokens are not adjusted for `TickSize` in the offers.

#### 2.9.1. Fields

We do not introduce new fields.

#### 2.9.2. Transaction Fee

The fee for this transaction does not change.

#### 2.9.3. Failure Conditions

We extend the `OfferCreate` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `TakerPays` or `TakerGets` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `MPTokenIssuance` object doesn't exist, fail with `tecOBJECT_NOT_FOUND` for `TakerPays` and `tecUNFUNDED_OFFER` for `TakerGets`.
2. `MPToken` object doesn't exist and the account is not the issuer of MPT, fail with `tecUNFUNDED_OFFER` for `TakerGets`.
3. `MPTLock` flag is set on the `MPTokenIssuance` of `TakerPays` or `TakerGets`, fail with `tecLOCKED`. `MPTLock` flag is set on the `MPToken` of the account, fail with `tecUNFUNDED_OFFER` for `TakerGets` and with `tecLOCKED` for `TakerPays`.
4. `MPTRequireAuth` flag is set and the account is not authorized, fail with `tecUNFUNDED_OFFER` for `TakerGets` and with `tecNO_AUTH` for `TakerPays`.
5. `MPTCanTransfer` flag is not set and the account is not the issuer of MPT. `OfferCreate` succeeds but doesn't cross other offers owned by holders. It crosses offers owned by an issuer. If `MPTCanTransfer` is cleared after an offer is created then this offer is removed from the order book on offer crossing or cross-currency payment.
6. `MPTCanTrade` flag is not set, fail with `tecNO_PERMISSION`. If `MPTCanTrade` is cleared after an offer is created then this offer is removed from the order book on offer crossing or cross-currency payment.
7. `TakerPays` or `TakerGets` holds MPT and `featureMPTokensV2` amendment is not enabled, fail with `temDISABLED`.
8. No part of the offer crossed, and the remainder cannot be placed in the order book, fail with `tecKILLED`. See [State Changes](#294-state-changes).
9. `TakerPays` or `TakerGets` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_CURRENCY`.

The issuer of the MPT in `TakerGets` can create the offer even if it cannot issue more of the MPT, because its `OutstandingAmount` is equal to its `MaximumAmount`.

#### 2.9.4. State Changes

On success `OfferCreate` creates and authorizes `MPToken` object for the offer's owner account if the offer is consumed, the offer's owner is not `MPToken` issuer, and `MPToken` object doesn't exist for `TakerPays`'s `mpt_issuance_id`.

The remainder of the offer is not placed in the order book if:

1. The quality of the offer cannot be represented, or
2. `TakerPays` holds an MPT with a transfer fee, and `TakerPays` multiplied by the transfer rate cannot be represented as an MPT amount.

If some of the offer crossed, the transaction succeeds without the remainder.

##### 2.9.4.1. Order Book Directory

The `DirectoryNode` of an order book with an MPT side stores the MPT in the `TakerPaysMPT` or `TakerGetsMPT` field (`UINT192`, the `mpt_issuance_id`). It does not have the `TakerPaysCurrency` and `TakerPaysIssuer`, or `TakerGetsCurrency` and `TakerGetsIssuer`, fields for that side.

The order book base key is the `SHA512-Half` of the `BookDir` key space (`B`) followed by the values in this table. For a domain order book, the `DomainID` follows them. The last 8 bytes of the hash are then set to zero (quality 0).

| `TakerPays` | `TakerGets` | Values after the key space                                 |
| ----------- | ----------- | ---------------------------------------------------------- |
| XRP or IOU  | XRP or IOU  | pays currency, gets currency, pays issuer, gets issuer     |
| XRP or IOU  | MPT         | `0x01`, pays currency, gets `mpt_issuance_id`, pays issuer |
| MPT         | XRP or IOU  | `0x02`, pays `mpt_issuance_id`, gets currency, gets issuer |
| MPT         | MPT         | `0x03`, pays `mpt_issuance_id`, gets `mpt_issuance_id`     |

The one-byte tag makes sure that two different order books cannot have the same key.

#### 2.9.5. MPToken Ledger Object

`MPToken` object is created as follows:

| Field Name  | JSON Type | Internal Type | Description                         |
| ----------- | --------- | ------------- | ----------------------------------- |
| `Account`   | String    | ACCOUNTID     | _(Required)_ Offer's owner account. |
| `MPTAmount` | String    | UINT64        | _(Required)_ Buy amount.            |
| `Flags`     | String    | UINT32        | _(Required)_ 0.                     |

#### 2.9.6. Example JSON

```json
{
  "Account": "rMTysmc799PzTvK228jNaua6w3b6VgYUjw",
  "Fee": "10",
  "Flags": 0,
  "TakerGets": {
    "mpt_issuance_id": "00000003430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "TakerPays": {
    "mpt_issuance_id": "00000002430427B80BD2D09D36B70B969E12801065F22308",
    "value": "100"
  },
  "TransactionType": "OfferCreate"
}
```

### 2.10. Transaction: `Payment`

`Payment` can have any cross-token payment combination. I.e., in addition to the current combination of XRP/IOU and IOU/IOU cross-token payment, `Payment` can have XRP/MPT, IOU/MPT, and MPT/MPT cross-token payment. MPT can be used to specify `Paths`, in which case `mpt_issuance_id` should be used instead of `currency` and `issuer` as shown in the `JSON` example below. MPT doesn't support payment rippling. `mpt_issuance_id` identifies a unique MPT. It's impossible to reference the same MPT with different issuer. If `Amount`, `DeliverMax`, `DeliverMin`, or `SendMax` fields are MPT then they are identified by `mpt_issuance_id`.

When `featureMPTokensV2` is enabled, the payment engine processes every `Payment` that delivers an MPT, also a payment of one MPT with no `Paths`. An MPT `Payment` can then use `Paths`, `tfNoRippleDirect`, and `tfLimitQuality`. In a path, an MPT step between two accounts can only be the first or the last step, and one of the two accounts must be the issuer of the MPT. An order book step with an MPT side can be at any position in the path.

#### 2.10.1. Fields

We do not introduce new fields.

A path element for an MPT has the type bit `0x40` followed by the `mpt_issuance_id`.

#### 2.10.2. Transaction Fee

The fee for this transaction does not change.

#### 2.10.3. Failure Conditions

We extend the `Payment` with the following failure conditions, where `MPTokenIssuance` refers to the ledger object defining the specific MPT type identified in the transaction's `Amount` or `SendMax` fields; `MPToken` refers to the ledger object representing the specific MPT balance of the account executing the transaction (if that account is not the issuer); and flags refer to those set on the `MPTokenIssuance` object unless explicitly stated as being set on the individual `MPToken` object:

1. `MPTokenIssuance` object doesn't exist, fail with `tecOBJECT_NOT_FOUND`.
2. `MPToken` object doesn't exist and the account is not the issuer of MPT, fail with `tecNO_AUTH`.
3. `MPTLock` flag is set on `MPTokenIssuance`, fail with `tecPATH_DRY` with `featureMPTokensV2`; without it, fail with `tecLOCKED`.
4. `MPTLock` flag is set on `MPToken`, fail with `tecPATH_DRY` with `featureMPTokensV2`; without it, fail with `tecLOCKED`.
5. `MPTRequireAuth` flag is set and the account is not authorized. Any transfer between unauthorized accounts fail with `tecNO_AUTH`.
6. `MPTCanTransfer` flag is not set and a holder pays a holder directly, fail with `tecNO_AUTH`.
7. `MPTCanTrade` flag is not set for an MPT of a cross-currency payment, fail with `tecNO_PERMISSION`.
8. `featureMPTokensV2` amendment is not enabled, and `Amount` holds MPT with `Paths`, or with a `SendMax` in a different asset, fail with `temMALFORMED`. `featureMPTokensV2` amendment is not enabled, `Amount` does not hold MPT, and `SendMax` holds MPT, fail with `temMALFORMED`.
9. A path element has the MPT type bit and also the currency or account type bit, fail with `temBAD_PATH`.
10. A path element has the MPT type bit and an issuer that is not the issuer of the MPT, fail with `temBAD_PATH`.
11. A path element follows an MPT path element and has an account, or has an issuer with no currency or MPT, fail with `temBAD_PATH`.
12. `Amount` or `SendMax` holds an MPT whose `mpt_issuance_id` has a zero issuer account, fail with `temBAD_CURRENCY`.
13. An MPT step between two accounts is not the first or the last step, or neither account of the step is the issuer of the MPT, fail with `temBAD_PATH`.
14. The MPT is a vault share, and the vault's asset is frozen or locked for the vault account or for the holder of the step. This check applies to the first and the last step of a path with more than one step. The payment engine does not use the path, and the payment fails with `tecPATH_DRY` if no other path can deliver.
15. The issuer pays with its own MPT into the first order book of a path, and a later order book in the same path gets that MPT, fail with `temBAD_PATH_LOOP`.
16. A direct payment where the issuer pays its own MPT, and `Amount` is greater than `MaximumAmount` (or `0x7FFF'FFFF'FFFF'FFFF` if `MaximumAmount` is absent) minus `OutstandingAmount`. With `featureMPTokensV2`: if `OutstandingAmount` is less than the limit, fail with `tecPATH_PARTIAL`, or, with `tfPartialPayment`, deliver only the remaining amount. If `OutstandingAmount` is equal to the limit, fail with `tecPATH_DRY`, with or without `tfPartialPayment`. Without `featureMPTokensV2`, fail with `tecPATH_PARTIAL` and do not deliver a partial amount, as in [XLS-33](../XLS-0033-multi-purpose-tokens/README.md).

#### 2.10.4. State Changes

We do not introduce new state changes.

An order book step charges the transfer fee of its input MPT when the previous step redeems, that is, when the MPT comes from a holder or from an earlier order book step. In a `Payment`, the step after an order book step charges the transfer fee of the output MPT to the sender. In offer crossing, the offer owner pays the transfer fee of the output MPT. No transfer fee applies when the MPT is the delivered asset and the destination is the issuer. An AMM does not pay a transfer fee on its output.

The payment engine removes an order book offer, and does not use it, if:

1. The offer's owner is not authorized to hold the asset that the offer gets. The `MPToken` does not have to exist.
2. `MPTCanTrade` is not set for an asset of the offer.
3. `MPTCanTransfer` is not set for an MPT of the offer, the offer's owner is not the issuer, and the MPT does not come from or go to the issuer at the start or the end of the path. This rule does not apply to the MPT that the offer gets if the previous step is an order book step.
4. The amounts of the offer, after the transfer fee, round to zero, and the funds of the offer's owner are unchanged from the start of the payment engine pass. If the funds changed, the payment engine does not use the offer and does not remove it.
5. A calculation with the amounts of the offer cannot be represented. This does not apply to an MPT output with a transfer fee that cannot be represented: the output is limited to the funds of the offer's owner, and the payment engine uses the offer.

#### 2.10.5. Example JSON

```json
{
  "Account": "rJ85Mok8YRNxSo7NnxKGrPuk29uAeZQqwZ",
  "DeliverMax": {
    "mpt_issuance_id": "00000010A407AF5856CCF3C42619DAA925813FC955C72983",
    "value": "100"
  },
  "DeliverMin": {
    "mpt_issuance_id": "00000010A407AF5856CCF3C42619DAA925813FC955C72983",
    "value": "90"
  },
  "Destination": "rHKBGB4vhnnVFmfrj4sUx3F9riz2CiHgCK",
  "Fee": "10",
  "Flags": 131072,
  "Paths": [
    [
      {
        "mpt_issuance_id": "00000004A407AF5856CCF3C42619DAA925813FC955C72983"
      },
      {
        "mpt_issuance_id": "0000000AA407AF5856CCF3C42619DAA925813FC955C72983"
      },
      {
        "mpt_issuance_id": "00000010A407AF5856CCF3C42619DAA925813FC955C72983"
      }
    ]
  ],
  "SendMax": "100000000"
}
```

### 2.11. RPC: `path_find`

#### 2.11.1. Request Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in MPT amount fields.

#### 2.11.2. Response Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in MPT amount fields, and `currency` subfield in `paths_computed` field.

#### 2.11.3. Failure Conditions

1. An entry of `source_currencies` has an `mpt_issuance_id` that is not a valid 192-bit hex string. (`srcCurMalformed`)
2. An entry of `source_currencies` has both `mpt_issuance_id` and `issuer`. (`srcIsrMalformed`)

#### 2.11.4. Example Request

```json
{
  "command": "path_find",
  "subcommand": "create",
  "destination_account": "rPMh7Pi9ct699iZUTWaytJUoHcJ7cgyziK",
  "destination_amount": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "value": "-1"
  },
  "send_max": "100000000000000",
  "source_account": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn"
}
```

#### 2.11.5. Example Response

```json
{
  "alternatives": [
    {
      "destination_amount": {
        "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
        "value": "100"
      },
      "paths_canonical": [],
      "paths_computed": [
        [
          {
            "issuer": "r9QxhA9RghPZBbUchA9HkrmLKaWvkLXU29",
            "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
            "type": 96
          }
        ]
      ],
      "source_amount": "100000000"
    }
  ],
  "destination_account": "rPMh7Pi9ct699iZUTWaytJUoHcJ7cgyziK",
  "destination_amount": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "value": "-1"
  },
  "destination_currencies": [
    "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "XRP"
  ],
  "full_reply": true,
  "ledger_current_index": 8,
  "source_account": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn",
  "validated": false
}
```

### 2.12. RPC: `ripple_path_find`

#### 2.12.1. Request Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in MPT amount fields.

#### 2.12.2. Response Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in MPT amount fields, and `currency` subfield in `paths_computed` field.

#### 2.12.3. Failure Conditions

1. An entry of `source_currencies` has an `mpt_issuance_id` that is not a valid 192-bit hex string. (`srcCurMalformed`)
2. An entry of `source_currencies` has both `mpt_issuance_id` and `issuer`. (`srcIsrMalformed`)

#### 2.12.4. Example Request

```json
{
  "command": "ripple_path_find",
  "destination_account": "rPMh7Pi9ct699iZUTWaytJUoHcJ7cgyziK",
  "destination_amount": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "value": "-1"
  },
  "send_max": "100000000000000",
  "source_account": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn"
}
```

#### 2.12.5. Example Response

```json
{
  "alternatives": [
    {
      "destination_amount": {
        "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
        "value": "100"
      },
      "paths_canonical": [],
      "paths_computed": [
        [
          {
            "issuer": "r9QxhA9RghPZBbUchA9HkrmLKaWvkLXU29",
            "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
            "type": 96
          }
        ]
      ],
      "source_amount": "100000000"
    }
  ],
  "destination_account": "rPMh7Pi9ct699iZUTWaytJUoHcJ7cgyziK",
  "destination_amount": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "value": "-1"
  },
  "destination_currencies": [
    "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
    "XRP"
  ],
  "full_reply": true,
  "ledger_current_index": 8,
  "source_account": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn",
  "validated": false
}
```

### 2.13. RPC: `amm_info`

#### 2.13.1. Request Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in asset fields.

#### 2.13.2. Response Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in MPT amount fields.

#### 2.13.3. Failure Conditions

1. `asset` or `asset2` is not a valid asset, for example an `mpt_issuance_id` that is not a valid 192-bit hex string. (`issueMalformed`)

#### 2.13.4. Example Request

```json
{
  "command": "amm_info",
  "asset": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83"
  },
  "asset2": {
    "mpt_issuance_id": "000000055C488AAC5813270850685FFD89F4A4A8F4CD4C83"
  }
}
```

#### 2.13.5. Example Response

```json
{
  "result": {
    "amm": {
      "account": "rKM4AJ3JkgmdhKkJLpBcRUSZo7Prq13BYS",
      "amount": {
        "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
        "value": "100"
      },
      "amount2": {
        "mpt_issuance_id": "000000055C488AAC5813270850685FFD89F4A4A8F4CD4C83",
        "value": "100"
      },
      "asset2_frozen": false,
      "asset_frozen": false,
      "auction_slot": {
        "account": "r9QxhA9RghPZBbUchA9HkrmLKaWvkLXU29",
        "discounted_fee": 0,
        "expiration": "2000-01-02T00:00:40+0000",
        "price": {
          "currency": "033EE62589A944E08A96DC309D6ADBD2FBCFBD11",
          "issuer": "rKM4AJ3JkgmdhKkJLpBcRUSZo7Prq13BYS",
          "value": "0"
        },
        "time_interval": 0
      },
      "lp_token": {
        "currency": "033EE62589A944E08A96DC309D6ADBD2FBCFBD11",
        "issuer": "rKM4AJ3JkgmdhKkJLpBcRUSZo7Prq13BYS",
        "value": "100"
      },
      "trading_fee": 0,
      "vote_slots": [
        {
          "account": "r9QxhA9RghPZBbUchA9HkrmLKaWvkLXU29",
          "trading_fee": 0,
          "vote_weight": 100000
        }
      ]
    },
    "ledger_current_index": 8,
    "status": "success",
    "validated": false
  }
}
```

### 2.14. RPC: `book_offers`

#### 2.14.1. Request Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in `taker_gets` and `taker_pays` fields.

#### 2.14.2. Response Fields

We do not introduce new fields.

`mpt_issuance_id` subfield replaces `currency` and `issuer` subfields in `TakerGets` and `TakerPays` fields.

#### 2.14.3. Failure Conditions

1. `taker_pays` or `taker_gets` has `mpt_issuance_id` and also `currency` or `issuer`. (`invalidParams`)
2. `taker_pays` has an `mpt_issuance_id` that is not a valid 192-bit hex string. (`srcCurMalformed`)
3. `taker_gets` has an `mpt_issuance_id` that is not a valid 192-bit hex string. (`dstAmtMalformed`)

#### 2.14.4. Example Request

```json
{
  "command": "book_offers",
  "ledger_index": "current",
  "taker": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn",
  "taker_gets": {
    "mpt_issuance_id": "000000065C488AAC5813270850685FFD89F4A4A8F4CD4C83"
  },
  "taker_pays": {
    "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83"
  }
}
```

#### 2.14.5. Example Response

```json
{
  "result": {
    "ledger_current_index": 12,
    "offers": [
      {
        "Account": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn",
        "BookDirectory": "55795BD0628C360A24D3163A2A1EDD66AA9F715E94E9C1D954232CE5E5C6B16D",
        "BookNode": "0",
        "Flags": 0,
        "LedgerEntryType": "Offer",
        "OwnerNode": "0",
        "PreviousTxnID": "1177EC0BC778D39306481F6D2E33C267DB783800A58EE2F90C91AE38F1B023AD",
        "PreviousTxnLgrSeq": 11,
        "Sequence": 6,
        "TakerGets": {
          "mpt_issuance_id": "000000065C488AAC5813270850685FFD89F4A4A8F4CD4C83",
          "value": "101"
        },
        "TakerPays": {
          "mpt_issuance_id": "000000045C488AAC5813270850685FFD89F4A4A8F4CD4C83",
          "value": "100"
        },
        "index": "F4715C7C5957FE81246F259315494C671AF12C8B180BB32398DE5148B82ADD93",
        "owner_funds": "1000",
        "quality": "0.9900990099009901"
      }
    ],
    "status": "success",
    "validated": false
  }
}
```

### 2.15. Invariants

When `featureMPTokensV2` is enabled, these invariant checks apply. A violation fails the transaction with `tecINVARIANT_FAILED`. Rules 1 to 3 also fail the transaction with `fixCleanup3_4_0` when `featureMPTokensV2` is not enabled.

1. In `AMMCreate`, `AMMDeposit`, `OfferCreate`, and a `Payment` whose `SendMax` is in a different asset than `Amount`, an MPT moves from one holder to another only if `lsfMPTCanTrade` is set.
2. An MPT moves from one holder to another only if `lsfMPTCanTransfer` is set, and each account that sends or gets it is authorized and not locked. A _pseudo-account_, such as the AMM account, counts as authorized. These transactions do not need `lsfMPTCanTransfer`: `AMMWithdraw`; with `fixCleanup3_2_0`, `VaultWithdraw`, `LoanBrokerCoverWithdraw` and `LoanPay`; with `fixCleanup3_5_0`, `LoanBrokerDelete`, and `LoanManage` with `tfLoanDefault` for the Vault asset. With `fixCleanup3_4_0`, the lock check does not apply to the `LoanBroker` and Vault _pseudo-accounts_ in a `LoanManage` default for the Vault asset. Rules 1 and 2 do not apply to `AMMClawback`.
3. The change in `OutstandingAmount` is equal to the sum of the changes in the holder balances, and `OutstandingAmount` does not overflow.
4. `AMMWithdraw` and `AMMClawback` create at most two `MPToken` entries and delete at most two `MPToken` entries. These checks also apply when the transaction result is `tecINCOMPLETE`.
5. The AMM invariants of [XLS-30 §3.3.6](../XLS-0030-automated-market-maker/README.md#336-invariants) count a change to an `MPToken` with `lsfMPTAMM` as a change to the AMM pool.
6. A `Clawback` of an MPT changes only the `MPToken` of the `Holder` for that MPT. Its `MPTAmount` decreases by the smaller of `Amount` and the balance before the transaction. A `Clawback` does not change both a trust line and an `MPToken`.
7. A successful `AMMCreate` creates at most two `MPToken` entries, and a successful `CheckCash` creates at most one. `AMMCreate`, `CheckCash`, `OfferCreate`, and `Payment` do not delete an `MPToken`, and do not create or delete an `MPTokenIssuance`. A successful `AMMDelete` deletes at most two `MPToken` entries and creates none.

## 3. Rationale

The primary motivation for integrating Multi-Purpose Tokens (MPTs) into the XRPL’s Decentralized Exchange (DEX) is to ensure that the ledger’s next-generation token standard is not siloed from its existing liquidity ecosystem. While MPTs were designed to offer a more compact, scalable, and compliant alternative to traditional Trust Line-based tokens (IOUs), their utility is fundamentally capped if they cannot interact with Automated Market Makers (AMMs) or order books. By enabling MPTs as native trading assets, the ledger provides institutional issuers with a high-performance "Version 2" fungible token that retains the XRPL's core value proposition: atomic, cross-currency settlement. Unlike other blockchains that rely on smart contract standards like ERC-20, where DEX integration requires a wrapper or a complex external contract audit, the XRPL MPT/DEX integration is embedded at the protocol level. This ensures that compliance features—such as individual locks, global freezes, and clawbacks—are automatically enforced during trading without adding the latency or security risks associated with application-layer logic.

A cornerstone of this design is the high degree of transparency and parity between MPT and traditional IOU interactions within the DEX. Rather than introducing a disparate trading engine, the specification extends existing transaction types—such as OfferCreate, AMMCreate, and Payment—to support MPTs natively. This decision was driven by the need for ease of integration; by mirroring the behavior of the "Version 1" token standard, developers can leverage familiar design patterns and existing codebases. For the end user, the experience is intended to be virtually indistinguishable: an MPT functions as a first-class trading asset that can be paired with XRP or any other issued currency. This "plug-and-play" compatibility ensures that the transition to MPTs does not require a steep learning curve for the community or a costly overhaul of the ecosystem’s middleware.

Furthermore, the design prioritizes a unified liquidity model where the ledger's pathfinding logic treats MPTs and IOUs as functionally equivalent nodes. While MPTs use a unique mpt_issuance_id for technical precision, the underlying economic logic—such as cross-currency payments and order book mechanics—remains consistent. This prevents a fragmented developer experience where two different "flavors" of trading would need to be maintained. By choosing to wrap the new functionality within the ledger’s battle-tested DEX primitives, the XLS provides a robust and secure migration path, allowing institutions to adopt the more efficient MPT standard without losing access to the global liquidity and mature tooling that the XRP Ledger has cultivated over the past decade.

## 4. Security Considerations

While Multipurpose Tokens (MPT) inherit the core security model of the XRPL (including issuer-controlled freezes and authorization), this integration acknowledges the architectural shift from RippleState to MPT objects. Security is maintained by performing real-time verification of MPT-specific flags and ensuring that DEX quality calculations account for MPT-specific decimal scaling to prevent rounding exploits. Furthermore, the DEX engine treats MPT-specific freezes as immediate execution barriers, mirroring the existing IOU freeze behavior.

# Appendix

## Appendix A: `STIssue` serialization

`STIssue` type is extended to support MPT as follows:

- Break down `mpt_issuance_id` into its sequence number and account.
- The account is serialized in the first 160 bits, followed by a dedicated black hole account in the next 160 bits.
- Finally, the sequence number (32 bits) is serialized last, in little-endian byte order. This is the reverse of its byte order in `mpt_issuance_id`.
- Deserialization method reads 320-bit `currency` and `account`. If `account` is the black hole account then additional 32 bits have to be read and deserialized into a sequence number.
- This method maintains backward compatibility, doesn’t require a separate amendment, but adds 32 extra bits compared to the current format, or adds 160 bits compared to 192 bits required for serializing `mpt_issuance_id`.

| 160 bits MPT issuer account | 160 bits black-hole account | 32 bits sequence |
| --------------------------- | --------------------------- | ---------------- |

## Appendix B: Changelog

- [XLS-82.1](./82.1-fix-amm-v1_2/README.md): `fixAMMv1_2`. `AMMWithdraw` checks the reserve for a new `MPToken`.
- [XLS-82.2](./82.2-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. `CheckCash` rejects a `Check` with an MPT `SendMax` that is not valid.
- [XLS-82.3](./82.3-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. AMM owned entries and LP token authorization for MPT pool assets.
