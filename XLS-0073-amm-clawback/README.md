<pre>
  xls: 73
  title: AMMClawback
  description: Amendment to enable token issuers to claw back tokens from AMM pools for regulatory compliance
  implementation: https://github.com/XRPLF/rippled/pull/5142
  author: Shawn Xie <shawnxie@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/212
  requires: XLS-39, XLS-30
  created: 2024-08-02
  updated: 2026-12-07
</pre>

# AMMClawback

## 1. Abstract

The AMMClawback amendment enables token issuers to claw back tokens from wallets that have deposited into AMM pools, ensuring regulatory compliance. We introduced a new transaction type AMMClawback in this amendment and the AMMClawback transaction is allowed only when `lsfAllowTrustLineClawback` is enabled by the issuer. `lsfAllowTrustLineClawback` can be set only if the account has an empty owner directory through `AccountSet`.

## 2. Motivation

This proposal introduces new improvements on how AMM interacts with frozen asset and clawback.

### 2.1. AMM and Frozen Asset

Currently if an asset in the AMM pool is frozen for the depositor (the issuer set `lsfGlobalFreeze`, or froze the depositor's trust line for the asset), we can still deposit the paired token into the AMM pool (if the paired asset is not frozen). This proposal introduces:

- Prohibit a wallet from depositing new tokens (single-sided and double-sided) into an AMM pool if at least one of the tokens the wallet owns is frozen for the wallet: the issuer set `lsfGlobalFreeze`, or froze the wallet's trust line for the token. Before `fixCleanup3_3_0`, a freeze of the AMM account's trust line for an asset stops only a deposit of that asset (both assets with `tfLPToken`). With `fixCleanup3_3_0`, it stops every deposit ([XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md)).

### 2.2. AMM and Unauthorized Asset

At present, if an account is not authorized to hold a token in the AMM pool, it can still make a single deposit of the other paired token, provided it is authorized for that token. This proposal introduces:

- Prevent a wallet from depositing new tokens (either single-sided or double-sided) into an AMM pool if it is not authorized to hold one or both of the tokens in the pool.

### 2.3. AMM and Clawback

Currently, a token whose issuer has enabled clawback cannot be put in an AMM pool. This proposal introduces the following:

- Allow an account to create AMM pool even if one of the tokens has enabled `lsfAllowTrustLineClawback`. However, token issuers will not be allowed to claw back from the AMM account using the `Clawback` transaction.
- Introduce a new `AMMClawback` transaction to allow token issuers to exclusively claw back from AMM pools that has one of their tokens, according to the current proportion in the pool.

### 2.4. Amendments

- `AMMClawback`: the original amendment. It adds the `AMMClawback` transaction, lets `AMMCreate` use a token whose issuer has `lsfAllowTrustLineClawback`, and adds the `AMMDeposit` checks of both pool assets. The rules in this document apply under `AMMClawback` unless they name a later amendment.
- `fixAMMv1_2`, as described in [XLS-73.1](./73.1-fix-amm-v1_2/README.md):
  - the `AMMClawback` withdrawal checks the holder's reserve when it must create a trust line for the holder.
- `fixAMMv1_3`, as described in [XLS-73.2](./73.2-fix-amm-v1_3/README.md):
  - a withdrawal of all the holder's LP tokens rounds the asset amounts down; with `Amount`, the LP tokens are not adjusted; the AMM invariants fail the transaction when they are broken.
- `fixAMMClawbackRounding`, as described in [XLS-73.3](./73.3-fix-amm-clawback-rounding/README.md):
  - the last liquidity provider's `LPTokenBalance` is set to its LP token balance; with `Amount`, the LP tokens and the asset amounts round in favor of the AMM.
- `fixCleanup3_3_0`, as described in [XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md):
  - the `AMMDeposit` checks of both pool assets use the common _pseudo-account_ freeze rules; `AMMClawback` checks for precision loss; only `AMMWithdraw`, `AMMClawback`, and `AMMDelete` can delete the `AMM` entry.
- `fixCleanup3_4_0`, as described in [XLS-73.5](./73.5-fix-cleanup-3_4_0/README.md):
  - an `Amount` whose LP tokens equal the holder's LP tokens claws back all of them; an `Amount` that rounds a pool asset to zero fails; the holder's reserve does not stop the clawback; the frozen transfer invariant does not stop the clawback on a frozen AMM trust line.
- `MPTokensV2` (Draft), as described in [XLS-73.6](./73.6-mptokens-v2/README.md) and [XLS-82 §2.6](../XLS-0082-mpt-dex/README.md#26-transaction-ammclawback). At rippled 3.5.0 it is not supported (`Supported::No`), and this document does not include its rules:
  - a pool asset can be an MPT; an issuer can claw back an MPT whose `MPTokenIssuance` has `lsfMPTCanClawback`.

Other amendments change behavior that this document uses, but their own specifications hold the rules:

- `SingleAssetVault` ([XLS-65](../XLS-0065-single-asset-vault/README.md)): a `Clawback` from an AMM account fails with `tecPSEUDO_ACCOUNT` instead of `tecAMM_ACCOUNT`. See [XLS-39.3 §3.1.1](../XLS-0039-clawback/39.3-single-asset-vault/README.md#311-failure-conditions).
- `DeepFreeze` ([XLS-77 §3.1.8](../XLS-0077-deep-freeze/README.md#318-invariants)): the frozen transfer invariant fails a transaction that breaks it. Before `DeepFreeze`, a broken rule is only logged. See [§3.3.5](#335-state-changes).
- `PermissionDelegationV1_1` ([XLS-75 §3.3](../XLS-0075-permission-delegation/README.md#33-transaction-common-fields)): a delegate can send `AMMClawback` for the issuer.

## 3. Specification

### 3.1. Transaction: `AMMDeposit`

This proposal introduces changes to the behavior of the `AMMDeposit` transaction when tokens in trustlines interact with Automated Market Maker (AMM) pools. Assume we have created an Automated Market Maker (AMM) pool with two assets: A and B. Double-asset deposits and single-asset deposits of either asset are prohibited in the cases below.

#### 3.1.1. Fields

The fields of this transaction do not change.

#### 3.1.2. Transaction Fee

The fee for this transaction does not change.

#### 3.1.3. Failure Conditions

##### 3.1.3.1. Protocol-Level Failures

The checks run in `preclaim`, after the AMM is found and after its empty-state checks (`tecAMM_NOT_EMPTY`, `tecAMM_EMPTY`). Checks 1 and 2 run for `Asset`, then checks 1 and 2 run for `Asset2`. In each check, A is that pool asset. With `fixCleanup3_3_0`, the rules of [XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md) replace these checks.

1. The issuer of A has set `lsfRequireAuth` and the holder is not authorized to hold A. When the holder is not allowed to hold one of the tokens in the AMM pool, depositing the other asset is prohibited. The result is `tecNO_AUTH` if the holder has a trust line for A that is not authorized, and `tecNO_LINE` if the holder has no trust line for A. The issuer of A passes this check.
2. Asset A is frozen for the holder. Deposits are prohibited for the non-frozen asset B when its paired asset A is frozen. A is frozen if its issuer has `lsfGlobalFreeze`, or if the issuer froze the holder's trust line for A. The issuer of A is not stopped by a freeze of its own trust line, but is stopped by its `lsfGlobalFreeze`. (`tecFROZEN`)

#### 3.1.4. State Changes

The state changes of this transaction do not change.

#### 3.1.5. Example JSON

The JSON format of this transaction does not change.

### 3.2. Transaction: `AMMCreate`

#### 3.2.1. Fields

The fields of this transaction do not change.

#### 3.2.2. Transaction Fee

The fee for this transaction does not change.

#### 3.2.3. Failure Conditions

After the AMMClawback amendment, `AMMCreate` is allowed for a clawback-enabled issuer, one that has set the `lsfAllowTrustLineClawback` flag. Before it, `AMMCreate` is prohibited against this issuer (`tecNO_PERMISSION`).

#### 3.2.4. State Changes

The state changes of this transaction do not change.

#### 3.2.5. Example JSON

The JSON format of this transaction does not change.

### 3.3. Transaction: `AMMClawback`

This proposal introduces a new transaction type `AMMClawback` to allow asset issuers to claw back their assets from the AMM pool.

`AMMClawback` can be an inner transaction of a `Batch` ([XLS-56 §2.2.4.1](../XLS-0056-batch/README.md#2241-data-verification)).

#### 3.3.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                  |
| --------------- | -------- | --------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `AMMClawback` | Specifies the new transaction type `AMMClawback`. The integer value is 31.                                                   |
| Account         | Yes      | string    | ACCOUNT       | N/A           | Designates the issuer of the asset being clawed back, and must match the account submitting the transaction.                 |
| Holder          | Yes      | string    | ACCOUNT       | N/A           | Specifies the holder account of the asset to be clawed back.                                                                 |
| Asset           | Yes      | object    | ISSUE         | N/A           | Specifies the token that the issuer wants to claw back from the AMM pool.                                                    |
| Asset2          | Yes      | object    | ISSUE         | N/A           | Specifies the other asset in the AMM pool.                                                                                   |
| Amount          | No       | object    | AMOUNT        | N/A           | Specifies the amount of token to be clawed back from the AMM account. It must be in the `Asset` token and greater than zero. |

##### 3.3.1.1. `Asset`

Always put the token to be clawed back in `Asset` instead of `Asset2`. It has the following subfields:

| Field Name | Required | Description                                                                                        |
| ---------- | -------- | -------------------------------------------------------------------------------------------------- |
| `issuer`   | Yes      | Specifies the issuer of the token being clawed back. This must be the same as the `Account` field. |
| `currency` | Yes      | Specifies the currency to be clawed back.                                                          |

##### 3.3.1.2. `Asset2`

It has the following subfields:

| Field Name | Required    | Description                                        |
| ---------- | ----------- | -------------------------------------------------- |
| `issuer`   | Conditional | Specifies the paired token's issuer. Omit for XRP. |
| `currency` | Yes         | Specifies the paired token's currency.             |

##### 3.3.1.3. `Amount`

It has the following subfields:

| Field Name | Required | Description                                                                            |
| ---------- | -------- | -------------------------------------------------------------------------------------- |
| `issuer`   | Yes      | Specifies the issuer of the token being clawed back. This must be the same as `Asset`. |
| `currency` | Yes      | Specifies the currency to be clawed back.                                              |
| `value`    | Yes      | Specifies the maximum amount of this currency to be clawed back.                       |

#### 3.3.2. Flags

| Flag Name         | Flag Value   | Description                                                                                                           |
| ----------------- | ------------ | --------------------------------------------------------------------------------------------------------------------- |
| `tfClawTwoAssets` | `0x00000001` | Indicates if the issuer wants to claw back both tokens in the pool. The two assets must both be issued by the issuer. |

A flag other than `tfClawTwoAssets` and the universal flags (`tfFullyCanonicalSig`, `tfInnerBatchTxn`) fails the transaction with `temINVALID_FLAG`.

#### 3.3.3. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.3.4. Failure Conditions

##### 3.3.4.1. Data Verification

The checks run in this order:

1. The `AMMClawback` amendment is not enabled. (`temDISABLED`)
2. `Asset`, `Asset2`, or `Amount` is an MPT. (`temDISABLED`) `MPTokensV2` removes this check ([XLS-73.6](./73.6-mptokens-v2/README.md)).
3. `Flags` has a flag other than `tfClawTwoAssets` and the universal flags. (`temINVALID_FLAG`)
4. `Holder` is the same as `Account`. (`temMALFORMED`)
5. `Asset` is XRP. (`temMALFORMED`)
6. The `tfClawTwoAssets` flag is set, and the issuers of `Asset` and `Asset2` differ. `tfClawTwoAssets` can only be set if the issuer issues both assets in the AMM pool. An `Asset2` of XRP fails this check. (`temINVALID_FLAG`)
7. The provided `Asset`'s issuer does not match `Account` (`temMALFORMED`).
8. `Amount` is not in the `Asset` token. (`temBAD_AMOUNT`)
9. `Amount` is zero or negative. (`temBAD_AMOUNT`)

##### 3.3.4.2. Protocol-Level Failures

The checks in `preclaim` run in this order:

1. The `Holder` account does not exist. (`terNO_ACCOUNT`)
2. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
3. The issuer does not have the `lsfAllowTrustLineClawback` flag enabled, or has the `lsfNoFreeze` flag enabled. Issuers can only claw back issued tokens in the AMM pool if this flag is enabled (`tecNO_PERMISSION`).

During `doApply`:

4. The holder holds no LP tokens of the AMM. (`tecAMM_BALANCE`)
5. The withdrawal redeems all the holder's LP tokens (no `Amount`, or $T * f$ greater than $t$ in [§3.3.5](#335-state-changes)), the holder does not hold all the LP tokens of the AMM, and the amount of one pool asset rounds to zero. (`tecAMM_FAILED`)
6. The LP tokens to redeem are zero or negative, or more than the holder holds. (`tecAMM_INVALID_TOKENS`)
7. The withdrawal takes all of one pool asset but not all of the other, takes all LP tokens but not all of both assets, or takes more than the pool holds. (`tecAMM_BALANCE`)

Later amendments add checks. See [XLS-73.1](./73.1-fix-amm-v1_2/README.md), [XLS-73.2](./73.2-fix-amm-v1_3/README.md), [XLS-73.3](./73.3-fix-amm-clawback-rounding/README.md), [XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md), and [XLS-73.5](./73.5-fix-cleanup-3_4_0/README.md).

#### 3.3.5. State Changes

By designating the holder account, asset, asset2 and amount, this transaction will:

1. Claw back the specified amount of asset held by the specified holder account that are in the specified AMM account.
2. Initiate a two-asset withdrawal of the specified amount of tokens on the current proportion from the AMM pool.
3. Return the issuer's `Asset` to the issuer's account.
4. If the issuer only issues one token in the AMM pool, transfer the paired `Asset2`, which is not issued by the issuer, back to the holder's account.
5. If the two assets in the AMM pool are both issued by the issuer:
   1. If the `tfClawTwoAssets` flag is set, return the paired `Asset2`, which is also issued by the issuer, to the issuer as well. Both the `Asset` token and the paired token `Asset2` are clawed back.
   2. If the `tfClawTwoAssets` flag is not set, only the `Asset` token is clawed back, and the paired `Asset2` goes back to the holder.
6. If the requested amount of tokens (`Amount`) exceeds the holder's available balance in the AMM pool, claw back all the tokens owned by the specified holder.
7. If `Amount` is not given in the request, claw back all the tokens owned by the specified holder from the pool.

Let $A$ and $B$ be the pool balances of `Asset` and `Asset2`, $T$ the `LPTokenBalance`, and $t$ the holder's LP tokens. The withdrawal amounts are:

- With `Amount` $a$: let $f = a / A$. If $T * f$ is greater than $t$, the withdrawal is the same as without `Amount`. Otherwise the withdrawal is $a$ of `Asset`, $B * f$ of `Asset2`, and $T * f$ LP tokens. The LP tokens are then adjusted so that taking them from $T$ gives an exact result. If the adjusted LP tokens are less than $T * f$, both amounts are scaled by the ratio of the adjusted to the calculated LP tokens.
- Without `Amount`: the withdrawal redeems all $t$ LP tokens. If $t$ equals $T$, it takes all of $A$ and $B$. Otherwise it takes $A * t / T$ of `Asset` and $B * t / T$ of `Asset2`.

The amendments in [§2.4](#24-amendments) change these calculations.

The withdrawal works as an `AMMWithdraw` by the holder, with these differences:

- The freeze and authorization state of the holder and of the AMM account do not stop the withdrawal. Before `fixCleanup3_4_0`, the `TransfersNotFrozen` invariant can still fail it (see the invariants below).
- No transfer fee applies.
- If the holder has no trust line for a withdrawn token, the withdrawal creates it.
- If the `LPTokenBalance` becomes zero, the `AMM` entry is deleted, or stays in the empty state, as in [XLS-30 §3.3.5](../XLS-0030-automated-market-maker/README.md#335-deletion). The transaction succeeds in both cases. When the `AMM` entry is deleted, the AMM `AccountRoot` and its owner directory are also deleted.

After the withdrawal, the holder sends the `Asset` amount to the issuer, and also the `Asset2` amount if `tfClawTwoAssets` is set. These transfers have no transfer fee.

**Invariants:** These invariant checkers test `AMMClawback`:

- `ValidAMM`: the `AMMWithdraw` rule of [XLS-30 §3.3.6](../XLS-0030-automated-market-maker/README.md#336-invariants). Before `fixAMMv1_3`, a broken rule is only logged ([XLS-73.2](./73.2-fix-amm-v1_3/README.md)). `fixCleanup3_3_0` adds deletion rules ([XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md)).
- `AccountRootsNotDeleted`: a successful `AMMClawback` can delete at most one `AccountRoot`, the AMM account.
- `AccountRootsDeletedClean`: a deleted AMM account has a zero balance, a zero owner count, and no entries left, and its `AMM` entry is also deleted. A broken rule fails the transaction only with `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol`.
- `TransfersNotFrozen` ([XLS-77 §3.1.8](../XLS-0077-deep-freeze/README.md#318-invariants)): `AMMClawback` has the `OverrideFreeze` privilege, so it can move funds on a frozen or deep-frozen trust line, with one exception. If the line is an AMM trust line (`lsfAMMNode`) and its issuer does not have `lsfGlobalFreeze`, the privilege does not apply, and the transaction fails with `tecINVARIANT_FAILED` (with `DeepFreeze`). For example, this happens if the issuer of `Asset2` freezes the AMM account's trust line for `Asset2`, and `Asset2` goes to the holder. With `fixCleanup3_4_0`, the exception is removed ([XLS-73.5](./73.5-fix-cleanup-3_4_0/README.md)).
- `ObjectHasPseudoAccount`: with `fixCleanup3_3_0`, a deleted `AMM` entry has an `Account` field, and its AMM account is deleted in the same transaction ([XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md)).

#### 3.3.6. Example JSON

These examples are not taken from a ledger. The pool ratios in the text are for illustration. In each example, the holder owns enough LP Tokens to cover the `Amount`.

##### 3.3.6.1. Only one token is issued by the issuer

Assume we have an AMM pool consisting two tokens FOO and BAR. And the proportion of FOO and BAR is 1:2. And the issuer `rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL` only issues FOO, BAR is issued by some other account.

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Fee": "10",
  "Sequence": 5,
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Asset2": {
    "currency": "BAR",
    "issuer": "rHtptZx1yHf6Yv43s1RWffM3XnEYv3XhRg"
  },
  "Amount": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
    "value": "1000"
  }
}
```

- Upon execution, this transaction enables the issuer `rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL` to claw back at most 1000 FOO owned by holder `rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B` from AMM pool FOO/BAR.
- The transaction will result in the withdrawal of two corresponding assets from the AMM account on the current proportion:
  - The asset issued by the `Account` will be returned to the issuer `Account`. So 1000 FOO will be returned to the issuer `rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL`.
  - The other asset will be transferred back to the holder's wallet. Since the proportion of FOO and BAR is 1:2, and the holder owns enough LP Tokens to cover 1000 FOO, 2000 BAR will be transferred back to the holder's wallet.
  - If `Amount` is not given or its subfield `value` exceeds the holder's available balance, then all the holder's FOO will be clawed back from the AMM pool.
- `tfClawTwoAssets` can not be set because BAR is not issued by the issuer.

##### 3.3.6.2. Both tokens are issued by the same issuer

Assume we have an AMM pool consisting two tokens FOO and BAR. And the proportion of FOO and BAR is 1:2. And the issuer `rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL` issues both FOO and BAR.

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Fee": "10",
  "Sequence": 6,
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Asset2": {
    "currency": "BAR",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Amount": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
    "value": "1000"
  },
  "Flags": 1
}
```

- In this example, `tfClawTwoAssets` is set in the `Flags`, so 1000 FOO and 2000 BAR will both go back to the issuer. (If `tfClawTwoAssets` is not set in the `Flags`, 1000 FOO will go back to the issuer and 2000 BAR will be transferred back to the holder.)
- If `Amount` is not given or its subfield `value` exceeds the holder's available balance, then we will claw back the holder's existing balance of FOO in the AMM pool. And whether BAR will be clawed back or go back to the holder is still determined by the flag `tfClawTwoAssets`.

##### 3.3.6.3. Clawback all the tokens

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Fee": "10",
  "Sequence": 7,
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Asset2": {
    "currency": "BAR",
    "issuer": "rHtptZx1yHf6Yv43s1RWffM3XnEYv3XhRg"
  }
}
```

- Issuer will clawback all of the holder's FOO token balance in the AMM pool by omitting the `Amount` field.
- In this example, since BAR is issued by a different issuer, then `tfClawTwoAssets` is not allowed to be set. All holder's FOO in the AMM pool will be clawed back. And the corresponding BAR will go back to the holder.

##### 3.3.6.4. Clawback all the tokens issued by the same issuer

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Fee": "10",
  "Sequence": 8,
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Asset2": {
    "currency": "BAR",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Flags": 1
}
```

- In this example, both FOO and BAR are issued by the same issuer. So `tfClawTwoAssets` is allowed to be set.
- Since `Amount` is not given and `tfClawTwoAssets` is set, the issuer will clawback all the holder's FOO and the corresponding BAR from the AMM pool. (FOO and BAR clawed back amounts reflect the two-asset withdrawal amounts from redeeming all holder's LPtokens in the AMM pool.)
- `tfClawTwoAssets` is used to determine if BAR will be clawed back or goes back to the holder.

##### 3.3.6.5. Clawback token from a pool containing XRP

```json
{
  "TransactionType": "AMMClawback",
  "Account": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
  "Fee": "10",
  "Sequence": 9,
  "Holder": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B",
  "Asset": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL"
  },
  "Asset2": {
    "currency": "XRP"
  },
  "Amount": {
    "currency": "FOO",
    "issuer": "rPdYxU9dNkbzC5Y2h4jLbVJ3rMRrk7WVRL",
    "value": "1000"
  }
}
```

- In this example, the issuer will clawback 1000 FOO from the AMM pool FOO/XRP. And the corresponding proportion of XRP will go back to the holder.
- Notice XRP can not be clawed back.

### 3.4. Transaction: `Clawback`

The issuer can not claw back from the AMM account using the `Clawback` transaction, with or without the AMMClawback amendment ([XLS-39 §3.3.4.2](../XLS-0039-clawback/README.md#3342-protocol-level-failures)). The `AMMClawback` transaction is needed for the issuer to claw back from an AMM account.

#### 3.4.1. Fields

The fields of this transaction do not change.

#### 3.4.2. Transaction Fee

The fee for this transaction does not change.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Protocol-Level Failures

1. The issuer uses the `Clawback` transaction to claw back from an AMM account. (`tecAMM_ACCOUNT`) With `SingleAssetVault`, the result is `tecPSEUDO_ACCOUNT` ([XLS-39.3 §3.1.1](../XLS-0039-clawback/39.3-single-asset-vault/README.md#311-failure-conditions)).

#### 3.4.4. State Changes

The state changes of this transaction do not change.

#### 3.4.5. Example JSON

The JSON format of this transaction does not change.

## 4. Rationale

This change allows for the creation of AMM pools with clawback-enabled issuers while introducing a new transaction type (`AMMClawback`) for issuers to claw back assets from AMM accounts.

A direct `Clawback` from the AMM account would change one pool balance without a change to the LP tokens, and would take value from every liquidity provider. `AMMClawback` instead redeems the holder's LP tokens in a two-asset withdrawal at the current pool ratio. Thus the other liquidity providers keep the same share of the pool.

The issuer has authority only over its own token. Thus the paired asset goes to the holder, unless the issuer also issues it and sets `tfClawTwoAssets`.

The `AMMDeposit` checks of both pool assets stop a holder from getting a claim on a frozen or unauthorized asset through a deposit of the other pool asset.

## 5. Backwards Compatibility

### 5.1. AMMDeposit for Frozen Asset

Assume we have created an Automated Market Maker (AMM) pool with two assets: A and B. Currently, asset A is frozen for the depositor (the issuer set `lsfGlobalFreeze`, or froze the depositor's trust line for A). The following table outlines whether specific scenarios are allowed or prohibited for the current behavior and proposed behavior:

| Scenario                | Current Behavior | Proposed Behavior |
| ----------------------- | ---------------- | ----------------- |
| Double-Asset Deposit    | Prohibited       | Prohibited        |
| Only Deposit A (frozen) | Prohibited       | Prohibited        |
| Only Deposit B          | Allowed          | Prohibited        |

As illustrated in the table above, the primary change is that when one asset in the AMM pool is frozen, depositing the other asset is no longer allowed.

### 5.2. AMMDeposit for Unauthorized Asset

Assume we have created an Automated Market Maker (AMM) pool with two assets: A and B. The issuer of A has set `lsfRequireAuth` and the holder is not authorized to hold A. The table below summarizes the allowed and prohibited scenarios under the current and proposed behavior:

| Scenario                      | Current Behavior | Proposed Behavior |
| ----------------------------- | ---------------- | ----------------- |
| Double-Asset Deposit          | Prohibited       | Prohibited        |
| Only Deposit A (Unauthorized) | Prohibited       | Prohibited        |
| Only Deposit B                | Allowed          | Prohibited        |

The primary change is that when the holder is not allowed to hold one of the tokens in the AMM pool, depositing the other asset is no longer allowed.

### 5.3. AMMCreate with a Clawback-Enabled Issuer

Suppose an issuer has enabled clawback by setting the `lsfAllowTrustLineClawback` flag through an `AccountSet` transaction. Additionally, two trustlines have been established between the holder and the issuer for currencies A and B.

- **Pre-Amendment Behavior:**
  - If the holder attempts to create an AMM pool (`AMMCreate`) using the pair of trustline assets A and B associated with the issuer, the transaction will fail with a `tecNO_PERMISSION` error.

- **Post-Amendment Behavior:**
  - After the AMMClawback amendment, if the holder submits an `AMMCreate` transaction to create an AMM pool with assets A and B, the transaction will be successful.
  - However, if the issuer wants to claw back assets from the AMM account, they must use the `AMMClawback` transaction instead of the regular `Clawback` transaction.

## 8. Security Considerations

- **Issuer authority.** An issuer can claw back only a token that it issues, and only if it has `lsfAllowTrustLineClawback` and does not have `lsfNoFreeze`. An account can set `lsfAllowTrustLineClawback` only while its owner directory is empty, so a holder can know before it gets the token that the issuer can claw it back. The issuer cannot claw back a paired token that a different account issues.
- **Other liquidity providers.** The withdrawal is proportional, so the other liquidity providers keep the same share of the pool. With `fixAMMv1_3` and `fixAMMClawbackRounding`, the rounding is in favor of the pool.
- **Holder resistance.** Freeze and authorization do not stop the withdrawal. Before `fixCleanup3_4_0`, the frozen transfer invariant can stop it when a pool asset's issuer freezes the AMM account's trust line. With `fixCleanup3_4_0`, neither that invariant nor the holder's reserve stops it, so a holder cannot block a clawback by deleting its trust line and keeping a low XRP balance. Before `fixCleanup3_4_0` and with `fixAMMv1_2`, this blocks a clawback only if the issuer's XRP balance before the fee is also less than the holder's reserve.
- **Pool state.** `AMMClawback` uses the `AMMWithdraw` checks that stop a one-sided withdrawal or a withdrawal of more than the pool holds, and the AMM invariants apply to it.

# Appendix

## Appendix A: rippled Names

The recommended name for the `AMMClawback` transaction type in rippled is `ttAMM_CLAWBACK`.

## Appendix B: Changelog

- [XLS-73.1](./73.1-fix-amm-v1_2/README.md): `fixAMMv1_2`. Holder reserve check for a new trust line.
- [XLS-73.2](./73.2-fix-amm-v1_3/README.md): `fixAMMv1_3`. Rounding in favor of the AMM, and enforced invariants.
- [XLS-73.3](./73.3-fix-amm-clawback-rounding/README.md): `fixAMMClawbackRounding`. Last liquidity provider's `LPTokenBalance`, and rounding with `Amount`.
- [XLS-73.4](./73.4-fix-cleanup-3_3_0/README.md): `fixCleanup3_3_0`. Common freeze checks for `AMMDeposit`, the precision loss check, and the deletion invariant.
- [XLS-73.5](./73.5-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Equal LP tokens claw back all, a zero rounded amount fails, no holder reserve check, and no frozen transfer invariant failure on an AMM trust line.
- [XLS-73.6](./73.6-mptokens-v2/README.md): `MPTokensV2` (XLS-82, Draft). MPT pool assets in `AMMClawback` and `AMMDeposit`.
