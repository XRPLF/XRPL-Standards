<pre>
  xls: 30.2
  title: AMM Withdrawal Reserve and Maximum Offer
  description: Checks the reserve when AMMWithdraw creates a trust line, and lets a single-path AMM offer fall back to its maximum size
  implementation: https://github.com/XRPLF/rippled/pull/5176
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 30.2 AMM Withdrawal Reserve and Maximum Offer

## 1. Abstract

The `fixAMMv1_2` amendment makes two changes to the parent [XLS-30](../README.md):

- **Withdrawal reserve.** `AMMWithdraw` checks that the account has the reserve for a trust line that the withdrawal must create.
- **Maximum offer fallback.** When a single-path AMM offer cannot match the order book quality, the AMM can still offer its maximum size if that offer is better than the order book.

All other parent behavior is unchanged.

## 2. Motivation

Without the reserve check, a withdrawal could create a trust line for an account that does not have the reserve for it.

Without the fallback, the AMM gave no liquidity in a single path when it could not compute an offer at the order book quality, even when its maximum offer was better than the order book.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AMMWithdraw`

#### 3.1.1. Failure Conditions

Adds to parent [§3.7.4.2](../README.md#3742-protocol-level-failures), during `doApply`, before each asset is sent:

- The asset is a token, the account has no trust line for it (always true when the account is the token's issuer, although then no trust line is created), and the account does not have the reserve for one more object. The account's XRP balance before the transaction fee, or its current balance if that is larger, is compared with the reserve. An account that owns fewer than two objects needs no reserve. (`tecINSUFFICIENT_RESERVE`)

When the amendment is not enabled, the withdrawal creates the trust line without a reserve check.

### 3.2. Transaction: `Payment`

#### 3.2.1. State Changes

Changes the single-path rule in parent [§3.8.5](../README.md#385-state-changes): if there are order book offers and the AMM cannot make an offer at the order book quality, the AMM makes the maximum offer (99% of the output pool) if that offer's quality is better than the best order book offer. When the amendment is not enabled, the AMM makes no offer in this case.

## 4. Rationale

The reserve rule is the same as for `TrustSet`: the first two owned objects need no reserve. The balance before the fee is used so that the transaction fee alone cannot make the check fail.

## 5. Security Considerations

The reserve check stops an account from using AMM withdrawals to own more objects than its reserve allows. The maximum offer is used only if it is better than the order book, so the payment does not get a worse price.
