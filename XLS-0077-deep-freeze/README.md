<pre>
  xls: 77
  title: Deep Freeze
  description: Enhancement to prevent token misuse by frozen account holders and improve regulatory compliance
  implementation: https://github.com/XRPLF/rippled/pull/5187
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/220
  created: 2024-07-08
  updated: 2026-12-07
</pre>

# Deep-freeze

## 1. Abstract

This amendment empowers token issuers on the XRP Ledger to prevent token misuse by frozen account holders. The document outlines enhancements to the interactions between frozen assets and payments, ensuring that frozen token holders cannot receive funds from accounts other than the issuer until or unless their trustline is unfrozen. These changes will enable token issuers to more easily comply with regulations on the XRPL. For example, prevent tokens from flowing to wallets identified on sanctions lists, thereby enhancing regulatory compliance for use cases such as regulated stablecoins and real-world assets (RWA).

## 2. Motivation

This proposal introduces a new deep-freeze feature for the trustlines that interacts with payment, offers, DEX and AMM. In essence, issuers can stop holders who have been deep-frozen from sending funds to, or receiving funds from, accounts other than the issuer. Payments directly between the issuer and the holder stay allowed.

### 2.1. Amendments

- `DeepFreeze`: the original amendment. It adds the `lsfLowDeepFreeze` and `lsfHighDeepFreeze` flags, the `tfSetDeepFreeze` and `tfClearDeepFreeze` flags of `TrustSet`, the deep-freeze checks of the payment engine, `OfferCreate`, and `NFTokenAcceptOffer`, the `account_lines` fields, and the freeze invariants. The rules in this document apply under `DeepFreeze` unless they name a later amendment.
- `fixEnforceNFTokenTrustlineV2`, as described in [XLS-77.1](./77.1-fix-enforce-nftoken-trustline-v2/README.md):
  - `NFTokenAcceptOffer` also checks the deep freeze of the broker, of the seller that accepts a buy offer, and of the `NFToken` issuer that gets a transfer fee.
- `fixCleanup3_1_3`, as described in [XLS-77.2](./77.2-fix-cleanup-3_1_3/README.md):
  - the deep-freeze flag invariant checks every changed trust line, not only the last one.
- `fixCleanup3_4_0`, as described in [XLS-77.3](./77.3-fix-cleanup-3_4_0/README.md):
  - the transfer invariant lets `AMMClawback` move funds on every frozen AMM trust line, and exempts the First-Loss Capital transfer of a `LoanManage` default.
- `fixCleanup3_5_0`, as described in [XLS-77.4](./77.4-fix-cleanup-3_5_0/README.md):
  - the transfer invariant checks the trust lines of an account only if the account is an issuer on one of them.

Other amendments apply the deep-freeze rule of this document, but their own specifications hold the rules:

- `fixFrozenLPTokenTransfer` ([XLS-30.5 §3.1.1](../XLS-0030-automated-market-maker/30.5-fix-frozen-lp-token-transfer/README.md#311-failure-conditions)): an account that is frozen for a pool asset of an AMM cannot send its LP tokens. A trust line that the issuer has deep frozen is also frozen by the issuer, so the rule applies to it. No deep-freeze rule changes.
- `TokenEscrow`: `EscrowFinish` of an IOU fails with `tecFROZEN` if the trust line of the destination is deep frozen ([XLS-85 §2.6.3.2](../XLS-0085-token-escrow/README.md#2632-protocol-level-failures)). `EscrowCancel` does not check the deep freeze ([XLS-85 §2.7.3.2](../XLS-0085-token-escrow/README.md#2732-protocol-level-failures)).
- `fixCleanup3_3_0` ([XLS-64.1 §3.1.1.2](../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3112-withdrawal-failure-conditions)): a withdrawal from a _pseudo-account_ (AMM, Vault, LoanBroker) fails if the destination is deep frozen for the asset.
- `LendingProtocol` ([XLS-66 §3.1.7](../XLS-0066-lending-protocol/README.md#317-freezelock)): the Lending Protocol transactions check the deep freeze of the accounts that receive the asset.
- `PermissionDelegationV1_1`: the `TrustlineFreeze` and `TrustlineUnfreeze` granular permissions do not allow `tfSetDeepFreeze` or `tfClearDeepFreeze` ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)). A delegated `TrustSet` that sets them needs the full `TrustSet` permission ([XLS-75 §3.3.1.2](../XLS-0075-permission-delegation/README.md#3312-granular-permission-checks)).

## 3. Specification

### 3.1. Ledger Entry: `RippleState`

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

The fields of this ledger entry do not change.

#### 3.1.3. Flags

Two new flags `lsfLowDeepFreeze` and `lsfHighDeepFreeze` are introduced in the `RippleState` (trustline) object.

| Flag Name           | Flag Value   | Description                                                                                                       |
| ------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------- |
| `lsfLowDeepFreeze`  | `0x02000000` | The low account has deep-frozen the trust line, preventing the high account from sending and receiving the asset. |
| `lsfHighDeepFreeze` | `0x04000000` | The high account has deep-frozen the trust line, preventing the low account from sending and receiving the asset. |

A trust line can have a deep-freeze flag only if it also has the regular freeze flag of the same side (see [§3.2.4](#324-failure-conditions) and [§3.1.8](#318-invariants)).

Unlike a regular freeze, a deep freeze has the same effect whichever side set it. The payment engine, `OfferCreate`, and `NFTokenAcceptOffer` treat a trust line as deep frozen if it has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`.

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The reserves of this ledger entry do not change.

#### 3.1.6. Deletion

The deletion rules of this ledger entry do not change.

#### 3.1.7. Freeze/Lock

The Deep-freeze feature is a setting on a trust line. When an issuer enacts Deep-freeze, the following rules apply to the tokens in that trust line:

- Payments can still occur directly between the two parties of the deep-frozen trust line.
- The counterparty of that trust line can _no longer increase or decrease_ its balance on the deep-frozen trust line, except in direct payments to the issuer. The counterparty can only send the deep-frozen currencies directly to the issuer.
- The counterparty can neither send nor receive from others on the deep-frozen trustline.
- The counterparty's offers to buy or sell the tokens in the deep-frozen trustline are considered **unfunded**.
- The balance of a deep-frozen trust line counts as zero when the protocol reads the funds that an account can spend, for example for offers, checks, and NFT buy offers. The `book_offers` RPC also reports these funds as zero (`owner_funds`, `taker_gets_funded`).
- Checks: `CheckCreate` and `CheckCash` use the regular freeze checks. Because a deep freeze needs a regular freeze of the same side, these checks also apply to a deep freeze:
  - `CheckCreate` fails with `tecFROZEN` if the issuer has a global freeze, if the issuer has frozen the trust line of the check owner, or if the destination has frozen its own trust line. The check owner is not checked if it is the issuer, and the destination is not checked if it is the issuer. A trust line that does not exist passes. `CheckCreate` does not check whether the issuer has frozen or deep frozen the trust line of the destination.
  - `CheckCash` fails with `tecPATH_PARTIAL` if the trust line of the check owner for the check amount has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`, because the funds of the owner count as zero.
  - `CheckCash` fails with `tecFROZEN` if the issuer has a global freeze or has frozen the trust line of the destination. The check does not apply if the destination is the issuer. This check runs after the funds check.
  - `CheckCash` delivers the funds with the payment engine, so the rippling rule of [§3.4.3](#343-failure-conditions) also stops a delivery to a trust line that the destination has deep frozen. The result is the result of the payment engine.

An individual address can deep-freeze its trust line to an issuer or financial institution. This has no effect on transactions between the institution and other users. However it does the following:

- It prevents other addresses from sending that financial institution's tokens to the individual address.
- It also prevents the individual address from sending the token to other non-issuer addresses.

#### 3.1.8. Invariants

A transaction that breaks one of these invariants fails with `tecINVARIANT_FAILED`.

1. **Deep freeze without freeze.** After the transaction, no changed, created, or deleted trust line has `lsfLowDeepFreeze` without `lsfLowFreeze`, or `lsfHighDeepFreeze` without `lsfHighFreeze`. This invariant does not depend on the `DeepFreeze` amendment. Before `fixCleanup3_1_3`, only the last trust line that the invariant visits decides the result; see [XLS-77.2](./77.2-fix-cleanup-3_1_3/README.md).
2. **Transfers not frozen.** The invariant groups the trust lines whose balance the transaction changes by currency and by account. Each changed trust line is in the group of both of its accounts. For a group of account `X`, a line is a _sender_ if the balance of the counterparty of `X` on that line goes down, and a _receiver_ if it goes up. A new trust line has a balance of zero before the transaction, and a deleted trust line has a balance of zero after it. For each group:
   1. If the group has no senders or no receivers, it passes: `X` issues tokens or gets them back.
   2. Otherwise, a line of the group fails if `X` has `lsfGlobalFreeze`, if the line has the deep-freeze flag of the side of `X`, or if the line is a sender and has the regular freeze flag of the side of `X`.
   3. A line that fails is allowed if the transaction has the `OverrideFreeze` privilege (only `AMMClawback` has it), and the line does not have `lsfAMMNode` or `X` has `lsfGlobalFreeze`. With `fixCleanup3_4_0`, more transfers are allowed; see [XLS-77.3](./77.3-fix-cleanup-3_4_0/README.md).

   A line that fails, fails the transaction. If the issuer of the currency does not exist, the transaction also fails. Before `DeepFreeze`, the invariant only logs these violations, and the transaction does not fail. With `fixCleanup3_5_0`, the invariant skips some groups; see [XLS-77.4](./77.4-fix-cleanup-3_5_0/README.md).

#### 3.1.9. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.10. Example JSON

The JSON format of this ledger entry does not change.

### 3.2. Transaction: `TrustSet`

#### 3.2.1. Fields

The fields of this transaction do not change.

#### 3.2.2. Flags

Two new flags `tfSetDeepFreeze` and `tfClearDeepFreeze` are introduced in the `TrustSet` transaction.

| Flag Name           | Flag Value   | Description                              |
| ------------------- | ------------ | ---------------------------------------- |
| `tfSetDeepFreeze`   | `0x00400000` | Deep freeze the trust line.              |
| `tfClearDeepFreeze` | `0x00800000` | Clear the deep-freeze on the trust line. |

#### 3.2.3. Transaction Fee

The fee for this transaction does not change.

#### 3.2.4. Failure Conditions

In this section, the _side of the account_ is the side of the trust line that belongs to the `Account` of the transaction: low if `Account` is the low account, otherwise high. The checks are the same for an issuer and for a holder.

##### 3.2.4.1. Data Verification

1. The `DeepFreeze` amendment is not enabled, and the transaction sets `tfSetDeepFreeze` or `tfClearDeepFreeze`. (`temINVALID_FLAG`)

##### 3.2.4.2. Protocol-Level Failures

These checks apply when `DeepFreeze` is enabled, whether or not the trust line exists. For a trust line that does not exist, the current flags are zero.

1. The account has `lsfNoFreeze`, and the transaction sets `tfSetFreeze` or `tfSetDeepFreeze`. (`tecNO_PERMISSION`) Before `DeepFreeze`, `tfSetFreeze` from an account with `lsfNoFreeze` does not fail. An existing trust line does not get the freeze flag, but a trust line that the transaction creates does.
2. The transaction sets `tfSetFreeze` or `tfSetDeepFreeze`, and also sets `tfClearFreeze` or `tfClearDeepFreeze`. (`tecNO_PERMISSION`)
3. After the flags of the transaction are applied to the current flags of the trust line, the side of the account has the deep-freeze flag but not the regular freeze flag. (`tecNO_PERMISSION`) This check rejects:
   - `tfSetDeepFreeze` on a trust line that the account has not frozen, unless the same transaction also sets `tfSetFreeze`. Deep freeze _requires a regular freeze of the same side_.
   - `tfClearFreeze` on a trust line that the account has deep frozen, unless the same transaction also sets `tfClearDeepFreeze`.

#### 3.2.5. State Changes

1. If `tfSetDeepFreeze` is set, the trust line is deep-frozen: `lsfLowDeepFreeze` is set when the low account deep-freezes the trust line, and `lsfHighDeepFreeze` when the high account does.
2. If `tfClearDeepFreeze` is set, the deep-freeze on the trust line is cleared.
3. If the trust line does not exist and the transaction creates it, the new trust line gets the freeze and deep-freeze flags that the transaction sets, on the side of the account. The freeze flags alone do not create a trust line: if `LimitAmount` is zero, no quality is set, and `tfSetfAuth` is not set, the transaction fails with `tecNO_LINE_REDUNDANT`. If the account cannot pay the reserve of the new trust line, the transaction fails with `tecNO_LINE_INSUF_RESERVE`.

#### 3.2.6. Example JSON

The JSON format of this transaction does not change.

### 3.3. Transaction: `OfferCreate`

#### 3.3.1. Fields

The fields of this transaction do not change.

#### 3.3.2. Transaction Fee

The fee for this transaction does not change.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Protocol-Level Failures

Both checks run after the global-freeze checks of the two assets. Check 2 runs after the checks of the issuer of `TakerPays` that are not specific to deep freeze: the issuer must exist (`tecNO_ISSUER`), and the trust line authorization checks must pass.

1. The trust line of the account for `TakerGets` is deep frozen. The funds of the account for `TakerGets` count as zero, so the offer is unfunded. (`tecUNFUNDED_OFFER`)
2. `TakerPays` is not XRP, the account is not the issuer of `TakerPays`, and the trust line of the account for `TakerPays` has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`. (`tecFROZEN`)

#### 3.3.4. State Changes

1. Any existing offers where the owner has been deep-frozen on the `TakerPays` token **can no longer be consumed and will be considered as an _unfunded_ offer that will be implicitly canceled by new Offers that cross it.**
2. An existing offer whose owner has a deep-frozen trust line for its `TakerGets` token has zero funds, so it is also unfunded and is removed in the same way.

#### 3.3.5. Example JSON

The JSON format of this transaction does not change.

### 3.4. Transaction: `Payment`

Payment engine executes paths that are made of steps to connect the sender to the receiver. In general, funds can be deposited into a trustline through one of two steps:

- Rippling
- Order book or AMM

This proposal proposes changes to both steps above to ensure a deep-frozen trustline _cannot_ increase its balance. In the payment engine, offers and AMM pools can be consumed in the path when a cross-currency payment is involved, resulting in a change to the trustline balance. This proposal introduces behavior changes to the order book step when trustlines have been deep-frozen. See [Appendix B](#appendix-b-payment-engine-examples) for examples.

#### 3.4.1. Fields

The fields of this transaction do not change.

#### 3.4.2. Transaction Fee

The fee for this transaction does not change.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Protocol-Level Failures

1. Rippling: **the receipt of funds in a deep-frozen trust line as a result of a rippling step will fail.** A step that moves the token between an account and the issuer fails if the trust line between them has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`, unless the step is the only step of the payment (a direct payment between the issuer and the holder). The same rule stops the holder from sending from the trust line to an account other than the issuer. If no path can deliver the payment, it fails with `tecPATH_DRY`.

#### 3.4.4. State Changes

1. Order book: **if the offer owner has been deep-frozen for the `TakerPays` token (buy amount), the offer is considered to be _unfunded_.** This is not a failure of the `Payment`: the payment engine skips the offer and removes it from the ledger, as it does any other unfunded offer.
2. Order book: if the offer owner has a deep-frozen trust line for the `TakerGets` token (sell amount), the funds of the owner count as zero, so the offer is also unfunded.

#### 3.4.5. Example JSON

The JSON format of this transaction does not change.

### 3.5. Transaction: `NFTokenAcceptOffer`

[XLS-20.7 §3.1.1.1](../XLS-0020-non-fungible-tokens/20.7-deep-freeze/README.md#3111-protocol-level-failures) lists the same rules as a patch to the NFT specification.

#### 3.5.1. Fields

The fields of this transaction do not change.

#### 3.5.2. Transaction Fee

The fee for this transaction does not change.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Protocol-Level Failures

1. The account that pays the IOU (the buy offer owner, or `Account` when it accepts a sell offer in direct mode) has a deep-frozen trust line for it. Its funds count as zero. (`tecINSUFFICIENT_FUNDS`)
2. `NFTokenSellOffer` is present, its `Amount` is not XRP, and the issuer of the `Amount` does not exist. (`tecNO_ISSUER`)
3. `NFTokenSellOffer` is present, its `Amount` is not XRP, the seller (the sell offer owner) is not the issuer of the `Amount`, and the trust line of the seller for the `Amount` has `lsfLowDeepFreeze` or `lsfHighDeepFreeze`. (`tecFROZEN`) This check applies in direct and brokered mode.

With `fixEnforceNFTokenTrustlineV2`, more accounts that receive the IOU are checked; see [XLS-77.1](./77.1-fix-enforce-nftoken-trustline-v2/README.md).

#### 3.5.4. State Changes

The state changes of this transaction do not change.

#### 3.5.5. Example JSON

The JSON format of this transaction does not change.

### 3.6. RPC: `account_lines`

#### 3.6.1. Request Fields

The request fields of this RPC do not change.

#### 3.6.2. Response Fields

Each object in the `lines` array can have two more fields:

| Field Name         | JSON Type | Description                                                                         |
| ------------------ | --------- | ----------------------------------------------------------------------------------- |
| `deep_freeze`      | `boolean` | `true` if the requested account has deep frozen this trust line. Omitted otherwise. |
| `deep_freeze_peer` | `boolean` | `true` if the peer account has deep frozen this trust line. Omitted otherwise.      |

#### 3.6.3. Failure Conditions

The failure conditions of this RPC do not change.

#### 3.6.4. Example Request

The request format of this RPC does not change.

#### 3.6.5. Example Response

An item of `lines` for a trust line that the requested account (the issuer) has frozen and deep frozen:

```json
{
  "account": "rPEPPER7kfTD9w2To4CQk6UCfuHM9c6GDY",
  "balance": "-10",
  "currency": "USD",
  "freeze": true,
  "deep_freeze": true,
  "limit": "0",
  "limit_peer": "100",
  "quality_in": 0,
  "quality_out": 0
}
```

## 4. Rationale

### 4.1. Why can't we embed the disallow-receiving into the existing freeze without introducing a new flag?

Altering the existing freeze functionality to disallow receiving would be a significant breaking change, potentially disrupting the workflows of current users. Instead, it is preferable to introduce a configurable flag, offering additional flexibility without affecting the existing behavior.

### 4.2. Why can't this be a separate feature named "block-receiving"?

The block-receiving feature shares similarities with the existing freeze functionality, as both aim to prevent unauthorized or blacklisted parties from transferring funds. Creating it as a separate feature would introduce unnecessary complexities, such as the need to add a new account-level flag to toggle the feature. Integrating it into the existing framework avoids these complications while maintaining consistency.

### 4.3. AMM

The AMM step of the payment engine does not require any changes because, currently, an AMM step fails if the AMM account is frozen for any involved asset. Since a deep-frozen asset would already be regularly frozen, no additional checks are needed when an asset is deep-frozen. A payment through an AMM to or from a deep-frozen holder fails at the rippling step between the holder and the issuer (§3.4.3).

### 4.4. `AMMWithdraw` Transaction

This proposal does not change the `AMMWithdraw` transaction. Before `fixCleanup3_3_0`, `AMMWithdraw` fails with `tecFROZEN` if the issuer has frozen the trust line of the account, so a deep freeze that the issuer set stops the withdrawal. A deep freeze that the holder set on its own trust line does not. With `fixCleanup3_3_0`, a regular freeze does not stop a withdrawal to the account itself, but a withdrawal to an account that is deep frozen for the asset fails with `tecFROZEN`, and a global freeze or a freeze of the AMM account for the asset still fails the withdrawal. A withdrawal to the issuer of the asset passes these checks ([XLS-64.1 §3.1.1.2](../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3112-withdrawal-failure-conditions)).

### 4.5. Why does a deep freeze have the same effect from either side?

A regular freeze from one side only stops the other side from sending. A deep freeze stops the token from moving into or out of the trust line, except in a direct payment with the issuer. The payment engine, `OfferCreate`, and `NFTokenAcceptOffer` check both deep-freeze flags, so a holder that deep-freezes its own trust line also stops the token from moving through it.

## 5. Security Considerations

- **Freeze guarantee.** A deep freeze removes the ability of a holder to get more of the token or to send it to an account other than the issuer. A holder can still pay the issuer, and the issuer can still pay the holder. An issuer that must stop the holder from receiving the token from, or sending it to, third parties must use a deep freeze, not only a regular freeze.
- **No Freeze.** An account with `lsfNoFreeze` cannot set a regular freeze or a deep freeze. Holders can rely on `lsfNoFreeze` to know that the issuer cannot freeze or deep-freeze their trust lines.
- **Order of flags.** A deep freeze needs a regular freeze of the same side, and that regular freeze cannot be cleared while the deep freeze is set. So a side is never deep frozen without being frozen, and every rule that checks the regular freeze of a side also applies when that side has set a deep freeze. The deep-freeze invariant (§3.1.8) makes this a ledger invariant.
- **Offers.** An offer whose owner is deep frozen cannot be used, and the payment engine removes it. A deep freeze can therefore cause the offers of the holder to be deleted without action from the holder.
- **Backstop.** If a transaction moves frozen funds through a path that the checks do not cover, the transfer invariant (§3.1.8) fails the transaction. Some transfers are exempt: `AMMClawback`, and with `fixCleanup3_4_0` a `LoanManage` default. In the group of an issuer, the invariant checks only the freeze flags of the issuer side, so it does not check a deep freeze that only the holder set. The transaction checks stop those transfers.
- **Other transaction types.** A transaction type that moves IOUs without the payment engine must check the deep freeze of the receiver itself. The XLS of each such transaction states its checks (see §2.1).

# Appendix

## Appendix A: FAQ

### A.1: How does MPT freeze/lock behavior differ from IOU?

The MPT freeze/lock functionality differs somewhat from how IOUs work today. When an MPT holder is locked, they cannot send or receive MPT payments, so a single flag is sufficient. In contrast, for IOUs, the regular freeze only disallows sending. If the issuer wants to block receiving as well, they must apply a deep-freeze.

## Appendix B: Payment Engine Examples

### B.1: Rippling

Let's take a look at an example of how deep-freeze impacts rippling:

```
+-------+           USD           +---------+           USD           +-------+
| Alice | ----------------------> | Gateway | ----------------------> |  Bob  |
+-------+                         +---------+ (Bob is deep-frozen)    +-------+
```

Consider the following scenario:

1. Issuer account issues USD to both Alice and Bob, each of which has a trustline.
2. Issuer deep-freezes Bob's trustline by submitting a `TrustSet` with `tfSetFreeze` and `tfSetDeepFreeze` flags.
3. Alice attempts to send a USD `Payment` to Bob. The transaction _fails_ because Bob's USD trustline has been deep-frozen and can no longer receive funds.

### B.2: Order Book

Let's take a look at an example of how deep-freeze impacts order book:

```
                                                                 Bob's Offer
+-------+         USD            +---------+        USD       +--------------+      XRP     +-------+
| Alice | ---------------------> | Gateway | ---------------> | Sell: 100 XRP| -----------> | Carol |
+-------+     SendMax: 100 USD   +---------+                  +--------------+              +-------+
              Amount: 100 XRP                                 | Buy: 100 USD |
                                                              +--------------+
                                                            (Bob is deep-frozen)
```

Consider the following scenario:

1. Issuer account issues USD to both Alice and Bob, each of which has a trustline.
2. Issuer deep-freezes Bob's trustline by submitting a `TrustSet` with `tfSetFreeze` and `tfSetDeepFreeze` flags.
3. Alice attempts to send XRP to Carol through a `Payment` transaction using Bob's offer to exchange USD for XRP. Alice fails to send XRP to Carol because Bob's offer is unfunded due to the deep-frozen trustline.

## Appendix C: Changelog

- [XLS-77.1](./77.1-fix-enforce-nftoken-trustline-v2/README.md): `fixEnforceNFTokenTrustlineV2`. More deep-freeze checks in `NFTokenAcceptOffer`.
- [XLS-77.2](./77.2-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`. The deep-freeze flag invariant checks every changed trust line.
- [XLS-77.3](./77.3-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Transfer invariant exemptions for `AMMClawback` on AMM trust lines and for a `LoanManage` default.
- [XLS-77.4](./77.4-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. The transfer invariant skips accounts that are not an issuer on any changed trust line.
