<pre>
  xls: 30
  title: Automated Market Maker on XRPL
  description: Non-custodial automated market maker as a native feature to the XRPL DEX with unique auction mechanism for trading advantages
  implementation: https://github.com/XRPLF/rippled/pull/4294
  author: Aanchal Malhotra <amalhotra@ripple.com>, David J. Schwartz <david@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/78
  created: 2022-06-30
  updated: 2026-12-07
</pre>

# Automated Market Maker on XRP Ledger

## 1. Abstract

The XRPL decentralized exchange (DEX) currently provides liquidity exclusively by manual market making and order books. This proposal adds non-custodial automated market maker (AMM) as a native feature to the XRPL DEX in a way that provides increased returns to those who provide liquidity for the AMM and minimizes the risk of losses due to volatility.

We propose a unique mechanism where the AMM instance continuously auctions off trading advantages to arbitrageurs, charging them and giving these earnings to its liquidity providers. This allows liquidity providers to take a large share of the profits that would normally be taken by arbitrageurs.

The AMM instance charges a spread on the trades that change the ratio of tokens in the instance's pools. This trading fee is added to the AMM instance's capital pool, thus adding to the liquidity providers' returns.

The AMM instances also provide governance rights to the largest share holders of the AMM instance. This allows them to vote on the trading fee the instance charges.

XRPL's AMM based DEX interacts with XRPL's limit order book (LOB)-based DEX so that users of AMM pools have access to all order flow and liquidity on LOB DEX, and vice versa. The payment and order placement transactors automatically determine whether swapping within a liquidity pool or through the order book will provide the best price for the user and execute accordingly. Pathfinding considers paths with both order books and AMMs in various combinations to improve the overall exchange rate.

## 2. Motivation

AMMs are agents that pool liquidity and make it available to traders according to a predetermined algorithm. This is a proposal for geometric mean market maker (GM3)-based DEX as a native XRPL feature. GM3 algorithmically discovers a fair exchange value, stabilized by arbitrage, to automatically produce liquidity. On XRPL, this would provide liquidity pools between XRP and issued assets as well as between any two issued assets. Arbitrageurs play a significant role in keeping the AMM DEX in a stable state with respect to external markets.

Several things that contribute to the costs that trading imposes on AMM pools are naturally much less significant on XRPL:

- **Low transaction fee:** An arbitrageur only submits a transaction when the expected profit from the transaction exceeds the transaction fee. XRPL’s transaction fees are much lower than those on most DeFi chains. This benefits the AMM instance pools by narrowing the time windows in which the instance suffers decreased trading volume due to its spot-market price being off due to volatility or asymmetric trading.

- **Fast finality:** Arbitrageurs take risk (for which they must be compensated at the instance pool’s expense) due to the block times. Prices may change while their transaction is in flux. XRPL has faster block times than many of the fastest competing major blockchains.

- **Canonical transaction ordering:** Transactions on XRPL are canonically ordered. Other blockchains have block producers, miners, or stakers who try to extract value from arbitrage transactions by delaying, reordering, front-running, or selectively including them to extract more value from the pool and the arbitrageurs. XRPL doesn’t have this.

AMMs are more effective and lucrative when transactions execute quickly, cheaply, and fairly. This means that XRPL AMM could provide more liquidity at lower prices, yet still provide a compelling return.

### 2.1. Overview of XRPL AMM features

**AMM Instance Representation**

- We propose the existing [**`AccountRoot`**](https://xrpl.org/accountroot.html) ledger entry and a new ledger entry **`AMM`** to represent an AMM instance with two asset pools. New transaction type **`AMMCreate`** is used to create **`AccountRoot`** and the corresponding **`AMM`** ledger entries. In this version we propose to allow for the creation of only one AMM instance per unique asset pair.

**Trading on AMM Instance**

- To enable adding and removing liquidity to and from the two pools of the AMM instance, we introduce two new transaction types **`AMMDeposit`** and **`AMMWithdraw`** respectively. The proposal allows for both _equal-asset_ as well as _single-sided_ deposits and withdrawals. Adding liquidity to an AMM instance yields pool shares called **`LPTokens`** that are issued by the AMM instance represented as XRPL [tokens](https://xrpl.org/tokens.html#tokens). **`LPTokens`** can be bought, sold and can be used to make payments exactly as other issued assets/tokens on the ledger.

- To enable exchanging one pool asset of the AMM instance for the other - a swap - we propose the existing [**`Payment`**](https://xrpl.org/payment.html) transaction.

- Users can trade against specific AMM instances using the new transactions **`AMMDeposit`** and **`AMMWithdraw`**, and the existing **`Payment`** transaction:
  1. `AMMDeposit`: The deposit transaction is used to add liquidity to the AMM instance pool, thus obtaining some share of the instance's pools in the form of `LPTokens`.
  2. `AMMWithdraw`: The withdraw transaction is used to remove liquidity from the AMM instance pool, thus redeeming some share of the pools that one owns in the form of `LPTokens`.
  3. `Payment`: The payment transaction is used to exchange one asset of the AMM instance for the other.

**Votable Trading Fee**

- The AMM instance charges a trading fee on the portion of the trade that changes the ratio of tokens in the AMM instance. This fee is added to the AMM instance's pools and is distributed proportionally to the **`LPToken`** holders upon redemption of **`LPTokens`**.
  High trading fee may deter user participation, thus reducing the trading volume and consequently LPs revenue. On the other hand, low trading fee naturally means lower revenue for LPs. Instead of hardcoding the trading fee in the protocol, we propose it be a votable parameter for the **`LPToken`** holders. The assumption is that LPs being the significant stakeholders in an AMM instance are best positioned to collectively make this decision in a balanced way.

**Two-way Interoperable AMM and LOB-based DeXs**

- XRPL's AMM-based and the existing LOB-based DeXs are two-way interoperable, i.e. the interleaved execution of the AMM trades with the existing order book based DeX on XRPL. The key to this integration is transparent injection of the AMM offer into the liquidity stream, which is fed into the payment execution engine. This ensures aggregated liquidity across different DeXs and better exchange rate for the traders.

**Novel Feature: Continuous Auction Mechanism**

- Problem: Due to volatility or asymmetric trading, when relative price of assets in AMM pools goes out-of-sync with that of external markets, AMM does not adjust the prices automatically due to lack of external market information (price-feed) natively. As a result, arbitrageurs intervene, but they have to:
  - Wait until the profit from the arbitrage transaction (and thus the pool’s expected loss) exceeds the trading fees
  - Race/Compete against others, thus reducing their success probability

- Implications: Liquidity Providers lose because:
  - During the **wait window**, there is a decreased trading volume (and thus decreased revenue) for the pool
  - Arbitrageurs make profits from arbitrage transaction at pool's (LPs’) expense

- Our Approach: Create a mechanism that makes it:
  - Easy (higher success probability) for arbitrageurs by eliminating the race condition, AND
  - Profitable for liquidity providers by further narrowing the window of decreased trading volume for the pool and sharing the profits from arbitrage transaction

- Our Innovative Solution: To achieve the above mentioned, we introduce a mechanism for the AMM instance to continuously auction-off trading advantages for a 24-hour slot at zero trading fee! Anyone can bid for the auction slot with the units of **`LPtokens`**. The slot-holder can send the arbitrage transaction **immediately** without the need to wait for their profits to exceed the trading fee, thus eliminating the race condition for them. This also reduces the **time window** for which the pool suffers decreased trading volume. Additionally, part of proceeds (**`LPTokens`**) from the auction are deleted/burnt that effectively increases LP token holders' ownership in the pool proportionally. Since it's a continuous auction mechanism, if someone outbids an auction slot-holder, part of proceeds from the auction are refunded to the previous slot-holder (computed pro-rata). For details refer to [Transaction: `AMMBid`](#310-transaction-ammbid) and [Continuous Auction Mechanism](#41-continuous-auction-mechanism).

As slot holder will have significant advantages for arbitrage, it’s expected that arbitrageurs will bid up the price of the auction slot to nearly the value they extract through arbitrage.

- Expected Results
  - Eliminates wait time & race condition for auction slot holder (arbitrageur)
  - Narrows time windows in which the pool suffers decreased trading volume
  - Liquidity providers additionally reap a share of profits that would otherwise go JUST to arbitrageurs

### 2.2. Amendments

- `AMM`: the original amendment. It adds the `AMM` ledger entry, the `AMMID` field of `AccountRoot`, and the `AMMCreate`, `AMMDeposit`, `AMMWithdraw`, `AMMVote`, `AMMBid`, and `AMMDelete` transactions. The rules in this document apply under `AMM` unless they name a later amendment.
- Retired fixes. Their behavior applies on every ledger, so this document states it as the only rule:
  - `fixUniversalNumber`: AMM calculations use the `Number` type.
  - `fixAMMOverflowOffer`: a single-path AMM offer with no order book offer to compare is limited to 99% of the output pool.
  - `fixAMMv1_1`: swaps round in favor of the AMM; the spot-price-quality offer solves for the side that gives a better result; the last liquidity provider's `LPTokenBalance` is set to that provider's balance.
  - `fixInnerObjTemplate`: the `AuctionSlot` and `VoteEntry` inner objects always use their templates, so a default field reads as its default value.
- `fixPreviousTxnID`, as described in [XLS-30.1](./30.1-fix-previous-txn-id/README.md):
  - the `AMM` entry gets the `PreviousTxnID` and `PreviousTxnLgrSeq` fields.
- `fixAMMv1_2`, as described in [XLS-30.2](./30.2-fix-amm-v1_2/README.md):
  - `AMMWithdraw` checks the reserve when it must create a trust line; a single-path AMM offer falls back to the maximum offer.
- `fixReducedOffersV2`, as described in [XLS-30.3](./30.3-fix-reduced-offers-v2/README.md):
  - a multi-path AMM offer limited by its input is reduced with strict rounding.
- `AMMClawback`, as described in [XLS-30.4](./30.4-amm-clawback/README.md) and [XLS-73](../XLS-0073-amm-clawback/README.md):
  - `AMMCreate` accepts assets whose issuer can claw back; `AMMDeposit` checks authorization and freeze for both pool assets.
- `fixFrozenLPTokenTransfer`, as described in [XLS-30.5](./30.5-fix-frozen-lp-token-transfer/README.md):
  - an LP token cannot be sent by an account that is frozen for a pool asset.
- `fixAMMv1_3`, as described in [XLS-30.6](./30.6-fix-amm-v1_3/README.md):
  - deposit and withdrawal amounts round in favor of the AMM; `AMMBid` rejects duplicate `AuthAccounts`; the AMM invariants are enforced.
- `SingleAssetVault`, as described in [XLS-30.7](./30.7-single-asset-vault/README.md) and [XLS-65](../XLS-0065-single-asset-vault/README.md):
  - `AMMCreate` checks for an address collision before `doApply`; a new AMM account has `Sequence` 0.
- `fixCleanup3_2_0`, as described in [XLS-30.8](./30.8-fix-cleanup-3_2_0/README.md):
  - a deposit into an empty AMM removes the `AuthAccounts` of the earlier auction slot.
- `fixCleanup3_3_0`, as described in [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md):
  - common pseudo-account freeze checks for `AMMDeposit` and `AMMWithdraw`; a precision loss check; a guard against division by zero; AMM deletion checks; AMM offers are not used in domain books.
- `fixCleanup3_4_0`, as described in [XLS-30.10](./30.10-fix-cleanup-3_4_0/README.md):
  - an `AMMBid` on a zero-fee AMM pays at least the minimum price for a fee of 1; an amount overflow in `AMMDeposit` or `AMMWithdraw` fails with `tecAMM_FAILED`.
- `fixCleanup3_5_0`, as described in [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md):
  - limits the entries an AMM account may own; requires authorization for both pool assets to bid with, buy, or receive LP tokens; `AMMBid` fails if its price or burn rounds to zero or the burn leaves too few LP tokens.
- `MPTokensV2`, as described in [XLS-30.12](./30.12-mptokens-v2/README.md) and [XLS-82](../XLS-0082-mpt-dex/README.md). At rippled 3.5.0 it is not supported (`Supported::No`), and this document does not include its rules:
  - a pool asset can be an MPT.

Other amendments change behavior that this document uses, but their own specifications hold the rules:

- `DeepFreeze` ([XLS-77 §3.1.7](../XLS-0077-deep-freeze/README.md#317-freezelock)): a deep-frozen trust line is also frozen, so the AMM freeze checks reject it. No AMM rule changes.
- `PermissionedDEX` ([XLS-81](../XLS-0081-permissioned-dex/README.md)): a payment ([XLS-81 §3.4.1.1](../XLS-0081-permissioned-dex/README.md#3411-domainid)) or offer ([XLS-81 §3.3.5](../XLS-0081-permissioned-dex/README.md#335-state-changes)) that uses a domain order book does not use AMM liquidity.
- `LendingProtocol` ([XLS-66](../XLS-0066-lending-protocol/README.md)): like `SingleAssetVault`, it makes a new AMM account start with `Sequence` 0 ([XLS-64 §3.1.2.2](../XLS-0064-pseudo-account/README.md#3122-sequence)).

## 3. Specification

We propose the existing **`AccountRoot`** object together with a new ledger object **`AMM`** to represent an AMM instance. Currently, the **`AccountRoot`** object type describes a single account, its settings, and XRP balance on the XRP ledger. The **`AccountRoot`** and the **`AMM`** objects that represent an AMM instance can be created using the new **`AMMCreate`** transaction. The AMM can be traded against using the new **`AMMDeposit`** and **`AMMWithdraw`** and the existing **`Payment`** transactions. Additionally, the AMM instance in "empty" state can be deleted using the `AMMDelete` transaction.

Note that in this version, only equal-weighted two asset pools are supported. However, differing weighted pools could be supported in future versions.

A pool asset is XRP or a trust line token. A transaction in this specification that has an MPT as an asset or an amount fails with `temDISABLED`. `MPTokensV2` changes this rule; see [XLS-30.12](./30.12-mptokens-v2/README.md).

Each AMM transaction can be sent by a delegate, as described in [XLS-75 §3.3](../XLS-0075-permission-delegation/README.md#33-transaction-common-fields).

### 3.1. Definitions

1. **Conservation Function**: We propose a weighted geometric mean market maker (GM3) for AMM price discovery:

$$C = \Gamma_{A}^{W_{A}} *  \Gamma_{B}^{W_{B}} \tag{I}$$

where,

- $\Gamma_{A}$: Current balance of token $A$ in the AMM instance pool
- $\Gamma_{B}$: Current balance of token $B$ in the AMM instance pool
- $W_{A}$: Normalized weight of token $A$ in the AMM instance pool
- $W_{B}$: Normalized weight of token $B$ in the AMM instance pool

In this version of the proposal, pools must be of equal value. The implicit normalized weights are $W_{A} = W_{B} = 0.5$.

2. **Liquidity Providers**: Liquidity providers (LPs) are the traders who add liquidity to the AMM instance's pools, thus earning shares of the pools in the form of `LPTokens`.

3. **LPTokens**: LP tokens represent the liquidity providers' shares of the AMM instance's pools. `LPTokens` are [tokens](https://xrpl.org/tokens.html) on XRPL. Each `LPToken` represents a proportional share of each pool of the AMM instance. The AMM instance account _issues_ the `LPTokens` to LPs upon liquidity provision. `LPTokens` are _balanced_ in the LPs trustline upon liquidity removal.

4. **Spot-Price**: Spot-price (SP) is the weighted ratio of the instance's pool balances. $SP_{A}^{B}$ is the spot-price of asset $A$ relative to asset $B$. $TFee$ is the trading fee paid by the trader for trades executed against the AMM instance.

$$SP_{A}^{B}  = \frac{\frac{\Gamma_B}{W_B}}{\frac{\Gamma_A}{W_A}} * \frac{1}{\left(1-TFee\right)} \tag{II}$$

5. **Effective-Price**: The effective price (EP) of a trade is defined as the ratio of the tokens the trader sold or swapped in (Token $B$) and the token they got in return or swapped out (Token $A$).

$$EP_{A}^{B} = \frac{\Delta_B}{\Delta_A} \tag{III}$$

6. **Slippage**: Slippage is defined as the percentage change in the effective price of a trade relative to the pre-swap spot-price.

### 3.2. Ledger Entry: `AccountRoot`

#### 3.2.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.2.2. Fields

We introduce a new field called `AMMID` to the `AccountRoot` object. It provides an easy link to the corresponding `AMM` object and a way to identify the AMM `AccountRoot`.

| Field Name | Constant | Required | Internal Type | Default Value | Description                                                                                                                                       |
| ---------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| AMMID      | Yes      | No       | UINT256       | N/A           | The ID of the `AMM` entry, as described in [Object Identifier](#331-object-identifier). Present only on the AMM account, and set when it is made. |

#### 3.2.3. Ownership

The ownership of this ledger entry does not change.

#### 3.2.4. Reserves

**Reserve Requirement:** None

There is no reserve for the `AccountRoot` ledger entry created by an `AMMCreate` transaction. See [`AMM` Reserves](#334-reserves).

#### 3.2.5. Deletion

**Deletion Transactions:** `AMMWithdraw`, [`AMMDelete`](#35-transaction-ammdelete). Under `AMMClawback`, also `AMMClawback` ([XLS-73 §3.3](../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback)).

**Deletion Conditions:**

1. When a withdrawal makes the `LPTokenBalance` 0, the transaction deletes the AMM account. See [`AMM` Deletion](#335-deletion).
2. `AMMDelete` deletes the AMM account of an AMM in the empty state. See [`AMMDelete` State Changes](#354-state-changes).

The `AMM` entry, the AMM `AccountRoot`, and its owner directory are deleted together, after all of the AMM account's trust lines are deleted.

**Account Deletion Blocker:** Not applicable. The AMM account cannot sign transactions, so it cannot submit `AccountDelete`.

#### 3.2.6. Pseudo-Account

**Uses Pseudo-Account:** Yes. The AMM account is a _pseudo-account_ as described in [XLS-64 §3.1](../XLS-0064-pseudo-account/README.md#31-ledger-entry-accountroot).

- **Purpose:** The `Balance` field of the AMM `AccountRoot` holds the XRP pool. Trust lines between the AMM account and each issuer hold the token pools. The AMM account issues the LP tokens.
- **AccountID Derivation:** For `i` from 0 to 255:
  - Compute `hash` = `SHA512-Half`(`i` (16 bits) || [Parent Ledger Hash](https://xrpl.org/ledgerhashes.html) || `AMMID`).
  - Compute `AccountID` = `RIPEMD160`(`SHA256`(`hash`)).
  - If no `AccountRoot` with that `AccountID` exists, use it.

  If all 256 addresses exist, `AMMCreate` fails with `tecDUPLICATE`. With `SingleAssetVault`, it fails earlier, in `preclaim`, with `terADDRESS_COLLISION`.

- **Capabilities:** The new `AccountRoot` has a `Balance` of 0 and the flags `lsfDisableMaster`, `lsfDefaultRipple`, and `lsfDepositAuth`. It has no regular key and no signer list, so no transaction can be signed for it. Its `Sequence` is the sequence of the ledger that creates it. With `SingleAssetVault` or `LendingProtocol`, its `Sequence` is 0.
- **Incoming funds:** An XRP `Payment` to the AMM account fails with `tecNO_PERMISSION`. A `TrustSet` that makes a new trust line to the AMM account is allowed only if the AMM is not empty (else `tecAMM_EMPTY`), and only for its LP token (else `tecNO_PERMISSION`). A `Clawback` against an AMM account fails with `tecAMM_ACCOUNT` (with `SingleAssetVault`, `tecPSEUDO_ACCOUNT`).

#### 3.2.7. Invariants

The AMM account follows the _pseudo-account_ invariants in [XLS-64 §3.1.8](../XLS-0064-pseudo-account/README.md#318-invariants). These invariant checkers test the AMM account:

- `ValidNewAccountRoot`: with `SingleAssetVault` or `LendingProtocol`, only `AMMCreate` (and the other transactions that make a _pseudo-account_) can create it, its `Sequence` is 0 and its flags are exactly `lsfDisableMaster`, `lsfDefaultRipple`, and `lsfDepositAuth`.
- `ValidPseudoAccounts`: it has exactly one _pseudo-account_ field (`AMMID`), its `Sequence` does not change, it has the three flags above, it has no `RegularKey`, and it has no sponsorship fields. A violation fails the transaction only with `SingleAssetVault`. With `fixCleanup3_5_0`, each entry that a transaction adds to its owner directory must be one of the entries listed in [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md).
- `AccountRootsNotDeleted`: a successful `AMMDelete` deletes exactly one `AccountRoot`. A successful `AMMWithdraw` or `AMMClawback` can delete one. No other AMM transaction can delete one.
- `AccountRootsDeletedClean`: when the AMM account is deleted, the `AMM` entry that `AMMID` names is also deleted. A violation fails the transaction only with `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol`.

#### 3.2.8. RPC Name

The RPC name of this ledger entry does not change.

#### 3.2.9. Example JSON

```json
{
  "LedgerEntryType": "AccountRoot",
  "Account": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
  "AMMID": "5B1B2E9B7CAB2C7E6E6B5C7E1C8E3D2F1A0B9C8D7E6F5A4B3C2D1E0F9A8B7C6D",
  "Balance": "25000000000",
  "Flags": 26214400,
  "OwnerCount": 1,
  "Sequence": 0,
  "PreviousTxnID": "E3FE6EA3D48F0C2B639448020EA4F03D4F4F8FFDB243A852A0F59177921B4879",
  "PreviousTxnLgrSeq": 99999999
}
```

`Flags` is `lsfDisableMaster | lsfDefaultRipple | lsfDepositAuth` (`0x01900000`).

### 3.3. Ledger Entry: `AMM`

#### 3.3.1. Object Identifier

**Key Space:** `0x0041` (`'A'`)

**ID Calculation Algorithm:** The `AMMID` is the `SHA512-Half` of the following values, concatenated in order:

- The `AMM` space key (`0x0041`)
- The `issuer` of the first asset
- The `currency` of the first asset
- The `issuer` of the second asset
- The `currency` of the second asset

The two assets are in canonical order: the asset with the lower currency code is first, and for equal currency codes the asset with the lower issuer is first. XRP has a zero currency code and a zero issuer, so it is always first. The `AMMID` does not depend on the order of the assets in the transaction, so there is one AMM for each asset pair. Applications can find the AMM, and from it the AMM account, from the asset pair.

#### 3.3.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                                                   |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `AMM`         | The ledger entry type, `0x0079`.                                                                                                                              |
| Account           | Yes      | Yes      | ACCOUNT       | N/A           | The AMM account.                                                                                                                                              |
| TradingFee        | No       | No       | UINT16        | `0`           | The trading fee, in units of 1/100,000. See [`TradingFee`](#3321-tradingfee). The field is absent when the fee is 0.                                          |
| VoteSlots         | No       | No       | ARRAY         | N/A           | The trading fee votes. See [`VoteSlots`](#3322-voteslots).                                                                                                    |
| AuctionSlot       | No       | No       | OBJECT        | N/A           | The auction slot. See [`AuctionSlot`](#3324-auctionslot). `AMMCreate` sets it, so it is present on every `AMM` entry.                                         |
| LPTokenBalance    | No       | Yes      | AMOUNT        | N/A           | The total amount of LP tokens that the AMM account has issued.                                                                                                |
| Asset             | Yes      | Yes      | ISSUE         | N/A           | The first asset of the pool, in canonical order (see [Object Identifier](#331-object-identifier)).                                                            |
| Asset2            | Yes      | Yes      | ISSUE         | N/A           | The second asset of the pool, in canonical order.                                                                                                             |
| OwnerNode         | No       | Yes      | UINT64        | N/A           | The page of the AMM account's owner directory that holds this entry.                                                                                          |
| PreviousTxnID     | No       | No       | HASH256       | N/A           | `fixPreviousTxnID`: the hash of the transaction that last changed this entry. See [XLS-30.1](./30.1-fix-previous-txn-id/README.md).                           |
| PreviousTxnLgrSeq | No       | No       | UINT32        | N/A           | `fixPreviousTxnID`: the sequence of the ledger that holds the transaction that last changed this entry. See [XLS-30.1](./30.1-fix-previous-txn-id/README.md). |

##### 3.3.2.1. `TradingFee`

Valid values for this field are between 0 and 1000 inclusive. The unit is 1/100,000, so a value of 1 is 0.001% (1/10 of a basis point) and the maximum, 1000, is 1%. The fee is charged on the part of a trade that changes the ratio of the pool assets: on the asset paid in for a `Payment` or a single-asset `AMMDeposit`, and on the asset paid out for a single-asset `AMMWithdraw`. The fee stays in the pool, so it goes to the LP token holders in proportion to their LP tokens.

##### 3.3.2.2. `VoteSlots`

The `VoteSlots` field holds up to eight votes on the trading fee. It is an array of `VoteEntry` objects.

`AMMVote` computes the `TradingFee` as the mean of the votes, weighted by the LP token balance of each voter when the vote is counted:

$$TradingFee = \frac{\sum_{i}(LPTokens_i * fee_i)}{\sum_{i}(LPTokens_i)}$$

where $LPTokens_i$ is the LP token balance of the account in `VoteEntry` $i$ and $fee_i$ is its `TradingFee`. The result is rounded to the nearest integer.

##### 3.3.2.3. `VoteEntry`

Each member of the `VoteSlots` field is an object that describes the vote for the trading fee by the LP of that instance. A `VoteEntry` object has the following fields:

| Field Name | Required | JSON Type | Internal Type | Description                                                                                                                                                                                        |
| ---------- | -------- | --------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Account    | Yes      | string    | AccountID     | The account that voted.                                                                                                                                                                            |
| TradingFee | No       | number    | UINT16        | The fee that the account voted for, from 0 to 1000. The field is absent when the vote is 0.                                                                                                        |
| VoteWeight | Yes      | number    | UINT32        | The voter's share of the LP tokens when the vote was last counted, in units of 1/100,000: `LPTokens * 100000 / LPTokenBalance`, rounded to the nearest integer. Valid values are from 0 to 100000. |

##### 3.3.2.4. `AuctionSlot`

The `AuctionSlot` object has the following fields:

| Field Name    | Required | JSON Type | Internal Type | Description                                                                                                                                                          |
| ------------- | -------- | --------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Account       | Yes      | string    | AccountID     | The account that holds the auction slot.                                                                                                                             |
| Expiration    | Yes      | number    | UINT32        | The time, in seconds since the [Ripple Epoch](https://xrpl.org/basic-data-types.html#specifying-time), when the slot ends. It is 24 hours after the slot was bought. |
| DiscountedFee | No       | number    | UINT16        | The trading fee for the slot holder and its `AuthAccounts`: `TradingFee`/10, rounded down. The field is absent when the value is 0.                                  |
| Price         | Yes      | string    | AMOUNT        | The price that was paid for the slot, in LP tokens.                                                                                                                  |
| AuthAccounts  | No       | array     | Array         | Up to four accounts that also trade at the `DiscountedFee`. Each member is an `AuthAccount` object with one field, `Account`.                                        |

#### 3.3.3. Ownership

**Owner:** The AMM account. No other account owns the `AMM` entry.

**Directory Registration:** The `AMM` entry is in the AMM account's owner directory, at the page that `OwnerNode` names.

#### 3.3.4. Reserves

**Reserve Requirement:** None

There is no reserve for the AMM `AccountRoot` or the `AMM` entry. Instead, `AMMCreate` destroys a higher transaction fee. See [Transaction Fee](#342-transaction-fee).

#### 3.3.5. Deletion

**Deletion Transactions:** `AMMWithdraw`, [`AMMDelete`](#35-transaction-ammdelete). Under `AMMClawback`, also `AMMClawback` ([XLS-73 §3.3](../XLS-0073-amm-clawback/README.md#33-transaction-ammclawback)).

**Deletion Conditions:**

1. When a transaction makes the `LPTokenBalance` 0, it deletes the AMM account's trust lines, which have a zero balance. It reads at most 512 entries of the AMM account's owner directory, and the `AMM` entry counts as one of them.
   - If all trust lines are deleted within that limit, it then deletes the `AMM` entry, the owner directory, and the AMM `AccountRoot`.
   - Else the AMM stays in the _empty state_: the `AMM` entry and the AMM account remain, with an `LPTokenBalance` of 0. The transaction still succeeds.
2. An AMM in the empty state can be deleted with `AMMDelete`, or can get new liquidity with `AMMDeposit` and the `tfTwoAssetIfEmpty` flag.

**Account Deletion Blocker:** No. The `AMM` entry is only in the AMM account's owner directory.

#### 3.3.6. Invariants

After each successful `AMMCreate`, `AMMDeposit`, `AMMWithdraw`, `AMMClawback`, `AMMVote`, `AMMBid`, `AMMDelete`, `Payment`, `OfferCreate`, or `CheckCash`, the following must be true. Let $\Gamma_{A}$ and $\Gamma_{B}$ be the pool balances and $T$ the `LPTokenBalance` after the transaction.

1. `AMMCreate`: $\Gamma_{A}$, $\Gamma_{B}$, and $T$ are greater than zero, and $T$ equals the LP token amount computed from $\sqrt{\Gamma_{A} * \Gamma_{B}}$ as in [§3.4.4.1](#3441-trustlines) (rounded down with `fixAMMv1_3`).
2. `AMMDeposit`: $\Gamma_{A}$, $\Gamma_{B}$, and $T$ are greater than zero, and $\sqrt{\Gamma_{A} * \Gamma_{B}} \ge T$, or the two values are within a relative distance of $10^{-11}$.
3. `AMMWithdraw` and `AMMClawback`: the same as `AMMDeposit`, except that all three values can be zero together, after the final withdrawal.
4. `AMMVote`: the pool balances and the `LPTokenBalance` do not change.
5. `AMMBid`: the pool balances do not change. The `LPTokenBalance` does not increase and stays greater than zero.
6. `AMMDelete`: on `tesSUCCESS`, the `AMM` entry is deleted. On `tecINCOMPLETE`, the `AMM` entry does not change.
7. `Payment`, `OfferCreate`, and `CheckCash`: the `AMM` entry does not change. The pool balances can change.

The `ValidAMM` invariant checker tests these rules. It runs only when the result is `tesSUCCESS` or `tecINCOMPLETE`. When `fixAMMv1_3` is not enabled, the server logs a violation of these rules but does not fail the transaction. With `fixAMMv1_3`, a violation fails the transaction with `tecINVARIANT_FAILED`. See [XLS-30.6](./30.6-fix-amm-v1_3/README.md). `fixCleanup3_3_0` and `fixCleanup3_5_0` add rules; see [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md) and [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md).

With `fixCleanup3_3_0`, the `ObjectHasPseudoAccount` invariant checker also requires that a deleted `AMM` entry has an `Account` field and that its AMM account is deleted in the same transaction.

The payment engine also checks each AMM offer that it consumes, as described in [`Payment` Failure Conditions](#384-failure-conditions). That check is part of the transaction, not an invariant checker.

#### 3.3.7. RPC Name

**RPC Type Name:** `amm`

The `ledger_entry` method finds an `AMM` entry with the `amm` field. Its value is the entry ID as a string, or an object with `asset` and `asset2`.

#### 3.3.8. Example JSON

```json
{
  "LedgerEntryType": "AMM",
  "Account": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "USD",
    "issuer": "rhub8VRN55s94qWKDv6jmDy1pUykJzF3wq"
  },
  "AuctionSlot": {
    "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
    "DiscountedFee": 60,
    "Expiration": 721870180,
    "Price": {
      "currency": "039C99CD9AB0B70B32ECDA51EAAE471625608EA2",
      "issuer": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
      "value": "0"
    }
  },
  "Flags": 0,
  "LPTokenBalance": {
    "currency": "039C99CD9AB0B70B32ECDA51EAAE471625608EA2",
    "issuer": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
    "value": "71150.53584131501"
  },
  "OwnerNode": "0",
  "TradingFee": 600,
  "VoteSlots": [
    {
      "VoteEntry": {
        "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
        "TradingFee": 600,
        "VoteWeight": 100000
      }
    }
  ],
  "PreviousTxnID": "E3FE6EA3D48F0C2B639448020EA4F03D4F4F8FFDB243A852A0F59177921B4879",
  "PreviousTxnLgrSeq": 99999999
}
```

### 3.4. Transaction: `AMMCreate`

We define a new transaction **`AMMCreate`** specifically for creating a new AMM instance represented by an **`AccountRoot`** object and the corresponding **`AMM`** object.

#### 3.4.1. Fields

| Field Name      | Required | JSON Type        | Internal Type | Default Value | Description                                                                                                              |
| --------------- | -------- | ---------------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------ |
| TransactionType | Yes      | string           | UINT16        | `AMMCreate`   | Specifies the new transaction type **`AMMCreate`**. The integer value is 35.                                             |
| Amount          | Yes      | string or object | AMOUNT        | N/A           | Specifies one of the pool assets (XRP or token) of the AMM instance.                                                     |
| Amount2         | Yes      | string or object | AMOUNT        | N/A           | Specifies the other pool asset of the AMM instance.                                                                      |
| TradingFee      | Yes      | number           | UINT16        | N/A           | Specifies the fee, in units of 1/100,000, to be charged to the traders for the trades executed against the AMM instance. |

##### 3.4.1.1. `Amount` and `Amount2`

`Amount` and `Amount2` are the first deposit into the pool. They must be different assets, and each must be greater than zero. An asset that is an LP token of an AMM is not allowed.

##### 3.4.1.2. `TradingFee`

Trading fee is a percentage of the trading volume. Valid values for this field are between 0 and 1000 inclusive. A value of 1 is equivalent to 1/10 bps or 0.001%, allowing trading fee between 0% and 1%.

#### 3.4.2. Transaction Fee

**Fee Structure:** Custom

The minimum `Fee` for `AMMCreate` is one owner reserve increment, in drops of XRP. The fee is destroyed, as for all transactions. This takes the place of a reserve for the AMM account and the `AMM` entry.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

1. `Amount` and `Amount2` are the same asset. (`temBAD_AMM_TOKENS`)
2. `Amount` or `Amount2` has an invalid currency code (`temBAD_CURRENCY`), or is XRP with an issuer (`temBAD_ISSUER`).
3. `Amount` or `Amount2` is zero or negative. (`temBAD_AMOUNT`)
4. `TradingFee` is greater than 1000. (`temBAD_FEE`)

##### 3.4.3.2. Protocol-Level Failures

The checks run in this order:

1. An AMM for the asset pair already exists. (`tecDUPLICATE`)
2. The account is not the issuer of `Amount` or `Amount2`, and is not authorized to hold it. (`tecNO_AUTH` or `tecNO_LINE`)
3. `Amount` or `Amount2` is frozen for the account, globally or on its trust line. (`tecFROZEN`)
4. The issuer of a token asset does not have the `lsfDefaultRipple` flag. (`terNO_RIPPLE`)
5. The account does not have enough XRP for the reserve of one more owned object (the LP token trust line). (`tecINSUF_RESERVE_LINE`)
6. The account does not hold `Amount` or `Amount2`. For XRP, the balance is what is left after the reserve for one more object. Frozen and unauthorized token balances count as zero. (`tecUNFUNDED_AMM`)
7. `Amount` or `Amount2` is an LP token. (`tecAMM_INVALID_TOKENS`)
8. `SingleAssetVault`: no free AMM account address exists. (`terADDRESS_COLLISION`) See [XLS-30.7](./30.7-single-asset-vault/README.md).
9. Without `AMMClawback`: the issuer of a token asset has `lsfAllowTrustLineClawback`. (`tecNO_PERMISSION`) With `AMMClawback`, this check does not apply. See [XLS-30.4](./30.4-amm-clawback/README.md).

#### 3.4.4. State Changes

**On Success (`tesSUCCESS`):**

1. A new AMM `AccountRoot` is created, as described in [Pseudo-Account](#326-pseudo-account).
2. A new `AMM` entry is created and linked into the AMM account's owner directory. `Asset` and `Asset2` are in canonical order. `LPTokenBalance` is the initial LP token amount (see below).
3. The submitting account gets the vote slot and the auction slot:
   - `VoteSlots` has one `VoteEntry` with the account, `TradingFee`, and a `VoteWeight` of 100000.
   - `AuctionSlot` has the account, `Expiration` = parent ledger close time + 86400, `Price` = 0 LP tokens, and `DiscountedFee` = `TradingFee`/10.
   - `TradingFee` is set from the transaction.
4. The AMM account sends the initial LP tokens to the submitting account, which makes the LP token trust line (see [Trustlines](#3441-trustlines)).
5. The submitting account sends `Amount` and `Amount2` to the AMM account. The [transfer fee](https://xrpl.org/transfer-fees.html) is not charged.
6. Each new AMM trust line for a token asset gets the `lsfAMMNode` flag. All trust lines that the AMM makes have a zero limit on the AMM side, so the AMM account cannot get tokens that it did not ask for.

##### 3.4.4.1. Trustlines

A successful `AMMCreate` transaction will automatically create the following trust lines:

- A trust line between the AMM account and the issuer of each token asset. These hold the token pools.
- A trust line between the AMM account and the submitting account for the LP token. The LP token is identified by:
  - issuer: the AMM account;
  - currency: `0x03` followed by the first 19 bytes of `SHA512-Half`(`currency1` || `currency2`), where `currency1` and `currency2` are the 160-bit currency codes of the two assets in canonical order. The prefix `0x03` identifies an LP token.

The initial LP token amount is:

$$LPTokens = \sqrt{\Gamma_{A} * \Gamma_{B}}$$

where $\Gamma_{A}$ and $\Gamma_{B}$ are `Amount` and `Amount2`. This is the conservation function (I) with $W_{A} = W_{B} = 0.5$. With `fixAMMv1_3`, the result is rounded down.

#### 3.4.5. Example JSON

```json
{
  "TransactionType": "AMMCreate",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Amount": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd",
    "value": "25"
  },
  "Amount2": "250000000",
  "Fee": "2000000",
  "Flags": 0,
  "Sequence": 6,
  "TradingFee": 500
}
```

### 3.5. Transaction: `AMMDelete`

Anyone can call the `AMMDelete` transactor.

#### 3.5.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                      |
| --------------- | -------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------ |
| TransactionType | Yes      | string    | UINT16        | `AMMDelete`   | Specifies the new transaction type **`AMMDelete`**. The integer value is 40.                     |
| Asset           | Yes      | object    | ISSUE         | N/A           | Specifies one of the assets of the AMM instance against which the transaction is to be executed. |
| Asset2          | Yes      | object    | ISSUE         | N/A           | Specifies the other asset of the AMM instance against which the transaction is to be executed.   |

##### 3.5.1.1. `Asset` and `Asset2`

`Asset` and `Asset2` identify the AMM. They can be in either order. For XRP, the object has only `currency`. For a token, it has `currency` and `issuer`.

| Field Name | Required    | Description                       |
| ---------- | ----------- | --------------------------------- |
| currency   | Yes         | The currency code.                |
| issuer     | Conditional | The issuer. Required for a token. |

#### 3.5.2. Transaction Fee

The fee for this transaction does not change.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

There are no transaction-specific data checks.

##### 3.5.3.2. Protocol-Level Failures

1. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
2. The AMM is not in the empty state (its `LPTokenBalance` is not 0). (`tecAMM_NOT_EMPTY`)

#### 3.5.4. State Changes

`AMMDelete` deletes the trust lines of an AMM in the empty state. It reads at most 512 entries of the AMM account's owner directory in one transaction, and the `AMM` entry counts as one of them. Anyone can submit it.

**On Success (`tesSUCCESS`):**

1. All remaining trust lines of the AMM account are deleted, then the `AMM` entry, the owner directory, and the AMM `AccountRoot`.

**On `tecINCOMPLETE`:**

1. The limit was reached before all trust lines were deleted. The trust lines that were deleted stay deleted, and the `AMM` entry is kept. Submit another `AMMDelete` to continue.

#### 3.5.5. Example JSON

```json
{
  "TransactionType": "AMMDelete",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  },
  "Fee": "10",
  "Flags": 0,
  "Sequence": 9
}
```

### 3.6. Transaction: `AMMDeposit`

With **`AMMDeposit`** transaction, XRPL AMM allows for both:

- **all assets** liquidity provision
- **single asset** liquidity provision

#### 3.6.1. Fields

| Field Name      | Required    | JSON Type        | Internal Type | Default Value | Description                                                                                                                                                  |
| --------------- | ----------- | ---------------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| TransactionType | Yes         | string           | UINT16        | `AMMDeposit`  | Specifies the new transaction type **`AMMDeposit`**. The integer value is 36.                                                                                |
| Asset           | Yes         | object           | ISSUE         | N/A           | Specifies one of the assets of the AMM instance against which the transaction is to be executed. See [`Asset` and `Asset2`](#3511-asset-and-asset2).         |
| Asset2          | Yes         | object           | ISSUE         | N/A           | Specifies the other asset of the AMM instance against which the transaction is to be executed.                                                               |
| Amount          | Conditional | string or object | AMOUNT        | N/A           | The amount of one pool asset to deposit. See [`Amount`](#3611-amount). Required by some flags; see [Flags](#362-flags).                                      |
| Amount2         | Conditional | string or object | AMOUNT        | N/A           | The amount of the other pool asset to deposit. Required by some flags; see [Flags](#362-flags).                                                              |
| EPrice          | Conditional | string or object | AMOUNT        | N/A           | The maximum effective price, in the `Amount` asset, to pay for each LP token. See [`EPrice`](#3612-eprice). Required by some flags; see [Flags](#362-flags). |
| LPTokenOut      | Conditional | object           | AMOUNT        | N/A           | The amount of LP tokens to receive. Required by some flags; see [Flags](#362-flags).                                                                         |
| TradingFee      | No          | number           | UINT16        | N/A           | The trading fee to set on an empty AMM. See [`TradingFee`](#3613-tradingfee).                                                                                |

##### 3.6.1.1. `Amount`

If the asset is XRP, `Amount` is a string of drops. If it is a token, it is an object with `currency`, `issuer`, and `value`. `Amount` and `Amount2` must be assets of the AMM, and must be different assets.

`Amount` must be greater than zero, except with `tfLimitLPToken`, where it can be zero. A zero `Amount` with `tfLimitLPToken` means that only `EPrice` limits the deposit.

##### 3.6.1.2. `EPrice`

For **`AMMDeposit`** transaction, the token out is always `LPToken`. `EPrice` is the maximum amount of the `Amount` asset to pay for each LP token, and it must be in the `Amount` asset. It is used only with `tfLimitLPToken`.

##### 3.6.1.3. `TradingFee`

This field is only valid with the `tfTwoAssetIfEmpty` flag, when the AMM is in the empty state. It sets the AMM's `TradingFee`, from 0 to 1000. If it is absent, the fee is 0.

#### 3.6.2. Flags

Exactly one of the following flags must be set. Each flag selects one way to deposit, and allows only some fields.

| Flag Name           | Flag Value | Fields                                        | Description                                                                                                                                                |
| ------------------- | ---------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tfLPToken`         | 0x00010000 | `LPTokenOut`, optional `Amount` and `Amount2` | Deposit both assets in proportion to get `LPTokenOut`. `Amount` and `Amount2`, if present, are minimum deposits. They must be both present or both absent. |
| `tfSingleAsset`     | 0x00080000 | `Amount`, optional `LPTokenOut`               | Deposit only `Amount`. `LPTokenOut`, if present, is the minimum LP tokens to receive.                                                                      |
| `tfTwoAsset`        | 0x00100000 | `Amount`, `Amount2`, optional `LPTokenOut`    | Deposit both assets in proportion, up to `Amount` and `Amount2`. `LPTokenOut`, if present, is the minimum.                                                 |
| `tfOneAssetLPToken` | 0x00200000 | `Amount`, `LPTokenOut`                        | Deposit one asset, up to `Amount`, to get exactly `LPTokenOut`.                                                                                            |
| `tfLimitLPToken`    | 0x00400000 | `Amount`, `EPrice`                            | Deposit one asset, up to `Amount`, at an effective price of no more than `EPrice`.                                                                         |
| `tfTwoAssetIfEmpty` | 0x00800000 | `Amount`, `Amount2`, optional `TradingFee`    | Deposit exactly `Amount` and `Amount2` into an AMM in the empty state.                                                                                     |

A field that the flag does not list must be absent. `TradingFee` is allowed only with `tfTwoAssetIfEmpty`.

The processing of each combination is in [Appendix A](#appendix-a-specifying-different-parameters-for-ammdeposit-transaction).

#### 3.6.3. Transaction Fee

The fee for this transaction does not change.

#### 3.6.4. Failure Conditions

##### 3.6.4.1. Data Verification

1. A flag other than those in [Flags](#362-flags) is set. (`temINVALID_FLAG`)
2. The number of deposit flags set is not exactly one, or a field is present or absent against the rules in [Flags](#362-flags). (`temMALFORMED`)
3. `Asset` and `Asset2` are the same asset (`temBAD_AMM_TOKENS`), or one of them has an invalid currency code (`temBAD_CURRENCY`), or is XRP with an issuer (`temBAD_ISSUER`).
4. `Amount` and `Amount2` are the same asset. (`temBAD_AMM_TOKENS`)
5. `LPTokenOut` is zero or negative. (`temBAD_AMM_TOKENS`)
6. `Amount` or `Amount2` is not one of `Asset` and `Asset2` (`temBAD_AMM_TOKENS`), or has an invalid asset as in check 3, or is negative or zero (`temBAD_AMOUNT`). A zero `Amount` is allowed with `EPrice`.
7. `EPrice` is not in the `Amount` asset (`temBAD_AMM_TOKENS`), or is zero or negative (`temBAD_AMOUNT`).
8. `TradingFee` is greater than 1000. (`temBAD_FEE`)

##### 3.6.4.2. Protocol-Level Failures

The checks in `preclaim` run in this order:

1. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
2. With `tfTwoAssetIfEmpty`, the AMM is not in the empty state. (`tecAMM_NOT_EMPTY`) With another flag, the AMM is in the empty state. (`tecAMM_EMPTY`)
3. Authorization and freeze checks for the two pool assets. These depend on the amendments:
   - `fixCleanup3_3_0`: for each pool asset, the account is not the asset issuer and is not authorized to hold it (`tecNO_AUTH` or `tecNO_LINE`), or the deposit freeze rules of [XLS-64.1 §3.1.1.1](../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3111-deposit-failure-conditions) reject it (`tecFROZEN`). See [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md).
   - `AMMClawback`, without `fixCleanup3_3_0`: for each pool asset, the account is not the asset issuer and is not authorized to hold it, or the asset is frozen for the account. See [XLS-30.4](./30.4-amm-clawback/README.md).
   - Without either amendment: no check of both pool assets.
4. For each asset that the account deposits (with `tfLPToken`, each pool asset):
   - The account is not the asset issuer and is not authorized to hold it. (`tecNO_AUTH` or `tecNO_LINE`)
   - Without `fixCleanup3_3_0`: the asset is frozen for the AMM account, or globally (`tecFROZEN`); or the account's own trust line is frozen (`tecFROZEN`).
   - Except with `tfLPToken`, the account does not hold the amount (`tecUNFUNDED_AMM`). For XRP, the balance must also leave the reserve, including one more object if the account has no LP token trust line. For XRP and an account with no LP token trust line, the failure is `tecINSUF_RESERVE_LINE`.
5. `LPTokenOut` is not the AMM's LP token. (`temBAD_AMM_TOKENS`)
6. The account holds no LP tokens and does not have enough XRP for the reserve of one more object. (`tecINSUF_RESERVE_LINE`)

During `doApply`:

7. The calculated LP token amount is zero or negative. (`tecAMM_INVALID_TOKENS`; before `fixAMMv1_3`, some paths return `tecAMM_FAILED`.)
8. A minimum in the transaction is not met: the deposit amounts with `tfLPToken`, `LPTokenOut` with `tfSingleAsset` or `tfTwoAsset`, or a proportional deposit that fits neither `Amount` nor `Amount2` with `tfTwoAsset`. With `tfOneAssetLPToken`, the computed deposit is more than `Amount`, which is a maximum. (`tecAMM_FAILED`)
9. With `tfLimitLPToken`, the deposit that `EPrice` gives is zero or negative. (`tecAMM_FAILED`)
10. A calculated deposit amount is zero or negative (`temBAD_AMOUNT`), or the account does not hold it (`tecUNFUNDED_AMM`). For XRP, the balance must leave the reserve, including one more object if the account has no LP token trust line.
11. `fixCleanup3_4_0`: a calculated amount is out of range for its asset. (`tecAMM_FAILED`) See [XLS-30.10](./30.10-fix-cleanup-3_4_0/README.md).
12. `fixCleanup3_3_0` and `fixAMMv1_3`: the new LP token balance is greater than $\sqrt{\Gamma_{A} * \Gamma_{B}}$ by more than a relative distance of $10^{-11}$. (`tecPRECISION_LOSS`) See [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md).

The checks for each field combination are in [Appendix A](#appendix-a-specifying-different-parameters-for-ammdeposit-transaction).

#### 3.6.5. State Changes

**On Success (`tesSUCCESS`):**

1. The account sends the deposit amounts to the AMM account. XRP changes the `Balance` of each account. A token changes the AMM account's trust line with the issuer.
2. The AMM account sends the LP tokens to the account. The LP token trust line is created if it does not exist.
3. `LPTokenBalance` increases by the LP tokens sent.
4. The [transfer fee](https://xrpl.org/transfer-fees.html) is not charged.
5. With `tfTwoAssetIfEmpty`, the account gets $\sqrt{Amount * Amount2}$ LP tokens, as for `AMMCreate`, and the AMM gets a new `TradingFee`, vote slot, and auction slot, as for `AMMCreate`: the account gets the vote slot and the auction slot, and `TradingFee` is the transaction's `TradingFee`, or 0. `fixCleanup3_2_0`: the `AuthAccounts` of the earlier auction slot are removed. See [XLS-30.8](./30.8-fix-cleanup-3_2_0/README.md).
6. The trading fee is the AMM's `TradingFee`, or the `DiscountedFee` if the account holds the auction slot or is in its `AuthAccounts` and the slot is not expired.

The conservation function is not kept after a deposit; it increases. For more details refer to [Appendix A](#appendix-a-specifying-different-parameters-for-ammdeposit-transaction).

##### 3.6.5.1. Notation

Let the following represent the pool composition of AMM instance before trade:

- $\Gamma_{A}$: Current balance of asset $A$
- $\Gamma_{B}$: Current balance of asset $B$
- $\Gamma_{LPTokens}$: Current balance of outstanding `LPTokens` issued by the AMM instance

Let the following represent the assets being deposited as a part of **`AMMDeposit`** transaction and the corresponding `LPTokens` being issued by the AMM instance.

- $\Delta_{A}$: Balance of asset $A$ being added
- $\Delta_{B}$: Balance of asset $B$ being added
- $\Delta_{LPTokens}$: Balance of `LPTokens` issued to the LP after a successful **`AMMDeposit`** transaction

And let $TFee$ represent the trading fee paid by the account that initiated the transaction to the AMM instance's account. This fee is added to the corresponding AMM instance pool and is proportionally divided among the `LPToken` holders.

##### 3.6.5.2. All assets deposit (pure liquidity provision)

If the trader deposits proportional values of both assets without changing their relative pricing, no trading fee is charged on the transaction. If $A$
and $B$ are the assets being deposited in return for
$\Delta_{LPTokens}$, then

$$\Delta_{A} = \left(\frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}\right) * \Gamma_{A} \tag{1}$$

AND

$$\Delta_{B} = \left(\frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}\right) * \Gamma_{B} \tag{2}$$

Following is the updated pool composition of the AMM instance after successful transaction:

- $\Gamma_{A} = \Gamma_{A} + \Delta_{A}$: Current new balance of asset $A$
- $\Gamma_{B} = \Gamma_{B} + \Delta_{B}$: Current new balance of asset $B$
- $\Gamma_{LPTokens} = \Gamma_{LPTokens} + \Delta_{LPTokens}$: Current new balance of outstanding `LPTokens`

##### 3.6.5.3. Single asset deposit

Let $B$ be the only asset being deposited in return for $\Delta_{LPTokens}$. This is the same as an equal deposit followed by a swap. The trading fee is charged only on the part of the deposit that is swapped.

Let

- $R = \frac{\Delta_{B}}{\Gamma_{B}}$
- $F_{1} = (1-TFee)$
- $F_{2} = \frac{(1 - \frac{TFee}{2})}{F_1}$
- $C = \sqrt{F_2^2 + \frac{R}{F_1}} - F_2$, then

$$\Delta_{LPTokens} = \Gamma_{LPTokens} * \frac{R - C}{1 + C} \tag{3}$$

This is the general formula with $W_{B} = 0.5$.

Equation 4 solves equation 3 for $\Delta_{B}$, given $\Delta_{LPTokens}$. Let $t_1 = \frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}$, $t_2 = 1 + t_1$, and $d = F_2 - \frac{t_1}{t_2}$. Then $R$ is the root of

$$\frac{R^2}{t_2^2} + R * \left(\frac{2d}{t_2} - \frac{1}{F_1}\right) + d^2 - F_2^2 = 0 \tag{4}$$

and $\Delta_{B} = R * \Gamma_{B}$.

In equations 3 to 8, $TFee$ is the fee as a fraction: the `TradingFee` value divided by 100,000.

Following is the updated pool composition of the AMM instance after successful trade:

- $\Gamma_{B} = \Gamma_{B} + \Delta_{B}$: Current new balance of asset $B$
- $\Gamma_{LPTokens} = \Gamma_{LPTokens} + \Delta_{LPTokens}$: Current new balance of outstanding `LPTokens`

#### 3.6.6. Example JSON

```json
{
  "TransactionType": "AMMDeposit",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  },
  "Amount": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd",
    "value": "2.5"
  },
  "Amount2": "30000000",
  "Fee": "10",
  "Flags": 1048576,
  "Sequence": 7
}
```

`Flags` is `tfTwoAsset`.

### 3.7. Transaction: `AMMWithdraw`

With `AMMWithdraw` transaction, this proposal allows for both the following:

- **all assets** liquidity withdrawal
- **single asset** liquidity withdrawal

#### 3.7.1. Fields

| Field Name      | Required    | JSON Type        | Internal Type | Default Value | Description                                                                                                                                                                  |
| --------------- | ----------- | ---------------- | ------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes         | string           | UINT16        | `AMMWithdraw` | Specifies the new transaction type **`AMMWithdraw`**. The integer value is 37.                                                                                               |
| Asset           | Yes         | object           | ISSUE         | N/A           | Specifies one of the assets of the AMM instance against which the transaction is to be executed.                                                                             |
| Asset2          | Yes         | object           | ISSUE         | N/A           | Specifies the other asset of the AMM instance against which the transaction is to be executed.                                                                               |
| Amount          | Conditional | object or string | AMOUNT        | N/A           | Specifies one of the pools assets that the trader wants to remove. See [`Amount`](#3711-amount). Required by some flags; see [Flags](#372-flags).                            |
| Amount2         | Conditional | string or object | AMOUNT        | N/A           | Specifies the other asset that the trader wants to remove. Required by some flags; see [Flags](#372-flags).                                                                  |
| EPrice          | Conditional | object           | AMOUNT        | N/A           | Specifies the effective-price of the token out after successful execution of the transaction. See [`EPrice`](#3712-eprice). Required by some flags; see [Flags](#372-flags). |
| LPTokenIn       | Conditional | object           | AMOUNT        | N/A           | Specifies the amount of shares of the AMM instance pools that the trader wants to redeem or trade in. Required by some flags; see [Flags](#372-flags).                       |

##### 3.7.1.1. `Amount`

If the asset is XRP, `Amount` is a string of drops. If it is a token, it is an object with `currency`, `issuer`, and `value`. `Amount` and `Amount2` must be assets of the AMM, and must be different assets.

`Amount` is the amount to withdraw, or the minimum amount with `tfOneAssetLPToken`, `tfOneAssetWithdrawAll`, and `tfLimitLPToken`. It must be greater than zero, except with those three flags, where it can be zero to set no minimum.

##### 3.7.1.2. `EPrice`

For `AMMWithdraw`, the asset paid in is always the LP token. `EPrice` is the maximum number of LP tokens to pay for each unit of the `Amount` asset. It must be in the AMM's LP token and must be greater than zero. It is used only with `tfLimitLPToken`.

#### 3.7.2. Flags

Exactly one of the following seven flags must be set. Each flag selects one way to withdraw, and allows only some fields. A field that the flag does not list must be absent.

| Flag Name               | Flag Value | Fields                | Description                                                                                 |
| ----------------------- | ---------- | --------------------- | ------------------------------------------------------------------------------------------- |
| `tfLPToken`             | 0x00010000 | `LPTokenIn`           | Withdraw both assets in proportion to `LPTokenIn`.                                          |
| `tfWithdrawAll`         | 0x00020000 | None                  | Withdraw both assets for all of the account's LP tokens.                                    |
| `tfOneAssetWithdrawAll` | 0x00040000 | `Amount`              | Withdraw only the `Amount` asset for all of the account's LP tokens. `Amount` is a minimum. |
| `tfSingleAsset`         | 0x00080000 | `Amount`              | Withdraw exactly `Amount` of one asset.                                                     |
| `tfTwoAsset`            | 0x00100000 | `Amount`, `Amount2`   | Withdraw both assets in proportion, up to `Amount` and `Amount2`.                           |
| `tfOneAssetLPToken`     | 0x00200000 | `Amount`, `LPTokenIn` | Withdraw one asset for exactly `LPTokenIn`. `Amount` is a minimum.                          |
| `tfLimitLPToken`        | 0x00400000 | `Amount`, `EPrice`    | Withdraw one asset at an effective price of no more than `EPrice`. `Amount` is a minimum.   |

The processing of each combination is in [Appendix B](#appendix-b-specifying-different-parameters-for-ammwithdraw-transaction).

#### 3.7.3. Transaction Fee

The fee for this transaction does not change.

#### 3.7.4. Failure Conditions

##### 3.7.4.1. Data Verification

1. A flag other than those in [Flags](#372-flags) is set. (`temINVALID_FLAG`)
2. The number of withdrawal flags set is not exactly one, or a field is present or absent against the rules in [Flags](#372-flags). (`temMALFORMED`)
3. `Asset` and `Asset2` are the same asset (`temBAD_AMM_TOKENS`), or one of them has an invalid currency code (`temBAD_CURRENCY`), or is XRP with an issuer (`temBAD_ISSUER`).
4. `Amount` and `Amount2` are the same asset. (`temBAD_AMM_TOKENS`)
5. `LPTokenIn` is zero or negative. (`temBAD_AMM_TOKENS`)
6. `Amount` or `Amount2` is not one of `Asset` and `Asset2` (`temBAD_AMM_TOKENS`), or has an invalid asset as in check 3, or is negative or zero (`temBAD_AMOUNT`). A zero `Amount` is allowed with `tfOneAssetWithdrawAll`, `tfOneAssetLPToken`, and `tfLimitLPToken`.
7. `EPrice` has an invalid asset as in check 3 (`temBAD_CURRENCY` or `temBAD_ISSUER`), or is zero or negative (`temBAD_AMOUNT`).

##### 3.7.4.2. Protocol-Level Failures

The checks in `preclaim` run in this order:

1. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
2. The AMM is in the empty state. (`tecAMM_EMPTY`)
3. For `Amount` and `Amount2`, if present:
   - The amount is more than the pool balance of that asset. (`tecAMM_BALANCE`)
   - The account is not authorized to hold the asset. The issuer of the asset always passes. Otherwise, if the issuer has `lsfRequireAuth`, the account must have a trust line that the issuer authorized (else `tecNO_AUTH`, or `tecNO_LINE` if it has no trust line). If the issuer does not require authorization, an account with no trust line passes, because the withdrawal makes the trust line.
   - Freeze checks:
     - `fixCleanup3_3_0`: the withdrawal freeze rules of [XLS-64.1 §3.1.1.2](../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#3112-withdrawal-failure-conditions) reject the withdrawal. (`tecFROZEN`) See [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md).
     - Without `fixCleanup3_3_0`: the asset is frozen for the AMM account, or globally; or the account's own trust line is frozen. (`tecFROZEN`)
4. The account holds no LP tokens. LP tokens on a frozen trust line count as zero. (`tecAMM_BALANCE`)
5. `LPTokenIn` is not the AMM's LP token. (`temBAD_AMM_TOKENS`)
6. `LPTokenIn` is more than the account holds. (`tecAMM_INVALID_TOKENS`)
7. `EPrice` is not the AMM's LP token. (`temBAD_AMM_TOKENS`)
8. With `tfLPToken` or `tfWithdrawAll`, check 3 runs for both pool assets.

During `doApply`:

9. The LP tokens to redeem are zero or negative, or more than the account holds. (`tecAMM_INVALID_TOKENS`; before `fixAMMv1_3`, some paths return `tecAMM_FAILED`.)
10. The withdrawal takes all of one pool asset but not all of the other, takes all LP tokens but not all of both assets, or takes more than the pool holds. (`tecAMM_BALANCE`)
11. An equal withdrawal by LP tokens rounds one side to zero. (`tecAMM_FAILED`)
12. A minimum in the transaction is not met (`Amount` with `tfOneAssetLPToken`, `tfOneAssetWithdrawAll`, or `tfLimitLPToken`). (`tecAMM_FAILED`)
13. `fixAMMv1_2`: the withdrawal must create a trust line for the account, and the account does not have the reserve for it. (`tecINSUFFICIENT_RESERVE`) See [XLS-30.2](./30.2-fix-amm-v1_2/README.md).
14. `fixCleanup3_3_0`: with `tfLimitLPToken`, `EPrice` gives a zero denominator in the effective price formula. (`tecAMM_FAILED`)
15. `fixCleanup3_4_0`: a calculated amount is out of range for its asset. (`tecAMM_FAILED`) See [XLS-30.10](./30.10-fix-cleanup-3_4_0/README.md).
16. `fixCleanup3_3_0` and `fixAMMv1_3`: the new LP token balance is greater than $\sqrt{\Gamma_{A} * \Gamma_{B}}$ by more than a relative distance of $10^{-11}$. (`tecPRECISION_LOSS`)

The checks for each field combination are in [Appendix B](#appendix-b-specifying-different-parameters-for-ammwithdraw-transaction).

#### 3.7.5. State Changes

**On Success (`tesSUCCESS`):**

1. If the account is the only liquidity provider and its LP token balance is within a relative distance of $10^{-3}$ of `LPTokenBalance`, `LPTokenBalance` is first set to the account's balance. This removes rounding differences before the last withdrawal. If the only liquidity provider's balance is not within that distance, the transaction fails with `tecAMM_INVALID_TOKENS`.
2. The AMM account sends the withdrawn assets to the account. The account's trust line is created if it does not exist. The [transfer fee](https://xrpl.org/transfer-fees.html) is not charged.
3. The account's LP tokens are redeemed, and `LPTokenBalance` decreases by the same amount.
4. The trading fee is the AMM's `TradingFee`, or the `DiscountedFee` if the account holds the auction slot or is in its `AuthAccounts` and the slot is not expired.
5. If `LPTokenBalance` becomes 0, the AMM is deleted, or stays in the empty state, as described in [Deletion](#335-deletion).
6. `fixCleanup3_3_0`: if the account is the issuer of a pool asset, it receives the real pool balances, even if a pool asset is frozen.

The conservation function is not kept after a withdrawal; it decreases. For more details refer to [Appendix B](#appendix-b-specifying-different-parameters-for-ammwithdraw-transaction).

##### 3.7.5.1. Notation

Let following represent the pool composition of the AMM instance before withdrawal:

- $\Gamma_{A}$: Current balance of asset $A$
- $\Gamma_{B}$: Current balance of asset $B$
- $\Gamma_{LPTokens}$: Current balance of outstanding `LPTokens` issued by the AMM instance

Let following represent the assets being withdrawn as a part of `AMMWithdraw` transaction and the corresponding `LPTokens` being redeemed.

- $\Delta_A$: Balance of asset $A$ being withdrawn
- $\Delta_B$: Balance of asset $B$ being withdrawn
- $\Delta_{LPTokens}$: Balance of `LPTokens` being redeemed

Let $TFee$ represent the trading fee paid by the trader to the AMM instance, if applicable. The fee is added to the appropriate pool and is distributed proportionally among the `LPToken` holders upon liquidity withdrawal.

##### 3.7.5.2. All assets withdrawal (Pure liquidity withdrawal)

If the trader withdraws proportional values of both assets without changing their relative pricing, no trading fee is charged on the transaction.
If $A$ and $B$ are the assets being withdrawn by redeeming $\Delta_{LPTokens}$, then

$$\Delta_A = \left(\frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}\right) * \Gamma_A \tag{5}$$

AND

$$\Delta_B = \left(\frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}\right) * \Gamma_B \tag{6}$$

Following is the updated pool composition of the AMM instance after successful trade:

- $\Gamma_{A} = \Gamma_{A} - \Delta_{A}$: Current new balance of asset $A$
- $\Gamma_{B} = \Gamma_{B} - \Delta_{B}$: Current new balance of asset $B$
- $\Gamma_{LPTokens} = \Gamma_{LPTokens} - \Delta_{LPTokens}$: Current new balance of outstanding `LPTokens`

##### 3.7.5.3. Single asset withdrawal

Single asset withdrawal can be conceptualized as two sub trades of _equal_ asset withdrawal and a _swap_. Let asset $B$
be the only asset being withdrawn to redeem $\Delta_{LPTokens}$ and let

- $R = \frac{\Delta_B}{\Gamma_B}$
- $C = R * TFee + 2 - TFee$, then

$$\Delta_{LPTokens} = \Gamma_{LPTokens} * \frac{C - \sqrt{C^2 - 4R}}{2} \tag{7}$$

Equation 8 solves equation 7 for $\Delta_{B}$. Let $t_1 = \frac{\Delta_{LPTokens}}{\Gamma_{LPTokens}}$. Then

$$\Delta_{B} = \Gamma_{B} * \frac{t_1^2 - t_1 * (2 - TFee)}{t_1 * TFee - 1} \tag{8}$$

With `tfLimitLPToken`, the transaction solves equation 8 together with $EPrice = \frac{\Delta_{LPTokens}}{\Delta_{B}}$:

$$\Delta_{LPTokens} = \Gamma_{LPTokens} * \frac{\Gamma_{LPTokens} + \Gamma_{B} * EPrice * (TFee - 2)}{\Gamma_{LPTokens} * TFee - \Gamma_{B} * EPrice}$$

and then $\Delta_{B} = \frac{\Delta_{LPTokens}}{EPrice}$.

Following is the updated pool composition of the AMM instance after successful trade:

- $\Gamma_B = \Gamma_B - \Delta_{B}$: Current new balance of asset $B$
- $\Gamma_{LPTokens} = \Gamma_{LPTokens} - \Delta_{LPTokens}$: Current new balance of outstanding `LPTokens`

#### 3.7.6. Example JSON

```json
{
  "TransactionType": "AMMWithdraw",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  },
  "Amount": "10000000",
  "Fee": "10",
  "Flags": 524288,
  "Sequence": 8
}
```

`Flags` is `tfSingleAsset`.

### 3.8. Transaction: `Payment` (`AMM Swap`)

In order to exchange one asset of the AMM instance's pools for another, we DO NOT introduce a new transaction. Instead, we propose to use the existing [**`Payment`**](https://xrpl.org/payment.html) transaction.

#### 3.8.1. Fields

An XRPL **`Payment`** transaction represents a transfer of value from one account to another. This transaction type can be used for several types of payments. One can accomplish an equivalent of a swap with the **`Payment`** transaction. Following are the relevant fields of a **`Payment`** transaction.

| Field Name  | Required | JSON Type       | Internal Type | Default Value | Description                                                                                                                                                                                                                   |
| ----------- | -------- | --------------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Amount      | Yes      | Currency Amount | AMOUNT        | N/A           | Used to specify the amount of currency that the trader wants to deliver to a destination account. For an AMM swap, this is the amount of currency that the trader wants to swap out of the pool.                              |
| Destination | Yes      | String          | AccountID     | N/A           | Used to specify the account that the trader wants to deliver the currency to. This should be either the same account as the transaction or any other account that the trader wishes to send this currency amount to.          |
| SendMax     | No       | Currency Amount | AMOUNT        | N/A           | Used to specify the maximum amount of currency that the trader is willing to send from the account issuing the transaction. For an AMM swap, this is the amount of currency that the trader is willing to swap into the pool. |

#### 3.8.2. Flags

| Flag Name        | Flag Value | Description                               |
| ---------------- | ---------- | ----------------------------------------- |
| `tfLimitQuality` | 0x00040000 | Used to specify the **quality** of trade. |

The `tfLimitQuality` flag is used to specify the **quality** of trade. This is defined as the ratio of the amount in to amount out. In other words, it is the ratio of amounts in `Amount` and `SendMax` fields of a `Payment` transaction.

For an AMM swap, if a trader wants to buy (swap out) one unit of currency specified in `Amount` field for not more than `X` units per currency specified in `SendMax`, the trader would use the following equation:
$$ SendMax = X \* Amount$$

where `X` is equal to the `LimitSpotPrice` for the trade, i.e. the threshold on the spot-price of asset out after trade.

#### 3.8.3. Transaction Fee

The fee for this transaction does not change.

#### 3.8.4. Failure Conditions

The failure conditions of `Payment` do not change. An AMM is a source of liquidity for the payment engine, so it does not add failure codes. The following AMM rules apply:

1. A `BookStep` uses the AMM for its asset pair only if the AMM is not in the empty state.
2. An AMM offer is not used if a pool balance is zero, for example because the AMM account is frozen for that asset.
3. If the payment engine finds that an AMM offer is consumed for more than its amounts, or breaks the pool product rule (see [State Changes](#385-state-changes)), the payment fails with `tecINVARIANT_FAILED`.
4. `fixFrozenLPTokenTransfer`: a payment step that sends an LP token to its AMM account fails with `terNO_LINE` if the sender is frozen for a pool asset. See [XLS-30.5](./30.5-fix-frozen-lp-token-transfer/README.md).
5. `fixCleanup3_5_0`: a payment step that moves an LP token between an account and its AMM account fails if the account is not authorized for both pool assets. See [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md).

#### 3.8.5. State Changes

**On Success (`tesSUCCESS`):**

1. The swapped asset, if XRP, is transferred from AMM instance account to the account that initiated the transaction or vice-versa, thus changing the `Balance` field of each account
2. The swapped asset, if token, is balanced between the AMM instance account and the issuer account.
3. The pool composition is updated as described below.
4. The AMM account never pays the [transfer fee](https://xrpl.org/transfer-fees.html) on the asset it sends. The payment engine charges the transfer fee as usual on other steps.
5. The `AMM` entry does not change.

The payment engine compares the AMM with the order book at each step:

- **Single path:** if there are order book offers, the AMM makes one offer at the quality of the best order book offer. The offer is the smaller of two sizes: the size after which the AMM spot price quality equals that quality, and the size whose own quality equals it. If the rounded offer has a quality worse than the target, its size is reduced to 99.99% to improve the quality. If the quality is still worse, the AMM makes no offer. If there are no order book offers, the AMM offer is limited to 99% of the output pool. `fixAMMv1_2`: if the AMM cannot make an offer at the order book quality, it makes the 99% offer when that offer's quality is better than the order book. See [XLS-30.2](./30.2-fix-amm-v1_2/README.md).
- **Multiple paths:** the AMM makes offers of a size that grows with the Fibonacci sequence. The first offer pays in 0.025% of the initial input pool. The AMM makes at most 30 offers in one payment. `fixReducedOffersV2`: when such an offer is reduced by its input, strict rounding is used. See [XLS-30.3](./30.3-fix-reduced-offers-v2/README.md).
- The AMM does not make an offer if its spot price quality is not better than the order book quality, or is within a relative distance of $10^{-7}$ of it.
- The AMM offer of one `BookStep` is used at most once in each iteration of the payment engine.
- The trading fee is the AMM's `TradingFee`, or the `DiscountedFee` if the account that sends the payment holds the auction slot or is in its `AuthAccounts` and the slot is not expired.
- With `PermissionedDEX`, a `BookStep` on a domain order book does not use the AMM. `fixCleanup3_3_0`: the AMM is also left out of the quality estimate for a domain order book. See [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md).
- The product of the pool balances after the AMM offer is consumed must not be less than before, or must be within a relative distance of $10^{-7}$.

##### 3.8.5.1. Swap computation

Let the following represent the pool composition of the AMM instance before a swap.

- $\Gamma_{A}$: Current balance of asset $A$ in the pool
- $\Gamma_{B}$: Current balance of asset $B$ in the pool

Let the following represent the balances of assets $B$ and $A$ being swapped in and out of the AMM instance pools respectively with `Payment` transaction.

- $\Delta_{A}$: Balance of asset $A$ being swapped out of the AMM instance's pool
- $\Delta_{B}$: Balance of asset $B$ being swapped into the AMM instance's pool

With $W_{A} = W_{B} = 0.5$, we can compute $\Delta_{A}$, given $\Delta_{B}$ and $TFee$ as follows:

$$\Delta_{A} = \Gamma_{A} - \frac{\Gamma_{A} * \Gamma_{B}}{\Gamma_{B} + \Delta_{B} * \left(1-TFee\right)} \tag{9}$$

Similarly, we can compute $\Delta_{B}$, given $\Delta_{A}$ and $TFee$ as follows:

$$\Delta_{B} = \frac{\frac{\Gamma_{A} * \Gamma_{B}}{\Gamma_{A} - \Delta_{A}} - \Gamma_{B}}{1-TFee} \tag{10}$$

Each step of equations 9 and 10 rounds in favor of the AMM: $\Delta_{A}$ is rounded down and $\Delta_{B}$ is rounded up. A negative result is set to zero.

To change the spot-price of token $A$ traded out relative to token $B$ traded into the pool from $SP_{A}^{B}$ to $SP_{A}^{'B}$, required $\Delta_{B}$ can be computed as follows:

$$\Delta_B = \Gamma_{B} *  \left[ \left(\frac{SP_{A}^{'B}}{SP_{A}^{B}}\right)^{\left(\frac{W_A}{W_A+ W_B}\right) } - 1\right] \tag{11}$$

Equation 11 does not include the trading fee. The payment engine makes a single-path AMM offer at the order book quality with two fee-dependent constraints: the spot price quality after the offer is not worse than the target, and the quality of the offer is not worse than the target. It solves a quadratic equation for the first constraint, on the side of the offer that gives the better result for the integral asset, and takes the smaller offer that meets both. It rounds the solution in favor of the AMM.

We can compute the average slippage $S(\Delta_B)$ for the token traded in as follows:

$$S(\Delta_B) = SS_B * \Delta_B \tag{12}$$

where $SS_B$, the slippage slope is the derivative of the slippage when the traded amount tends to zero.

$$SS_B = \frac{\left(1-TFee\right) * \left(W_B+W_A\right)}{2*\Gamma_B*W_A } \tag{13}$$

We can compute the average slippage $S(\Delta_A)$ for the token traded out as follows:
$$S(\Delta_A) = SS_{A} * \Delta_{A} \tag{14}$$

where $SS_A$, the slippage slope is the derivative of the slippage when the traded amount tends to zero.
$$SS_{A} = \frac{W_{A} + W_{B}}{2 * \Gamma_{B} * W_{A}} \tag{15}$$

Equations 12 to 15 are informative. The implementation does not use them.

The following is the updated pool composition after a successful transaction:

- $\Gamma_{A} = \Gamma_{A} - \Delta{A}$: Current new balance of asset
  $A$
- $\Gamma_{B} = \Gamma_{B} + \Delta_{B}$: Current new balance of asset
  $B$

The fee stays in the pool, so the product $\Gamma_{A} * \Gamma_{B}$ increases a little after a swap with a nonzero fee. The ratio of the two assets, and so their relative price, changes.

#### 3.8.6. Example JSON

The JSON format of this transaction does not change.

### 3.9. Transaction: `AMMVote`

This proposal allows for the `TradingFee` of the AMM instance be a votable parameter. We introduce the new **`AMMVote`** transaction. Any XRPL account that holds `LPTokens` for an AMM instance may submit this transaction to vote for the trading fee for that instance.

#### 3.9.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                       |
| --------------- | -------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `AMMVote`     | Specifies the new transaction type **`AMMVote`**. The integer value is 38.                                                                                                                        |
| Asset           | Yes      | object    | ISSUE         | N/A           | Specifies one of the assets of the AMM instance against which the transaction is to be executed.                                                                                                  |
| Asset2          | Yes      | object    | ISSUE         | N/A           | Specifies the other asset of the AMM instance against which the transaction is to be executed.                                                                                                    |
| TradingFee      | Yes      | number    | UINT16        | N/A           | Specifies the fee, in units of 1/100,000. Valid values for this field are between 0 and 1000 inclusive. A value of 1 is equivalent to 1/10 bps or 0.001%, allowing trading fee between 0% and 1%. |

#### 3.9.2. Transaction Fee

The fee for this transaction does not change.

#### 3.9.3. Failure Conditions

##### 3.9.3.1. Data Verification

1. `Asset` and `Asset2` are the same asset (`temBAD_AMM_TOKENS`), or one of them has an invalid currency code (`temBAD_CURRENCY`), or is XRP with an issuer (`temBAD_ISSUER`).
2. `TradingFee` is greater than 1000. (`temBAD_FEE`)

##### 3.9.3.2. Protocol-Level Failures

1. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
2. The AMM is in the empty state. (`tecAMM_EMPTY`)
3. The account holds no LP tokens of the AMM. LP tokens on a frozen trust line count as zero. (`tecAMM_INVALID_TOKENS`)

#### 3.9.4. State Changes

**On Success (`tesSUCCESS`):**

1. Each existing `VoteEntry` is updated:
   - If its account no longer holds LP tokens, the entry is removed.
   - Else its `VoteWeight` is computed again from the account's current LP token balance. If the account is the submitter, its `TradingFee` is set to the new vote.
2. If the submitter has no `VoteEntry`:
   - If there are fewer than eight entries, a new entry is added.
   - Else the entry with the fewest LP tokens is found. For equal LP tokens, the entry with the lower fee is lower, and for an equal fee, the entry with the lower account ID is lower. The new vote replaces that entry only if the submitter holds more LP tokens, or the same LP tokens and votes for a higher fee.
   - Else the vote is not added, but the other entries are still updated. The transaction succeeds.
3. `TradingFee` is computed again from the entries, as described in [`VoteSlots`](#3322-voteslots). The `DiscountedFee` of the auction slot is set to `TradingFee`/10. A zero value is stored as an absent field.

#### 3.9.5. Example JSON

```json
{
  "TransactionType": "AMMVote",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  },
  "TradingFee": 600,
  "Fee": "10",
  "Flags": 0,
  "Sequence": 10
}
```

### 3.10. Transaction: `AMMBid`

We introduce a novel mechanism for an AMM instance to auction-off the trading advantages to users (arbitrageurs) at a **discounted** `TradingFee` for a 24 hour slot. Any account that owns corresponding `LPTokens` can bid for the auction slot of that AMM instance. This is a continuous auction, any account can bid for the slot any time. Part of the proceeds from the auction, i.e. `LPTokens` are refunded to the current slot-holder computed on a pro rata basis. Remaining part of the proceeds - in the units of `LPTokens`- is burnt, thus effectively increasing the LPs shares.

We introduce a new transaction **`AMMBid`** to place a bid for the auction slot.

#### 3.10.1. Fields

The transaction may have the following optional and required fields:

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                   |
| --------------- | -------- | --------- | ------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `AMMBid`      | Specifies the new transaction type **`AMMBid`**. The integer value is 39.                                                     |
| Asset           | Yes      | object    | ISSUE         | N/A           | Specifies one of the assets of the AMM instance against which the transaction is to be executed.                              |
| Asset2          | Yes      | object    | ISSUE         | N/A           | Specifies the other asset of the AMM instance against which the transaction is to be executed.                                |
| BidMin          | No       | object    | AMOUNT        | N/A           | The minimum price to pay for the slot, in LP tokens. If the computed slot price is `Y`, the bidder pays max(`BidMin`, `Y`).   |
| BidMax          | No       | object    | AMOUNT        | N/A           | The maximum price to pay for the slot, in LP tokens. If the computed slot price is more than `BidMax`, the transaction fails. |
| AuthAccounts    | No       | array     | Array         | N/A           | Up to four accounts that also trade at the discounted fee. Each member is an `AuthAccount` object with one field, `Account`.  |

#### 3.10.2. Transaction Fee

The fee for this transaction does not change.

#### 3.10.3. Failure Conditions

##### 3.10.3.1. Data Verification

1. `Asset` and `Asset2` are the same asset (`temBAD_AMM_TOKENS`), or one of them has an invalid currency code (`temBAD_CURRENCY`), or is XRP with an issuer (`temBAD_ISSUER`).
2. `BidMin` or `BidMax` has an invalid asset as in check 1 (`temBAD_CURRENCY` or `temBAD_ISSUER`), or is zero or negative (`temBAD_AMOUNT`).
3. `AuthAccounts` has more than four members. (`temMALFORMED`)
4. `fixAMMv1_3`: `AuthAccounts` includes the submitting account, or an account more than one time. (`temMALFORMED`) See [XLS-30.6](./30.6-fix-amm-v1_3/README.md).

##### 3.10.3.2. Protocol-Level Failures

The checks in `preclaim` run in this order:

1. No AMM exists for `Asset` and `Asset2`. (`terNO_AMM`)
2. The AMM is in the empty state. (`tecAMM_EMPTY`)
3. An account in `AuthAccounts` does not exist. (`terNO_ACCOUNT`)
4. The account holds no LP tokens of the AMM. LP tokens on a frozen trust line count as zero. (`tecAMM_INVALID_TOKENS`)
5. `fixCleanup3_5_0`: the account is not authorized for both pool assets. (`tecNO_AUTH`, `tecNO_LINE`, or `tecNO_ISSUER`) See [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md).
6. `BidMin` or `BidMax` is not the AMM's LP token. (`temBAD_AMM_TOKENS`)
7. `BidMin` or `BidMax` is more than the account holds, or is not less than `LPTokenBalance`. (`tecAMM_INVALID_TOKENS`) Checks 6 and 7 run for `BidMin` first, then for `BidMax`.
8. `BidMin` is more than `BidMax`. (`tecAMM_INVALID_TOKENS`)

During `doApply`:

9. The computed price is more than `BidMax`. (`tecAMM_FAILED`)
10. The price to pay is more than the account holds. (`tecAMM_INVALID_TOKENS`)
11. `fixCleanup3_5_0`: the price or the LP tokens to burn round to zero (`tecPRECISION_LOSS`), or the burn leaves the `LPTokenBalance` below the floor (`tecAMM_FAILED`). See [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md).

#### 3.10.4. State Changes

**On Success (`tesSUCCESS`):**

1. The bidder pays the slot price computed by the [slot pricing scheduling algorithm](#31042-slot-pricing-scheduling-algorithm), limited by `BidMin` and `BidMax`.
2. If the slot is **Occupied** (see below), the bidder sends a refund to the current slot holder: $(1-t)*B$ LP tokens, where $B$ is the `Price` that the holder paid and $t$ is the fraction of the slot time that is used. The holder gets the refund even if it is no longer authorized for the pool assets.
3. The rest of the price is burned: those LP tokens are redeemed from the bidder, and `LPTokenBalance` decreases by the same amount. If the slot is not occupied, all of the price is burned.
4. The auction slot is set: `Account` is the bidder, `Expiration` is the parent ledger close time + 86400, `Price` is the price paid, `DiscountedFee` is `TradingFee`/10, and `AuthAccounts` is the transaction's `AuthAccounts`, or is removed if the transaction has none.

##### 3.10.4.1. Slot pricing

The minimum price to buy a slot for 24-hour period is called `MinSlotPrice` (`M`). The slot time of 24 hours is divided into 20 intervals of 72 minutes. The current interval is `floor((current time - (Expiration - 86400)) / 4320)`, from 0 to 19. An auction slot can be in one of the following states at any given time:

1. **Empty** - no account holds the slot, the slot is expired, or the holder's account does not exist.

2. **Occupied** - an account holds the slot, in intervals 0 to 18.

3. **Tailing** - an account holds the slot, in the last interval (19).

The slot holder trades at the discounted fee in State 2 or 3, until `Expiration`.

##### 3.10.4.2. Slot pricing scheduling algorithm

I. Slot state - **Empty** or **Tailing**, then

Slot Price = `M`

II. Slot state - **Occupied**, then

Let `B` be the `Price` that the current holder paid, in LP tokens. Let `t` be the fraction of the slot time that is used: `t` = (interval + 1)/20. So `t` is 0.05 in interval 0, 0.1 in interval 1, and 0.95 in interval 18.

1. In the first interval (`t` = 0.05), the price is:

$$f(t) = B * 1.05 + M$$

2. In the other intervals, the price decreases slowly for most of the slot time and quickly near the end:

$$f(t) = B * 1.05 * (1-t^{60}) + M$$

The slot price approaches `M` as `t` approaches 1.

3. The refund to the current slot-holder is computed as in [State Changes](#3104-state-changes).

4. Let `X` be the price from the steps above. The bidder pays:
   - If `BidMin` and `BidMax` are present: max(`X`, `BidMin`) if `X` <= `BidMax`. Else the transaction fails with `tecAMM_FAILED`.
   - If only `BidMin` is present: max(`X`, `BidMin`).
   - If only `BidMax` is present: `X` if `X` <= `BidMax`. Else the transaction fails with `tecAMM_FAILED`.
   - Else `X`.

The **MinSlotPrice** is:

$$M = LPTokenBalance * \frac{TFee}{25}$$

where $TFee$ is the AMM's `TradingFee` divided by 100,000. `fixCleanup3_4_0`: if the `TradingFee` is 0, `X` is at least the `M` for a `TradingFee` of 1. See [XLS-30.10](./30.10-fix-cleanup-3_4_0/README.md).

#### 3.10.5. Example JSON

```json
{
  "TransactionType": "AMMBid",
  "Account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
  "Asset": { "currency": "XRP" },
  "Asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  },
  "AuthAccounts": [
    {
      "AuthAccount": {
        "Account": "rMKXGCbJ5d8LbrqthdG46q3f969MVK2Qeg"
      }
    }
  ],
  "BidMax": {
    "currency": "039C99CD9AB0B70B32ECDA51EAAE471625608EA2",
    "issuer": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
    "value": "100"
  },
  "Fee": "10",
  "Flags": 0,
  "Sequence": 11
}
```

### 3.11. RPC: `amm_info`

The `amm_info` method returns the state of an AMM.

#### 3.11.1. Request Fields

| Field Name     | Required    | JSON Type        | Description                                                                   |
| -------------- | ----------- | ---------------- | ----------------------------------------------------------------------------- |
| `asset`        | Conditional | object           | One asset of the AMM. Required with `asset2`. Not allowed with `amm_account`. |
| `asset2`       | Conditional | object           | The other asset of the AMM. Required with `asset`.                            |
| `amm_account`  | Conditional | string           | The AMM account. Required if `asset` and `asset2` are absent.                 |
| `account`      | No          | string           | An account. If present, `lp_token` is that account's LP token balance.        |
| `ledger_hash`  | No          | string           | The ledger to use.                                                            |
| `ledger_index` | No          | string or number | The ledger to use.                                                            |

#### 3.11.2. Response Fields

The response has an `amm` object, the ledger index, and `validated`. The `amm` object has:

| Field Name      | Always Present | JSON Type        | Description                                                                                                                                        |
| --------------- | -------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `amount`        | Yes            | string or object | The pool balance of the first asset.                                                                                                               |
| `amount2`       | Yes            | string or object | The pool balance of the second asset.                                                                                                              |
| `lp_token`      | Yes            | object           | The `LPTokenBalance`, or the LP token balance of `account` if the request has it.                                                                  |
| `trading_fee`   | Yes            | number           | The `TradingFee`.                                                                                                                                  |
| `account`       | Yes            | string           | The AMM account.                                                                                                                                   |
| `vote_slots`    | No             | array            | The votes. Each member has `account`, `trading_fee`, and `vote_weight`.                                                                            |
| `auction_slot`  | No             | object           | The auction slot: `account`, `price`, `discounted_fee`, `expiration` (ISO 8601), `time_interval` (0 to 19, or 20 if expired), and `auth_accounts`. |
| `asset_frozen`  | No             | boolean          | For a token, `true` if the first asset is frozen for the AMM account.                                                                              |
| `asset2_frozen` | No             | boolean          | For a token, `true` if the second asset is frozen for the AMM account.                                                                             |

#### 3.11.3. Failure Conditions

1. The request does not have exactly one of the pair `asset` and `asset2`, or `amm_account`. (`invalidParams`) With API version 3 or later, this check runs after checks 2 to 4.
2. `asset` or `asset2` is malformed. (`issueMalformed`)
3. `amm_account` is not a string, is not a valid address, or names an account that does not exist; or `account` is not a string, is not a valid address, or names an account that does not exist. (`actMalformed`)
4. `amm_account` is an account that is not an AMM account. (`actNotFound`)
5. No AMM exists for `asset` and `asset2`. (`actNotFound`)

#### 3.11.4. Example Request

```json
{
  "command": "amm_info",
  "asset": { "currency": "XRP" },
  "asset2": {
    "currency": "TST",
    "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd"
  }
}
```

#### 3.11.5. Example Response

This is an example. The values are not from a real ledger.

```json
{
  "amm": {
    "account": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
    "amount": "25000000000",
    "amount2": {
      "currency": "TST",
      "issuer": "rP9jPyP5kyvFRb6ZiRghAGw5u8SGAmU4bd",
      "value": "250"
    },
    "asset2_frozen": false,
    "auction_slot": {
      "account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
      "discounted_fee": 50,
      "expiration": "2023-11-14T14:53:00+0000",
      "price": {
        "currency": "039C99CD9AB0B70B32ECDA51EAAE471625608EA2",
        "issuer": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
        "value": "0"
      },
      "time_interval": 0
    },
    "lp_token": {
      "currency": "039C99CD9AB0B70B32ECDA51EAAE471625608EA2",
      "issuer": "rp9E3FN3gNmvePGhYnf414T2TkUuoxu8vM",
      "value": "2500000"
    },
    "trading_fee": 500,
    "vote_slots": [
      {
        "account": "rJVUeRqDFNs2xqA7ncVE6ZoAhPUoaJJSQm",
        "trading_fee": 500,
        "vote_weight": 100000
      }
    ]
  },
  "ledger_current_index": 99999999,
  "validated": false
}
```

## 4. Rationale

### 4.1. Continuous Auction Mechanism

The bid price to purchase the slot must adjust dynamically to function as an auction. If the slot is full, i.e. if an account owns the auction slot, the following should hold:

- the price should drop as the slot gets older.
- one must pay more (per unit time) than the value at which the slot was bought.
- the previous slot holder may lose their slot, in which case they receive a pro-rata refund (for their remaining time) and the rest goes to the pool (LPs).

The complex mechanism is how the price to buy the slot should drop as the occupied slot gets older. We introduce the slot price-schedule algorithm to answer the following questions:

1. How is the additional price one must pay per unit time to replace the holder of an existing slot determined?
2. How is the additional amount shared between the pool and the account losing its slot?
3. What is the amount per unit time for a slot when the slot is empty?

The algorithm is in [Slot pricing scheduling algorithm](#31042-slot-pricing-scheduling-algorithm).

## 5. Reference Implementation

The reference implementation of this spec can be found in `rippled`:

- https://github.com/XRPLF/rippled/pull/4294
- https://github.com/XRPLF/rippled/pull/4626
- https://github.com/XRPLF/rippled/pull/4674
- https://github.com/XRPLF/rippled/pull/4682

The patches in [Amendments](#22-amendments) name the pull requests for each later amendment.

## 6. Security Considerations

- **No control of the AMM account:** The AMM account has no usable keys and `lsfDisableMaster`. It cannot submit a transaction, so only the AMM transactions and the payment engine move its funds.
- **Rounding:** Swaps, deposits, and withdrawals round in favor of the pool. With `fixAMMv1_3`, LP tokens round down on deposit and up on withdrawal, and asset amounts round up on deposit and down on withdrawal. Rounding errors cannot be used to take value from the other liquidity providers.
- **Invariants:** The checks in [Invariants](#336-invariants) stop a transaction that would make $\sqrt{\Gamma_{A} * \Gamma_{B}}$ less than the `LPTokenBalance`, or change the pool when it must not change.
- **Freeze and authorization:** A frozen pool asset cannot be deposited. A withdrawal of a frozen pool asset fails, except that with `fixCleanup3_3_0` the asset issuer can always withdraw it, and an account whose own trust line has a regular freeze can withdraw it unless the trust line is deep frozen. LP tokens on a frozen trust line count as zero. `fixFrozenLPTokenTransfer` stops an account that is frozen for a pool asset from sending its LP tokens back to the AMM; `fixCleanup3_5_0` requires authorization for both pool assets to get LP tokens by an offer, a payment, an NFT offer, or a bid.
- **Unsolicited LP tokens:** The AMM's trust lines have a zero limit on the AMM side, and a new trust line to the AMM account is allowed only for its LP token.
- **Deletion:** An AMM with many LP trust lines is deleted in steps of 512 owner-directory entries (the `AMM` entry counts as one), so one transaction does a limited amount of work.
- **Auction slot:** The refund to the earlier slot holder is never more than the price paid. `fixCleanup3_4_0` and `fixCleanup3_5_0` stop the slot from being bought for zero or nearly zero LP tokens.

# Appendix

## Appendix A: Specifying different parameters for **`AMMDeposit`** transaction

The proposal allows for traders to specify different combinations of the fields for **`AMMDeposit`** transaction. The implementation will figure out the best possible sub operations based on trader's specifications. Here are the recommended valid combinations. Other invalid combinations may result in the failure of transaction.

- `LPTokenOut`, `[Amount]`, `[Amount2]`
- `Amount`, `[LPTokenOut]`
- `Amount` , `Amount2`, `[LPTokenOut]`
- `Amount` and `LPTokenOut`
- `Amount` and `EPrice`
- `Amount` , `Amount2`, `[TradingFee]` (only on an AMM in the empty state)

Implementation details for above combinations:

1. Fields specified: `LPTokenOut`, `[Amount]`, `[Amount2]`

Such a transaction assumes proportional deposit of pools assets in exchange for the specified amount of `LPTokenOut` of the AMM instance.

- Use equations 1 & 2 to compute the amount of each asset to be deposited, given the amount of $\Delta_{LPTokenOut}$ specified as `LPTokenOut`

If the account that initiated the transaction holds sufficient balances, the transaction is successful. It fails otherwise with `tecUNFUNDED_AMM`.

Similarly, if `[Amount]`, `[Amount2]` are specified and the amount of either asset computed above is less than the amounts specified in these fields, then the transaction fails with `tecAMM_FAILED`.

2. Fields specified: `Amount`, `[LPTokenOut]`

Such a transaction assumes single asset deposit of the amount of asset specified by `Amount`. This is essentially an _equal_ asset deposit and a _swap_.

- Check if the account that initiated the transaction holds the amount of `Amount`.
- If not, the transaction fails with an error code. Otherwise,
  - Use equation 3 to compute amount of `LPTokenOut` ~ $\Delta_{LPTokenOut}$ to be issued, given either the amount of drops of `XRP` or the amount of tokens in `Amount`.

If the asset to be deposited is a token, specifying the `value` field is required, else the transaction will fail.

If `LPTokenOut` field exists, and the amount of `LPTokenOut` computed above is less than the that specified in this field, then the transaction fails.

3. Fields specified: `Amount`, `Amount2` and `[LPTokenOut]`

Such a transaction assumes proportional deposit of pool assets with the constraints on the maximum amount of each asset that the trader is willing to deposit.

- Use equation 1 to compute the amount of $\Delta_{LPTokenOut}$, given the amount in `Amount`. Let this be `Z`
- Use equation 2 to compute the amount of asset2, given $\Delta_{LPTokenOut}$ ~ `Z`. Let the computed amount of asset2 be `X`.
  - If `X` <= amount in `Amount2`:
    - The amount of asset1 to be deposited is the one specified in `Amount`
    - The amount of asset2 to be deposited is `X`
    - The amount of `LPTokenOut` to be issued is `Z`
  - If X > amount in `Amount2`:
    - Use equation 2 to compute $\Delta_{LPTokenOut}$, given the amount in `Amount2`. Let this be `W`
    - Use equation 1 to compute the amount of asset1, given $\Delta_{LPTokenOut}$ ~ `W` from above. Let the computed amount of asset1 be `Y`
    - If `Y` <= amount in `Amount`:
      - The amount of asset1 to be deposited is `Y`
      - The amount of asset2 to be deposited is the one specified in `Amount2`
      - The amount of `LPTokenOut` to be issued is `W`

else, failed transaction.

If `LPTokenOut` field exists, and the amount of `LPTokenOut` computed above is less than the that specified in this field, then the transaction fails.

4. Fields specified: `Amount` and `LPTokenOut`

Such a transaction assumes that a single asset `asset1` is deposited to obtain some share of the AMM instance's pools represented by amount in `LPTokenOut`. Since adding liquidity to the pool with one asset changes the ratio of the assets in the two pools, thus changing the relative pricing, trading fee is charged on the amount of the deposited asset that causes this change.

- Check if the account that initiated the transaction holds the amount of `Amount`.
- If not, the transaction fails with an error code. Otherwise,
  - Use equation 4 to compute the amount of asset1 to be deposited, given $\Delta_{LPTokenOut}$ represented by amount of `LPTokenOut`
  - If the computed amount is more than `Amount`, the transaction fails with `tecAMM_FAILED`.

5. Fields specified: `Amount` and `EPrice`

Such a transaction assumes single asset deposit with the following two constraints:

a. amount of asset1 if specified in `Amount` specifies the maximum amount of asset1 that the trader is willing to deposit

b. The effective-price of the `LPToken` traded out does not exceed the specified `EPrice`

- If `Amount` is not zero:
  - Use equation 3 to compute the amount of `LPTokenOut` out, given the amount of `Amount`. Let this be `X`
  - Use equation `III` to compute the effective-price of the trade given `Amount` amount as the asset in and the `LPTokens` amount ~ `X` as asset out. Let this be `Y`.
  - If `Y` <= amount in `EPrice`:
    - The amount of asset1 to be deposited is given by amount in `Amount`
    - The amount of `LPTokenOut` to be issued is `X`
- If (`Amount` is zero) OR (`Y`>`EPrice`):
  - Use equations 3 & `III` and the given `EPrice` to compute the following two variables:
    - The amount of asset1 in. Let this be `Q`
    - The amount of `LPTokenOut` out. Let this be `W`
  - The amount of asset1 to be deposited is `Q`
  - The amount of `LPTokenOut` to be issued is `W`

Following updates after a successful **`AMMDeposit`** transaction:

- The deposited asset, if XRP, is transferred from account that initiated the transaction to AMM instance account, thus changing the `Balance` field of each account
- The deposited asset, if token, are balanced between the AMM account and the issuer account trustline.
- The `LPTokenOut` are issued by the AMM instance account to the account that initiated the transaction and a new trustline is created, if there does not exist one.
- The pool composition is updated. Note that the conservation function is not preserved in case of liquidity provision (and is not expected to.)

## Appendix B: Specifying different parameters for **`AMMWithdraw`** transaction

The proposal allows for traders to specify different combinations of the above mentioned fields for **`AMMWithdraw`** transaction. The implementation will figure out the best possible operations based on trader's specifications. Here are the recommended possible combinations. Other invalid combinations may result in the failure of transaction.

- `LPTokenIn`
- `Amount`
- `Amount` and `Amount2`
- `Amount` and `LPTokenIn`
- `Amount` and `EPrice`

Implementation details for the above combinations:

1. Fields specified: `LPTokenIn`

Such a transaction assumes proportional withdrawal of pool assets for the amount of `LPTokenIn`. Since withdrawing assets proportionally from the AMM instance pools does not change the ratio of the two assets in the pool and thus does not affect the relative pricing, trading fee is not charged on such a transaction.

- Check if the account that initiated the transaction holds the amount of `LPTokenIn`.
- If not, the transaction fails with an error code. Otherwise,
  - Use equations 5 & 6 to compute the amount of both the assets in the AMM instance pool, given the redeemed $\Delta_{LPTokenIn}$ represented by `LPTokenIn`

2. Fields specified: `Amount`

Such a transaction assumes withdrawal of single asset equivalent to the amount specified in `Amount`. With `tfOneAssetWithdrawAll`, the transaction uses all of the account's LP tokens as `LPTokenIn` and processes it as combination 4.

- Use equation 7 to compute the $\Delta_{LPTokenIn}$, given the amount in `Amount`.

If the account that submitted the transaction holds the amount of $\Delta_{LPTokenIn}$ computed above, then the transaction is successful. It fails otherwise.

3. Fields specified: `Amount` and `Amount2`

Such a transaction assumes all assets withdrawal with the constraints on the maximum amount of each asset that the trader is willing to withdraw.

- Use equation 5 to compute $\Delta_{LPTokenIn}$, given the amount in `Amount`. Let this be `Z`
- Use equation 6 to compute the amount of asset2, given $\Delta_{LPTokenIn}$ ~ `Z`. Let the computed amount of asset2 be `X`
- If `X` <= amount in `Amount2`:
  - The amount of asset1 to be withdrawn is the one specified in `Amount`
  - The amount of asset2 to be withdrawn is `X`
  - The amount of `LPTokenIn` redeemed is `Z`
- If `X`> amount in `Amount2`:
  - Use equation 5 to compute $\Delta_{LPTokenIn}$, given the amount in `Amount2`. Let this be `Q`
  - Use equation 6 to compute the amount of asset1, given $\Delta_{LPTokenIn}$ ~ `Q`. Let the computed amount of asset1 be `W`
  - The amount of asset2 to be withdrawn is the one specified in `Amount2`
  - The amount of asset1 to be withdrawn is `W`
  - The amount of `LPTokenIn` redeemed is `Q`

The transaction MUST fail if the account initiating the transaction does not hold the amount of `LPTokenIn` computed above.

4. Fields specified: `Amount` and `LPTokenIn`

Such a transaction assumes withdrawal of single asset specified in `Amount` proportional to the share represented by the amount of `LPTokenIn`. Since a single sided withdrawal changes the ratio of the two assets in the AMM instance pools, thus changing their relative pricing, trading fee is charged on the amount of asset1 that causes that change.

- Check if the account that initiated the transaction holds the amount of `LPTokenIn`.
- If not, the transaction fails with an error code. Otherwise,
  - Use equation 8 to compute the amount of asset1, given the redeemed $\Delta_{LPTokenIn}$ represented by `LPTokenIn`. Let this be `Y`.
  - If (amount exists for `Amount` & `Y` >= amount in `Amount`) || (amount field does not exist for `Amount`):
    - The amount of asset out is `Y`
    - The amount of `LPTokens` redeemed is `LPTokenIn`

else transaction fails.

5. Fields specified: `Amount` and `EPrice`

Such a transaction assumes withdrawal of single asset with the following constraints:

a. amount of asset1 if specified in `Amount` specifies the minimum amount of asset1 that the trader is willing to withdraw

b. The effective price of asset traded out does not exceed the amount specified in `EPrice`

- Use equations 8 & `III` and amount in `EPrice`to compute the two variables, i.e.,
  - asset in as `LPTokenIn`. Let this be `X`
  - asset out as that in `Amount`. Let this be `Y`
- If (amount exists for `Amount` & `Y` >= amount in `Amount`) || (amount field does not exist for `Amount`):
  - The amount of assetOut is given by `Y`
  - The amount of LPTokens is given by `X`

else transaction fails.

Following updates after a successful **`AMMWithdraw`** transaction:

- The withdrawn asset, if XRP, is transferred from AMM instance account to the account that initiated the transaction, thus changing the `Balance` field of each account
- The withdrawn asset, if token, is balanced between the AMM instance account and the issuer account.
- The `LPTokens` ~ $\Delta_{LPTokenIn}$ are balanced between the AMM instance account and the account that initiated the transaction.
- The pool composition is updated. Conservation function is not preserved in case of liquidity withdrawal (and is not expected to.)

## Appendix C: Changelog

- [XLS-30.1](./30.1-fix-previous-txn-id/README.md): `fixPreviousTxnID`. `PreviousTxnID` and `PreviousTxnLgrSeq` on the `AMM` entry.
- [XLS-30.2](./30.2-fix-amm-v1_2/README.md): `fixAMMv1_2`. `AMMWithdraw` reserve check and the single-path maximum offer fallback.
- [XLS-30.3](./30.3-fix-reduced-offers-v2/README.md): `fixReducedOffersV2`. Strict rounding when a multi-path AMM offer is reduced by its input.
- [XLS-30.4](./30.4-amm-clawback/README.md): `AMMClawback` (XLS-73). Clawback-enabled assets in AMMs, and the `AMMDeposit` checks of both pool assets.
- [XLS-30.5](./30.5-fix-frozen-lp-token-transfer/README.md): `fixFrozenLPTokenTransfer`. LP tokens of an account that is frozen for a pool asset cannot move.
- [XLS-30.6](./30.6-fix-amm-v1_3/README.md): `fixAMMv1_3`. Rounding in favor of the AMM, unique `AuthAccounts`, and enforced invariants.
- [XLS-30.7](./30.7-single-asset-vault/README.md): `SingleAssetVault` (XLS-65). Address collision check in `preclaim`, and the AMM account starts with `Sequence` 0.
- [XLS-30.8](./30.8-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. A deposit into an empty AMM removes old `AuthAccounts`.
- [XLS-30.9](./30.9-fix-cleanup-3_3_0/README.md): `fixCleanup3_3_0`. Common pseudo-account freeze checks, precision loss check, `EPrice` division guard, deletion invariants, and no AMM in domain books.
- [XLS-30.10](./30.10-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`. Zero-fee `AMMBid` minimum price, and `tecAMM_FAILED` on overflow.
- [XLS-30.11](./30.11-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`. Limits the entries an AMM account may own, requires LP token authorization for both pool assets, and adds `AMMBid` price, burn, and floor checks.
- [XLS-30.12](./30.12-mptokens-v2/README.md): `MPTokensV2` (XLS-82, Draft). MPT pool assets.
