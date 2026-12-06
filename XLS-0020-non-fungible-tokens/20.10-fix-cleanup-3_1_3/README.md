<pre>
  xls: 20.10
  title: Delete Expired NFToken Offers on Accept
  description: NFTokenAcceptOffer deletes an expired offer that it names and fails with tecEXPIRED
  implementation: https://github.com/XRPLF/rippled/pull/5707
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.10 Delete Expired NFToken Offers on Accept

## 1. Abstract

With the `fixCleanup3_1_3` amendment, an `NFTokenAcceptOffer` that names an expired offer deletes each expired offer that it names, and then fails with `tecEXPIRED`. The transaction does not transfer the NFT or any funds.

## 2. Motivation

Before the amendment, an expired offer causes `NFTokenAcceptOffer` to fail before it changes the ledger, so the expired offer stays on the ledger and its owner keeps paying its reserve until someone cancels it.

## 3. Specification

### 3.1. Transaction: `NFTokenAcceptOffer`

No fields are added or removed.

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

This changes check 2 of parent [§3.8.3.2 Protocol-Level Failures](../README.md#3832-protocol-level-failures). With the amendment, an expired offer does not fail that check. The other checks of parent §3.8.3.2 run. If they pass, the transaction fails with `tecEXPIRED` and makes the state changes in §3.1.2.

#### 3.1.2. State Changes

With the amendment, if `NFTokenBuyOffer` or `NFTokenSellOffer` names an offer whose `Expiration` is less than or equal to the close time of the parent ledger:

1. Each named offer that has expired is deleted (see parent [§3.2.6 Deletion](../README.md#326-deletion)).
2. The transaction result is `tecEXPIRED`. No other state changes of parent [§3.8.4 State Changes](../README.md#384-state-changes) occur. A named offer that has not expired is not deleted.

## 4. Rationale

A `tec` result applies the fee and lets the transaction delete the expired offers. This releases the reserve of the offer owners.

## 5. Security Considerations

Only an offer that has already expired is deleted. Any account can already cancel an expired offer with `NFTokenCancelOffer`, so the amendment gives no new power to the account that submits the transaction.
