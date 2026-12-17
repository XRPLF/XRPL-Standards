<pre>
  xls: 39
  title: Clawback Support
  description: Enabling clawback for IOUs to meet regulatory requirements
  implementation: https://github.com/XRPLF/rippled/pull/4553
  author: Nikolaos D. Bougalis <nikb@bougalis.net>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/94
  created: 2023-03-04
  updated: 2026-12-15
</pre>

# Clawback Support

## 1. Abstract

Although the XRP Ledger offers rich support for [tokens](https://xrpl.org/tokens.html) (a.k.a. IOUs or issued assets), including offering issuers the ability to [freeze](https://xrpl.org/freezes.html) issuances, in order to meet regulatory requirements, some issuers need to be able to go further, by having the ability to "[clawback](https://en.wikipedia.org/wiki/Clawback)" their issued assets. **Trust-line tokens can be clawed back by an issuer if, and only if, `lsfAllowTrustLineClawback` is set.** Under `MPTokensV1`, an issuer can claw back an MPT only if `lsfMPTCanClawback` is set on the `MPTokenIssuance`.

:bangbang: This proposal deals only with issued assets. **The proposed clawback
support _cannot_ be used to claw back XRP.**

## 2. Motivation

Jurisdictions may require issuers of digital assets to have a way to recover funds in certain circumstances. The `Clawback` feature can provide a way to comply with these regulations.

### 2.1. Amendments

- `Clawback`: the original amendment. It adds the `lsfAllowTrustLineClawback` flag, the `asfAllowTrustLineClawback` `AccountSet` flag, and the `Clawback` transaction for trust-line tokens. The amendment is retired, so the behavior in this specification applies on every ledger.
- `MPTokensV1`, as described in [XLS-39.1](./39.1-mptokens-v1/README.md) and [XLS-33 §3.9](../XLS-0033-multi-purpose-tokens/README.md#39-transaction-clawback):
  - lets `Clawback` claw back an MPT, with the `Holder` field.
- `AMMClawback`, as described in [XLS-39.2](./39.2-amm-clawback/README.md) and [XLS-73 §3.4](../XLS-0073-amm-clawback/README.md#34-transaction-clawback):
  - lets `AMMCreate` use a token whose issuer has `lsfAllowTrustLineClawback`. `Clawback` from an AMM account still fails; the issuer uses `AMMClawback`.
- `SingleAssetVault`, as described in [XLS-39.3](./39.3-single-asset-vault/README.md) and [XLS-64 §3.2.2](../XLS-0064-pseudo-account/README.md#322-failure-conditions):
  - makes `Clawback` fail when the holder is a _pseudo-account_ (`tecPSEUDO_ACCOUNT`).
- `Sponsor`, as described in [XLS-39.4](./39.4-sponsor/README.md) and [XLS-68 §3.6.3.4](../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored):
  - lets a sponsor pay the fee of `Clawback` and `AccountSet`, puts both on the reserve-sponsorship allow-list, and releases the sponsored reserve of the holder's side of a trust line that `Clawback` returns to its default state.
- `PermissionDelegationV1_1`, as described in [XLS-39.5](./39.5-permission-delegation-v1_1/README.md) and [XLS-75 §3.2.3.3](../XLS-0075-permission-delegation/README.md#3233-non-delegable-transactions):
  - makes `Clawback` delegable. `AccountSet` is not delegable, and no granular permission lets a delegate set `asfAllowTrustLineClawback`.
- `MPTokensV2` (Draft), as described in [XLS-39.6](./39.6-mptokens-v2/README.md) and [XLS-82 §2.15](../XLS-0082-mpt-dex/README.md#215-invariants):
  - makes the `Clawback` invariants that do not fail the transaction fail it, and adds invariants for an MPT balance change.

`DynamicMPT` ([XLS-94 §3.3](../XLS-0094-dynamic-MPT/README.md#33-transaction-mptokenissuanceset)) lets an MPT issuer set `lsfMPTCanClawback` after it creates the issuance. It does not change the `Clawback` transaction.

## 3. Specification

This proposal introduces no new on ledger structures. It introduces one new transaction: `Clawback`, gated by the `Clawback` amendment. That amendment is retired.

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

The fields of this ledger entry do not change.

#### 3.1.3. Flags

This proposal introduces 1 additional flag for the `Flags` field of `AccountRoot`:

| Flag Name                   | Flag Value   | Description                                                                          |
| --------------------------- | ------------ | ------------------------------------------------------------------------------------ |
| `lsfAllowTrustLineClawback` | `0x80000000` | Trust-line tokens can be clawed back by an issuer if, and only if, this flag is set. |

Clawback is disabled by default. The account must set this flag through an [`AccountSet`](#32-transaction-accountset) transaction.

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The reserves of this ledger entry do not change.

#### 3.1.6. Deletion

The deletion rules of this ledger entry do not change.

#### 3.1.7. Invariants

1. After `lsfAllowTrustLineClawback` has been successfully set, it cannot be reverted: IF `<AccountRoot>.Flags` has `lsfAllowTrustLineClawback` set THEN `<AccountRoot>'.Flags` has `lsfAllowTrustLineClawback` set. No transaction clears the flag: `AccountSet` has no `ClearFlag` handling for it.

#### 3.1.8. RPC Name

The RPC name of this ledger entry does not change. The `account_info` RPC reports `lsfAllowTrustLineClawback` as `allowTrustLineClawback` in `account_flags`.

#### 3.1.9. Example JSON

The JSON format of this ledger entry does not change.

### 3.2. Transaction: `AccountSet`

#### 3.2.1. Fields

The fields of this transaction do not change.

#### 3.2.2. Flags

| Flag Name                   | Flag Value | Description                                      |
| --------------------------- | ---------- | ------------------------------------------------ |
| `asfAllowTrustLineClawback` | `16`       | Sets `lsfAllowTrustLineClawback` on the account. |

`asfAllowTrustLineClawback` is valid only in `SetFlag`. A `ClearFlag` of `asfAllowTrustLineClawback` is not an error, and it has no effect.

#### 3.2.3. Transaction Fee

The fee for this transaction does not change.

#### 3.2.4. Failure Conditions

##### 3.2.4.1. Data Verification

1. `SetFlag` and `ClearFlag` are both `asfAllowTrustLineClawback` (`temINVALID_FLAG`).

##### 3.2.4.2. Protocol-Level Failures

1. The account attempts to set `lsfAllowTrustLineClawback` while `lsfNoFreeze` is set, because clawback cannot be enabled on an account that has already disclaimed the ability to freeze trustlines (`tecNO_PERMISSION`).
2. The account attempts to set `lsfAllowTrustLineClawback` and its owner directory is not empty, meaning the account has any entry in its owner directory. This includes trust lines that other accounts opened to it and objects sent to it, such as escrows, checks, payment channels, or credentials (`tecOWNERS`).
3. Reversely, the account attempts to set `lsfNoFreeze` while `lsfAllowTrustLineClawback` is set (`tecNO_PERMISSION`).

Checks 1 and 2 also run when `lsfAllowTrustLineClawback` is already set. Thus an account that has the flag and has entries in its owner directory gets `tecOWNERS` if it sets the flag again.

#### 3.2.5. State Changes

1. When the transaction sets `asfAllowTrustLineClawback`, sets `lsfAllowTrustLineClawback` on the account. After this flag has been successfully set, it cannot be reverted, and the account permanently gains the ability to clawback on trustlines.

#### 3.2.6. Example JSON

The JSON format of this transaction does not change.

### 3.3. Transaction: `Clawback`

The **`Clawback`** transaction modifies a trustline object, or under `MPTokensV1` an `MPToken` object. The transaction supports all the existing "common" fields for a transaction.

#### 3.3.1. Fields

| Field Name      | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                                              |
| --------------- | ----------- | --------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes         | string    | UINT16        | `Clawback`    | Indicates the new transaction type **`Clawback`**. The integer value is `30`. The recommended name is `ttCLAWBACK`.                      |
| Account         | Yes         | string    | ACCOUNT       | N/A           | Indicates the account which is executing this transaction.                                                                               |
| Amount          | Yes         | object    | AMOUNT        | N/A           | The amount to claw back. For a trust-line token, `issuer` is the counterparty (the holder). For an MPT, `Holder` names the counterparty. |
| Holder          | Conditional | string    | ACCOUNT       | N/A           | Required for an MPT `Amount`. Must be absent otherwise. `MPTokensV1`: the MPT holder to claw back from.                                  |

##### 3.3.1.1. `Account`

The account **MUST** be the issuer of the asset being clawed back. Note that in the XRP Ledger, trustlines are bidirectional and, under some configurations, both sides can be seen as the "issuer" of an asset. In this specification, the term issuer is used to mean the side of the trustline that has an outstanding balance (i.e. 'owes' the issued asset) that it wishes to claw back.

##### 3.3.1.2. `Amount`

It is not an error if the amount exceeds the holder's balance; in that case, the maximum available balance is clawed back. The available balance ignores freezes, so the issuer can claw back from a frozen or deep-frozen trustline, also when `lsfGlobalFreeze` is set.

For a trust-line token, the new balance is rounded to the precision of the token amount. If `Amount` is too small to change the holder's balance at that precision, the transaction succeeds and the balance does not change.

:bangbang: For a trust-line token, the sub-field `issuer` within `Amount` represents the token holder's address instead of the issuer's.

`MPTokensV1`: `Amount` can also be an MPT amount. Then the `Holder` field names the holder, and `mpt_issuance_id` names the MPT ([XLS-39.1](./39.1-mptokens-v1/README.md)).

#### 3.3.2. Flags

The universal transaction flags that are applicable to all transactions (e.g., `tfFullyCanonicalSig`) are valid. This proposal introduces no new transaction-specific flags.

#### 3.3.3. Transaction Fee

This transaction uses the standard transaction fee.

`PermissionDelegationV1_1`: `Clawback` is delegable ([XLS-39.5](./39.5-permission-delegation-v1_1/README.md)).

#### 3.3.4. Failure Conditions

##### 3.3.4.1. Data Verification

1. `Flags` has a bit set other than the universal transaction flags (`temINVALID_FLAG`).
2. `Amount` is not an MPT and `Holder` is present (`temMALFORMED`). This check also applies when `Amount` is XRP.
3. `Amount` is a trust-line token and the counterparty listed in `Amount` is the same as the `Account` issuing this transaction (`temBAD_AMOUNT`).
4. `Amount` is XRP (`temBAD_AMOUNT`).
5. `Amount` is a trust-line token and is zero or negative (`temBAD_AMOUNT`).
6. `MPTokensV1`: `Amount` is an MPT and the `MPTokensV1` amendment is not enabled (`temDISABLED`).
7. `MPTokensV1`: `Amount` is an MPT and `Holder` is absent (`temMALFORMED`).
8. `MPTokensV1`: `Amount` is an MPT and `Holder` is the same as `Account` (`temMALFORMED`).
9. `MPTokensV1`: `Amount` is an MPT and is zero, negative, or more than `0x7FFFFFFFFFFFFFFF` (`temBAD_AMOUNT`).

##### 3.3.4.2. Protocol-Level Failures

The holder is the `issuer` of `Amount` for a trust-line token, and `Holder` for an MPT.

1. The `Account` or the holder account does not exist (`terNO_ACCOUNT`).
2. `SingleAssetVault`: the holder is a _pseudo-account_ ([XLS-39.3](./39.3-single-asset-vault/README.md)) (`tecPSEUDO_ACCOUNT`).
3. The holder is an AMM account, that is, it has `AMMID` (`tecAMM_ACCOUNT`). To claw back from an AMM, the issuer uses `AMMClawback` ([XLS-39.2](./39.2-amm-clawback/README.md)). With `SingleAssetVault`, check 2 fails first for an AMM account.

For a trust-line token:

4. **Trust-line tokens can be clawed back by an issuer if, and only if, `lsfAllowTrustLineClawback` is set.** The transaction is attempted while `lsfAllowTrustLineClawback` is unset, or while `lsfNoFreeze` is set on the `Account` (`tecNO_PERMISSION`).
5. There is no trustline between the `Account` and the holder for the currency (`tecNO_LINE`).
6. The `Account` is not the issuer side of the trustline, that is, the trustline balance shows that the `Account` holds the token and the counterparty does not (`tecNO_PERMISSION`).
7. The holder's balance of the token, ignoring freezes, is zero or less (`tecINSUFFICIENT_FUNDS`).

`MPTokensV1`, for an MPT ([XLS-39.1](./39.1-mptokens-v1/README.md)):

8. The `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`).
9. The `MPTokenIssuance` does not have `lsfMPTCanClawback` set (`tecNO_PERMISSION`).
10. The `Account` is not the `Issuer` of the `MPTokenIssuance` (`tecNO_PERMISSION`).
11. The holder does not have an `MPToken` for the issuance (`tecOBJECT_NOT_FOUND`).
12. The holder's `MPTAmount`, ignoring locks and authorization, is zero (`tecINSUFFICIENT_FUNDS`).

#### 3.3.5. State Changes

For a trust-line token:

1. Moves the lesser of `Amount` and the holder's balance (ignoring freezes) from the holder back to the issuer, and adjusts the balance of the trustline accordingly.
2. If the holder's balance goes from positive to zero or less, the holder's side of the trustline is otherwise in its default state (the holder's `NoRipple` flag differs from the holder's `lsfDefaultRipple` setting, the holder's freeze flag is not set (the issuer's freeze flag is not checked), the holder's limit is 0, and the holder's quality in and out are 0), and the holder's reserve flag is set: clears the holder's reserve flag and decreases the holder's `OwnerCount` by one. `Sponsor`: if a sponsor carries the reserve of the holder's side, the sponsor's count also decreases, and the holder's `HighSponsor` or `LowSponsor` field is removed ([XLS-39.4](./39.4-sponsor/README.md)).
3. If state change 2 applies, the balance is then zero, and the issuer's reserve flag is clear, removes the trustline.

`MPTokensV1`, for an MPT:

4. Decreases the holder's `MPToken.MPTAmount` and the `MPTokenIssuance.OutstandingAmount` by the lesser of `Amount` and the holder's `MPTAmount`. Locks and authorization are ignored. The `LockedAmount` of the `MPToken` does not change. The `MPToken` is not deleted.

#### 3.3.6. Invariants

These invariants apply to `Clawback`. They have no amendment gate.

1. When `Clawback` succeeds, at most one `RippleState` entry and at most one `MPToken` entry change.
2. When `Clawback` succeeds with a trust-line token and exactly one `RippleState` entry changes, the holder's balance after the transaction is not negative.
3. When `Clawback` fails, no `RippleState` entry and no `MPToken` entry change.

A violation of rules 1 to 3 fails the transaction.

`MPTokensV2` (Draft): the transaction also fails when a `RippleState` entry and an `MPToken` entry both change, when exactly one entry changes and it is not of the `Amount` type, and, for a trust-line token, when `Amount` is zero or negative, when the changed `RippleState` entry is not the trustline between the holder and `Account`, or when the holder's balance increases or is not equal to the rounded result of subtracting the lesser of `Amount` and the balance before the transaction from that balance. The amendment also adds checks for an MPT balance change ([XLS-39.6](./39.6-mptokens-v2/README.md)).

These general invariants also apply to `Clawback`:

- The freeze invariant ([XLS-77 §3.1.8](../XLS-0077-deep-freeze/README.md#318-invariants)) does not block `Clawback`. The funds go only to the issuer, and a transfer to the issuer is not checked for freezes.
- MPT issuance and `MPToken` ([XLS-33 §3.1.8](../XLS-0033-multi-purpose-tokens/README.md#318-invariants), rule 6, and [XLS-33 §3.2.7](../XLS-0033-multi-purpose-tokens/README.md#327-invariants), rule 5): `Clawback` creates and deletes no `MPTokenIssuance` and no `MPToken`. A violation fails the transaction.
- MPT balance ([XLS-33 §3.1.8](../XLS-0033-multi-purpose-tokens/README.md#318-invariants), rule 2): the change in `OutstandingAmount` equals the sum of the changes in `MPTAmount` and `LockedAmount` of all `MPToken` entries of the MPT. Under `MPTokensV2` or `fixCleanup3_4_0`, a violation fails the transaction ([XLS-33.7](../XLS-0033-multi-purpose-tokens/33.7-fix-cleanup-3_4_0/README.md)).

#### 3.3.7. Example JSON

```json
{
  "TransactionType": "Clawback",
  "Account": "rp6abvbTbjoce8ZDJkT6snvxTZSYMBCC9S",
  "Amount": {
    "currency": "FOO",
    "issuer": "rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW",
    "value": "314.159"
  },
  "Flags": 0,
  "Fee": "10",
  "Memos": [
    {
      "Memo": {
        "MemoType": "526561736f6e",
        "MemoData": "5468697320636c61776261636b2077617320617574686f72697a6564206279204a6f652e"
      }
    }
  ]
}
```

In execution, this transaction would claw back at most **314.159 FOO** issued by `rp6abvbTbjoce8ZDJkT6snvxTZSYMBCC9S` and held by `rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW`. If `rsA2LpzuawewSBQXkiju3YQTMzW13pAAdW` did not have a trustline set up, the error `tecNO_LINE` would be returned and a fee would be consumed. If the trustline's balance is `0`, the error is `tecINSUFFICIENT_FUNDS`.

## 4. Rationale

Clawback is disabled by default and requires the issuer to have an empty owner directory (i.e., no existing trustlines, offers, etc) before the issuer is allowed to enable this feature. This design prefers a cautious approach where the issuer needs to take overt action to enable clawback capabilities. This helps ensure that token holders are aware of the possibility of clawback before they choose to hold any particular token.

### 4.1. Advantages and Disadvantages

**Advantages**

- Issuers that are restricted from issuing on ledger because of regulatory requirements requiring the ability to clawback funds will be able to issue tokens.
- By being able to "clawback" issuers can ensure that the "on-chain" view is representative of the balance.
- Compared to other on-ledger features (e.g. freeze), clawback is minimal and trivial to implement.
- `Clawback` is disabled by default, this gives token holders more confidence that they won't be clawed back randomly.

**Disadvantages**

- Introduces an additional transaction, along with the complexity that comes with that.
- Issuers now get additional power, which may be concerning to token holders.
- Requires additional documentation, including highlighting the fact that clawback cannot be applied to XRP.

## 5. Backwards Compatibility

No backward compatibility issues found.

### 5.1. Compatibility with Automated Market Maker (XLS-30)

The Automated Market Maker (AMM) gives an account the ability to deposit issued tokens into AMM instance pool, in the form of `LPToken`. `Clawback` cannot claw back from an AMM account (`tecAMM_ACCOUNT`, or `tecPSEUDO_ACCOUNT` with `SingleAssetVault`). Before the `AMMClawback` amendment, `AMMCreate` fails with `tecNO_PERMISSION` if either of the tokens' issuers enabled the `lsfAllowTrustLineClawback` flag on their account ([XLS-30 §3.4.3.2](../XLS-0030-automated-market-maker/README.md#3432-protocol-level-failures), check 9).

`AMMClawback` ([XLS-73 §3.2](../XLS-0073-amm-clawback/README.md#32-transaction-ammcreate)) lets such an AMM be created, and adds the `AMMClawback` transaction ([XLS-73 §3.3](../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback)) to claw back from an AMM pool. See [XLS-39.2](./39.2-amm-clawback/README.md).

### 5.2. Compatibility with Token Escrow (XLS-85)

`TokenEscrow` ([XLS-85 §2.5.4](../XLS-0085-token-escrow/README.md#254-state-changes)) lets an account lock issued tokens in an escrow. The locked tokens of a trust-line token move out of the holder's trustline, and the locked tokens of an MPT move from `MPTAmount` to `LockedAmount`. Thus `Clawback` cannot claw them back while they are in the escrow. [XLS-34](../XLS-0034-paychan-escrow-for-tokens/README.md), an earlier proposal for token escrows and payment channels, is Withdrawn.

### 5.3. Compatibility with Cross-Chain Bridges (XLS-38)

`XChainCreateBridge` fails with `tecNO_PERMISSION` when the bridge asset on the chain of the transaction is a trust-line token whose issuer has `lsfAllowTrustLineClawback` ([XLS-38 §3.5.3.2](../XLS-0038-cross-chain-bridge/README.md#3532-protocol-level-failures)). A clawback would break the rule that the locked funds back the wrapped funds. `XChainBridge` is obsolete in rippled 3.5.0: validators cannot vote for it.

### 5.4. Other Clawback Transactions

These transactions claw back funds that a ledger object holds, and use the same issuer flags as `Clawback`:

- `AMMClawback` ([XLS-73 §3.3](../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback)) claws back from an AMM pool.
- `VaultClawback` ([XLS-65 §3.7](../XLS-0065-single-asset-vault/README.md#37-transaction-vaultclawback)) claws back from a Vault.
- `LoanBrokerCoverClawback` ([XLS-66 §3.7](../XLS-0066-lending-protocol/README.md#37-transaction-loanbrokercoverclawback)) claws back the first-loss capital of a `LoanBroker`.
- `ConfidentialMPTClawback` ([XLS-96 §3.10](../XLS-0096-confidential-mpt/README.md#310-transaction-confidentialmptclawback)) claws back a confidential MPT balance. It needs `lsfMPTCanClawback`.

## 6. Test Plan

Test cases need to ensure the following:

- The account that signs and submits `Clawback` transaction must be the token issuer
- Token issuer cannot clawback from themselves
- `Clawback` of a trust-line token adheres to account flags `lsfAllowTrustLineClawback`, `lsfGlobalFreeze` and `lsfNoFreeze`
- The issuer is only able to claw back the specific amount of funds that specified in the transaction, but can't exceed the maximum amount of funds the holder has
- Test that the `Clawback` feature does not interfere with any other features of the token, such as Offers

## 7. Security Considerations

Clawback gives an issuer power over balances that holders consider their own. These rules limit that power:

- An issuer can enable clawback only while its owner directory is empty. Thus no trustline to the issuer exists when the flag is set, and every holder can see the flag before they create a trustline.
- The flag cannot be cleared. An issuer without the flag cannot claw back trust-line tokens until its owner directory is empty and it sets the flag.
- `lsfAllowTrustLineClawback` and `lsfNoFreeze` exclude each other. An issuer that has given up the ability to freeze cannot claw back trust-line tokens. MPT clawback depends only on `lsfMPTCanClawback`.
- Only the issuer side of a trustline can claw back, and only up to the holder's balance. A clawback cannot make a balance negative or create a trustline.
- `Clawback` cannot take funds from an AMM account. A partial removal of an AMM pool asset outside the AMM transactions would break the pool's accounting. `AMMClawback` handles that case.
- Clawback cannot be used on XRP.
