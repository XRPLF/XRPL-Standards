<pre>
  xls: 30.6
  title: Frozen LP Token Transfer
  description: Treats the LP tokens of an account that is frozen for a pool asset as frozen
  implementation: https://github.com/XRPLF/rippled/pull/5227
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 30.6 Frozen LP Token Transfer

## 1. Abstract

Under the `fixFrozenLPTokenTransfer` amendment, LP tokens are frozen for an account that is frozen for either pool asset of the AMM. Such an account cannot send its LP tokens, and its LP token balance counts as zero for payments and offers. This patch changes the parent [XLS-30](../README.md) `Payment` rules. All other parent behavior is unchanged.

## 2. Motivation

An LP token is a claim on both pool assets. Before the amendment, an account that was frozen for a pool asset could still send its LP tokens to another account, which could then withdraw the frozen asset from the AMM.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `Payment`

#### 3.1.1. Failure Conditions

Adds to parent [§3.8.4](../README.md#384-failure-conditions):

1. When the payment engine reads an account's balance of an LP token, the balance is zero if the account is frozen for either pool asset of the AMM. A frozen account is one whose trust line for the asset is frozen by the issuer, or whose asset is globally frozen or locked.
2. A payment step that sends an LP token from an account to the AMM account fails with `terNO_LINE` if the account is frozen for either pool asset.

The same balance rule applies to offers: an offer that sells the LP token of such an account is unfunded.

`AMMWithdraw`, `AMMVote`, and `AMMBid` read the LP token balance directly, and do not use this rule. Their own freeze checks apply.

## 4. Rationale

The rule uses the freeze of the pool assets, not a freeze of the LP token itself, so an issuer of a pool asset can stop a frozen holder from moving value through the AMM without a freeze on the AMM account.

## 5. Security Considerations

The rule closes a way to move value out of a frozen trust line. It does not freeze the LP tokens of accounts that are not frozen.
