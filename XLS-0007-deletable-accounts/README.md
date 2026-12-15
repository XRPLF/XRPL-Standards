<pre>
  xls: 7
  title: Deletable Accounts
  description: A feature for completely removing accounts from the ledger and recovering the reserve from those accounts
  implementation: https://github.com/XRPLF/rippled/commit/a3a9dc26b4d4f049cf87fb7152f1fcef6697e505
  author: Scott Schurr <scott@ripple.com>, Nik Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/8
  created: 2019-10-01
  updated: 2026-12-07
</pre>

# Deletable Accounts

## 1. Abstract

One desirable feature for the XRP Ledger would be for it to be possible to completely remove an account from the ledger and recover the reserve from that account. We call this a _deletable account_.

There are three primary concerns with deleting accounts:

1. If an account has obligations to other accounts on the ledger the account should not be deletable.
1. Once an account is deleted, if that account were to be recreated it should not be possible to replay old transactions on the newly created account.
1. Abuse should be discouraged. We'd like to avoid a situation, say, where someone creates thousands of accounts and later recovers all of the funds that were tied up in the account reserves.

An account is deleted with a new `AccountDelete` transaction, which sends the XRP left over after the account is deleted to a `Destination`. Each new account (other than a _pseudo-account_) has its `AccountRoot`'s `Sequence` field initialized to the current `LedgerSequence` value, not to one, so old transactions cannot be replayed on a resurrected account.

## 2. Motivation

### 2.1. Account Obligations

What are the sorts of obligations that can occur between accounts on the XRP ledger? There are quite a few. But let's start with the classic: a [trust line](https://xrpl.org/trust-lines-and-issuing.html). A trust line, in part, tracks the balance of an [issued currency](https://xrpl.org/issued-currencies-overview.html) between two accounts in the XRP Ledger. Whenever that balance is anything other than zero, that means one of the two accounts owes that much of the currency to the other account.

#### 2.1.1. What Is Desirable

Conservatively, if one account owes currency to another account both of those accounts must be retained on the ledger until the debt is resolved.

Here's a list of all the ledger objects that represent obligations, both debts and other sorts, between accounts:

- [`Check`](https://xrpl.org/check.html),
- [`Escrow`](https://xrpl.org/escrow-object.html),
- [`PayChannel`](https://xrpl.org/paychannel.html), and
- [`RippleState`](https://xrpl.org/ripplestate.html) (the in-ledger representation of a TrustLine)

Clearly an account that holds any of these types of ledger objects should not be deleted from the ledger.

`Escrow` is worth expanding on. An `Escrow` is often between two accounts. But an `Escrow` may be from one account to the same account. Note that an `Escrow` from an account to itself is still an obligation between accounts; it's an obligation from that account to all of the other accounts on the ledger. That `Escrow` says, in effect, the escrowing account will retain ownership of the escrowed XRP (i.e., not spend that XRP) until the `Escrow` expires.

There are a few ledger types that an account can hold _without_ any obligations to other accounts. Those are:

- [`DepositPreauth`](https://xrpl.org/depositpreauth-object.html),
- [`DirectoryNode`](https://xrpl.org/directorynode.html),
- [`Offer`](https://xrpl.org/offer.html),
- [`SignerList`](https://xrpl.org/signerlist.html), and
- `Ticket` (not yet in the XRP Ledger Documentation Portal).

And, finally, there are transactions that don't (directly) add or remove any of the account's directory entries:

- [`AccountSet`](https://xrpl.org/accountset.html),
- [`Payment`](https://xrpl.org/payment.html), and
- [`SetRegularKey`](https://xrpl.org/setregularkey.html).

So, at least by the guidelines we've set out so far, an account should be deletable if it holds none of the following ledger types:

- [`Check`](https://xrpl.org/check.html),
- [`Escrow`](https://xrpl.org/escrow-object.html),
- [`PayChannel`](https://xrpl.org/paychannel.html), or
- [`RippleState`](https://xrpl.org/ripplestate.html) (the in-ledger representation of a TrustLine).

#### 2.1.2. What Is Achievable

However there's a fly in this ointment. It is not uniformly easy to tell when an account is associated with one of these obligations. Generally an obligation leaves a link behind in the directories of accounts the obligation is associated with. For example when a `RippleState` is added to the ledger, the two accounts associated with that `RippleState` each have a link added from their directory to the new `RippleState`. Those links make it relatively easy to see that the accounts are related to the `RippleState`. You just have to walk the account's directory entries.

`Check`s also have links similar to the ones that are added for `RippleState`. And `Escrow`s created since November 14 2017 (when [fix1523](https://xrpl.org/known-amendments.html#fix1523) was enabled) also have similar links.

But older `Escrow`s (none of which are on the production XRP Ledger) and all current `PayChannel` objects only have one link: a link to the owner.

We'll call these obligations that lack a back link from their destination accounts _legacy obligations_.

The lack of a link from the destination to a legacy obligation means we can't currently prevent deletion of an account that is the destination of a legacy obligation.

What to do?

- Add an amendment so new `PayChannel`s have links from their destination as well as from their owner. That way new `PayChannel`s will have the desired behavior. The amendment will affect the `PaymentChannelCreate` transaction and the `account_channels` and `account_objects` RPC commands.
- An account that is the destination of a legacy obligation _can_ be deleted. There is not enough information available to prevent it.
- Add rules for handling `Escrow` and `PaymentChannel` transactions where the destination account is missing from the ledger. These rules are in the [`EscrowFinish`](#33-transaction-escrowfinish), [`PaymentChannelClaim`](#34-transaction-paymentchannelclaim), and [`PaymentChannelFund`](#35-transaction-paymentchannelfund) sections.

The upshot is that, as long as legacy `PayChannel` or `Escrow` objects are in the ledger, a person deleting an account needs to be careful. But if an account goes missing, then transactions operating on legacy obligations will have reasonable behavior.

### 2.2. Amendments

- `DeletableAccounts`: the original amendment. It added the `AccountDelete` transaction and the new starting `Sequence`. It is retired, so its rules apply to every ledger.
- `fix1523` and `fixPayChanRecipientOwnerDir` (retired): an `Escrow` and a `PayChannel` have a link from the owner directory of the destination. They are part of the rules in this specification.
- `NonFungibleTokensV1_1`, as described in [XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md) and [XLS-20 §3.10](../XLS-0020-non-fungible-tokens/README.md#310-transaction-accountdelete):
  - deletes `NFTokenOffer` entries, and blocks deletion of an account that owns an `NFToken` or has an `NFToken` it issued in the ledger
- `fixNFTokenRemint` (retired), as described in [XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md):
  - adds the `FirstNFTokenSequence` gap check
- `DID`, as described in [XLS-7.2](./7.2-did/README.md) and [XLS-40 §3.2.5](../XLS-0040-decentralized-identity/README.md#325-deletion):
  - deletes the `DID` of the account
- `PriceOracle`, as described in [XLS-7.3](./7.3-price-oracle/README.md) and [XLS-47 §3.2.5](../XLS-0047-PriceOracles/README.md#325-deletion):
  - deletes the `Oracle` entries of the account
- `Credentials`, as described in [XLS-7.4](./7.4-credentials/README.md) and [XLS-70 §3.7](../XLS-0070-credentials/README.md#37-transaction-common-fields):
  - adds the optional `CredentialIDs` field for deposit authorization, and deletes the `Credential` entries in the owner directory of the account
- `fixCleanup3_2_0`, as described in [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md):
  - makes the `AccountRootsDeletedClean` invariant fail the transaction, closes an expired payment channel only after its expiration time, and limits the sum that sets a channel `Expiration` to the largest 32-bit value
- `PermissionDelegationV1_1`, as described in [XLS-7.6](./7.6-permission-delegation-v1_1/README.md) and [XLS-75 §3.1.5](../XLS-0075-permission-delegation/README.md#315-deletion):
  - deletes the `Delegate` entries that the account granted or received
- `Sponsor`, as described in [XLS-7.7](./7.7-sponsor/README.md) and [XLS-68 §3.10](../XLS-0068-sponsored-fees-and-reserves/README.md#310-transaction-accountdelete):
  - requires a sponsored account to send its XRP to its sponsor, blocks deletion of a sponsor, and makes `Sponsorship` a blocking entry
- `Cosign` (Draft, not supported in rippled 3.5.0), as described in [XLS-7.8](./7.8-cosign/README.md) and [XLS-103 §3.2.5](../XLS-0103-onchain-cosigner/README.md#325-deletion):
  - makes `TransactionProposal` a blocking entry, and deletes the `TransactionProposal` keyed to each `Ticket` that `AccountDelete` deletes

Other features add ledger entry types that block deletion and do not change the rules in this specification: `XChainBridge` ([XLS-38 §3.2.5](../XLS-0038-cross-chain-bridge/README.md#325-deletion)), `MPTokensV1` ([XLS-33 §3.8](../XLS-0033-multi-purpose-tokens/README.md#38-transaction-accountdelete)), `PermissionedDomains` ([XLS-80 §3.1.5](../XLS-0080-permissioned-domains/README.md#315-deletion)), `SingleAssetVault` ([XLS-65 §3.1.6](../XLS-0065-single-asset-vault/README.md#316-deletion)), `LendingProtocol` ([XLS-66 §3.1.5](../XLS-0066-lending-protocol/README.md#315-deletion)), and `TokenEscrow` ([XLS-85 §2.1.3](../XLS-0085-token-escrow/README.md#213-ownership)). [Deletion](#315-deletion) lists them.

## 3. Specification

The `DeletableAccounts` amendment makes two coordinated changes:

- The starting `Sequence` of each new `AccountRoot` is the `LedgerSequence` of the ledger that creates it.
- The `AccountDelete` transaction deletes an `AccountRoot` from the ledger.

`DeletableAccounts`, `fix1523`, and `fixPayChanRecipientOwnerDir` are retired, so these rules apply to every ledger. Each new `Check`, `Escrow`, and `PayChannel` has a link from the owner directory of its destination, so an account that is the destination of one of these objects cannot be deleted.

Later amendments add ledger entry types, and so change the list of objects that `AccountDelete` deletes or that block it. [Deletion](#315-deletion) lists every type at rippled 3.5.0, with the amendment that added it.

### 3.1. Ledger Entry: `AccountRoot`

This change does not show in the structure of the `AccountRoot`, but an `AccountRoot` can be deleted from the ledger.

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

| Field Name | Constant | Required | Internal Type | Default Value | Description                                                                      |
| ---------- | -------- | -------- | ------------- | ------------- | -------------------------------------------------------------------------------- |
| Sequence   | No       | Yes      | UINT32        | N/A           | The account's `Sequence` number. Its starting value changes with this amendment. |

##### 3.1.2.1. `Sequence`

An `AccountRoot` carries a 32-bit `Sequence` value. A transaction that creates an account sets `Sequence` to the `LedgerSequence` of the ledger the transaction is applied to. These transactions create accounts:

- a `Payment` of XRP to an account that does not exist, and
- an `XChainAddClaimAttestation` or `XChainAddAccountCreateAttestation` that creates the destination account ([XLS-38 §3.9.4](../XLS-0038-cross-chain-bridge/README.md#394-state-changes), [XLS-38 §3.12.4](../XLS-0038-cross-chain-bridge/README.md#3124-state-changes)).

A _pseudo-account_ ([XLS-64 §3.1.2.2](../XLS-0064-pseudo-account/README.md#3122-sequence)) has `Sequence` `0` if `SingleAssetVault` or `LendingProtocol` is enabled. Otherwise its `Sequence` is the `LedgerSequence`.

#### 3.1.3. Ownership

The ownership of this ledger entry does not change.

#### 3.1.4. Reserves

The reserves of this ledger entry do not change.

#### 3.1.5. Deletion

**Deletion Transactions:** `AccountDelete`

**Deletion Conditions:**

1. `Sequence + 255` of the `AccountRoot` is not greater than the `LedgerSequence` of the ledger the transaction is applied to.
2. `FirstNFTokenSequence + MintedNFTokens + 255` of the `AccountRoot` is not greater than the `LedgerSequence`. A missing field counts as `0` (see [XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md)).
3. `MintedNFTokens` is equal to `BurnedNFTokens`, and the account owns no `NFTokenPage` (see [XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md)).
4. The account sponsors no object and no account: it has no `SponsoringOwnerCount` and no `SponsoringAccountCount` field (see [XLS-7.7](./7.7-sponsor/README.md)).
5. Each entry in the owner directory of the account is of a type that `AccountDelete` deletes (table below).
6. The owner directory of the account has at most 1000 entries.

Each ledger entry type that `AccountDelete` does not delete blocks deletion if it is in the owner directory. The table lists the types at rippled 3.5.0 that can be in the owner directory of an account that can sign a transaction.

| Ledger entry type                                                 | `AccountDelete`               | Amendment                                                                                             |
| ----------------------------------------------------------------- | ----------------------------- | ----------------------------------------------------------------------------------------------------- |
| `Offer`                                                           | Deletes it                    | `DeletableAccounts`                                                                                   |
| `SignerList`                                                      | Deletes it                    | `DeletableAccounts`                                                                                   |
| `Ticket`                                                          | Deletes it                    | `DeletableAccounts`, `TicketBatch` ([XLS-13 §3.1.5](../XLS-0013-tickets/README.md#315-deletion))      |
| `DepositPreauth`                                                  | Deletes it                    | `DeletableAccounts`                                                                                   |
| `NFTokenOffer`                                                    | Deletes it                    | `NonFungibleTokensV1_1` ([XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md))                         |
| `DID`                                                             | Deletes it                    | `DID` ([XLS-7.2](./7.2-did/README.md))                                                                |
| `Oracle`                                                          | Deletes it                    | `PriceOracle` ([XLS-7.3](./7.3-price-oracle/README.md))                                               |
| `Credential`                                                      | Deletes it                    | `Credentials` ([XLS-7.4](./7.4-credentials/README.md))                                                |
| `Delegate`                                                        | Deletes it                    | `PermissionDelegationV1_1` ([XLS-7.6](./7.6-permission-delegation-v1_1/README.md))                    |
| `Check`                                                           | Blocks (`tecHAS_OBLIGATIONS`) | `DeletableAccounts`                                                                                   |
| `Escrow`                                                          | Blocks (`tecHAS_OBLIGATIONS`) | `DeletableAccounts`                                                                                   |
| `PayChannel`                                                      | Blocks (`tecHAS_OBLIGATIONS`) | `DeletableAccounts`                                                                                   |
| `RippleState`                                                     | Blocks (`tecHAS_OBLIGATIONS`) | `DeletableAccounts`                                                                                   |
| `NFTokenPage` (not in the owner directory; found by key range)    | Blocks (`tecHAS_OBLIGATIONS`) | `NonFungibleTokensV1_1` ([XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md))                         |
| `Bridge`, `XChainOwnedClaimID`, `XChainOwnedCreateAccountClaimID` | Blocks (`tecHAS_OBLIGATIONS`) | `XChainBridge` ([XLS-38 §3.2.5](../XLS-0038-cross-chain-bridge/README.md#325-deletion))               |
| `MPTokenIssuance`, `MPToken`                                      | Blocks (`tecHAS_OBLIGATIONS`) | `MPTokensV1` ([XLS-33 §3.8](../XLS-0033-multi-purpose-tokens/README.md#38-transaction-accountdelete)) |
| `PermissionedDomain`                                              | Blocks (`tecHAS_OBLIGATIONS`) | `PermissionedDomains` ([XLS-80 §3.1.5](../XLS-0080-permissioned-domains/README.md#315-deletion))      |
| `Vault`                                                           | Blocks (`tecHAS_OBLIGATIONS`) | `SingleAssetVault` ([XLS-65 §3.1.6](../XLS-0065-single-asset-vault/README.md#316-deletion))           |
| `LoanBroker`, `Loan`                                              | Blocks (`tecHAS_OBLIGATIONS`) | `LendingProtocol` ([XLS-66 §3.1.5](../XLS-0066-lending-protocol/README.md#315-deletion))              |
| `Sponsorship`                                                     | Blocks (`tecHAS_OBLIGATIONS`) | `Sponsor` ([XLS-7.7](./7.7-sponsor/README.md))                                                        |

An IOU `Escrow` is also in the owner directory of the token issuer (`TokenEscrow`, [XLS-85 §2.1.3](../XLS-0085-token-escrow/README.md#213-ownership)), so it blocks deletion of that issuer.

A _legacy obligation_ is an obligation that has no link from the owner directory of its destination. Only a `PayChannel` created before `fixPayChanRecipientOwnerDir`, or an `Escrow` created before `fix1523`, can be a legacy obligation. An account that is the destination of a legacy obligation _can_ be deleted. There is not enough information available to prevent it.

#### 3.1.6. Invariants

1. **AccountRootsNotDeleted.** A successful transaction that must delete an account (`AccountDelete`, `AMMDelete`, `VaultDelete`, `LoanBrokerDelete`) deletes exactly one `AccountRoot`. A successful `AMMWithdraw` or `AMMClawback` can delete one `AccountRoot`. No other transaction deletes an `AccountRoot`.
2. **ValidNewAccountRoot.** A transaction creates at most one `AccountRoot`. Only a successful transaction that can create an account (`Payment`, `XChainAddClaimAttestation`, `XChainAddAccountCreateAttestation`) or a pseudo-account (`AMMCreate`, `VaultCreate`, `LoanBrokerSet`) creates one. The `Sequence` of the new `AccountRoot` is as described in [`Sequence`](#3121-sequence). If `SingleAssetVault` or `LendingProtocol` is enabled, only a transaction that can create a pseudo-account can create a pseudo-account, and the `Flags` of the pseudo-account are exactly `lsfDisableMaster`, `lsfDefaultRipple`, and `lsfDepositAuth`.
3. **AccountRootsDeletedClean.** A deleted `AccountRoot` has a zero `Balance`, a zero `OwnerCount`, and no `SponsoredOwnerCount`, `SponsoringOwnerCount`, `SponsoringAccountCount`, or `Sponsor` field. After the transaction, the ledger has no owner directory, `SignerList`, `DID`, or `NFTokenPage` of the deleted account. For a pseudo-account, the object that it links to is also deleted. This invariant fails a transaction only if `fixCleanup3_2_0`, `Sponsor`, `SingleAssetVault`, or `LendingProtocol` is enabled (see [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md)).

Rules 1 and 2 apply to every ledger. The invariants that check every transaction also check `AccountDelete`: `XRPNotCreated` (the XRP that leaves `Account` arrives at `Destination`, and only the fee is destroyed), `XRPBalanceChecks`, and `TransactionFeeCheck`. The `Sponsor` amendment adds two invariants that check sponsor counts (see [XLS-7.7](./7.7-sponsor/README.md)).

#### 3.1.7. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.8. Example JSON

The JSON format of this ledger entry does not change.

### 3.2. Transaction: `AccountDelete`

An account is deleted with an `AccountDelete` transaction. The transaction type value is `21`.

#### 3.2.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value   | Description                                                                                                               |
| --------------- | -------- | --------- | ------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `AccountDelete` | Identifies this as an `AccountDelete` transaction.                                                                        |
| Account         | Yes      | string    | ACCOUNT       | N/A             | Account that is being deleted.                                                                                            |
| Destination     | Yes      | string    | ACCOUNT       | N/A             | Account that receives remaining XRP from deleted Account.                                                                 |
| DestinationTag  | No       | number    | UINT32        | N/A             | Destination tag that receives remaining XRP from deleted Account.                                                         |
| CredentialIDs   | No       | array     | VECTOR256     | N/A             | Credentials that authorize the deposit to `Destination`. Added by `Credentials` ([XLS-7.4](./7.4-credentials/README.md)). |

##### 3.2.1.1. `Destination`

The `AccountDelete` carries a `Destination` without an `Amount`. The `Destination` receives whatever XRP is left when the transaction completes.

`AccountDelete` has no transaction flags. Only the universal flags (`tfFullyCanonicalSig`, and `tfInnerBatchTxn` in a `Batch`) are valid.

#### 3.2.2. Transaction Fee

**Fee Structure:** Custom

The base fee of an `AccountDelete` transaction is one [owner reserve](https://xrpl.org/reserves.html#owner-reserves) (the reserve increment of the ledger). The base fee is the same if the transaction is multisigned. The server applies the usual load scaling to this base fee.

With `BatchV1_1`, an `AccountDelete` can be an inner transaction of a `Batch` ([XLS-56 §2.2.3](../XLS-0056-batch/README.md#223-transaction-fee)). Its own `Fee` is then `0`, and the outer `Batch` pays one owner reserve for it.

#### 3.2.3. Failure Conditions

##### 3.2.3.1. Data Verification

1. `CredentialIDs` is present and `Credentials` is not enabled. (`temDISABLED`)
2. `Account` and `Destination` are the same. (`temDST_IS_SRC`)
3. `CredentialIDs` is empty or has more than 8 entries. (`temMALFORMED`)
4. `fixCleanup3_4_0`: an entry of `CredentialIDs` is zero. (`temMALFORMED`) See [XLS-70.6](../XLS-0070-credentials/70.6-fix-cleanup-3_4_0/README.md).
5. `CredentialIDs` has a duplicate entry. (`temMALFORMED`)

The common checks of every transaction run after check 1 and before check 2. For example, a `Flags` value with a bit other than a universal flag fails with `temINVALID_FLAG`.

##### 3.2.3.2. Protocol-Level Failures

The checks are in this order:

1. In an open ledger, the `Fee` is less than the owner reserve after load scaling. (`telINSUF_FEE_P`)
2. `Account` does not have sufficient XRP to pay the fee. (`terINSUF_FEE_B`, or `tecINSUFF_FEE` in a closed ledger if the balance is more than zero) If the transaction has a fee sponsor, the check uses the funds of the sponsor, not `Account`: the `FeeAmount` of the `Sponsorship` object, limited by its `MaxFee`, if the object exists; otherwise the XRP `Balance` of the co-signing sponsor minus its reserve. In a closed ledger, `tecINSUFF_FEE` applies if those funds are more than zero (see [XLS-7.7](./7.7-sponsor/README.md)).
3. `Destination` is not present in the ledger. (`tecNO_DST`)
4. `Destination` has `lsfRequireDestTag` and the transaction has no `DestinationTag`. (`tecDST_TAG_NEEDED`)
5. An entry of `CredentialIDs` does not exist, does not have `Account` as its subject, or is not accepted. (`tecBAD_CREDENTIALS`)
6. `CredentialIDs` is not present, `Destination` has `lsfDepositAuth`, and `Destination` has not preauthorized `Account`. A _pseudo-account_ always has `lsfDepositAuth`, so a pseudo-account cannot be the `Destination` unless it has preauthorized `Account`. (`tecNO_PERMISSION`)
7. `MintedNFTokens` of `Account` is not equal to `BurnedNFTokens`, or `Account` owns an `NFTokenPage`. (`tecHAS_OBLIGATIONS`)
8. `Account` has a `Sponsor` field, and `Destination` is not that sponsor. (`tecNO_SPONSOR_PERMISSION`)
9. `Account` has a `SponsoringOwnerCount` or `SponsoringAccountCount` field. (`tecHAS_OBLIGATIONS`)
10. `Sequence + 255` of the `AccountRoot` of `Account` is greater than the `LedgerSequence`. (`tecTOO_SOON`)
11. `FirstNFTokenSequence + MintedNFTokens + 255` of `Account` is greater than the `LedgerSequence`. A missing field counts as `0`. (`tecTOO_SOON`)
12. The owner directory of `Account` has an entry of a type that blocks deletion (see [Deletion](#315-deletion)). (`tecHAS_OBLIGATIONS`)
13. The owner directory of `Account` has more than 1000 entries. (`tefTOO_BIG`)
14. `CredentialIDs` is present and one of the credentials is expired. The transaction deletes each expired credential in the list, and these deletions stay in the ledger. (`tecEXPIRED`) With `fixCleanup3_1_3`, if a deletion fails, the transaction fails with the result of that deletion instead (see [XLS-70.3](../XLS-0070-credentials/70.3-fix-cleanup-3_1_3/README.md)).
15. `CredentialIDs` is present, `Destination` has `lsfDepositAuth`, and `Destination` has not preauthorized `Account` or the set of credentials. (`tecNO_PERMISSION`)

Checks 1 and 2 are the common fee checks. Checks 3 to 13 run before the transaction is applied. Checks 14 and 15 run when the transaction is applied.

Checks 12 and 13 run together, one owner directory entry at a time, in directory order. For each entry, check 12 runs first, and then the entry is counted. The first entry that fails decides the result. Thus an account that has a blocking entry and more than 1000 entries fails with `tecHAS_OBLIGATIONS` if the first blocking entry is one of the first 1001 entries, and with `tefTOO_BIG` if it is not.

#### 3.2.4. State Changes

If successful, the `AccountDelete`:

1. Deletes each entry in the owner directory of `Account`. Each entry is of a type that `AccountDelete` deletes (see [Deletion](#315-deletion)). If the entry is also in the owner directory of another account, it removes the entry from that directory. It removes an `Offer` from its order book directory. It reduces the `OwnerCount` of the account that owns the entry.
2. Transfers the XRP left in `Account` to `Destination`. The `delivered_amount` in the metadata is this amount.
3. If `Account` has a `Sponsor`, reduces the `SponsoringAccountCount` of the sponsor by one (see [XLS-7.7](./7.7-sponsor/README.md)).
4. Deletes the owner directory of `Account`.
5. Clears `lsfPasswordSpent` on `Destination` if the transferred amount is more than zero.
6. Removes the `AccountRoot` of `Account` from the ledger.

#### 3.2.5. Example JSON

The following example is an `AccountDelete` transaction that deletes account "a" and sends the remaining XRP to another account, [`rrrrrrrrrrrrrrrrrrrrrhoLvTp`](https://xrpl.org/accounts.html#special-addresses). The `Fee` is one owner reserve, for a ledger with an owner reserve of 200,000 drops. This is an example, not a transaction from the ledger. The `SigningPubKey` and `TxnSignature` values are shortened.

```json
{
  "Account": "rnUy2SHTrB9DubsPmkJZUXTf5FcNDGrYEA",
  "Destination": "rrrrrrrrrrrrrrrrrrrrrhoLvTp",
  "Fee": "200000",
  "Flags": 2147483648,
  "Sequence": 5143,
  "SigningPubKey": "029A80E85C9...81CC071B7D0C",
  "TransactionType": "AccountDelete",
  "TxnSignature": "3045022100F...C64162FA0630"
}
```

### 3.3. Transaction: `EscrowFinish`

There are three transactions that affect `Escrow` objects. **`EscrowCreate`** is unaffected. The destination must be present for this transaction to succeed. **`EscrowCancel`** is unaffected, except that the destination cannot send it, because the destination account is missing from the ledger. **`EscrowFinish`** changes as follows.

#### 3.3.1. Fields

The fields of this transaction do not change.

#### 3.3.2. Transaction Fee

The fee for this transaction does not change.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Protocol-Level Failures

1. The destination account is missing from the ledger. (`tecNO_DST`) An `EscrowFinish` cannot create (or resurrect) an account. The `Escrow` object stays in the ledger and does not change.

#### 3.3.4. State Changes

The state changes of this transaction do not change.

#### 3.3.5. Example JSON

The JSON format of this transaction does not change.

### 3.4. Transaction: `PaymentChannelClaim`

There are three transactions that affect `PayChannel` objects. **`PaymentChannelCreate`** is unaffected. The destination must be present for this transaction to succeed. **`PaymentChannelClaim`** can exhibit a lot of different behaviors (see [PaymentChannelClaim](https://xrpl.org/paymentchannelclaim.html)) depending on its arguments. The rules below apply when the destination account is missing from the ledger.

#### 3.4.1. Fields

The fields of this transaction do not change.

#### 3.4.2. Transaction Fee

The fee for this transaction does not change.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Protocol-Level Failures

1. The **source** address of a channel sends XRP from the channel to the destination (the transaction has a `Balance` that is more than the channel `Balance` and not more than the channel `Amount`), and the destination account is missing from the ledger. (`tecNO_DST`) The channel does not change.

#### 3.4.4. State Changes

If the destination account is missing from the ledger:

1. The **source** address of a channel can set the channel to expire after the channel's `SettleDelay` (`tfClose`). The new `Expiration` is the close time of the previous ledger plus `SettleDelay`. It replaces the current `Expiration` only if the current one is absent or later. With `fixCleanup3_2_0`, the sum stops at the largest 32-bit value (see [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md)). This succeeds.
2. The **source** address of a channel can clear a pending `Expiration` time (`tfRenew`). This succeeds.
3. The **source** address of a channel can close a channel immediately if the channel has no XRP remaining (`tfClose`). This succeeds.
4. **Any address** sending this transaction closes the channel if its `Expiration` or `CancelAfter` time has passed. The time has passed if the close time of the previous ledger is equal to or later than it. With `fixCleanup3_2_0`, the close time must be later than it (see [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md)). Any validly-formed `PaymentChannelClaim` transaction has this effect regardless of the contents of the transaction. This succeeds.

The **destination** address of a channel can do nothing in any of these cases; the destination account is missing from the ledger.

#### 3.4.5. Example JSON

The JSON format of this transaction does not change.

### 3.5. Transaction: `PaymentChannelFund`

#### 3.5.1. Fields

The fields of this transaction do not change.

#### 3.5.2. Transaction Fee

The fee for this transaction does not change.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Protocol-Level Failures

1. The destination is not in the ledger. (`tecNO_DST`) The `PayChannel` does not change. If the channel has expired, the transaction closes it before this check, as in [`PaymentChannelClaim`](#344-state-changes) rule 4. With `fixCleanup3_2_0`, the minimum `Expiration` of `PaymentChannelFund` uses the same limit on the sum as `PaymentChannelClaim` rule 1 (see [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md)).

#### 3.5.4. State Changes

The state changes of this transaction do not change.

#### 3.5.5. Example JSON

The JSON format of this transaction does not change.

### 3.6. RPC: `account_objects`

The `account_objects` RPC command can return only those objects that block account deletion. This helps users find what they must remove before they can delete an account. `LoanBroker` and `Loan` entries also block deletion, but the command does not return them with `deletion_blockers_only`.

#### 3.6.1. Request Fields

| Field Name             | Required | JSON Type | Description                                                                                                                                                          |
| ---------------------- | -------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| deletion_blockers_only | No       | boolean   | If `true`, the response has only the objects of the account that block deletion. If `type` is also present, the response has only the blocking objects of that type. |

With `deletion_blockers_only`, the command returns objects of these types: `check`, `escrow`, `nft_page`, `payment_channel`, `state`, `xchain_owned_claim_id`, `xchain_owned_create_account_claim_id`, `bridge`, `mpt_issuance`, `mptoken`, `permissioned_domain`, `vault`, `sponsorship`, and `transaction_proposal`. If `type` is not one of these, the response has no objects. `TransactionProposal` entries can exist only when the `Cosign` amendment is enabled (see [XLS-7.8](./7.8-cosign/README.md)).

#### 3.6.2. Response Fields

The response fields do not change. `account_objects` is the array of matching objects.

#### 3.6.3. Failure Conditions

The `deletion_blockers_only` field adds no failure condition.

#### 3.6.4. Example Request

```json
{
  "method": "account_objects",
  "params": [
    {
      "account": "rnUy2SHTrB9DubsPmkJZUXTf5FcNDGrYEA",
      "ledger_index": "validated",
      "deletion_blockers_only": true
    }
  ]
}
```

#### 3.6.5. Example Response

```json
{
  "result": {
    "account": "rnUy2SHTrB9DubsPmkJZUXTf5FcNDGrYEA",
    "account_objects": [],
    "ledger_index": 5000000,
    "validated": true,
    "status": "success"
  }
}
```

## 4. Rationale

### 4.1. Rules for a Missing Destination

It's worth thinking hard about the behavior an `Escrow` and a `PayChannel` should exhibit if their destination account goes missing. When thinking about this it is worthwhile to consider two related issues:

1. Once deleted, an account can be resurrected (see [Resurrecting An Account](#611-resurrecting-an-account)). To a `PayChannel` and an `Escrow`, a destination account that has been deleted and resurrected is indistinguishable from an account that was never deleted. Since that's the case, how many special conditions do we want for the case where the destination account is missing (and might be resurrected later)?

   My personal take is that we should minimize the number of special conditions that we handle when a destination is absent since that destination may very well be resurrected in the future.

1. Whatever rules we choose should be minimal and unsurprising. We actually never expect to see these rules applied to `Escrow`s on the production ledger. There are currently no escrows in the production ledger that meet the conditions where these rules would apply. However we do expect these rules may be applied to some number of `PayChannel`s.

### 4.2. Why 256

Requiring the `AccountRoot`'s `Sequence` plus 255 to be not greater than the current `LedgerSequence` is the result of an abundance of caution. It would probably be adequate for the `AccountRoot`'s `Sequence` to be one less than the current `LedgerSequence`. One less should be sufficient to prevent problems if an account is deleted and resurrected in the same ledger. But a difference of 256 gives us some breathing room (to account for things like the TxQ and transaction retries). The particular choice of 256 versus other numbers matches the occurrence rate of flag ledgers. This means there are slightly fewer arbitrary numbers for XRP Ledger users to remember.

### 4.3. The Account Deletion Fee

Once we understand the actual uses of account deletion it will be possible to lower the `AccountDelete` minimum fee with an amendment. But having a high fee allows us to start with a conservative approach.

### 4.4. How To Delete An Account

We expect deleting an account to be an unusual enough circumstance that it deserves its own, brand new, transaction. We'll call it `AccountDelete`.

What are the upsides?

- We can give the new transaction exactly the behavior that we want, rather than relying on some pre-existing transaction being pretty close to what we want.

- It will be easier to find account deletion in the ledger history.

- We can return better error messages if we're certain that the user's intent is to delete the account.

- An `AccountDelete` transaction can do extra work, like deleting `DepositPreauth`s or `Ticket`s from the account.

- We can give the `AccountDelete` transaction a `Destination` without an `Amount`. The `Destination` receives whatever XRP is left when the transaction completes.

What are the downsides? Simply that we're adding a new transaction type.

### 4.5. Do the suggested rules miss any conditions that should prevent an account from being deleted?

We don't think so. Of course, the proposed rule changes and the implementation should be very carefully reviewed.

### 4.6. Are there preferable approaches besides using a new `AccountDelete` transaction to delete accounts?

Using a standard `Payment` transaction instead of `AccountDelete` was discussed as a possibility. The feeling was that a transaction specifically designed for deleting an account was a better choice.

- An explicit `AccountDelete` improves clarity in the transaction itself and in history for what was intended to be accomplished.
- An explicit `AccountDelete` transaction makes it sensible to perform helpful operations, like destroying an account's leftover `Ticket`s. The additional work makes no sense within the context of a `Payment` transaction.
- An explicit `AccountDelete` with no `Amount` field removes a scenario where a partial payment might be deployed.

### 4.7. Is the proposed `AccountDelete` doing too much work? Should we force people to manually remove any excess `SignerList`, `DepositPreauth`, or `Ticket` objects in their directory?

We don't think so. The work it does is beneficial in three ways:

1. If a user wants to delete an account, the work it does makes it easier for that account to be removed from the ledger. In this way it benefits the owner of the account.
1. It saves the user fees that would be associated with manually removing each of those items from the ledger. This also is a benefit for the owner of the account.
1. It removes unwanted entries from the ledger. That benefits all users of the XRP Ledger.

### 4.8. Should `AccountDelete` support an optional `DeliverMin` field?

No. If you want to delete the account, you just want it gone. As long as the XRP is recovered you've accomplished your goal. If we discover a reason in the future why a `DeliverMin` is desirable then we can add it later.

### 4.9. Should we allow the `Destination` of an `AccountDelete` to be the same as the `Account`?

Such a transaction would destroy and resurrect the account in a single step.

No. This is a conservative choice. If two different transactions are required to delete and then to recreate an account, then the ledger history will actually show the account being deleted and then recreated as two separate events. If they happen in the same transaction then the metadata record shows an `AccountRoot` modification, which is not actually what happened.

This is also the kind of capability that could be added later if a crying need shows up.

### 4.10. Is it fair to require the `Destination` of an `AccountDelete` to already exist?

Yes. This too is the conservative choice. It allows `AccountDelete` to not know about account creation, which currently only Payment knows. Simpler code runs faster and has fewer bugs.

This too is a capability that could be added later if there is a crying need.

### 4.11. Should there be a flag that prevents a `Payment` from accidentally resurrecting an account?

This was considered and rejected. In hindsight it would have been great to require a Payment to set a flag if it was creating an account. Or, even better, have a distinct transaction to create an account. Neither of those are in place today.

What we could do today is add a flag to the `Payment` transaction that would prevent account creation. The general belief is that even if such a flag were added the actual adoption of the flag would be minimal. The added complexity would not be worth the payoff.

## 5. Backwards Compatibility

### 5.1. Consequences of Using the `LedgerSequence` as the First `Sequence`

Having the initial `Sequence` number of an account root be the current `LedgerSequence` rather than one will complicate the lives of folks who do air gapped account setup.

What is air gapped account setup?

For some folks, setting up a new account on the XRP Ledger is a multi-step process. They want to create the account, yes. But they also want to set certain flags on the `AccountRoot`. They may also want to set up a `RegularKey` or, possibly, give the account multisigning capability by adding a `SignerList`. Getting it all done takes multiple transactions. That is account setup.

_Air gapped_ account setup is when you want to write all of the setup transactions in one shot on an air gapped computer. The air gapping keeps the private key used to sign all of those transactions more secure. Then you (manually) carry all of those signed transactions over to a computer that is connected to the web and submit them to the Ledger.

Historically air gapped account setup has been pretty easy because the newly created account always had `Sequence` one. However if the `Sequence` value of a newly created account varies depending on when the account is created the problem gets harder.

There is at least one work around. But the work around is complicated enough that the description is given in Appendix A. Not here.

## 6. Security Considerations

### 6.1. Preventing Replay

A very important part of the XRP Ledger's security model is that any given transaction can be applied at most once. So we should not only be concerned with accounts being deleted. We also need to be concerned with old transactions if that deleted account is ever recreated in the ledger.

#### 6.1.1. Resurrecting An Account

But first, how could an account be recreated after it has been deleted?

Turns out that's pretty easy. All it takes is a single payment of XRP to the account ID of the deleted account and the account springs back to life. The XRP payment must be sufficient to meet the base reserve. That's it!

The resurrected account has no recollection of its previous life. In effect, it has the same name -- the same _identity_ -- as the earlier account. But that's all it has in common. So the resurrected account is neither a zombie nor a clone; it has a duplicate of the deleted account's social security number.

Why is it so easy to resurrect an account? Because once an account is deleted it's _gone_. The current ledger has no idea that the account ever existed. So, as far as the ledger is concerned, the resurrected account is actually a brand new account.

If a deleted account is ever resurrected in this way we want to be sure that old transactions from that identity cannot be re-applied against the resurrected account.

#### 6.1.2. Preventing Replay on a Resurrected Account

The standard mechanism for preventing transaction replay on a given account is the `Sequence` number. Any successful transaction must carry the matching `Sequence` number or else the transaction is rejected. Certain kinds of failing transactions (the _nearly_ successful ones, coded `tec`) also must carry the matching `Sequence` number.

Once the transaction succeeds (or fails with a `tec`) the `AccountRoot`'s `Sequence` is incremented. This increment prevents that `AccountRoot` from accepting that previous `Sequence` number in a transaction ever again.

We can leverage this behavior to make resurrected accounts never accept old transactions. Here's how:

1. Only allow an account to be deleted if its `AccountRoot`'s `Sequence` number plus 255 is not greater than the current `LedgerSequence` number (see [Deletion](#315-deletion)). This should be an easy requirement for most accounts to meet. There are two ways to fail to meet the requirement.
   1. In order to fail that requirement an account would need to, on average, put one or more transactions into every validated ledger. Such accounts do, indeed, exist. But they are rare. See Appendix B.

   1. Another way to fail that requirement is for the account in question to have been created within the last 20 minutes or so.

   In either case, simply letting an account (that hasn't been extraordinarily busy) sit quietly for a little while will let the `LedgerSequence` get far enough past the `AccountRoot`'s `Sequence` that the account can be deleted.

1. Change the rule for the starting value of the `AccountRoot`'s `Sequence` number on a new account (see [`Sequence`](#3121-sequence)). Historically the `Sequence` number has always started at 1.

Now, when a new account is created, any valid transactions from a previously existing account with the same account ID cannot be replayed on the resurrected account. The sequence numbers of any old transactions are in the past. Every one of those old transactions will fail with a `tefPAST_SEQ` error code.

### 6.2. Account Resurrection

This account resurrection thing seems like it could be dangerous. Is there a way to prevent that? Yes, it could be prevented, but at a fairly high cost.

In order to prevent a deleted account from being resurrected, the ledger would need to keep a record of each deleted account. Consider, if account deletion becomes popular, there may eventually be millions of deleted accounts. So any record of deleted accounts needs to be compact, scalable, and support efficient lookup. And, at least with the current design, there would be no cost to ledger users for adding more deleted account records. So users would not be motivated to try to limit the number of deleted accounts that they create.

Therefore, rather than deal with the problem of unbounded in-ledger deleted account record storage, we're choosing to live with the peculiarities of account resurrection.

### 6.3. Avoiding Abuse

The XRP Ledger doesn't have very many levers to discourage abusive behaviors. Pretty much all it can do is make abusive behaviors more expensive.

So, at least for the initial release, deleting an account will not return _all_ of the XRP. To accomplish this a transaction that deletes an account has a minimum fee that is equal to the [owner reserve](https://xrpl.org/reserves.html#owner-reserves) (see [Transaction Fee](#322-transaction-fee)). At the time of this writing (September 2019) that owner reserve is 5 XRP. So if someone creates an account with 20 XRP, they can get 20 XRP minus 5 XRP equals 15 XRP back.

One other possible form of abuse would be deleting an account with a huge number of directory entries. If a single transaction affects too many ledger nodes then the transaction can't complete because it produces too much metadata. Producing too much metadata helps no one. All of the nodes on the network execute the transaction which fails and then the transaction's fee is burned.

So rather than allow deleting an account to fail with a `tecOVERFLOW` we set a limit of 1000 directory entries that will be deleted along with the account. This is a high enough number for any reasonable deletable account. And it's also low enough that there shouldn't be any issue with an account delete producing a `tecOVERFLOW` result. So if an account has more than 1000 directory entries, attempting to delete that account will give a `tefTOO_BIG` result.

### 6.4. Legacy Obligations

An account that is the destination of a legacy obligation _can_ be deleted (see [What Is Achievable](#212-what-is-achievable)). Caveat emptor.

### 6.5. Hardening Transaction Processing

All transactions should be audited to make sure they handle a missing `AccountRoot` as well as possible.

# Appendix

## Appendix A: A Process for Air Gapped Account Setup

As noted in the [Consequences of Using the `LedgerSequence` as the First `Sequence`](#51-consequences-of-using-the-ledgersequence-as-the-first-sequence) section, air gapped account setup becomes more difficult once the `LedgerSequence` is the first `Sequence` of a brand new `AccountRoot`. Previously a person could build their setup transactions and use them seconds, months, or years later. That will no longer be possible.

Three accommodations are required:

1. The person building the transactions must guess approximately the `LedgerSequence` that will be active when their new account is created. We'll call this the first possible ledger sequence.

1. Additionally, the person must decide how much variability they want to allow for when their new account is created. In 2019 so far ledgers are closing about once every 3.7 seconds. So if you want variability of 60 seconds, that's about 17 ledgers. If you want variability of 10 minutes (600 seconds) that's about 165 ledgers. By adding the number of ledgers of variability to the first possible ledger sequence, then you get what we'll call the last possible ledger sequence.

1. Finally, the person must monitor the network using the `ledger` RPC command to identify an appropriate time to apply the transactions.

Once the first and last possible ledger sequences are known the transactions can be constructed. Here is the process.

1. Construct the transaction that will fund the new account. Set the `LastLedgerSequence` field of the transaction to the value of the last possible ledger sequence. This will prevent the transaction from succeeding in case the buffer is entirely missed.

1. Construct a set of [no-op transactions](https://xrpl.org/cancel-or-skip-a-transaction.html). The first no-op transaction uses as its `Sequence` the first possible ledger sequence. Then build as many additional no-op transactions as are needed to allow for the desired variability. Each no-op transaction uses the next sequence value for its `Sequence`. So, for 60 seconds of variability it would take about 17 no-op transactions total. The last no-op transaction has the last possible ledger sequence as its `Sequence`.

1. The no-op transactions supply the buffer. Now create the additional (non-no-op) transactions that should be applied to the account in question. These transactions use `Sequence` numbers starting one after the last possible ledger sequence and increment from there.

1. Move all of the (signed) transactions from the air gapped machine over to the machine attached to the network.

1. Using the `ledger` RPC command, monitor the main network for the first possible ledger sequence.

1. When the `"open"` ledger shows a `"seqNum"` equal to or greater than the first possible ledger sequence then submit all of the transactions to the network.

1. Depending on the number of transactions in the account setup, how busy the server you submit the transactions to is, and how busy the network is, it is possible that not all of the transactions will be processed or queued. Assuming all the transactions are properly signed and well formed, if the server is busy one or more of the transactions may return the error response "slowDown", "tooBusy", or "telCAN_NOT_QUEUE". If this occurs consider dividing your transactions into smaller batches and submit the batches to consecutive ledgers. However, once the new account is successfully created you don't have to hurry to get the transactions into the ledger (except for transactions where the `LastLedgerSequence` field is filled in).

The "buffer" works by providing transactions that no one cares if they fail. If the account's first `Sequence` number is several past the first possible ledger sequence, then those no-op transactions simply fail with a `tefPAST_SEQ` error code and are dropped from the network. The remaining no-op transactions are applied to the account, but have no negative consequences other than the fee they burn.

## Appendix B: Main Net Accounts With `Sequence` Greater Than `LedgerSequence`

The Ripple Data team examined a recent ledger and found a total of three accounts on the Main Net where the `AccountRoot` `Sequence` field got ahead of the `LedgerSequence`. Here are the transactions where the differences were largest for those three accounts. Note that the table is wide and you need to scroll left and right to see all the contents.

| Account                            |                                                 Transaction Hash | Tx Sequence | Ledger Index |   Ahead By |
| :--------------------------------- | ---------------------------------------------------------------: | ----------: | -----------: | ---------: |
| rBxy23n7ZFbUpS699rFVj1V9ZVhAq6EGwC | D739D41D5C899E1FC9EC59B92B29F2B6FBD4C4259EA3395CBBA31511121EFE4A |  52,235,732 |   47,915,816 |  4,319,916 |
| rEr3hxu5aim5tDWwH7H8BK47K91tR8c7FM | F077665E0BE74A22F8E098561B83DDAD7AD9B83E95257CCEFF69741F14DFBCA1 |  80,387,155 |   43,829,273 | 36,557,882 |
| rH3uSRUJYoJhK4kL9x1mzUhDimKE2n3oT6 | 2607AEE01EFE10CAF698E1576FD3430A6FD35B86BF78EA49D2BFB03E8D918D75 |  47,797,501 |   43,830,353 |  3,967,148 |

## Appendix C: rippled Implementation Notes

### C.1. `TxQ`

If an `AccountDelete` transaction goes into the TxQ, it is considered a blocker. It is handled the same way `SetRegularKey` and `SignerListSet` transactions are handled by the TxQ.

## Appendix D: Changelog

- [XLS-7.1](./7.1-non-fungible-tokens-v1_1/README.md): `NonFungibleTokensV1_1`. `NFTokenOffer` deletion, NFT blockers, and the `FirstNFTokenSequence` gap check.
- [XLS-7.2](./7.2-did/README.md): `DID`. `DID` deletion.
- [XLS-7.3](./7.3-price-oracle/README.md): `PriceOracle`. `Oracle` deletion.
- [XLS-7.4](./7.4-credentials/README.md): `Credentials`. `CredentialIDs` and `Credential` deletion.
- [XLS-7.5](./7.5-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`. `AccountRootsDeletedClean` enforcement, the payment channel expiration boundary, the limit on the channel expiration sum, and the channel result codes.
- [XLS-7.6](./7.6-permission-delegation-v1_1/README.md): `PermissionDelegationV1_1`. `Delegate` deletion.
- [XLS-7.7](./7.7-sponsor/README.md): `Sponsor`. Sponsored and sponsoring accounts.
- [XLS-7.8](./7.8-cosign/README.md): `Cosign` (Draft). `TransactionProposal` blocks deletion and is deleted with its `Ticket`.
