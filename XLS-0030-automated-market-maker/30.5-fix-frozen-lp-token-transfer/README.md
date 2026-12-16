<pre>
  xls: 30.5
  title: Frozen LP Token Transfer
  description: Treats the LP tokens of an account that is frozen for a pool asset as frozen
  implementation: https://github.com/XRPLF/rippled/pull/5227
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 30.5 Frozen LP Token Transfer

## 1. Abstract

Under the `fixFrozenLPTokenTransfer` amendment, LP tokens are frozen for an account that is frozen for either pool asset of the AMM. Such an account cannot send its LP tokens to any other account, including the AMM account, in a `Payment`. Where a transaction reads the LP token balance with freeze handling, the balance counts as zero. These transactions are `OfferCreate` and the offers it crosses, `CheckCash`, and NFT offers in LP tokens. This patch changes the parent [XLS-30](../README.md) `Payment` rules and adds rules for those transactions. All other parent behavior is unchanged.

## 2. Motivation

An LP token is a claim on both pool assets. Before the amendment, an account that was frozen for a pool asset could still send its LP tokens to another account, which could then withdraw the frozen asset from the AMM.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `Payment`

#### 3.1.1. Failure Conditions

Adds to parent [§3.8.4](../README.md#384-failure-conditions): a `Payment` that sends LP tokens from an account to any other account fails if the sender is frozen for either pool asset. This includes a payment to the AMM account. A frozen account is one whose trust line for the asset is frozen by the issuer, or whose asset is globally frozen or locked. The `Payment` fails with `tecPATH_DRY`.

A plain LP token `Payment` does not use the zero balance of §3.2. The step check above stops it.

### 3.2. Transactions That Read the LP Token Balance

#### 3.2.1. Failure Conditions

A transaction that reads the LP token balance of an account with freeze handling uses a balance of zero if the account is frozen for either pool asset. The balance is zero for these transactions:

| Transaction                                                 | Result when the balance is zero |
| ----------------------------------------------------------- | ------------------------------- |
| `OfferCreate` that sells the LP token                       | `tecUNFUNDED_OFFER`             |
| `CheckCash` of an amount in the LP token                    | `tecPATH_PARTIAL`               |
| `NFTokenCreateOffer` for a buy offer priced in the LP token | `tecUNFUNDED_OFFER`             |
| `NFTokenAcceptOffer` for an offer in the LP token           | `tecINSUFFICIENT_FUNDS`         |

For `NFTokenAcceptOffer`, the balance of the paying account is read: the owner of the buy offer, or the account that accepts a sell offer.

An offer that sells the LP token of such an account is unfunded.

`AMMWithdraw`, `AMMVote`, and `AMMBid` read the LP token balance directly, and do not use this rule. Their own freeze checks apply.

## 4. Rationale

The rule uses the freeze of the pool assets, not a freeze of the LP token itself, so an issuer of a pool asset can stop a frozen holder from moving value through the AMM without a freeze on the AMM account.

## 5. Security Considerations

The rule closes a way to move value out of a frozen trust line. It does not freeze the LP tokens of accounts that are not frozen.
