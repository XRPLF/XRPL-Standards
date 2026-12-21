<pre>
  xls: 30.11
  title: AMM Owned Entries and LP Token Authorization
  description: Limits the entries an AMM account may own, requires pool asset authorization to get LP tokens, and adds AMMBid price and burn checks
  implementation: https://github.com/XRPLF/rippled/pull/8181; https://github.com/XRPLF/rippled/commit/9660c6069ac303f9cc7797c9cbdfc55d2e83fc59; https://github.com/XRPLF/rippled/commit/0641a6607abbd11f3a0b30d6b63576b5a1321a79; https://github.com/XRPLF/rippled/commit/f342fbfbf6ba77fdba0f330d3fd057c067e9990b; https://github.com/XRPLF/rippled/commit/291be0270ec5d9f6788d8eadf56934b22ac9215d; https://github.com/XRPLF/rippled/commit/d7560e2c234abaa862e55a4b54f9a5da2a7a9a0e
  author: Timur Yalymov (@tyalymov), Denis Angell (@dangell7), Chenna Keshava B S <ckeshavabs@ripple.com>, Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-11-25
  updated: 2026-12-07
</pre>

# 30.11 AMM Owned Entries and LP Token Authorization

## 1. Abstract

The `fixCleanup3_5_0` amendment makes these changes to the parent [XLS-30](../README.md):

- **Pseudo-account directory contents.** [XLS-64.4 §3.1.1](../../XLS-0064-pseudo-account/64.4-fix-cleanup-3_5_0/README.md#311-invariants) requires every entry that a transaction adds to a _pseudo-account_'s owner directory to be one that the owning object's specification allows. This patch lists the entries an AMM _pseudo-account_ may own.
- **LP token authorization.** An account must be authorized for both pool assets of an AMM to bid with its LP tokens, to buy them with an offer, to get them from or return them to the AMM account in a payment, or to pay or get them in an NFT offer (this also needs `fixEnforceNFTokenTrustlineV2`).
- **Zero price or burn.** `AMMBid` fails if the price or the LP tokens to burn round to zero.
- **LP token floor.** `AMMBid` fails if the burn leaves too few LP tokens for the pool.

All other parent behavior is unchanged.

## 2. Motivation

An AMM _pseudo-account_ cannot sign transactions, so an entry linked into its owner directory that the AMM does not manage could never be removed, and would block deletion of the AMM. Listing the entries the AMM manages lets the invariant reject any other entry.

An LP token is a claim on both pool assets. An account that is not authorized to hold a pool asset could get that claim through the LP token, and so go around the issuer's `lsfRequireAuth`.

In an AMM with a very small `LPTokenBalance` compared to its pool, the `AMMBid` price and burn can round to zero LP tokens. The bidder then gets the slot for nothing. A burn can also reduce the `LPTokenBalance` so much that the rounding of later deposits and withdrawals is too coarse.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Invariants

When the amendment is enabled, each entry that a transaction adds to the owner directory of the AMM _pseudo-account_ (the `AccountRoot` with `AMMID`) must be one of these:

- the `AMM` entry identified by `AMMID`;
- its holding of `AMM.Asset` or `AMM.Asset2`: the `RippleState` for an IOU, or the `MPToken` for an MPT (with `MPTokensV2`). XRP has no holding entry;
- a `RippleState` for the AMM's LP token in which the _pseudo-account_ is one side.

Entries that are already in the owner directory are not checked. When the amendment is not enabled, the entries the AMM _pseudo-account_ owns are not checked.

### 3.2. LP Token Authorization

An account is _authorized for the LP token_ when, for each of the two pool assets of the AMM:

- for an IOU, the issuer exists (else `tecNO_ISSUER`), and the account is the issuer of the asset or passes the weak authorization check: if the issuer has `lsfRequireAuth`, the account has a trust line that the issuer authorized (else `tecNO_AUTH`, or `tecNO_LINE` if the account has no trust line). With `fixCleanup3_4_0`, a _pseudo-account_ with a trust line that the issuer did not authorize also passes;
- for an MPT (with `MPTokensV2`), the issuer passes, and so does a _pseudo-account_ (with `SingleAssetVault` or `MPTokensV2`). Otherwise the issuance must exist (else `tecOBJECT_NOT_FOUND`), and if it has `lsfMPTRequireAuth`, the account needs an authorized `MPToken` or a valid domain credential (else `tecNO_AUTH`, or `tecEXPIRED` for an expired domain credential);
- XRP needs no check.

With the amendment, these transactions check that the account is authorized for the LP token:

| Transaction or step                            | Account checked                                                          | Result on failure                                                                     |
| ---------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| `AMMBid`                                       | The bidder                                                               | The check's code. See §3.3.1.                                                         |
| `OfferCreate` that gets an LP token            | The offer owner                                                          | The check's code, or `terNO_LINE` / `terNO_AUTH` when the transaction can be retried. |
| Payment step from or to the AMM account        | The account that gets the LP token from, or sends it to, the AMM account | The check's code. The strand is not used.                                             |
| Order book offer that pays or gets an LP token | The offer owner                                                          | The payment engine removes the offer.                                                 |
| NFT offer for an amount in an LP token         | Each account that pays or gets the LP token (see below)                  | The check's code.                                                                     |

For an NFT offer, the check covers the owner of the buy offer and the owner of the sell offer. When one offer is accepted alone, it also covers the accepting account. In brokered mode, the broker is checked only if `NFTokenBrokerFee` is present, and then for the asset of the fee. It also needs `fixEnforceNFTokenTrustlineV2`.

The previous slot holder in `AMMBid` gets its refund even if it is not authorized for the LP token.

### 3.3. Transaction: `AMMBid`

#### 3.3.1. Failure Conditions

Adds to parent [§3.10.3.2](../README.md#31032-protocol-level-failures):

- After the check that the account holds LP tokens: the account is not authorized for the LP token, as described in §3.2. (`tecNO_AUTH`, `tecNO_LINE`, or `tecNO_ISSUER`)
- During `doApply`: the price to pay, or the LP tokens to burn after the rounding of the `LPTokenBalance`, is zero. (`tecPRECISION_LOSS`) When the amendment is not enabled, the bidder gets the slot and no LP tokens are burned.
- During `doApply`: the burn makes the `LPTokenBalance` less than $\sqrt{\Gamma_{A} * \Gamma_{B}} / 10000$, where $\Gamma_{A}$ and $\Gamma_{B}$ are the pool balances. (`tecAMM_FAILED`)

#### 3.3.2. Invariants

Adds to the `AMMBid` rule in parent [§3.3.6](../README.md#336-invariants): after the bid, $LPTokenBalance * 10000 \ge \sqrt{\Gamma_{A} * \Gamma_{B}}$. A violation fails the transaction with `tecINVARIANT_FAILED`, also when `fixAMMv1_3` is not enabled.

## 4. Rationale

The owned entries are those that `AMMCreate`, `AMMDeposit`, `AMMWithdraw` and `AMMDelete` create and remove. Liquidity providers' LP token trust lines are linked into the AMM _pseudo-account_'s directory because it issues the LP token.

The authorization check uses the weak check that `AMMDeposit` uses, because an account can be authorized for a pool asset before it has a trust line. It fails on a missing IOU issuer, because then no one can grant the authorization. The refund to the previous slot holder is not checked: burning the refund would take funds that the holder paid, and failing the bid would let an unauthorized holder keep the slot.

The floor of 1/10,000 of the pool's geometric mean keeps enough LP token precision for later transactions.

## 5. Security Considerations

The list of owned entries must include every entry the AMM transactions link into the _pseudo-account_'s directory. An entry missing from it would make a valid AMM transaction fail the invariant.

An LP token offer placed before the amendment, or by an owner that lost its authorization later, is removed when the payment engine reaches it. An unauthorized owner cannot get or give the LP token through the order book.
