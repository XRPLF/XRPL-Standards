<pre>
  xls: 66
  title: Lending Protocol
  description: XRP Ledger-native protocol for issuing uncollateralized, fixed-term loans using pooled funds, enabling on-chain credit origination.
  implementation: https://github.com/XRPLF/rippled/pull/5270
  author: Vytautas Vito Tumas <vtumas@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/190
  requires: XLS-65, XLS-64
  created: 2024-10-18
  updated: 2026-12-15
</pre>

# Lending Protocol

## 1. Abstract

Decentralized Finance (DeFi) lending represents a transformative force within the blockchain ecosystem. It revolutionizes traditional financial services by offering a peer-to-peer alternative without intermediaries like banks or financial institutions. At its core, DeFi lending platforms empower users to borrow and lend digital assets directly, fostering financial inclusion, transparency, and efficiency.

This proposal introduces fundamental primitives for an XRP Ledger-native Lending Protocol. The protocol offers straightforward on-chain uncollateralized fixed-term loans, utilizing pooled funds with pre-set terms for interest-accruing loans. The design relies on off-chain underwriting and risk management to assess the creditworthiness of the borrowers. However, the First-Loss Capital protection scheme absorbs some of the losses in case of a Loan Default.

This version intentionally skips the complex mechanisms of automated on-chain collateral and liquidation management. Instead, it focuses on the primitives and the essential components for on-chain credit origination. Therefore, the primary design principle is flexibility and reusability to enable the introduction of additional complex features in the future.

## 2. Motivation

The Lending Protocol uses the [Vault](../XLS-0065-single-asset-vault/README.md#31-ledger-entry-vault) on-chain object to provision assets from one or more depositors. A Loan Broker is responsible for managing the Lending Protocol and the associated Vault. The Vault Owner and Loan Broker must be on the same account, but this may change in the future.

The specification introduces two new ledger entries: `LoanBroker` and `Loan`. The `LoanBroker` object captures the Lending Protocol-specific details, such as fees and First-Loss Capital cover. Furthermore, it tracks the funds taken from the `Vault`. The `Loan` object captures the Loan agreement between the Loan Broker and the Borrower.

The specification introduces the following transactions:

- **`LoanBrokerSet`**: A transaction to create a new `LoanBroker` object.
- **`LoanBrokerDelete`**: A transaction to delete an existing `LoanBroker` object.
- **`LoanBrokerCoverDeposit`**: A transaction to deposit First-Loss Capital.
- **`LoanBrokerCoverWithdraw`**: A transaction to withdraw First-Loss Capital.
- **`LoanBrokerCoverClawback`**: A transaction to clawback the First-Loss Capital. This transaction can only be submitted by the Issuer of the asset.
- **`LoanSet`**: A transaction to create a new `Loan` object.
- **`LoanDelete`**: A transaction to delete an existing `Loan` object.
- **`LoanManage`**: A transaction to manage an existing `Loan`.
- **`LoanPay`**: A transaction to make a `Loan` payment.

The flow of the lending protocol is as follows. `VaultCreate` in step 1 is unrestricted and accepts both open-ended and closed-ended Vaults. Under `LendingProtocolV1_1`, `LoanBrokerSet` in step 2 requires that the Vault be closed-ended, because new Loan Brokers cannot be created against open-ended Vaults. Deposits in step 3 occur during Subscription, and each `LoanSet` in step 5 can succeed only during Investment and only when its final scheduled payment plus the redemption buffer does not exceed the Vault's `RedemptionDate`. See [XLS-66.4.2](./66.4-lending-protocol-v1_1/66.4.2-closed-ended-loan-gates.md).

1. The Loan Broker creates a `Vault` ledger entry.
2. The Loan Broker creates a `LoanBroker` ledger entry with a `LoanBrokerSet` transaction.
3. The Depositors deposit assets into the `Vault`.
4. Optionally, the Loan Broker deposits First-Loss Capital into the `LoanBroker` with the `LoanBrokerCoverDeposit` transaction.
5. The Loan Broker and Borrower create a `Loan` object with a `LoanSet` transaction and the requested principal (excluding fees) is transered to the Borrower.
6. If the Borrower fails to pay the Loan, the Loan Broker can default the `Loan` using the `LoanManage` transaction.
7. Once the Loan has matured (or defaulted), the Borrower or the Loan Broker can delete it using a `LoanDelete` transaction.
8. Optionally, the Loan Broker can withdraw the First-Loss Capital using the `LoanBrokerCoverWithdraw` transaction.
9. When all `Loan` objects are deleted, the Loan Broker can delete the `LoanBroker` object with a `LoanBrokerDelete` transaction.
10. When all `LoanBroker` objects are deleted, the Loan Broker can delete the `Vault` object.

### 2.1. Compliance Features

The Lending Protocol supports the Clawback and Freeze controls of the Vault asset's Issuer.

#### 2.1.1. Clawback

Clawback is a mechanism by which an asset Issuer (IOU or MPT, not XRP) claws back the funds. The Issuer may clawback funds from the First-Loss Capital.

#### 2.1.2. Freeze

Freeze is a mechanism by which an asset Issuer (IOU or MPT, not XRP) freezes an `Account`, preventing that account from sending the Asset. Deep Freeze is a mechanism by which an asset Issuer prevents an `Account` from both sending and receiving an Asset. Finally, an Issuer may enact a global freeze, which prevents everyone from sending or receiving the Asset. Note that in both single-account and global freezes, the Asset can be sent to the Issuer.

If the Issuer freezes a Borrower's account, the Borrower cannot make loan payments. However, a frozen account does not lift the obligation to repay a Loan. If the Issuer Deep Freezes a Borrower's account, the Borrower cannot make loan payments.

A Deep Freeze does not affect the Loan Broker's functions. However, a Deep Freeze will prevent the Loan Broker from receiving any Lending Protocol Fees.

The Issuer may also Freeze or Deep Freeze the `_pseudo-account_` of the Loan Broker. A Freeze on the `_pseudo-account_` does not prevent the Loan Broker from creating new Loans, and existing Loans are not affected. In contrast, a Deep Freeze prevents new Loans, and prevents a Loan payment only when the fee goes to the `_pseudo-account_`. See [§3.1.7](#317-freezelock).

### 2.2. Risk Management

Risk management involves mechanisms that mitigate the risks associated with lending. To protect investors' assets, we have introduced an optional first-loss capital protection scheme. This scheme requires the Loan Broker to deposit a fund that can be partially liquidated to cover losses in the event of a loan default. The amount of first-loss capital required is a percentage of the total debt owed to the Vault. In case of a default, a portion of the first-loss capital will be liquidated based on the minimum required cover. The liquidated capital is placed back into the Vault to cover some of the loss.

### 2.3. Interest Rates

There are three basic interest rates associated with a Loan:

- **`Interest Rate`**: The regular interest rate based on the principal amount. It is the cost of borrowing funds.
- **`Late Interest Rate`**: A higher interest rate charged for a late payment.
- **`Full Payment Rate`**: An interest rate charged for repaying the total Loan early.

See [Appendix C](#appendix-c-loanpay-implementation-reference) for detailed formulas on how these rates are applied during payment processing.

### 2.4. Fees

The lending protocol charges a number of fees that the Loan Broker can configure. The protocol will not charge the fees if the Loan Broker has not deposited enough First-Loss Capital.

- **`Management Fee`**: This is a fee charged by the Loan Broker, calculated as a percentage of the interest earned on loans. It's deducted from the interest that would otherwise go to the Vault depositors. Essentially, borrowers pay the full interest, but before that interest reaches depositors, the Loan Broker takes their cut.
- **`Loan Origination Fee`**: A nominal fee paid to the Loan Broker taken from the principal lent.
- **`Loan Service Fee`**: A nominal fee paid on top of each loan payment.
- **`Late Payment Fee`**: A nominal fee paid on top of a late payment.
- **`Early Payment Fee`**: A nominal fee paid on top of an early payment.

### 2.5. Terminology

#### 2.5.1. Terms

- **`Fixed-Term Loan`**: A type of Loan with a known end date and a constant periodic payment schedule.
- **`Principal`**: The original sum of money borrowed that must be repaid, excluding interest or other fees.
- **`Interest`**: The cost of borrowing the Asset, calculated as a percentage of the loan principal, which the Borrower pays to the Lender over time.
- **`Default`**: The failure by the Borrower to meet the obligations of a loan, such as missing payments.
- **`First-Loss Capital`**: The portion of capital that absorbs initial losses in case of a Default, protecting the Vault from loss.
- **`Term`**: The period over which a Borrower must repay the Loan.
- **`Amortization`**: The gradual repayment of a loan through scheduled payments that cover both interest and principal over time. For the complete amortization formula and implementation details, see [Appendix C.1](#c1-conceptual-loan-value).
- **`Repayment Schedule`**: A detailed plan that outlines when and how much a borrower must pay to repay the Loan funds.
- **`Grace Period`**: A set period after the Loan's due date after which the Loan Broker can default the Loan

#### 2.5.2. Actors

- **`LoanBroker`**: The entity issuing the Loan.
- **`Borrower`**: The account that is borrowing funds.

### 2.6. System Diagram

![Architecture Graph](./architecture.svg)

### 2.7. Amendments

The parent protocol is `LendingProtocol` (`featureLendingProtocol`). Amendment comparisons use distinct labels for distinct axes:

- `LendingProtocol (parent)`, `LendingProtocolV1_1` and `LendingProtocolV1_2` compare behavior before and after a feature amendment.
- Before `fixCleanupX` and `fixCleanupX` compare behavior before and after a fix amendment, independently of the state of the other amendments.
- Cash-basis accounting (`LendingProtocolV1_1`) and fixed precision (`LendingProtocolV1_2`) are selected by the Vault's `LEVersion`, which `VaultCreate` records from the amendments enabled when the Vault is created. A Vault keeps the rules it was created under for its whole life. `LEVersion` absent or `0` is a Legacy Vault, `1` is a cash-basis Vault, and `2` is a fixed-precision Vault (see [XLS-65 §3.1.2](../XLS-0065-single-asset-vault/README.md#312-fields)). Rules labeled `LendingProtocol (parent)` for these accounting changes apply to Legacy Vaults.

- `fixCleanup3_1_3`, as described in [XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md):
  - caps the `LoanPay` transaction fee, returns `tecNO_PERMISSION` for an overpayment on a Loan that does not allow it, truncates the payment amount to the Loan scale, and adds a `LoanBroker` cover-balance invariant.
- `fixCleanup3_2_0`, as described in [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md):
  - adds precision checks to first-loss capital deposits, withdrawals and clawbacks, rounds the minimum cover at the Vault scale, lets cover withdrawals bypass `lsfMPTCanTransfer`, checks the broker pseudo-account freeze on `LoanBrokerDelete`, and changes amortization rounding.
- `fixCleanup3_3_0`, as described in [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md):
  - replaces the freeze checks of `LoanBrokerCoverDeposit` and `LoanBrokerCoverWithdraw`.
- `LendingProtocolV1_1`, as described in [XLS-66.4](./66.4-lending-protocol-v1_1/README.md):
  - [66.4.1 Cash-Basis Loans](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md): for Vaults with `LEVersion` 1 or later, interest is recognized in `Vault.AssetsTotal` when it is paid, and `LoanBroker.DebtTotal` tracks principal only.
  - [66.4.2 Closed-Ended Loan Gates](./66.4-lending-protocol-v1_1/66.4.2-closed-ended-loan-gates.md): restricts `LoanSet` to the Investment phase with a pre-Redemption maturity buffer and requires closed-ended Vaults for new Loan Brokers.
  - [66.4.3 Loan Invariants](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md): adds `Loan` and `LoanBroker` invariants on creation, deletion, flags and payments.
- `fixCleanup3_4_0`, as described in [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md):
  - prevents impairing a loan before it is late, stops impairment and unimpairment from rewriting `Loan.NextPaymentDueDate`, and makes the due-date and grace-period boundaries exclusive.
  - removes redundant pseudo-account authorization checks from `LoanPay`, relaxes the holding check in `LoanSet`, adds a holding check to `LoanBrokerCoverWithdraw`, allows `CredentialIDs` on `LoanBrokerCoverWithdraw`, and exempts `LoanManage` default from the freeze invariants.
- `fixCleanup3_5_0`, as described in [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md):
  - rejects value fields outside the asset's range, rejects a `LoanSet` whose overpayment rates take the whole overpayment, adds a signing-key check to `CounterpartySignature`, makes `LoanBrokerDelete` check and create the owner's holding for the cover payout, and waives `lsfMPTCanTransfer` in the MPT transfer invariant for a default (when `fixCleanup3_4_0` is also enabled) and a broker deletion.
- `LendingProtocolV1_2`, as described in [XLS-66.7](./66.7-lending-protocol-v1_2/README.md):
  - [66.7.1 Fixed-Precision Loans](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md): for Vaults with `LEVersion` 2, `LoanBroker` and `Loan` amounts stay on the Vault's fixed precision grid, and new Loans and cover deposits are bounded by the Vault's capacity zones.
  - [66.7.2 Private Loan Broker](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md): adds a private `LoanBroker` that only lends to members of a Permissioned Domain.
  - [66.7.3 Lending Transactions in Batch](./66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md): allows the nine Lending Protocol transactions as `Batch` inner transactions.
- `Cosign`, as described in [XLS-66.8](./66.8-cosign/README.md) (Draft; `Cosign` is not supported at 3.5.0):
  - lets a `LoanSet` be the proposed transaction of an [XLS-103](../XLS-0103-onchain-cosigner/README.md) `TransactionProposal`, whose `CounterpartySignature` is collected on the ledger.

## 3. Specification

These rules apply to all nine Lending Protocol transactions:

- A transaction fails with `temDISABLED` if `LendingProtocol`, `SingleAssetVault` or `MPTokensV1` is not enabled, or if it has a `DomainID` field and `PermissionedDomains` is not enabled.
- The transactions are not delegable. A transaction with a `Delegate` field fails with `temINVALID` (or with `temDISABLED` if `PermissionDelegationV1_1` is not enabled).
- Before `LendingProtocolV1_2`, a `Batch` that contains one of these transactions as an inner transaction fails with `temINVALID_INNER_BATCH`. See [XLS-66.7.3](./66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md).
- A flag that the transaction does not define, other than the universal flags, fails with `temINVALID_FLAG`.
- <a id="mpt-domain-authorization"></a>MPT `DomainID` authorization: for an MPT whose `MPTokenIssuance` has a `DomainID`, an account with valid credentials for the domain is authorized, even if its `MPToken` lacks `lsfMPTAuthorized`. A strong authorization check still requires an `MPToken` (`tecNO_AUTH`). A weak authorization check with no `MPToken` and no valid credentials for the domain returns the result of the domain check.

### 3.1. Ledger Entry: `LoanBroker`

The `LoanBroker` object captures attributes of the Lending Protocol.

#### 3.1.1. Object Identifier

The key of the `LoanBroker` object is the result of [`SHA512-Half`](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#hashes) of the following values concatenated in order:

- The `LoanBroker` space key `0x006C` (Lower-case `l`).
- The `AccountID`(<https://xrpl.org/docs/references/protocol/binary-format/#accountid-fields>) of the account submitting the `LoanBrokerSet` transaction, i.e. `Lender`.
- The transaction `Sequence` number. If the transaction used a [Ticket](https://xrpl.org/docs/concepts/accounts/tickets/), use the `TicketSequence` value.

#### 3.1.2. Fields

The `LoanBroker` object has the following fields:

| Field Name             | Constant | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                           |
| ---------------------- | :------: | :------: | :-------: | :-----------: | :-----------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `LedgerEntryType`      |   Yes    |   Yes    | `string`  |   `UINT16`    |   `0x0088`    | Ledger object type.                                                                                                                                                                                                                   |
| `LedgerIndex`          |   Yes    |   Yes    | `string`  |   `HASH256`   |     `N/A`     | Ledger object identifier.                                                                                                                                                                                                             |
| `Flags`                |    No    |   Yes    | `number`  |   `UINT32`    |       0       | Ledger object flags.                                                                                                                                                                                                                  |
| `PreviousTxnID`        |    No    |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The ID of the transaction that last modified this object.                                                                                                                                                                             |
| `PreviousTxnLgrSeq`    |    No    |   Yes    | `number`  |   `UINT32`    |     `N/A`     | The sequence of the ledger containing the transaction that last modified this object.                                                                                                                                                 |
| `Sequence`             |   Yes    |   Yes    | `number`  |   `UINT32`    |     `N/A`     | The transaction sequence number that created the `LoanBroker`.                                                                                                                                                                        |
| `LoanSequence`         |    No    |   Yes    | `number`  |   `UINT32`    |       1       | A sequential identifier for Loan objects, incremented each time a new Loan is created by this LoanBroker instance.                                                                                                                    |
| `OwnerNode`            |   Yes    |   Yes    | `number`  |   `UINT64`    |     `N/A`     | Identifies the page where this item is referenced in the owner's directory.                                                                                                                                                           |
| `VaultNode`            |   Yes    |   Yes    | `number`  |   `UINT64`    |     `N/A`     | Identifies the page where this item is referenced in the Vault's _pseudo-account_ owner's directory.                                                                                                                                  |
| `VaultID`              |   Yes    |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The ID of the `Vault` object associated with this Lending Protocol Instance.                                                                                                                                                          |
| `Account`              |   Yes    |   Yes    | `string`  |  `ACCOUNTID`  |     `N/A`     | The address of the `LoanBroker` _pseudo-account_.                                                                                                                                                                                     |
| `Owner`                |   Yes    |   Yes    | `string`  |  `ACCOUNTID`  |     `N/A`     | The address of the Loan Broker account.                                                                                                                                                                                               |
| `Data`                 |    No    |    No    | `string`  |    `BLOB`     |     None      | Arbitrary metadata about the `LoanBroker`. Limited to 256 bytes.                                                                                                                                                                      |
| `ManagementFeeRate`    |   Yes    |    No    | `number`  |   `UINT16`    |       0       | The 1/10th basis point fee charged by the Lending Protocol. Valid values are between 0 and 10000 inclusive. A value of 1 is equivalent to 1/10 bps or 0.001%                                                                          |
| `OwnerCount`           |    No    |    No    | `number`  |   `UINT32`    |       0       | The number of active Loans issued by the `LoanBroker`.                                                                                                                                                                                |
| `DebtTotal`            |    No    |    No    | `string`  |   `NUMBER`    |       0       | The total asset amount the protocol owes the Vault. For a Legacy Vault it includes interest. For a Vault with `LEVersion` 1 or later it is principal only; see [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md). |
| `DebtMaximum`          |    No    |    No    | `string`  |   `NUMBER`    |       0       | The maximum amount the protocol can owe the Vault. The default value of 0 means there is no limit to the debt.                                                                                                                        |
| `CoverAvailable`       |    No    |    No    | `string`  |   `NUMBER`    |       0       | The total amount of first-loss capital deposited into the Lending Protocol.                                                                                                                                                           |
| `CoverRateMinimum`     |   Yes    |    No    | `number`  |   `UINT32`    |       0       | The 1/10th basis point of the `DebtTotal` that the first-loss capital must cover. Valid values are between 0 and 100000 inclusive. A value of 1 is equivalent to 1/10 bps or 0.001%.                                                  |
| `CoverRateLiquidation` |   Yes    |    No    | `number`  |   `UINT32`    |       0       | The 1/10th basis point of minimum required first-loss capital that is liquidated to cover a Loan default. Valid values are between 0 and 100000 inclusive. A value of 1 is equivalent to 1/10 bps or 0.001%.                          |

A field with a default value is not stored when it has that value, unless the field is required.

`LendingProtocolV1_2` adds the `lsfLoanBrokerPrivate` flag and the optional `DomainID` field; see [XLS-66.7.2](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md).

#### 3.1.3. Ownership

The lending protocol object is stored in the ledger and tracked in an [Owner Directory](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/directorynode) owned by the account submitting the `LoanBrokerSet` transaction. Furthermore, the object is also tracked in the `OwnerDirectory` of the `Vault` _`pseudo-account`_. The `_pseudo_account_` `OwnerDirectory` page is captured by the `VaultNode` field.

The `RootIndex` of the `DirectoryNode` object is the result of [`SHA512-Half`](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#hashes) of the following values concatenated in order:

- The `OwnerDirectory` space key `0x004F`
- The `AccountID` of the directory owner: the submitting account for `OwnerNode`, or the Vault _pseudo-account_ for `VaultNode`.

#### 3.1.4. Reserves

The `LoanBroker` object costs two owner reserves for the account creating it: one for the `LoanBroker` and one for its _pseudo-account_.

#### 3.1.5. Deletion

1. All Loans associated with the LoanBroker must be deleted first.
2. The LoanBroker must have no outstanding debt owed to the Vault.

Any remaining First-Loss Capital is automatically transferred back to the broker owner upon deletion. The deletion fails if the cover cannot be paid out; see [§3.4.3.2](#3432-protocol-level-failures) checks 5 to 7.

**Account Deletion Blocker:** Yes. This object must be deleted before its owner account can be deleted.

#### 3.1.6. Pseudo-Account

The `LoanBroker` object _pseudo-account_ holds the First-Loss Capital deposited by the LoanBroker. The _pseudo-account_ follows the [XLS-64 §3.1](../XLS-0064-pseudo-account/README.md#31-ledger-entry-accountroot) specification for pseudo accounts. The `AccountRoot` object is created by the `LoanBrokerSet` transaction that creates the `LoanBroker`.

- `LendingProtocol (parent)`: What the _pseudo-account_ owns is not checked.
- `fixCleanup3_5_0`: The _pseudo-account_ may own only the `Loan` entries of this `LoanBroker` and its holding of `Vault.Asset` ([XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md)).

#### 3.1.7. Freeze/Lock

The `LoanBroker` _pseudo-account_ can be frozen or locked by the asset Issuer. The effects depend on the freeze level:

**Freeze on the _pseudo-account_:**

- Prevents withdrawing First-Loss Capital (`LoanBrokerCoverWithdraw` fails). With `fixCleanup3_3_0`, a withdrawal to the issuer is not prevented. Before it, a withdrawal to the issuer also fails (`tecINSUFFICIENT_FUNDS`).
- Does **not** prevent existing Loans from being paid. Borrower payments flow directly to the Vault _pseudo-account_ and do not require the LoanBroker _pseudo-account_ to send funds.
- Does **not** prevent the LoanBroker from creating new Loans. The principal goes from the Vault _pseudo-account_ to the Borrower directly.
- Before `fixCleanup3_3_0`: Does **not** prevent depositing additional First-Loss Capital (`LoanBrokerCoverDeposit` succeeds as long as the _pseudo-account_ is not deep frozen).
- `fixCleanup3_3_0`: Prevents depositing First-Loss Capital (`LoanBrokerCoverDeposit` fails). See [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md).

**Deep Freeze on the _pseudo-account_:**

- All effects of a regular freeze, plus:
- Prevents the LoanBroker from creating new Loans (`LoanSet` fails), because the _pseudo-account_ is the fallback destination for `LoanPay` fees.
- Prevents Loan payments (`LoanPay` fails) only when the fee goes to the _pseudo-account_: the cover is below the minimum, or the LoanBroker owner is deep frozen or not authorized for the asset. See [§3.11.4.2](#31142-protocol-level-failures) check 10.
  - A Deep Freeze does not affect Loan payment schedule.
- Prevents depositing First-Loss Capital (`LoanBrokerCoverDeposit` fails), because the _pseudo-account_ cannot receive funds.

**Deep Freeze on the LoanBroker Owner:**

- Prevents the LoanBroker owner from receiving fees directly. When the owner is deep frozen, fees are redirected to the LoanBroker _pseudo-account_'s First-Loss Capital pool instead.
- Prevents creating new Loans (`LoanSet` fails).
- Prevents deleting the LoanBroker (`LoanBrokerDelete` fails) if First-Loss Capital remains, because the capital cannot be returned to a deep-frozen owner.

**Global Freeze:**

- Prevents all Loan creation, Loan payments, and First-Loss Capital deposits/withdrawals for the affected asset, With `fixCleanup3_3_0`, except a First-Loss Capital withdrawal to the issuer. Before it, a withdrawal to the issuer also fails (`tecINSUFFICIENT_FUNDS`).

#### 3.1.8. Invariants

After every transaction, each `LoanBroker` that the transaction modified, or whose _pseudo-account_ holding of the `Vault.Asset` it modified, satisfies:

1. If `LoanBroker.OwnerCount = 0`, the _pseudo-account_ `DirectoryNode` has at most one node (the root), which holds at most one entry, a `RippleState` or an `MPToken`.
2. `LoanBroker.LoanSequence` does not decrease.
3. `LoanBroker.DebtTotal >= 0`.
4. `LoanBroker.CoverAvailable >= 0`.
5. The `Vault` referenced by `LoanBroker.VaultID` exists.
6. `LoanBroker.CoverAvailable` is not less than the _pseudo-account_ balance of the `Vault.Asset`.
7. Before `fixCleanup3_1_3`: there is no upper bound on `LoanBroker.CoverAvailable`.
8. `fixCleanup3_1_3`: `LoanBroker.CoverAvailable` is not greater than the _pseudo-account_ balance of the `Vault.Asset`, except in `LoanBrokerDelete`. See [XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md).
9. A transaction that modifies an existing `LoanBroker` does not change its `LedgerEntryType`, `LedgerIndex`, `Sequence`, `OwnerNode`, `VaultNode`, `VaultID`, `Account`, `Owner`, `ManagementFeeRate`, `CoverRateMinimum` or `CoverRateLiquidation`. The check also applies to a field that is added or removed.

`LendingProtocolV1_1` adds deletion invariants ([XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md)). `LendingProtocolV1_2` adds flag and `DomainID` invariants ([XLS-66.7.2](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md)).

#### 3.1.9. Accounting

This section describes Legacy Vaults (no `LEVersion`). For Vaults with `LEVersion` 1 or later, `DebtTotal` holds principal only and interest is recognized when paid; see [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).

The Lending Protocol tracks the funds owed to the associated Vault in the `DebtTotal` attribute. It captures the principal amount taken from the Vault and the interest due, excluding all fees. The `DebtMaximum` attribute controls the maximum debt a Lending Protocol may incur. Whenever the Lender issues a Loan, `DebtTotal` is incremented by the Loan principal and interest, excluding fees. When $DebtTotal \geq DebtMaximum$, the Lender cannot issue new loans until some of the debt is cleared. Furthermore, the Lender may not issue a loan that would cause the `DebtTotal` to exceed `DebtMaximum`.

**Examples**

**Example 1: Issuing a Loan**

_Initial States_

Vault:

- AssetsTotal = 100,000 Tokens
- AssetsAvailable = 100,000 Tokens
- SharesTotal = 100,000 Shares

Lending Protocol:

- DebtTotal = 0
- ManagementFeeRate = 0.1 (10%) — the fee charged against any interest

Loan (issued by the Lender):

- PrincipalRequested = 1,000 Tokens
- InterestRate = 0.1 (10%)
- TotalInterestOutstanding = PrincipalRequested × InterestRate = 100 Tokens _(simplified)_

_State Changes_

Vault:

- AssetsTotal = AssetsTotal + (TotalInterestOutstanding − (TotalInterestOutstanding × ManagementFeeRate))
  = 100,000 + (100 − (100 × 0.1)) = 100,000 + 90 = **100,090 Tokens**
- AssetsAvailable = AssetsAvailable − PrincipalRequested
  = 100,000 − 1,000 = **99,000 Tokens**
- SharesTotal = (UNCHANGED)

Lending Protocol:

- DebtTotal = DebtTotal + PrincipalRequested + (TotalInterestOutstanding − (TotalInterestOutstanding × ManagementFeeRate))
  = 0 + 1,000 + (100 − (100 × 0.1)) = 1,000 + 90 = **1,090 Tokens**

---

**Example 2: Loan Payment**

_Initial States_

Vault:

- AssetsTotal = 100,090 Tokens
- AssetsAvailable = 99,000 Tokens
- SharesTotal = 100,000 Shares

Lending Protocol:

- DebtTotal = 1,090 Tokens
- ManagementFeeRate = 0.1 (10%) — the fee charged against any interest

Loan:

- PrincipalRequested = 1,000 Tokens
- InterestRate = 0.1 (10%)
- PaymentRemaining = 2 _(simplified)_
- TotalInterestOutstanding = PrincipalRequested × InterestRate = 100 Tokens _(simplified)_

The Borrower makes a single payment:

- PaymentAmount = 550 Tokens
- PaymentPrincipalPortion = 500 Tokens
- PaymentInterestPortion = 50 Tokens

_State Changes_

Vault:

- AssetsTotal = (UNCHANGED)
- AssetsAvailable = AssetsAvailable + PaymentPrincipalPortion + (PaymentInterestPortion − (PaymentInterestPortion × ManagementFeeRate))
  = 99,000 + 500 + (50 − (50 × 0.1)) = **99,545 Tokens**
- SharesTotal = (UNCHANGED)

Lending Protocol:

- DebtTotal = DebtTotal − PaymentPrincipalPortion − (PaymentInterestPortion − (PaymentInterestPortion × ManagementFeeRate))
  = 1,090 − 500 − (50 − (50 × 0.1)) = **545 Tokens**

#### 3.1.10. First-Loss Capital

The First-Loss Capital is an optional mechanism to protect the Vault depositors from incurring a loss in case of a Loan default by absorbing some of the loss. The following parameters control this mechanism:

- `CoverAvailable` - the total amount of cover deposited by the Lending Protocol Owner.
- `CoverRateMinimum` - the percentage of `DebtTotal` that must be covered by the `CoverAvailable`.
- `CoverRateLiquidation` - the maximum percentage of the minimum required cover ($DebtTotal \times CoverRateMinimum$) that will be liquidated to cover a Loan Default.

Whenever the available cover falls below the minimum cover required, two consequences occur:

- The Lender cannot issue new Loans.
- The Lender cannot directly receive fees. The fees are instead added to the First-Loss Capital to cover the deficit.

**Examples**

**Example 1: Loan Default**

_Initial States_

Vault:

- AssetsTotal = 100,090 Tokens
- AssetsAvailable = 99,000 Tokens
- SharesTotal = 100,000 Tokens

Lending Protocol:

- DebtTotal = 1,090 Tokens
- CoverRateMinimum = 0.1 (10%)
- CoverRateLiquidation = 0.1 (10%)
- CoverAvailable = 1,000 Tokens

Loan:

- PrincipleOutstanding = 1,000 Tokens
- InterestOutstanding = 90 Tokens

_First-Loss Capital liquidation_

- DefaultAmount = PrincipleOutstanding + InterestOutstanding
  = 1,000 + 90 = 1,090 Tokens
- DefaultCovered = min((DebtTotal × CoverRateMinimum) × CoverRateLiquidation, DefaultAmount)
  = min((1,090 × 0.1) × 0.1, 1,090) = min(10.9, 1,090) = **10.9 Tokens**
- Loss = DefaultAmount − DefaultCovered
  = 1,090 − 10.9 = **1,079.1 Tokens**
- FundsReturned = DefaultCovered = **10.9 Tokens**

> Note: Loss + FundsReturned must equal PrincipleOutstanding + InterestOutstanding.

_State Changes_

Vault:

- AssetsTotal = AssetsTotal − Loss
  = 100,090 − 1,079.1 = **99,010.9 Tokens**
- AssetsAvailable = AssetsAvailable + FundsReturned
  = 99,000 + 10.9 = **99,010.9 Tokens**
- SharesTotal = (UNCHANGED)

Lending Protocol:

- DebtTotal = DebtTotal − (PrincipleOutstanding + InterestOutstanding)
  = 1,090 − (1,000 + 90) = **0 Tokens**
- CoverAvailable = CoverAvailable − DefaultCovered
  = 1,000 − 10.9 = **989.1 Tokens**

#### 3.1.11. RPC Name

**RPC Type Name:** `loan_broker`

- `account_objects` accepts `loan_broker` as the `type` filter.
- `ledger_entry` accepts a `loan_broker` parameter. It is either the object ID as a hex string, or an object with `owner` (an address) and `seq` (the `Sequence` or `TicketSequence` of the `LoanBrokerSet` that created it). A missing `owner` or `seq` fails with `malformedRequest`. An invalid `owner` fails with `malformedOwner`, and an invalid `seq` fails with `malformedSeq`.

#### 3.1.12. Example JSON

```json
{
  "LedgerEntryType": "LoanBroker",
  "Flags": 0,
  "PreviousTxnID": "6FCDB5135BBEA61BC2A2B07013CB9EB3015684D4536195A85D847370DECF8D0A",
  "PreviousTxnLgrSeq": 3964034,
  "Sequence": 3964022,
  "LoanSequence": 2,
  "OwnerNode": "0",
  "VaultNode": "0",
  "VaultID": "4AF1FD30BFAB1CDF10CF6783B37BA96873CBB7C4CE5DDFC89D9B8DB50BD29F54",
  "Account": "rhYWLRMWzrdSM5U2jPArbpH8kPuyVuWze4",
  "Owner": "rDNs1puRWQh4ezekGfVmtoEHAJ6fWbqCEA",
  "OwnerCount": 1,
  "DebtTotal": "1000.003710049006",
  "CoverAvailable": "500",
  "index": "18D3057DC8297940B1790354455A9108BA15760B3FBD85748137751FB781C311"
}
```

### 3.2. Ledger Entry: `Loan`

A Loan ledger entry captures various Loan terms on-chain. It is an agreement between the Borrower and the loan issuer.

#### 3.2.1. Object Identifier

The `LoanID` is calculated as follows:

- Calculate [`SHA512-Half`](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#hashes) of the following values:
  - The `Loan` space key `0x004C` (capital L)
  - The `LoanBrokerID` of the associated `LoanBroker` object.
  - The `LoanSequence` of the `LoanBroker` object.

#### 3.2.2. Fields

| Field Name                 | Constant | Required | JSON Type | Internal Type |      Default Value       | Description                                                                                                                                                                                                                                                                                                                         |
| -------------------------- | :------: | :------: | :-------: | :-----------: | :----------------------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `LedgerEntryType`          |   Yes    |   Yes    | `string`  |   `UINT16`    |         `0x0089`         | Ledger object type.                                                                                                                                                                                                                                                                                                                 |
| `LedgerIndex`              |   Yes    |   Yes    | `string`  |   `HASH256`   |          `N/A`           | Ledger object identifier.                                                                                                                                                                                                                                                                                                           |
| `Flags`                    |    No    |   Yes    | `number`  |   `UINT32`    |            0             | Ledger object flags.                                                                                                                                                                                                                                                                                                                |
| `PreviousTxnID`            |    No    |   Yes    | `string`  |   `HASH256`   |          `N/A`           | The ID of the transaction that last modified this object.                                                                                                                                                                                                                                                                           |
| `PreviousTxnLgrSeq`        |    No    |   Yes    | `number`  |   `UINT32`    |          `N/A`           | The ledger sequence containing the transaction that last modified this object.                                                                                                                                                                                                                                                      |
| `LoanSequence`             |   Yes    |   Yes    | `number`  |   `UINT32`    |          `N/A`           | The sequence number of the Loan.                                                                                                                                                                                                                                                                                                    |
| `OwnerNode`                |   Yes    |   Yes    | `number`  |   `UINT64`    |          `N/A`           | Identifies the page where this item is referenced in the `Borrower` owner's directory.                                                                                                                                                                                                                                              |
| `LoanBrokerNode`           |   Yes    |   Yes    | `number`  |   `UINT64`    |          `N/A`           | Identifies the page where this item is referenced in the `LoanBroker`s owner directory.                                                                                                                                                                                                                                             |
| `LoanBrokerID`             |   Yes    |   Yes    | `string`  |   `HASH256`   |          `N/A`           | The ID of the `LoanBroker` associated with this Loan Instance.                                                                                                                                                                                                                                                                      |
| `Borrower`                 |   Yes    |   Yes    | `string`  |  `ACCOUNTID`  |          `N/A`           | The address of the account that is the borrower.                                                                                                                                                                                                                                                                                    |
| `LoanOriginationFee`       |   Yes    |    No    | `string`  |   `NUMBER`    |            0             | A nominal funds amount paid to the `LoanBroker.Owner` when the Loan is created.                                                                                                                                                                                                                                                     |
| `LoanServiceFee`           |   Yes    |    No    | `string`  |   `NUMBER`    |            0             | A nominal funds amount paid to the `LoanBroker.Owner` with every Loan payment.                                                                                                                                                                                                                                                      |
| `LatePaymentFee`           |   Yes    |    No    | `string`  |   `NUMBER`    |            0             | A nominal funds amount paid to the `LoanBroker.Owner` when a payment is late.                                                                                                                                                                                                                                                       |
| `ClosePaymentFee`          |   Yes    |    No    | `string`  |   `NUMBER`    |            0             | A nominal funds amount paid to the `LoanBroker.Owner` when a full payment is made.                                                                                                                                                                                                                                                  |
| `OverpaymentFee`           |   Yes    |    No    | `number`  |   `UINT32`    |            0             | A prepayment penalty paid to the `LoanBroker`, as a rate of the overpayment amount, in 1/10th basis points. Valid values are between 0 and 100000 inclusive (0 - 100%). An overpayment is applied only if `OverpaymentInterestRate + OverpaymentFee` is below 100000; see [Overpayment Processing](#5-overpayment-processing).      |
| `InterestRate`             |   Yes    |    No    | `number`  |   `UINT32`    |            0             | Annualized interest rate of the Loan in 1/10th basis points.                                                                                                                                                                                                                                                                        |
| `LateInterestRate`         |   Yes    |    No    | `number`  |   `UINT32`    |            0             | A premium is added to the interest rate for late payments in 1/10th basis points. Valid values are between 0 and 100000 inclusive. (0 - 100%)                                                                                                                                                                                       |
| `CloseInterestRate`        |   Yes    |    No    | `number`  |   `UINT32`    |            0             | An interest rate charged for repaying the Loan early in 1/10th basis points. Valid values are between 0 and 100000 inclusive. (0 - 100%)                                                                                                                                                                                            |
| `OverpaymentInterestRate`  |   Yes    |    No    | `number`  |   `UINT32`    |            0             | A prepayment penalty paid to the Vault as interest, as a rate of the overpayment amount, in 1/10th basis points. Valid values are between 0 and 100000 inclusive (0 - 100%). An overpayment is applied only if `OverpaymentInterestRate + OverpaymentFee` is below 100000; see [Overpayment Processing](#5-overpayment-processing). |
| `StartDate`                |   Yes    |   Yes    | `number`  |   `UINT32`    | `CurrentLedgerTimestamp` | The timestamp of when the Loan started [Ripple Epoch](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#specifying-time).                                                                                                                                                                                      |
| `PaymentInterval`          |   Yes    |   Yes    | `number`  |   `UINT32`    |          `N/A`           | Number of seconds between Loan payments. `LoanSet` stores 60 if the transaction has no `PaymentInterval`.                                                                                                                                                                                                                           |
| `GracePeriod`              |   Yes    |    No    | `number`  |   `UINT32`    |            0             | The number of seconds after the Loan's Payment Due Date that the Loan can be Defaulted. The default of an absent field is 0. `LoanSet` stores 60 if the transaction has no `GracePeriod`, so a stored `Loan` has a value of at least 60.                                                                                            |
| `PreviousPaymentDueDate`   |    No    |    No    | `number`  |   `UINT32`    |           `0`            | The timestamp of when the previous payment was made in [Ripple Epoch](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#specifying-time).                                                                                                                                                                      |
| `NextPaymentDueDate`       |    No    |    No    | `number`  |   `UINT32`    |            0             | The timestamp of when the next payment is due in [Ripple Epoch](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#specifying-time).                                                                                                                                                                            |
| `PaymentRemaining`         |    No    |    No    | `number`  |   `UINT32`    |            0             | The number of payments remaining on the Loan.                                                                                                                                                                                                                                                                                       |
| `TotalValueOutstanding`    |    No    |    No    | `string`  |   `NUMBER`    |            0             | The total outstanding value of the Loan, including all fees and interest.                                                                                                                                                                                                                                                           |
| `PrincipalOutstanding`     |    No    |    No    | `string`  |   `NUMBER`    |            0             | The principal amount that the Borrower still owes.                                                                                                                                                                                                                                                                                  |
| `ManagementFeeOutstanding` |    No    |    No    | `string`  |   `NUMBER`    |            0             | The remaining Management Fee owed to the LoanBroker.                                                                                                                                                                                                                                                                                |
| `PeriodicPayment`          |    No    |   Yes    | `string`  |   `NUMBER`    |  Computed by `LoanSet`   | The calculated periodic payment amount for each payment interval.                                                                                                                                                                                                                                                                   |
| `LoanScale`                |   Yes    |    No    | `number`  |    `INT32`    |            0             | The scale factor that ensures all computed amounts are rounded to the same number of decimal places. It is determined based on the total loan value at creation time.                                                                                                                                                               |

A field with a default value is not stored when it has that value, unless the field is required. An absent field has its default value, so an absent `PrincipalOutstanding`, `TotalValueOutstanding`, `ManagementFeeOutstanding`, `PaymentRemaining`, `NextPaymentDueDate` or `LoanScale` is 0. `LoanSet` sets the fee, rate and `GracePeriod` fields from the transaction; see [§3.8.6](#386-state-changes). It also sets `NextPaymentDueDate` to `StartDate + PaymentInterval`, `PaymentRemaining` to `PaymentTotal` and `PrincipalOutstanding` to `PrincipalRequested`, and computes `TotalValueOutstanding`, `ManagementFeeOutstanding` and `LoanScale`.

##### 3.2.2.1. `TotalValueOutstanding`

The total outstanding value of the Loan, including management fee charged against the interest.

##### 3.2.2.2. `PrincipalOutstanding`

The principal amount that the Borrower still owes. This amount decreases each time the borrower makes a successful loan payment. This field ensures that the loan is fully settled on the final payment.

##### 3.2.2.3. `ManagementFeeOutstanding`

The remaining Management Fee owed to the LoanBroker. This amount decreases each time the borrower makes a successful loan payment. This field ensures that the loan is fully settled on the final payment.

##### 3.2.2.4. `TotalInterestOutstanding`

TotalInterestOutstanding represents the interest amount due from the Borrower. This value is not stored explicitly but is derived using the following formula: `TotalInterestOutstanding = TotalValueOutstanding - PrincipalOutstanding - ManagementFeeOutstanding`.

##### 3.2.2.5. `PeriodicPayment`

The periodic payment amount represents the precise sum the Borrower must pay during each payment cycle. For practical implementation, this value should be rounded UP when processing payments. The system automatically recalculates the PeriodicPayment following any overpayment by the borrower. For instance, when dealing with MPT loans, the calculated `PeriodicPayment` may be `10.251`. However, since MPTs only support whole number representations, the borrower would need to pay `11` units. The system maintains the precise periodic payment value at maximum accuracy since it is frequently referenced throughout loan payment computations.

#### 3.2.3. Flags

The `Loan` object supports the following flags:

| Flag Name            |  Flag Value  | Modifiable? |                      Description                       |
| -------------------- | :----------: | :---------: | :----------------------------------------------------: |
| `lsfLoanDefault`     | `0x00010000` |    `No`     |     If set, indicates that the Loan is defaulted.      |
| `lsfLoanImpaired`    | `0x00020000` |    `Yes`    |      If set, indicates that the Loan is impaired.      |
| `lsfLoanOverpayment` | `0x00040000` |    `No`     | If set, indicates that the Loan supports overpayments. |

#### 3.2.4. Ownership

The `Loan` objects are stored in the ledger and tracked in two [Owner Directories](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/directorynode).

- The `OwnerNode` is the `Owner Directory` of the `Borrower` who is the main `Owner` of the `Loan` object, and therefore is responsible for the owner reserve.
- The `LoanBrokerNode` is the `Owner Directory` for the `LoanBroker` _pseudo-account_ to track all loans associated with the same `LoanBroker` object.

#### 3.2.5. Reserves

The `Loan` object costs one owner reserve for the `Borrower`.

#### 3.2.6. Deletion

1. The Loan must be fully paid or defaulted. A Loan with remaining payments cannot be deleted.
2. Either the Borrower or the LoanBroker owner may submit the deletion.

**Account Deletion Blocker:** Yes. This object must be deleted before the Borrower's account can be deleted.

#### 3.2.7. Invariants

After every transaction, each `Loan` that the transaction created or modified satisfies:

1. If `Loan.PaymentRemaining = 0`, then `Loan.TotalValueOutstanding`, `Loan.PrincipalOutstanding` and `Loan.ManagementFeeOutstanding` are all `0`.
2. If `Loan.PaymentRemaining != 0`, then `Loan.TotalValueOutstanding`, `Loan.PrincipalOutstanding` and `Loan.ManagementFeeOutstanding` are not all `0`.
3. The `lsfLoanOverpayment` flag does not change.
4. `Loan.LoanServiceFee`, `Loan.LatePaymentFee`, `Loan.ClosePaymentFee`, `Loan.PrincipalOutstanding`, `Loan.TotalValueOutstanding` and `Loan.ManagementFeeOutstanding` are not negative.
5. `Loan.PeriodicPayment > 0`.
6. A transaction that modifies an existing `Loan` does not change its `LedgerEntryType`, `LedgerIndex`, `OwnerNode`, `LoanBrokerNode`, `LoanBrokerID`, `Borrower`, `LoanOriginationFee`, `LoanServiceFee`, `LatePaymentFee`, `ClosePaymentFee`, `OverpaymentFee`, `InterestRate`, `LateInterestRate`, `CloseInterestRate`, `OverpaymentInterestRate`, `StartDate`, `PaymentInterval`, `GracePeriod` or `LoanScale`. The check also applies to a field that is added or removed. This check does not apply to a `Loan` that the transaction deleted.

Under `LendingProtocol (parent)` checks 1 to 5 also apply to a `Loan` that the transaction deleted. `LendingProtocolV1_1` changes and extends this list ([XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md)), and adds the closed-ended maturity bound ([XLS-66.4.2](./66.4-lending-protocol-v1_1/66.4.2-closed-ended-loan-gates.md)).

#### 3.2.8. Loan Total Value

The loan's financial state is tracked through three key components:

- **PrincipalOutstanding**: Represents the remaining principal balance that the borrower must repay to satisfy the original loan amount.
- **TotalValueOutstanding**: Encompasses the complete remaining loan obligation, comprising the outstanding principal, all scheduled interest payments based on the original amortization schedule and the management fee paid on the interest. This value excludes any additional interest charges resulting from late payments, overpayments of full payments.
- **InterestOutstanding**: The total scheduled interest (including fee) remaining on the loan, derived as `TotalValueOutstanding - PrincipalOutstanding`.

**Asset-Specific Precision Handling**: Different asset types on the XRP Ledger have varying levels of precision that directly impact loan value calculations:

- **XRP (Drops)**: Only supports whole number values (1 drop = 0.000001 XRP)
- **MPTs (Multi-Purpose Tokens)**: Only support whole number values
- **IOUs**: Support up to 16 significant decimal digits

For every asset, including IOUs, `TotalValueOutstanding`, `PrincipalOutstanding` and `ManagementFeeOutstanding` are rounded to `Loan.LoanScale`. For XRP and MPTs, `Loan.LoanScale` is `0`, so these values are whole numbers. This rounding requirement means that:

1. **`TotalValueOutstanding`** is rounded **up** to `Loan.LoanScale`, so the borrower pays at least the full theoretical value. For a zero-interest Loan, `LoanSet` rounds it to nearest.

2. `LoanSet` rounds **`PrincipalOutstanding`** to nearest and **`ManagementFeeOutstanding`** down. A periodic payment rounds the target principal and fee to nearest (half-even). An overpayment rounds the new principal up and the new fee to nearest. [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md) changes the rounding of periodic payments.

3. Due to the cumulative effect of rounding across multiple payment cycles, these on-ledger values may deviate from their theoretical mathematical values at any given time. The code tracks the accumulated rounding error and sets no fixed bound on it.

**Important**: Implementations must **not** recalculate these values from the theoretical formulas during payment processing. The stored ledger values are the authoritative source of truth. The pseudo-code in [Appendix C](#appendix-c-loanpay-implementation-reference) demonstrates how to properly handle these rounding discrepancies while maintaining loan integrity.

**Late Payment Interest Treatment**: Late payment penalties and additional interest charges are calculated and collected separately from the core loan value. These charges do not modify the `TotalValueOutstanding` calculation, which remains anchored to the original scheduled payment terms.

#### 3.2.9. Impairment

Impairment allows the Loan Broker to register a "paper loss" with the Vault by increasing `Vault.LossUnrealized`. If the Borrower makes a payment, the impairment status is automatically cleared.

- Before `fixCleanup3_4_0`: A Loan can be impaired before its payment is overdue. Impairing while `Loan.NextPaymentDueDate` is still greater than the current ledger close time moves `Loan.NextPaymentDueDate` to the current ledger close time. Unimpairing rewrites `Loan.NextPaymentDueDate` to `max(Loan.PreviousPaymentDueDate, Loan.StartDate) + Loan.PaymentInterval` when that value is still greater than the current ledger close time, otherwise to the current ledger close time plus `Loan.PaymentInterval`.
- `fixCleanup3_4_0`: A Loan can be impaired only when the current ledger close time is greater than `Loan.NextPaymentDueDate`; equality is not late. Impair and unimpair do not modify `Loan.NextPaymentDueDate`.

#### 3.2.10. RPC Name

**RPC Type Name:** `loan`

- `account_objects` accepts `loan` as the `type` filter.
- `ledger_entry` accepts a `loan` parameter. It is either the object ID as a hex string, or an object with `loan_broker_id` (the `LoanBrokerID`, a hex string) and `loan_seq` (the `Loan.LoanSequence`). A missing field fails with `malformedRequest`. An invalid `loan_broker_id` fails with `malformedBroker`, and an invalid `loan_seq` fails with `malformedSeq`.

#### 3.2.11. Example JSON

```json
{
  "LedgerEntryType": "Loan",
  "Flags": 0,
  "PreviousTxnID": "6FCDB5135BBEA61BC2A2B07013CB9EB3015684D4536195A85D847370DECF8D0A",
  "PreviousTxnLgrSeq": 3964034,
  "LoanSequence": 1,
  "OwnerNode": "0",
  "LoanBrokerNode": "0",
  "LoanBrokerID": "18D3057DC8297940B1790354455A9108BA15760B3FBD85748137751FB781C311",
  "Borrower": "rEjXbJh2hwn2SVME1EvdCiH6TnU5TEpvf",
  "InterestRate": 500,
  "StartDate": 825161902,
  "PaymentInterval": 3600,
  "GracePeriod": 60,
  "NextPaymentDueDate": 825165502,
  "PaymentRemaining": 12,
  "TotalValueOutstanding": "1000.003710049006",
  "PrincipalOutstanding": "1000",
  "PeriodicPayment": "83.33364250408379297",
  "LoanScale": -12,
  "index": "A85F331533BFD21557C30F92DC3432BDEBEC85436A937C41FFCBB21EA9C07AED"
}
```

### 3.3. Transaction: `LoanBrokerSet`

The transaction creates a new `LoanBroker` object or updates an existing one.

#### 3.3.1. Fields

| Field Name             | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                                        |
| ---------------------- | :------: | :-------: | :-----------: | :-----------: | :------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`      |   Yes    | `string`  |   `UINT16`    |     `74`      | The transaction type.                                                                                                                              |
| `VaultID`              |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The Vault ID that the Lending Protocol will use to access liquidity.                                                                               |
| `LoanBrokerID`         |    No    | `string`  |   `HASH256`   |     `N/A`     | The Loan Broker ID that the transaction is modifying.                                                                                              |
| `Flags`                |    No    | `number`  |   `UINT32`    |       0       | Specifies the flags for the LoanBroker.                                                                                                            |
| `Data`                 |    No    | `string`  |    `BLOB`     |     None      | Arbitrary metadata in hex format. The field is limited to 256 bytes.                                                                               |
| `ManagementFeeRate`    |    No    | `number`  |   `UINT16`    |       0       | The 1/10th basis point fee charged by the Lending Protocol Owner. Valid values are between 0 and 10000 inclusive (0% - 10%).                       |
| `DebtMaximum`          |    No    | `string`  |   `NUMBER`    |       0       | The maximum amount the protocol can owe the Vault. 0 means no limit. Must be between 0 and 9223372036854775807 inclusive.                          |
| `CoverRateMinimum`     |    No    | `number`  |   `UINT32`    |       0       | The 1/10th basis point `DebtTotal` that the first-loss capital must cover. Valid values are between 0 and 100000 inclusive.                        |
| `CoverRateLiquidation` |    No    | `number`  |   `UINT32`    |       0       | The 1/10th basis point of minimum required first-loss capital liquidated to cover a Loan default. Valid values are between 0 and 100000 inclusive. |

`LendingProtocolV1_2` adds the `tfLoanBrokerPrivate` flag and the optional `DomainID` field; see [XLS-66.7.2](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md). Before `LendingProtocolV1_2`, any flag other than the universal flags fails with `temINVALID_FLAG`, and a transaction with `DomainID` fails with `temDISABLED`.

#### 3.3.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. `Data` field is present, non-empty, and exceeds 256 bytes. (`temINVALID`)
2. `ManagementFeeRate` is outside valid range (0 to 10000). (`temINVALID`)
3. `CoverRateMinimum` is outside valid range (0 to 100000). (`temINVALID`)
4. `CoverRateLiquidation` is outside valid range (0 to 100000). (`temINVALID`)
5. `DebtMaximum` is negative or greater than 9223372036854775807. (`temINVALID`)
6. `LoanBrokerID` is specified and the transaction specifies a fixed field (`ManagementFeeRate`, `CoverRateMinimum` or `CoverRateLiquidation`). (`temINVALID`)
7. `LoanBrokerID` is specified and is zero. (`temINVALID`)
8. `VaultID` is zero. (`temINVALID`)
9. One of `CoverRateMinimum` and `CoverRateLiquidation` is zero, and the other one is not. (Either both are zero, or both are non-zero) (`temINVALID`)

##### 3.3.3.2. Protocol-Level Failures

The checks run in this order: 1 and 2 (for both creating and modifying); when modifying, 7, 9, 8 and 10; when creating, 6, 3 and 4; then 11. Check 5 runs when the state changes are applied.

**If `LoanBrokerID` is not specified (creating new):**

1. `Vault` object with the specified `VaultID` does not exist on the ledger. (`tecNO_ENTRY`) This check also applies when modifying.
2. The submitter `AccountRoot.Account != Vault(VaultID).Owner`. (`tecNO_PERMISSION`) This check also applies when modifying.
3. A holding of the `Vault.Asset` cannot be added:
   1. For IOUs, the `Issuer` account does not exist (`terNO_ACCOUNT`), or it does not have `lsfDefaultRipple` set (`terNO_RIPPLE`).
   2. For MPTs, the `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`), or it does not have `lsfMPTCanTransfer` set (`tecNO_AUTH`).
4. The Vault _pseudo-account_ is frozen for the `Vault.Asset`.
   1. For IOUs. (`tecFROZEN`)
   2. For MPTs. (`tecLOCKED`)
5. After the submitter's `OwnerCount` is increased by 2 (for the `LoanBroker` object and its _pseudo-account_), the submitter's balance before the transaction fee is less than its reserve. (`tecINSUFFICIENT_RESERVE`)
6. - `LendingProtocol (parent)`: The check does not apply.
   - `LendingProtocolV1_1`: `Vault.VaultKind` is not `ClosedEnded`. (`tecNO_PERMISSION`) See [XLS-66.4.2](./66.4-lending-protocol-v1_1/66.4.2-closed-ended-loan-gates.md).

**If `LoanBrokerID` is specified (modifying existing):**

7. `LoanBroker` object with the specified `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
8. The submitter `AccountRoot.Account != LoanBroker(LoanBrokerID).Owner`. (`tecNO_PERMISSION`)
9. The transaction `VaultID` does not match `LoanBroker(LoanBrokerID).VaultID`. (`tecNO_PERMISSION`)
10. `DebtMaximum` is specified, is not zero, and is less than the current `LoanBroker.DebtTotal`. (`tecLIMIT_EXCEEDED`)

**Precision Validation:**

11. Any value field (`DebtMaximum`) cannot be represented in the `Vault.Asset` type without precision loss (relevant for XRP and MPT). (`tecPRECISION_LOSS`)
    - Before `fixCleanup3_5_0`: A value outside the range of the `Vault.Asset` type is not checked here.
    - `fixCleanup3_5_0`: A value outside the range of the `Vault.Asset` type also fails this check. See [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).
    - `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, a value that is not a multiple of the Vault's base unit also fails this check. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).

#### 3.3.4. State Changes

**If `LoanBrokerID` is not specified (creating new):**

1. Create `LoanBroker` ledger object. Set `Sequence` to the transaction `Sequence` (or `TicketSequence`), `VaultID`, `Owner` to the submitter, `Account` to the _pseudo-account_, and `LoanSequence` to `1`. Copy `Data`, `ManagementFeeRate`, `DebtMaximum`, `CoverRateMinimum` and `CoverRateLiquidation` from the transaction.

2. Create pseudo-account `AccountRoot` for the `LoanBroker`:
   - Set `AccountRoot.LoanBrokerID` to the new `LoanBrokerID`.

3. Add asset holding for the `pseudo-account`:
   - If the `Vault(VaultID).Asset` is an `IOU`:
     - Create a `RippleState` object between the `Issuer` and the `LoanBroker` _pseudo-account_.
   - If the `Vault(VaultID).Asset` is an `MPT`:
     - Create an `MPToken` object for the `LoanBroker` _pseudo-account_.

4. Directory linking:
   - Add `LoanBrokerID` to the `OwnerDirectory` of the submitting account (sets `OwnerNode`).
   - Add `LoanBrokerID` to the `OwnerDirectory` of the Vault's _pseudo-account_ (sets `VaultNode`).

5. Update submitting account:
   - Increment the submitting account's `OwnerCount` by 2 (one for the `LoanBroker` object, one for the _pseudo-account_).

**If `LoanBrokerID` is specified (modifying existing):**

6. Update `LoanBroker.Data` if provided in the transaction.
7. Update `LoanBroker.DebtMaximum` if provided in the transaction.

#### 3.3.5. Invariants

Under `LendingProtocolV1_1`, no new `LoanBroker` is created against a Vault whose `VaultKind` is not `ClosedEnded`. Updating an existing broker is unaffected. No invariant checker tests this rule; check 6 of [§3.3.3.2](#3332-protocol-level-failures) enforces it.

The `LoanBroker` invariants of [§3.1.8](#318-invariants) apply. The _pseudo-account_ rules of [XLS-64](../XLS-0064-pseudo-account/README.md) apply to the new `LoanBroker` _pseudo-account_.

#### 3.3.6. Example JSON

```json
{
  "TransactionType": "LoanBrokerSet",
  "Account": "rDNs1puRWQh4ezekGfVmtoEHAJ6fWbqCEA",
  "VaultID": "4AF1FD30BFAB1CDF10CF6783B37BA96873CBB7C4CE5DDFC89D9B8DB50BD29F54",
  "Flags": 0,
  "Data": "48656C6C6F20576F726C64",
  "ManagementFeeRate": 0,
  "DebtMaximum": "0",
  "CoverRateMinimum": 0,
  "CoverRateLiquidation": 0,
  "Fee": "1",
  "Sequence": 3964022
}
```

### 3.4. Transaction: `LoanBrokerDelete`

#### 3.4.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value | Description                                          |
| ----------------- | :------: | :-------: | :-----------: | :-----------: | :--------------------------------------------------- |
| `TransactionType` |   Yes    | `string`  |   `UINT16`    |     `75`      | The transaction type.                                |
| `LoanBrokerID`    |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The Loan Broker ID that the transaction is deleting. |

#### 3.4.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

1. `LoanBrokerID` is zero. (`temINVALID`)

##### 3.4.3.2. Protocol-Level Failures

1. `LoanBroker` object with the specified `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
2. The submitter `AccountRoot.Account != LoanBroker(LoanBrokerID).Owner`. (`tecNO_PERMISSION`)
3. `LoanBroker.OwnerCount != 0` (has outstanding loans). (`tecHAS_OBLIGATIONS`)
4. `LoanBroker.DebtTotal`, rounded toward zero at the scale of `Vault.AssetsTotal`, is not zero. This is a defensive check; the last `LoanDelete` sets `DebtTotal` to zero. (`tecHAS_OBLIGATIONS`)
5. `LoanBroker.CoverAvailable > 0` and the broker owner is deep frozen for the `Vault.Asset`.
   1. For IOUs. (`tecFROZEN`)
   2. For MPTs. (`tecLOCKED`)
6. - Before `fixCleanup3_2_0`: The check does not apply.
   - `fixCleanup3_2_0`: `LoanBroker.CoverAvailable > 0` and the broker _pseudo-account_ is frozen for the `Vault.Asset`. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
     1. For IOUs. (`tecFROZEN`)
     2. For MPTs. (`tecLOCKED`)
7. - Before `fixCleanup3_5_0`: The check does not apply.
   - `fixCleanup3_5_0`: `LoanBroker.CoverAvailable > 0` and the cover cannot be paid to the broker owner: the transfer check fails, the owner is not authorized for the asset, or the owner has no holding and one cannot be added. The `Issuer` is always authorized and needs no holding. These checks run before check 5. See [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).

When the state changes are applied, the transaction fails with `tecHAS_OBLIGATIONS` if, after the cover payout and the removal of its holding, the broker _pseudo-account_ still has an XRP balance, a non-zero `OwnerCount` or an owner directory. These checks are defensive.

#### 3.4.4. State Changes

1. Remove `LoanBrokerID` from the `OwnerDirectory` of the submitting account (using `OwnerNode`).
2. Remove `LoanBrokerID` from the `OwnerDirectory` of the Vault's _pseudo-account_ (using `VaultNode`).
3. Transfer `LoanBroker.CoverAvailable` from the broker _pseudo-account_ to the submitting account (transfer fee waived):
   - If `Vault.Asset` is `XRP`:
     - Decrease the `Balance` field of the `LoanBroker` _pseudo-account_ `AccountRoot` by `CoverAvailable`.
     - Increase the `Balance` field of the submitting account `AccountRoot` by `CoverAvailable`.
   - If `Vault.Asset` is an `IOU`:
     - Decrease the `RippleState` balance between the `LoanBroker` _pseudo-account_ and the `Issuer` by `CoverAvailable`.
     - Increase the `RippleState` balance between the submitting account and the `Issuer` by `CoverAvailable`.
   - If `Vault.Asset` is an `MPT`:
     - Decrease the `MPToken.MPTAmount` of the `LoanBroker` _pseudo-account_ `MPToken` object by `CoverAvailable`.
     - Increase the `MPToken.MPTAmount` of the submitting account `MPToken` object by `CoverAvailable`.
4. Remove the empty asset holding from the broker _pseudo-account_:
   - If `Vault.Asset` is an `IOU`: Delete the `RippleState` object between the broker _pseudo-account_ and the `Issuer`.
   - If `Vault.Asset` is an `MPT`: Delete the `MPToken` object for the broker _pseudo-account_.
5. Delete the `LoanBroker` _pseudo-account_ `AccountRoot` object.
6. Delete the `LoanBroker` ledger object.
7. Decrement the submitting account's `OwnerCount` by 2 (one for the `LoanBroker` object, one for the _pseudo-account_).

#### 3.4.5. Invariants

1. If `LoanBroker.OwnerCount = 0` the `DirectoryNode` will have at most one node (the root), which will hold at most one entry, a `RippleState` or an `MPToken`.
2. A `LoanBrokerDelete` that succeeds deletes exactly one `AccountRoot` (the broker _pseudo-account_), and the deleted account has a zero balance, a zero `OwnerCount`, no owner directory and no sponsorship fields.
3. `fixCleanup3_3_0`: The broker _pseudo-account_ does not exist after the `LoanBroker` is deleted. See [XLS-64.1](../XLS-0064-pseudo-account/64.1-fix-cleanup-3_3_0/README.md#313-invariants).
4. Before `fixCleanup3_5_0`: The MPT invariants allow at most one `MPToken` to be created or deleted in total.
5. `fixCleanup3_5_0`: The MPT invariants allow one `MPToken` to be created (the owner's holding) and one to be deleted (the _pseudo-account_ holding), and the MPT transfer invariant does not require `lsfMPTCanTransfer` for this transaction. See [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).

`LendingProtocolV1_1` adds deletion invariants ([XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md)).

#### 3.4.6. Example JSON

```json
{
  "TransactionType": "LoanBrokerDelete",
  "Account": "rDNs1puRWQh4ezekGfVmtoEHAJ6fWbqCEA",
  "LoanBrokerID": "18D3057DC8297940B1790354455A9108BA15760B3FBD85748137751FB781C311",
  "Fee": "1",
  "Sequence": 3964023
}
```

### 3.5. Transaction: `LoanBrokerCoverDeposit`

The transaction deposits First-Loss Capital into the `LoanBroker` object.

#### 3.5.1. Fields

| Field Name        | Required |      JSON Type       | Internal Type | Default Value | Description                                                |
| ----------------- | :------: | :------------------: | :-----------: | :-----------: | :--------------------------------------------------------- |
| `TransactionType` |   Yes    |       `string`       |   `UINT16`    |     `76`      | The transaction type.                                      |
| `LoanBrokerID`    |   Yes    |       `string`       |   `HASH256`   |     `N/A`     | The Loan Broker ID to which to deposit First-Loss Capital. |
| `Amount`          |   Yes    | `string` or `object` |   `AMOUNT`    |     `N/A`     | The First-Loss Capital amount to deposit.                  |

#### 3.5.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

1. `LoanBrokerID` is zero. (`temINVALID`)
2. `Amount <= 0`. (`temBAD_AMOUNT`)
3. `Amount` is not a legal net amount. (`temBAD_AMOUNT`)

##### 3.5.3.2. Protocol-Level Failures

1. `LoanBroker` object with the specified `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
2. The submitter `AccountRoot.Account != LoanBroker(LoanBrokerID).Owner`. (`tecNO_PERMISSION`)
3. `Amount` asset does not match the `Vault(LoanBroker(LoanBrokerID).VaultID).Asset`. (`tecWRONG_ASSET`)
4. The asset cannot be transferred from the submitter to the broker _pseudo-account_. The check passes if the submitter is the `Issuer`.
   1. For MPTs, the `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`), or it does not have `lsfMPTCanTransfer` set (`tecNO_AUTH`).
   2. For IOUs, rippling is disabled on both trust lines: the trust line has `NoRipple` set on the `Issuer` side, or, with no trust line, the `Issuer` does not have `lsfDefaultRipple` set. (`terNO_RIPPLE`)
5. - Before `fixCleanup3_3_0`: The submitting account is frozen for the asset.
     1. For IOUs. (`tecFROZEN`)
     2. For MPTs. (`tecLOCKED`)
   - `fixCleanup3_3_0`: Replaced; see [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md).
6. - Before `fixCleanup3_3_0`: The broker _pseudo-account_ is deep frozen for the asset.
     1. For IOUs. (`tecFROZEN`)
     2. For MPTs. (`tecLOCKED`)
   - `fixCleanup3_3_0`: Replaced; see [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md).
7. The submitting account is not authorized for the asset. The `Issuer` is always authorized and needs no holding. See the MPT `DomainID` rule in [§3](#mpt-domain-authorization).
   1. For IOUs, the submitter has no trust line to the `Issuer` (`tecNO_LINE`), or the `Issuer` requires authorization and the trust line is not authorized (`tecNO_AUTH`).
   2. For MPTs, the submitter has no `MPToken`, or the `MPTokenIssuance` requires authorization and the `MPToken` is not authorized. (`tecNO_AUTH`)
8. - Before `fixCleanup3_2_0`: The check does not apply.
   - `fixCleanup3_2_0`: `Amount`, rounded down to the precision of `LoanBroker.CoverAvailable`, is zero. (`tecPRECISION_LOSS`) See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
9. The submitting account has insufficient funds to deposit the `Amount`. A frozen or unauthorized balance counts as zero. (`tecINSUFFICIENT_FUNDS`)

#### 3.5.4. State Changes

1. Transfer `Amount` from the submitting account to the broker _pseudo-account_ (transfer fee waived):
   - If `Vault.Asset` is `XRP`:
     - Decrease the `Balance` field of the submitting account `AccountRoot` by `Amount`.
     - Increase the `Balance` field of the `LoanBroker` _pseudo-account_ `AccountRoot` by `Amount`.
   - If `Vault.Asset` is an `IOU`:
     - Decrease the `RippleState` balance between the submitting account and the `Issuer` by `Amount`.
     - Increase the `RippleState` balance between the `LoanBroker` _pseudo-account_ and the `Issuer` by `Amount`.
   - If `Vault.Asset` is an `MPT`:
     - Decrease the `MPToken.MPTAmount` of the submitting account `MPToken` object by `Amount`.
     - Increase the `MPToken.MPTAmount` of the `LoanBroker` _pseudo-account_ `MPToken` object by `Amount`.
2. Increase `LoanBroker.CoverAvailable` by `Amount`.

Under `fixCleanup3_2_0`, the amount transferred and added to `LoanBroker.CoverAvailable` is `Amount` rounded down to the precision of `LoanBroker.CoverAvailable`; see [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).

#### 3.5.5. Invariants

No transaction-specific invariant. The `LoanBroker` invariants of [§3.1.8](#318-invariants) apply, including, under `fixCleanup3_1_3`, that `LoanBroker.CoverAvailable` equals the broker _pseudo-account_ balance after the deposit.

#### 3.5.6. Example JSON

```json
{
  "TransactionType": "LoanBrokerCoverDeposit",
  "Account": "rMXpwfCWRGe8L9MCmF1zur9JRKzEJUNFBZ",
  "LoanBrokerID": "A9470DEFB52F18D1A11C2208D366D575EB4DE5A5D202AFED812F09FDA5B8D614",
  "Amount": {
    "currency": "USD",
    "issuer": "r9mLxFVg2C6vyEeUYuUe4xfibfsM9imY4B",
    "value": "500"
  },
  "Fee": "1",
  "Sequence": 3964249
}
```

### 3.6. Transaction: `LoanBrokerCoverWithdraw`

The `LoanBrokerCoverWithdraw` transaction withdraws the First-Loss Capital from the `LoanBroker`.

#### 3.6.1. Fields

| Field Name        | Required |      JSON Type       | Internal Type | Default Value | Description                                                                  |
| ----------------- | :------: | :------------------: | :-----------: | :-----------: | :--------------------------------------------------------------------------- |
| `TransactionType` |   Yes    |       `string`       |   `UINT16`    |     `77`      | Transaction type.                                                            |
| `LoanBrokerID`    |   Yes    |       `string`       |   `HASH256`   |     `N/A`     | The Loan Broker ID from which to withdraw First-Loss Capital.                |
| `Amount`          |   Yes    | `string` or `object` |   `AMOUNT`    |     `N/A`     | The First-Loss Capital amount to withdraw.                                   |
| `Destination`     |    No    |       `string`       |  `ACCOUNTID`  |     Empty     | An account to receive the assets. It must be able to receive the asset.      |
| `DestinationTag`  |    No    |       `number`       |   `UINT32`    |     Empty     | Arbitrary tag identifying the reason for the transaction to the destination. |

#### 3.6.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.6.3. Failure Conditions

##### 3.6.3.1. Data Verification

1. `LoanBrokerID` is zero. (`temINVALID`)
2. `Amount <= 0` or is not a legal net amount. (`temBAD_AMOUNT`)
3. `Destination` is specified and is zero. (`temMALFORMED`)

`fixCleanup3_4_0` adds a `CredentialIDs` check; see [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).

##### 3.6.3.2. Protocol-Level Failures

1. `Destination` (or submitter if not specified) is a _pseudo-account_. (`tecPSEUDO_ACCOUNT`)
2. `LoanBroker` object with the specified `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
3. The submitter `AccountRoot.Account != LoanBroker(LoanBrokerID).Owner`. (`tecNO_PERMISSION`)
4. `Amount.asset` does not match `Vault.Asset`. (`tecWRONG_ASSET`)
5. The asset cannot be transferred from the broker _pseudo-account_ to the destination. The check passes if the destination is the `Issuer`.
   1. For MPTs, the `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`), or it does not have `lsfMPTCanTransfer` set (`tecNO_AUTH`).
   2. For IOUs, rippling is disabled on both trust lines. (`terNO_RIPPLE`)
   - Before `fixCleanup3_2_0`: An MPT without `lsfMPTCanTransfer` fails this check unless the destination is the `Issuer`.
   - `fixCleanup3_2_0`: `lsfMPTCanTransfer` is not checked. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
6. If `Destination` is a third party, the destination account does not exist on the ledger. (`tecNO_DST`)
7. If `Destination` is a third party, the destination account requires a destination tag (`lsfRequireDestTag`) and no `DestinationTag` is provided. (`tecDST_TAG_NEEDED`)
8. If `Destination` is a third party, the destination account has deposit authorization (`lsfDepositAuth`) enabled and no preauthorization exists for the submitter. (`tecNO_PERMISSION`)
9. The destination account is not authorized for the asset. For a third-party destination, the check requires a holding (strong authorization). For a withdrawal to the submitter, a missing trust line passes unless the `Issuer` requires authorization (weak authorization). The `Issuer` is always authorized and needs no holding. See the MPT `DomainID` rule in [§3](#mpt-domain-authorization).
   1. For IOUs, a third-party destination has no trust line, or the `Issuer` requires authorization and the destination has no trust line (`tecNO_LINE`). The `Issuer` requires authorization and the trust line is not authorized (`tecNO_AUTH`).
   2. For MPTs, a third-party destination has no `MPToken`, or the `MPTokenIssuance` requires authorization and the `MPToken` is missing or not authorized. (`tecNO_AUTH`)
10. - Before `fixCleanup3_3_0`: The broker _pseudo-account_ is frozen for the asset (unless sending to the `Issuer`).
      1. For IOUs. (`tecFROZEN`)
      2. For MPTs. (`tecLOCKED`)
    - `fixCleanup3_3_0`: Replaced; see [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md).
11. - Before `fixCleanup3_3_0`: The destination account is deep frozen for the asset (unless sending to the `Issuer`).
      1. For IOUs. (`tecFROZEN`)
      2. For MPTs. (`tecLOCKED`)
    - `fixCleanup3_3_0`: Replaced; see [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md).
12. `LoanBroker.CoverAvailable` < `Amount`. (`tecINSUFFICIENT_FUNDS`)
13. `LoanBroker.CoverAvailable - Amount` < `LoanBroker.DebtTotal * LoanBroker.CoverRateMinimum`, where the product is rounded up to the precision of `LoanBroker.DebtTotal`. (`tecINSUFFICIENT_FUNDS`)
    - `fixCleanup3_2_0`: The product is rounded up to the precision of the Vault instead. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
14. The broker _pseudo-account_ holds less than `Amount` of the asset. A frozen balance counts as zero, except under `fixCleanup3_3_0` when the destination is the `Issuer`. (`tecINSUFFICIENT_FUNDS`)
15. - Before `fixCleanup3_2_0`: The check does not apply.
    - `fixCleanup3_2_0`: `Amount` is zero, or rounds to zero at the precision of `LoanBroker.CoverAvailable`. (`tecPRECISION_LOSS`) This check runs after check 4. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
16. `Destination` is a third party other than the `Issuer`, `Vault.Asset` is an `IOU`, and `Amount` exceeds the room left under the destination's trust line limit to the `Issuer`. A destination with no trust line has no room. (`tecNO_LINE`) The check applies only when the destination does not owe the `Issuer` (its balance is zero or positive). For `XRP` and `MPT` this check always passes. This check runs after check 8 and before check 9.

`fixCleanup3_4_0` adds checks for `CredentialIDs` and for a withdrawal to the submitter without a holding; see [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).

#### 3.6.4. State Changes

1. Decrease `LoanBroker.CoverAvailable` by `Amount`.
2. Transfer `Amount` from the broker _pseudo-account_ to the `Destination`, or to the submitting account if `Destination` is not specified (transfer fee waived):
   - If the funds go to the submitting account and it has no holding of `Vault.Asset`, first create a trust line or `MPToken` for it and increase its `OwnerCount` by 1.
   - If the `Vault(LoanBroker(LoanBrokerID).VaultID).Asset` is `XRP`:
     - Decrease the `Balance` field of `LoanBroker` _pseudo-account_ `AccountRoot` by `Amount`.
     - If `Destination` field is not specified:
       - Increase the `Balance` field of the submitter `AccountRoot` by `Amount`.
     - If `Destination` field is specified:
       - Increase the `Balance` field of the `Destination` `AccountRoot` by `Amount`.
   - If the `Vault(LoanBroker(LoanBrokerID).VaultID).Asset` is an `IOU`:
     - Decrease the `RippleState` balance between the `LoanBroker` _pseudo-account_ `AccountRoot` and the `Issuer` `AccountRoot` by `Amount`.
     - If `Destination` field is not specified:
       - Increase the `RippleState` balance between the submitter `AccountRoot` and the `Issuer` `AccountRoot` by `Amount`.
     - If `Destination` field is specified:
       - Increase the `RippleState` balance between the `Destination` `AccountRoot` and the `Issuer` `AccountRoot` by `Amount`.
   - If the `Vault(LoanBroker(LoanBrokerID).VaultID).Asset` is an `MPT`:
     - Decrease the `MPToken.MPTAmount` by `Amount` of the `LoanBroker` _pseudo-account_ `MPToken` object for the `Vault.Asset`.
     - If `Destination` field is not specified:
       - Increase the `MPToken.MPTAmount` by `Amount` of the submitter `MPToken` object for the `Vault.Asset`.
     - If `Destination` field is specified:
       - Increase the `MPToken.MPTAmount` by `Amount` of the `Destination` `MPToken` object for the `Vault.Asset`.

#### 3.6.5. Invariants

No transaction-specific invariant. The `LoanBroker` invariants of [§3.1.8](#318-invariants) apply.

1. Before `fixCleanup3_2_0`: The MPT transfer invariant applies its `lsfMPTCanTransfer` rule to this transaction without a waiver.
2. `fixCleanup3_2_0`: The MPT transfer invariant does not require `lsfMPTCanTransfer` for this transaction, matching the waiver in check 5. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).

#### 3.6.6. Example JSON

```json
{
  "TransactionType": "LoanBrokerCoverWithdraw",
  "Account": "rMXpwfCWRGe8L9MCmF1zur9JRKzEJUNFBZ",
  "LoanBrokerID": "A9470DEFB52F18D1A11C2208D366D575EB4DE5A5D202AFED812F09FDA5B8D614",
  "Amount": {
    "currency": "USD",
    "issuer": "r9mLxFVg2C6vyEeUYuUe4xfibfsM9imY4B",
    "value": "250"
  },
  "Fee": "1",
  "Sequence": 3964250
}
```

### 3.7. Transaction: `LoanBrokerCoverClawback`

The `LoanBrokerCoverClawback` transaction claws back the First-Loss Capital from the `LoanBroker`. The transaction can only be submitted by the Issuer of the Loan asset. Furthermore, the transaction can only clawback funds up to the minimum cover required for the current loans.

#### 3.7.1. Fields

| Field Name        | Required |      JSON Type       | Internal Type | Default Value | Description                                                                                                                                                 |
| ----------------- | :------: | :------------------: | :-----------: | :-----------: | :---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType` |   Yes    |       `string`       |   `UINT16`    |     `78`      | Transaction type.                                                                                                                                           |
| `LoanBrokerID`    |    No    |       `string`       |   `HASH256`   |     `N/A`     | The Loan Broker ID from which to clawback First-Loss Capital.                                                                                               |
| `Amount`          |    No    | `string` or `object` |   `AMOUNT`    |       0       | The First-Loss Capital amount to clawback. If the amount is `0` or not provided, clawback funds up to `LoanBroker.DebtTotal * LoanBroker.CoverRateMinimum`. |

##### 3.7.1.1. `LoanBrokerID`

The `LoanBrokerID` field identifies the `LoanBroker` from which to clawback First-Loss Capital. It must be provided if the `Amount` is an MPT, or if `Amount` is an IOU and the `issuer` is specified as the `Account` submitting the transaction. If `LoanBrokerID` is not provided, it is derived from the `Amount.issuer` field by looking up the corresponding _pseudo-account_ and reading its `LoanBrokerID`.

#### 3.7.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.7.3. Failure Conditions

##### 3.7.3.1. Data Verification

1. Neither `LoanBrokerID` nor `Amount` are specified. (`temINVALID`)
2. `LoanBrokerID` is specified and is zero. (`temINVALID`)
3. `Amount` specifies an XRP amount. (`temBAD_AMOUNT`)
4. `Amount` is specified and `Amount < 0`. (`temBAD_AMOUNT`)
5. `Amount` is specified and is not a legal net amount. (`temBAD_AMOUNT`)
6. `LoanBrokerID` is not specified and `Amount` specifies an MPT. (`temINVALID`)
7. `LoanBrokerID` is not specified, `Amount` specifies an IOU, and `Amount.issuer` is the submitter `Account` or zero. (`temINVALID`)

##### 3.7.3.2. Protocol-Level Failures

1. If `LoanBrokerID` is not specified:
   - The `Account(Amount.issuer)` does not exist. (`tecNO_ENTRY`)
   - The `Account(Amount.issuer)` exists but does not have `LoanBrokerID` set (not a LoanBroker _pseudo-account_). If it is set, treat `LoanBrokerID` as `Account(Amount.issuer).LoanBrokerID` for the rest of this transaction. (`tecOBJECT_NOT_FOUND`)
2. `LoanBroker` object with the specified (or derived) `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
3. `Vault.Asset` is `XRP` (cannot clawback native asset). (`tecNO_PERMISSION`)
4. The submitter is not the `Issuer` of the `Vault.Asset`. (`tecNO_PERMISSION`)
5. If `Amount` is specified, `Amount.asset` does not match `Vault.Asset` (allowing `Amount.issuer` to be either the submitter or `LoanBroker.Account` for IOUs). For an IOU, an `Amount.issuer` that is neither of them also fails. (`tecWRONG_ASSET`)
6. If `Vault.Asset` is an `IOU`:
   - The `AccountRoot` of the `Issuer` does not have the `lsfAllowTrustLineClawback` flag set (the asset does not support clawback). (`tecNO_PERMISSION`)
   - The `AccountRoot` of the `Issuer` has the `lsfNoFreeze` flag set (the asset cannot be frozen). (`tecNO_PERMISSION`)
7. If `Vault.Asset` is an `MPT`:
   - The `MPTokenIssuance` object does not exist on the ledger. (`tecOBJECT_NOT_FOUND`)
   - The `MPTokenIssuance` does not have the `lsfMPTCanClawback` flag set (the asset does not support clawback). (`tecNO_PERMISSION`)
8. `LoanBroker.CoverAvailable - (LoanBroker.DebtTotal × LoanBroker.CoverRateMinimum) <= 0` (cover already at minimum). (`tecINSUFFICIENT_FUNDS`)
   - Before `fixCleanup3_2_0`: The product is rounded up and not rounded to the asset precision.
   - `fixCleanup3_2_0`: The product is rounded up to the precision of the Vault. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
9. - Before `fixCleanup3_2_0`: The check does not apply.
   - `fixCleanup3_2_0`: `ClawAmount` is zero, or rounds to zero at the precision of `LoanBroker.CoverAvailable`. (`tecPRECISION_LOSS`) See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).

Checks 8 and 9 run after check 5 and before checks 6 and 7. After check 9, if the broker _pseudo-account_ holds less than `ClawAmount`, the transaction fails with `tecINTERNAL`; `LoanBroker.CoverAvailable` always matches that balance.

#### 3.7.4. State Changes

1. Compute `LoanBrokerID`:
   - If `LoanBrokerID` is specified, use that.
   - Otherwise: `LoanBrokerID = Account(Amount.issuer).LoanBrokerID`.
2. Compute `ClawAmount`:
   - If `Amount` is 0 or unset: `ClawAmount = LoanBroker.CoverAvailable - (LoanBroker.DebtTotal × LoanBroker.CoverRateMinimum)`.
   - Otherwise: `ClawAmount = min(Amount, LoanBroker.CoverAvailable - (LoanBroker.DebtTotal × LoanBroker.CoverRateMinimum))`.
3. Decrease `LoanBroker.CoverAvailable` by `ClawAmount`.
4. Transfer `ClawAmount` from the broker _pseudo-account_ to the submitter (transfer fee waived):
   - If `Vault.Asset` is an `IOU`:
     - Decrease the `RippleState` balance between the `LoanBroker` _pseudo-account_ and the `Issuer` by `ClawAmount`.
   - If `Vault.Asset` is an `MPT`:
     - Decrease the `MPToken.MPTAmount` of the `LoanBroker` _pseudo-account_ `MPToken` object by `ClawAmount`.

#### 3.7.5. Invariants

No transaction-specific invariant. The `LoanBroker` invariants of [§3.1.8](#318-invariants) apply.

#### 3.7.6. Example JSON

```json
{
  "TransactionType": "LoanBrokerCoverClawback",
  "Account": "r9mLxFVg2C6vyEeUYuUe4xfibfsM9imY4B",
  "LoanBrokerID": "A9470DEFB52F18D1A11C2208D366D575EB4DE5A5D202AFED812F09FDA5B8D614",
  "Amount": {
    "currency": "USD",
    "issuer": "r9mLxFVg2C6vyEeUYuUe4xfibfsM9imY4B",
    "value": "100"
  },
  "Fee": "1",
  "Sequence": 3964251
}
```

### 3.8. Transaction: `LoanSet`

The transaction creates a new `Loan` object.

#### 3.8.1. Fields

| Field Name                |  Required   | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                                                                                                                                         |
| ------------------------- | :---------: | :-------: | :-----------: | :-----------: | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType`         |     Yes     | `string`  |   `UINT16`    |     `80`      | The transaction type.                                                                                                                                                                                                                                                                                                               |
| `LoanBrokerID`            |     Yes     | `string`  |   `HASH256`   |     `N/A`     | The Loan Broker ID associated with the loan.                                                                                                                                                                                                                                                                                        |
| `Flags`                   |     No      | `number`  |   `UINT32`    |       0       | Specifies the flags for the Loan.                                                                                                                                                                                                                                                                                                   |
| `Data`                    |     No      | `string`  |    `BLOB`     |     None      | Arbitrary metadata in hex format. The field is limited to 256 bytes.                                                                                                                                                                                                                                                                |
| `Counterparty`            |     No      | `string`  |  `ACCOUNTID`  |     `N/A`     | The address of the counterparty of the Loan.                                                                                                                                                                                                                                                                                        |
| `CounterpartySignature`   | Conditional | `object`  |  `STOBJECT`   |     `N/A`     | The signature of the counterparty over the transaction. Required, except in a `Batch` inner transaction under `LendingProtocolV1_2`.                                                                                                                                                                                                |
| `LoanOriginationFee`      |     No      | `string`  |   `NUMBER`    |       0       | A nominal funds amount paid to the `LoanBroker.Owner` when the Loan is created.                                                                                                                                                                                                                                                     |
| `LoanServiceFee`          |     No      | `string`  |   `NUMBER`    |       0       | A nominal amount paid to the `LoanBroker.Owner` with every Loan payment.                                                                                                                                                                                                                                                            |
| `LatePaymentFee`          |     No      | `string`  |   `NUMBER`    |       0       | A nominal funds amount paid to the `LoanBroker.Owner` when a payment is late.                                                                                                                                                                                                                                                       |
| `ClosePaymentFee`         |     No      | `string`  |   `NUMBER`    |       0       | A nominal funds amount paid to the `LoanBroker.Owner` when an early full repayment is made.                                                                                                                                                                                                                                         |
| `OverpaymentFee`          |     No      | `number`  |   `UINT32`    |       0       | A prepayment penalty paid to the `LoanBroker`, as a rate of the overpayment amount, in 1/10th basis points. Valid values are between 0 and 100000 inclusive (0 - 100%). An overpayment is applied only if `OverpaymentInterestRate + OverpaymentFee` is below 100000; see [Overpayment Processing](#5-overpayment-processing).      |
| `InterestRate`            |     No      | `number`  |   `UINT32`    |       0       | Annualized interest rate of the Loan in 1/10th basis points. Valid values are between 0 and 100000 inclusive. (0 - 100%)                                                                                                                                                                                                            |
| `LateInterestRate`        |     No      | `number`  |   `UINT32`    |       0       | A premium added to the interest rate for late payments in 1/10th basis points. Valid values are between 0 and 100000 inclusive. (0 - 100%)                                                                                                                                                                                          |
| `CloseInterestRate`       |     No      | `number`  |   `UINT32`    |       0       | A Fee Rate charged for repaying the Loan early in 1/10th basis points. Valid values are between 0 and 100000 inclusive. (0 - 100%)                                                                                                                                                                                                  |
| `OverpaymentInterestRate` |     No      | `number`  |   `UINT32`    |       0       | A prepayment penalty paid to the Vault as interest, as a rate of the overpayment amount, in 1/10th basis points. Valid values are between 0 and 100000 inclusive (0 - 100%). An overpayment is applied only if `OverpaymentInterestRate + OverpaymentFee` is below 100000; see [Overpayment Processing](#5-overpayment-processing). |
| `PrincipalRequested`      |     Yes     | `string`  |   `NUMBER`    |     `N/A`     | The principal amount requested by the Borrower.                                                                                                                                                                                                                                                                                     |
| `PaymentTotal`            |     No      | `number`  |   `UINT32`    |       1       | The total number of payments to be made against the Loan. Must be greater than 0.                                                                                                                                                                                                                                                   |
| `PaymentInterval`         |     No      | `number`  |   `UINT32`    |      60       | Number of seconds between Loan payments. Must be at least 60.                                                                                                                                                                                                                                                                       |
| `GracePeriod`             |     No      | `number`  |   `UINT32`    |      60       | The number of seconds after the Loan's Payment Due Date that the Loan can be Defaulted. Must be between 60 and `PaymentInterval` inclusive.                                                                                                                                                                                         |

##### 3.8.1.1. `CounterpartySignature`

An inner object that contains the signature of the Lender over the transaction. The fields contained in this object are:

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                        |
| --------------- | :------: | :-------: | :-----------: | :-----------: | :----------------------------------------------------------------------------------------------------------------- |
| `SigningPubKey` |    No    | `string`  |   `STBLOB`    |     `N/A`     | The Public Key to be used to verify the validity of the signature.                                                 |
| `TxnSignature`  |    No    | `string`  |   `STBLOB`    |     `N/A`     | The signature of over all signing fields.                                                                          |
| `Signers`       |    No    |  `list`   |   `STARRAY`   |     `N/A`     | An array of transaction signatures from the `Counterparty` signers to indicate their approval of this transaction. |

The final transaction must include exactly one of

1. The `SigningPubKey` and `TxnSignature` fields, or
2. The `Signers` field and, optionally, an empty `SigningPubKey`.

Under `fixCleanup3_5_0`, option 2 does not allow an empty `SigningPubKey`; see [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).

The total fee for the transaction will be increased due to the extra signatures that need to be processed, similar to the additional fees for multisigning. The additional fee is $|signatures| \times base\\_fee$, where $|signatures|$ is the number of entries in `CounterpartySignature.Signers` if that field is present, `1` if `CounterpartySignature.TxnSignature` is present, and `0` otherwise.

If the `LoanSet` transaction is **not** part of a [`Batch` transaction](../XLS-0056-batch/README.md#22-transaction-batch), the total fee calculation for signatures will now be $(1 + |tx.Signers| + |signatures|) \times base\\_fee$. In other words, even without a `tx.Signers` list, the minimum fee will be $2 \times base\\_fee$. Otherwise, the fee is based on the total number of signatures in the outer transaction. See [Batch Fees](../XLS-0056-batch/README.md#223-transaction-fee) for further details.

- `LendingProtocol (parent)`: A `LoanSet` cannot be a `Batch` inner transaction; the `Batch` fails with `temINVALID_INNER_BATCH`.
- `LendingProtocolV1_2`: A `LoanSet` can be a `Batch` inner transaction, and the `Batch` fee rule above applies. See [XLS-66.7.3](./66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md).

This field is not a signing field (it will not be included in transaction signatures, though the `TxnSignature` or `Signers` field will be included in the stored transaction).

#### 3.8.2. Flags

| Flag Name           |  Flag Value  | Description                                    |
| ------------------- | :----------: | :--------------------------------------------- |
| `tfLoanOverpayment` | `0x00010000` | Indicates that the loan supports overpayments. |

Any other flag, other than the universal flags, fails with `temINVALID_FLAG`.

#### 3.8.3. Multi-Signing

The `LoanSet` transaction is a mutual agreement between the `Borrower` and the `LoanBroker.Owner` to create a Loan. Therefore, the `LoanSet` transaction must be signed by both parties.

Either of the parties (Borrower or Loan Issuer) may initiate the transaction. The user flow is as follows:

- `Borrower` initiates the transaction:
  1. The `Borrower` creates the transaction from their account, setting the pre-agreed terms.
     - Optionally, the `Borrower` may set the `Counterparty` to `LoanBroker.Owner`. In case the `Counterparty` field is not set, it is assumed to be the `LoanBroker.Owner`.

  2. The `Borrower` signs the transaction setting the `SigningPubKey`, `TxnSignature`, `Signers`, `Account`, `Fee`, `Sequence` fields.
  3. The `Borrower` sends the transaction to the `Loan Issuer`.
  4. The `Loan Issuer` verifies the loan-terms are as agreed upon and verifies the signature of the `Borrower`.
  5. The `Loan Issuer` signs the transaction, filling the `CounterpartySignature` field.
  6. The `Loan Issuer` submits the transaction.

- `Loan Issuer` initiates the transaction:
  1. The `Loan Issuer` creates the transaction from their account setting the pre-agreed terms.
     - The `Loan Issuer` must set the `Counterparty` to the `Borrower` account ID.

  2. The `Loan Issuer` signs the transaction setting the `SigningPubKey`, `TxnSignature`, `Signers`, `Account`, `Fee`, `Sequence` fields.
  3. The `Loan Issuer` sends the transaction to the `Borrower`.
  4. The `Borrower` verifies the loan-terms are as agreed upon and verifies the signature of the `Loan Issuer`.
  5. The `Borrower` signs the transaction, filling the `CounterpartySignature` field.
  6. The `Borrower` submits the transaction.

#### 3.8.4. Transaction Fee

The account specified in the `Account` field pays the transaction fee. The minimum fee is the standard transaction fee plus one base fee for each `CounterpartySignature` signature; see [§3.8.1.1](#3811-counterpartysignature).

#### 3.8.5. Failure Conditions

##### 3.8.5.1. Data Verification

The checks run in this order: 18, 3, 2, 4 to 17, then 1.

1. `LoanBrokerID` is zero. (`temINVALID`)
2. `CounterpartySignature` is not present and the transaction is not part of a `Batch` inner transaction. (`temBAD_SIGNER`) The `Batch` inner exception applies only under `LendingProtocolV1_2`, because before it a `LoanSet` cannot be a `Batch` inner transaction.
3. - `LendingProtocol (parent)`: The check does not apply; a `LoanSet` cannot be a `Batch` inner transaction.
   - `LendingProtocolV1_2`: The transaction is a `Batch` inner transaction and the `Counterparty` field is not specified. (`temBAD_SIGNER`; the outer `Batch` fails with `temINVALID_INNER_BATCH`) See [XLS-66.7.3](./66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md).
4. `CounterpartySignature.SigningPubKey`, or the `SigningPubKey` of an entry in `CounterpartySignature.Signers`, is not empty and is not a valid public key. (`temBAD_SIGNATURE`)
5. `Data` field is present, non-empty, and exceeds 256 bytes. (`temINVALID`)
6. `LoanServiceFee`, `LatePaymentFee`, or `ClosePaymentFee` is negative. (`temINVALID`)
7. `PrincipalRequested <= 0`. (`temINVALID`)
8. `LoanOriginationFee` is negative or exceeds `PrincipalRequested`. (`temINVALID`)
9. `InterestRate` exceeds maximum allowed value. (`temINVALID`)
10. `OverpaymentFee` exceeds maximum allowed value. (`temINVALID`)
11. `LateInterestRate` exceeds maximum allowed value. (`temINVALID`)
12. `CloseInterestRate` exceeds maximum allowed value. (`temINVALID`)
13. `OverpaymentInterestRate` exceeds maximum allowed value. (`temINVALID`)
14. `PaymentTotal <= 0`. (`temINVALID`)
15. `PaymentInterval` is less than `60` seconds. (`temINVALID`)
16. `GracePeriod` is less than `60` seconds or greater than the `PaymentInterval` (`60` if `PaymentInterval` is not specified). (`temINVALID`)
17. The transaction is simulated, and `CounterpartySignature.TxnSignature`, or a `TxnSignature` in `CounterpartySignature.Signers`, is not empty. (`temINVALID`)
18. The transaction has a `Sponsor` field and its `SponsorFlags` include `spfSponsorReserve`. A `LoanSet` cannot have a reserve sponsor. (`temINVALID_FLAG`) See [XLS-68 §3.6.3.4](../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored).

`fixCleanup3_5_0` adds a check on the overpayment rates and adds a signing-key check to `CounterpartySignature`; see [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).

##### 3.8.5.2. Protocol-Level Failures

The checks run in this order: 1 to 5, 25 to 27, then 6 to 12. The checks applied with the state changes follow.

1. The signature checks for the counterparty fail. The counterparty is `Counterparty`, or `LoanBroker.Owner` if `Counterparty` is not specified.
   - `Counterparty` is not specified and the `LoanBroker` does not exist. (`temBAD_SIGNER`)
   - `CounterpartySignature` is a single signature and the counterparty account does not exist. (`terNO_ACCOUNT`)
   - The counterparty is a _pseudo-account_. (`tefBAD_AUTH`)
   - `CounterpartySignature` is a single signature and its key is not the master key or the regular key of the counterparty (`tefBAD_AUTH`), or it is the master key and the master key is disabled (`tefMASTER_DISABLED`).
   - `CounterpartySignature` has `Signers`, and the counterparty has no signer list (`tefNOT_MULTI_SIGNING`), a signer is not on the list or uses a key that does not match (`tefBAD_SIGNATURE`), or the signer weights are below the quorum (`tefBAD_QUORUM`).
2. The loan schedule (`PaymentInterval × PaymentTotal + GracePeriod`) would overflow protocol time limits. (`tecKILLED`)
3. `LoanBroker` object with the specified `LoanBrokerID` does not exist on the ledger. (`tecNO_ENTRY`)
4. Neither the `Account` nor the `Counterparty` field are the `LoanBroker.Owner`. (`tecNO_PERMISSION`)
5. The `Borrower` `AccountRoot` object does not exist. (`terNO_ACCOUNT`)
6. `Vault.AssetsMaximum != 0` and `Vault.AssetsTotal >= Vault.AssetsMaximum` (vault at capacity). (`tecLIMIT_EXCEEDED`)
   - `LendingProtocolV1_1`: The check does not apply to a Vault with `LEVersion` 1 or later. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
7. Any value field (`PrincipalRequested`, `LoanOriginationFee`, `LoanServiceFee`, `LatePaymentFee`, `ClosePaymentFee`) cannot be represented in the `Vault.Asset` type without precision loss. (`tecPRECISION_LOSS`)
   - `fixCleanup3_5_0`: A value outside the range of the `Vault.Asset` type also fails this check. See [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).
8. A holding of the `Vault.Asset` cannot be added:
   1. For IOUs, the `Issuer` account does not exist (`terNO_ACCOUNT`), or it does not have `lsfDefaultRipple` set (`terNO_RIPPLE`).
   2. For MPTs, the `MPTokenIssuance` does not exist (`tecOBJECT_NOT_FOUND`), or it does not have `lsfMPTCanTransfer` set (`tecNO_AUTH`).
   - Before `fixCleanup3_4_0`: The check always runs.
   - `fixCleanup3_4_0`: The check runs only if the Borrower has no holding, or if `LoanOriginationFee` is non-zero and the `LoanBroker.Owner` has no holding. See [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).
9. The Vault _pseudo-account_ is frozen for the asset.
   1. For IOUs. (`tecFROZEN`)
   2. For MPTs. (`tecLOCKED`)
10. The LoanBroker _pseudo-account_ is deep frozen for the asset.
    1. For IOUs. (`tecFROZEN`)
    2. For MPTs. (`tecLOCKED`)
11. The Borrower is frozen for the asset.
    1. For IOUs. (`tecFROZEN`)
    2. For MPTs. (`tecLOCKED`)
12. The `LoanBroker.Owner` is deep frozen for the asset.
    1. For IOUs. (`tecFROZEN`)
    2. For MPTs. (`tecLOCKED`)

**Checked when the state changes are applied.** These checks run after checks 1 to 12, in this order: 28, 13, 14, 29, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24.

13. `Vault.AssetsAvailable < PrincipalRequested` (insufficient assets in the Vault). (`tecINSUFFICIENT_FUNDS`)
14. `Vault.AssetsMaximum != 0` and `Vault.AssetsTotal + InterestDue > Vault.AssetsMaximum` (expected interest would exceed vault assets cap). (`tecLIMIT_EXCEEDED`)
    - `LendingProtocolV1_1`: The check does not apply to a Vault with `LEVersion` 1 or later. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
15. The combination of `PrincipalRequested`, `InterestRate`, `PaymentTotal`, and `PaymentInterval` results in a total interest amount that is zero or negative due to precision limitations. (`tecPRECISION_LOSS`)
16. The loan terms result in a periodic payment that is too small to cover the interest accrued in the first period, leaving no amount to pay down the principal. (`tecPRECISION_LOSS`)
17. The calculated periodic payment is so small that it rounds down to zero when adjusted for the asset's precision. (`tecPRECISION_LOSS`)
18. The rounding of the periodic payment (due to asset precision) is significant enough that the total number of payments required to settle the loan differs from the specified `PaymentTotal`. (`tecPRECISION_LOSS`)
19. `LoanBroker.DebtMaximum != 0` and `LoanBroker.DebtMaximum < LoanBroker.DebtTotal + PrincipalRequested + InterestDue` (exceeds maximum debt). (`tecLIMIT_EXCEEDED`)
    - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `InterestDue` is not added. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
20. `LoanBroker.CoverAvailable < (LoanBroker.DebtTotal + PrincipalRequested + InterestDue) × LoanBroker.CoverRateMinimum` (insufficient first-loss capital). (`tecINSUFFICIENT_FUNDS`)
    - The new debt total is the one used by check 19.
    - Before `fixCleanup3_2_0`: The product is rounded up and not rounded to the asset precision.
    - `fixCleanup3_2_0`: The product is rounded up to the precision of the Vault. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).
21. After the Borrower's `OwnerCount` is increased by 1, the Borrower's balance is less than its reserve. If the Borrower is the submitter, the balance before the transaction fee is used. (`tecINSUFFICIENT_RESERVE`)
22. The Borrower's holding of the asset cannot be created (for example `tecNO_LINE_INSUF_RESERVE` or `tecINSUFFICIENT_RESERVE`), or the Borrower is not authorized for the asset after the holding is created. The `Issuer` is always authorized and needs no holding. See the MPT `DomainID` rule in [§3](#mpt-domain-authorization).
    1. For IOUs, the `Issuer` requires authorization and the trust line is not authorized. (`tecNO_AUTH`)
    2. For MPTs, the `MPTokenIssuance` requires authorization and the `MPToken` is not authorized. (`tecNO_AUTH`)
23. `LoanOriginationFee` is not zero and the holding of the `LoanBroker.Owner` cannot be created, or the `LoanBroker.Owner` is not authorized for the asset. The authorization check runs also if `LoanOriginationFee` is zero. The `Issuer` is always authorized and needs no holding. See the MPT `DomainID` rule in [§3](#mpt-domain-authorization).
    1. For IOUs, the `LoanBroker.Owner` has no trust line (`tecNO_LINE`), or the `Issuer` requires authorization and the trust line is not authorized (`tecNO_AUTH`).
    2. For MPTs, the `LoanBroker.Owner` has no `MPToken`, or the `MPTokenIssuance` requires authorization and the `MPToken` is not authorized. (`tecNO_AUTH`)
24. The `LoanBroker.LoanSequence` has reached its maximum value. (`tecMAX_SEQUENCE_REACHED`)
25. - `LendingProtocol (parent)`: The check does not apply.
    - `LendingProtocolV1_1`: The Vault is closed-ended and the parent ledger close time is less than or equal to `Vault.SubscriptionDate`. (`tecTOO_SOON`)
26. - `LendingProtocol (parent)`: The check does not apply.
    - `LendingProtocolV1_1`: The Vault is closed-ended and the parent ledger close time is greater than or equal to `Vault.RedemptionDate`. (`tecEXPIRED`)
27. - `LendingProtocol (parent)`: The check does not apply.
    - `LendingProtocolV1_1`: The Vault is closed-ended and `StartDate + (PaymentInterval × PaymentTotal) + 60 > Vault.RedemptionDate`; the expression is computed without overflow. (`tecNO_PERMISSION`)
28. - `LendingProtocol (parent)`: The check does not apply.
    - `LendingProtocolV1_2`: The `LoanBroker` is private and the Borrower is not a member of its domain. (`tecNO_AUTH`) See [XLS-66.7.2](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md).
29. A value field of check 7 is not rounded to `Loan.LoanScale`, the scale that the total value of the new Loan sets. (`tecPRECISION_LOSS`)

`LendingProtocolV1_2` adds capacity and precision checks for Vaults with `LEVersion` 2; see [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).

#### 3.8.6. State Changes

1. Create the `Loan` object. Its key uses the current `LoanBroker.LoanSequence`.
   - Set `LoanSequence`, `LoanBrokerID`, `Borrower`, `StartDate` (the parent ledger close time), `PaymentInterval`, and `NextPaymentDueDate = StartDate + PaymentInterval`.
   - Copy `LoanOriginationFee`, `LoanServiceFee`, `LatePaymentFee`, `ClosePaymentFee`, `OverpaymentFee`, `InterestRate`, `LateInterestRate`, `CloseInterestRate`, `OverpaymentInterestRate` and `GracePeriod` (default `60`) from the transaction.
   - Set `lsfLoanOverpayment` if `tfLoanOverpayment` is set.
   - Set `PrincipalOutstanding = PrincipalRequested`, `PaymentRemaining = PaymentTotal`, and the computed `PeriodicPayment`, `TotalValueOutstanding`, `ManagementFeeOutstanding` and `LoanScale`.
2. Increment `AccountRoot(Borrower).OwnerCount` by `1`.
3. Create asset holding for the Borrower if one does not exist:
   - If `Vault.Asset` is an `IOU`: Create a `RippleState` object between the `Issuer` and the `Borrower`.
   - If `Vault.Asset` is an `MPT`: Create an `MPToken` object for the `Borrower`.
4. Create asset holding for the `LoanBroker.Owner` if one does not exist and `LoanOriginationFee > 0`:
   - If `Vault.Asset` is an `IOU`: Create a `RippleState` object between the `Issuer` and the `LoanBroker.Owner`.
   - If `Vault.Asset` is an `MPT`: Create an `MPToken` object for the `LoanBroker.Owner`.
5. Transfer funds from Vault _pseudo-account_ (transfer fee waived):
   - If `Vault.Asset` is `XRP`:
     - Decrease the `Balance` field of `Vault` _pseudo-account_ `AccountRoot` by `PrincipalRequested`.
     - Increase the `Balance` field of `Borrower` `AccountRoot` by `PrincipalRequested - LoanOriginationFee`.
     - Increase the `Balance` field of `LoanBroker.Owner` `AccountRoot` by `LoanOriginationFee`.
   - If `Vault.Asset` is an `IOU`:
     - Decrease the `RippleState` balance between the `Vault` _pseudo-account_ and the `Issuer` by `PrincipalRequested`.
     - Increase the `RippleState` balance between the `Borrower` and the `Issuer` by `PrincipalRequested - LoanOriginationFee`.
     - Increase the `RippleState` balance between the `LoanBroker.Owner` and the `Issuer` by `LoanOriginationFee`.
   - If `Vault.Asset` is an `MPT`:
     - Decrease the `MPToken.MPTAmount` of the `Vault` _pseudo-account_ `MPToken` object by `PrincipalRequested`.
     - Increase the `MPToken.MPTAmount` of the `Borrower` `MPToken` object by `PrincipalRequested - LoanOriginationFee`.
     - Increase the `MPToken.MPTAmount` of the `LoanBroker.Owner` `MPToken` object by `LoanOriginationFee`.
6. Update `Vault` object:
   - Decrease `Vault.AssetsAvailable` by `PrincipalRequested`.
   - `LendingProtocol (parent)`: Increase `Vault.AssetsTotal` by `InterestDue` (interest owed to the Vault, excluding management fee).
   - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `Vault.AssetsTotal` is unchanged. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
7. Update `LoanBroker` object:
   - `LendingProtocol (parent)`: Increase `LoanBroker.DebtTotal` by `PrincipalRequested + InterestDue`.
   - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, increase `LoanBroker.DebtTotal` by `PrincipalRequested`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - Increment `LoanBroker.OwnerCount` by `1`.
   - Increment `LoanBroker.LoanSequence` by `1`.
8. Directory linking:
   - Add `LoanID` to the `OwnerDirectory` of the `LoanBroker` _pseudo-account_ (sets `LoanBrokerNode`).
   - Add `LoanID` to the `OwnerDirectory` of the `Borrower` (sets `OwnerNode`).

#### 3.8.7. Invariants

The `Loan` invariants of [§3.2.7](#327-invariants) and the `LoanBroker` invariants of [§3.1.8](#318-invariants) apply. In addition:

1. Under `LendingProtocolV1_1`, no closed-ended `LoanSet` succeeds outside the Investment phase or with `StartDate + (PaymentInterval × PaymentTotal) + LOAN_REDEMPTION_BUFFER > Vault.RedemptionDate`. This maturity bound is checked at origination only. The Vault invariant checks the phase; the `Loan` invariant checks the maturity bound. Only closed-ended Vaults exist under `LendingProtocolV1_1`, so these checks have no separate gate.
2. `fixCleanup3_4_0`: The MPT invariants allow a `LoanSet` to create at most two `MPToken` entries and to delete none. Before `fixCleanup3_4_0`, it may create or delete at most one `MPToken` in total. See [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).
3. `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, `Vault.AssetsDeployed` and `Vault.YieldUnrealized` change only in `LoanSet`, `LoanPay` and `LoanManage`. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).

#### 3.8.8. Example JSON

This is an example. The `CounterpartySignature` values are shortened and are not valid signatures.

```json
{
  "TransactionType": "LoanSet",
  "Account": "rMXpwfCWRGe8L9MCmF1zur9JRKzEJUNFBZ",
  "LoanBrokerID": "A9470DEFB52F18D1A11C2208D366D575EB4DE5A5D202AFED812F09FDA5B8D614",
  "Flags": 0,
  "Counterparty": "rEY12QsZrCoCPJuRiVz2XDWdmFDXhwH8Ws",
  "CounterpartySignature": {
    "SigningPubKey": "EDB2CB4FD3790665A84D241E4441483AFE51AFD1FF41338CC5FE541A36D8E251F...",
    "TxnSignature": "02EB0F64F1CBCCF552D4F012AB41BC5C41C2E6CDD8D699AD533A4CD8A98041112..."
  },
  "LoanOriginationFee": "0",
  "LoanServiceFee": "0",
  "LatePaymentFee": "0",
  "ClosePaymentFee": "0",
  "OverpaymentFee": 0,
  "InterestRate": 500,
  "LateInterestRate": 0,
  "CloseInterestRate": 0,
  "OverpaymentInterestRate": 0,
  "PrincipalRequested": "1000",
  "PaymentTotal": 12,
  "PaymentInterval": 3600,
  "GracePeriod": 60,
  "Fee": "2",
  "Sequence": 3964250
}
```

### 3.9. Transaction: `LoanDelete`

The transaction deletes an existing `Loan` object.

#### 3.9.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value | Description                              |
| ----------------- | :------: | :-------: | :-----------: | :-----------: | :--------------------------------------- |
| `TransactionType` |   Yes    | `string`  |   `UINT16`    |     `81`      | The transaction type.                    |
| `LoanID`          |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The ID of the Loan object to be deleted. |

#### 3.9.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.9.3. Failure Conditions

##### 3.9.3.1. Data Verification

1. `LoanID` is zero. (`temINVALID`)

##### 3.9.3.2. Protocol-Level Failures

1. `Loan` object with the specified `LoanID` does not exist on the ledger. (`tecNO_ENTRY`)
2. `Loan.PaymentRemaining > 0` (loan is still active). (`tecHAS_OBLIGATIONS`)
3. The submitter is not the `LoanBroker.Owner` or the `Loan.Borrower`. (`tecNO_PERMISSION`)

#### 3.9.4. State Changes

1. Remove `LoanID` from the `OwnerDirectory` of the `LoanBroker` _pseudo-account_ (using `LoanBrokerNode`).
2. Remove `LoanID` from the `OwnerDirectory` of the `Borrower` (using `OwnerNode`).
3. Delete the `Loan` object.
4. Decrement `LoanBroker.OwnerCount` by `1`.
5. If `LoanBroker.OwnerCount == 0` and `LoanBroker.DebtTotal != 0`:
   - Set `LoanBroker.DebtTotal = 0` (forgive any remaining rounding dust). The remaining value rounds toward zero to `0` at the scale of `Vault.AssetsTotal`.
6. Decrement `AccountRoot(Borrower).OwnerCount` by `1`.

#### 3.9.5. Invariants

1. `LendingProtocol (parent)`: The `Loan` invariants 1 to 5 of [§3.2.7](#327-invariants) apply to the deleted `Loan`. Invariant 1 requires that a `Loan` with `PaymentRemaining = 0` has zero `PrincipalOutstanding`, `TotalValueOutstanding` and `ManagementFeeOutstanding`.
2. `LendingProtocolV1_1`: The per-entry `Loan` invariants do not apply to a deleted `Loan`, and only `LoanDelete` may delete a `Loan`. See [XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md).
3. The `LoanBroker` invariants of [§3.1.8](#318-invariants) apply.

#### 3.9.6. Example JSON

```json
{
  "TransactionType": "LoanDelete",
  "Account": "rEY12QsZrCoCPJuRiVz2XDWdmFDXhwH8Ws",
  "LoanID": "4879266F80767AEB8BC899AC98CA85C74563647F71E974ACC6207102EC629587",
  "Fee": "1",
  "Sequence": 3964247
}
```

### 3.10. Transaction: `LoanManage`

#### 3.10.1. Fields

| Field Name        | Required | JSON Type | Internal Type | Default Value | Description                              |
| ----------------- | :------: | :-------: | :-----------: | :-----------: | :--------------------------------------- |
| `TransactionType` |   Yes    | `string`  |   `UINT16`    |     `82`      | The transaction type.                    |
| `LoanID`          |   Yes    | `string`  |   `HASH256`   |     `N/A`     | The ID of the Loan object to be updated. |
| `Flags`           |    No    | `number`  |   `UINT32`    |       0       | Specifies the flags for the Loan.        |

#### 3.10.2. Flags

`LoanManage` transaction `Flags` are mutually exclusive. Any other flag, other than the universal flags, fails with `temINVALID_FLAG`. A `LoanManage` with none of these flags passes the checks and changes nothing, except the `fixCleanup3_1_3` normalization ([XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md)).

| Flag Name        |  Flag Value  | Description                                    |
| ---------------- | :----------: | :--------------------------------------------- |
| `tfLoanDefault`  | `0x00010000` | Indicates that the Loan should be defaulted.   |
| `tfLoanImpair`   | `0x00020000` | Indicates that the Loan should be impaired.    |
| `tfLoanUnimpair` | `0x00040000` | Indicates that the Loan should be un-impaired. |

#### 3.10.3. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.10.4. Failure Conditions

##### 3.10.4.1. Data Verification

1. `LoanID` is zero. (`temINVALID`)
2. More than one of `tfLoanDefault`, `tfLoanImpair`, or `tfLoanUnimpair` flags are set (flags are mutually exclusive). (`temINVALID_FLAG`)

##### 3.10.4.2. Protocol-Level Failures

1. `Loan` object with the specified `LoanID` does not exist on the ledger. (`tecNO_ENTRY`)
2. `Loan.Flags` has `lsfLoanDefault` set (a defaulted loan cannot be modified). (`tecNO_PERMISSION`)
3. `Loan.Flags` has `lsfLoanImpaired` set and `tfLoanImpair` flag is specified (cannot impair an already impaired loan). (`tecNO_PERMISSION`)
4. `Loan.Flags` has neither `lsfLoanImpaired` nor `lsfLoanDefault` set and `tfLoanUnimpair` flag is specified (cannot unimpair an unimpaired loan). (`tecNO_PERMISSION`)
5. `Loan.PaymentRemaining == 0` (fully paid loan cannot be modified). (`tecNO_PERMISSION`)
6. Default too soon (`tecTOO_SOON`):
   - `Before fixCleanup3_4_0`: `tfLoanDefault` is specified and `currentTime < Loan.NextPaymentDueDate + Loan.GracePeriod`.
   - `fixCleanup3_4_0`: `tfLoanDefault` is specified and `currentTime <= Loan.NextPaymentDueDate + Loan.GracePeriod`.
7. The submitter is not the `LoanBroker.Owner`. (`tecNO_PERMISSION`)
8. Impairment exceeds the Vault's lent assets (`tecLIMIT_EXCEEDED`):
   - `LendingProtocol (parent)`: `tfLoanImpair` flag is specified and `Vault.LossUnrealized + (Loan.TotalValueOutstanding - Loan.ManagementFeeOutstanding) > Vault.AssetsTotal - Vault.AssetsAvailable` (impairment would exceed vault's unavailable assets).
   - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1, the added loss is `Loan.PrincipalOutstanding` instead of `Loan.TotalValueOutstanding - Loan.ManagementFeeOutstanding`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, the check is `Vault.LossUnrealized + Loan.PrincipalOutstanding > Vault.AssetsDeployed`. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).
9. Impair too soon (`tecTOO_SOON`):
   - `Before fixCleanup3_4_0`: The check does not apply.
   - `fixCleanup3_4_0`: `tfLoanImpair` is specified and `currentTime <= Loan.NextPaymentDueDate` (can only impair a loan whose payment is already overdue). This check runs before check 8.

#### 3.10.5. State Changes

1. If the `tfLoanDefault` flag is specified:
   - Compute `DefaultAmount`:
     - `LendingProtocol (parent)`: `DefaultAmount = Loan.TotalValueOutstanding - Loan.ManagementFeeOutstanding` (principal + interest owed to Vault).
     - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `DefaultAmount = Loan.PrincipalOutstanding`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - Compute `MinimumCover = LoanBroker.DebtTotal × LoanBroker.CoverRateMinimum`, rounded up.
   - Compute `DefaultCovered = min(round_up(min(MinimumCover × LoanBroker.CoverRateLiquidation, DefaultAmount), Loan.LoanScale), LoanBroker.CoverAvailable)`.
   - Compute `VaultLoss = DefaultAmount - DefaultCovered`.
   - Update `Vault` object:
     - Decrease `Vault.AssetsTotal` by `VaultLoss`, rounded down to the scale of `Vault.AssetsTotal`.
     - Increase `Vault.AssetsAvailable` by `DefaultCovered`.
     - For an IOU, if `Vault.AssetsAvailable` is then greater than `Vault.AssetsTotal` by less than the rounding precision (more than 13 orders of magnitude smaller than `Vault.AssetsAvailable`), set `Vault.AssetsTotal = Vault.AssetsAvailable`.
     - If `Loan.Flags` has `lsfLoanImpaired` set:
       - Decrease `Vault.LossUnrealized` by `DefaultAmount`.
   - Update `LoanBroker` object:
     - Decrease `LoanBroker.DebtTotal` by `DefaultAmount`, rounded to the scale of `Vault.AssetsTotal`.
     - Decrease `LoanBroker.CoverAvailable` by `DefaultCovered`.
   - Update `Loan` object:
     - Set `lsfLoanDefault` flag.
     - Set `Loan.TotalValueOutstanding = 0`.
     - Set `Loan.PaymentRemaining = 0`.
     - Set `Loan.PrincipalOutstanding = 0`.
     - Set `Loan.ManagementFeeOutstanding = 0`.
     - Set `Loan.NextPaymentDueDate = 0`.
     - `Loan.PreviousPaymentDueDate` is unchanged.
   - Transfer `DefaultCovered` from the `LoanBroker` _pseudo-account_ to the `Vault` _pseudo-account_ (transfer fee waived):
     - If `Vault.Asset` is `XRP`:
       - Decrease the `Balance` field of `LoanBroker` _pseudo-account_ `AccountRoot` by `DefaultCovered`.
       - Increase the `Balance` field of `Vault` _pseudo-account_ `AccountRoot` by `DefaultCovered`.
     - If `Vault.Asset` is an `IOU`:
       - Decrease the `RippleState` balance between the `LoanBroker` _pseudo-account_ and the `Issuer` by `DefaultCovered`.
       - Increase the `RippleState` balance between the `Vault` _pseudo-account_ and the `Issuer` by `DefaultCovered`.
     - If `Vault.Asset` is an `MPT`:
       - Decrease the `MPToken.MPTAmount` of the `LoanBroker` _pseudo-account_ `MPToken` object by `DefaultCovered`.
       - Increase the `MPToken.MPTAmount` of the `Vault` _pseudo-account_ `MPToken` object by `DefaultCovered`.
2. If the `tfLoanImpair` flag is specified:
   - Compute `LossUnrealized`:
     - `LendingProtocol (parent)`: `LossUnrealized = Loan.TotalValueOutstanding - Loan.ManagementFeeOutstanding`.
     - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `LossUnrealized = Loan.PrincipalOutstanding`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - Update `Vault` object:
     - Increase `Vault.LossUnrealized` by `LossUnrealized`.
   - Update `Loan` object:
     - Set `lsfLoanImpaired` flag.
     - `NextPaymentDueDate`:
       - `Before fixCleanup3_4_0`: If the current ledger close time is less than `Loan.NextPaymentDueDate`, set `Loan.NextPaymentDueDate` to the current ledger close time.
       - `fixCleanup3_4_0`: `Loan.NextPaymentDueDate` is unchanged.
3. If the `tfLoanUnimpair` flag is specified:
   - Compute `LossReversed`:
     - `LendingProtocol (parent)`: `LossReversed = Loan.TotalValueOutstanding - Loan.ManagementFeeOutstanding`.
     - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `LossReversed = Loan.PrincipalOutstanding`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - Update `Vault` object:
     - Decrease `Vault.LossUnrealized` by `LossReversed`.
   - Update `Loan` object:
     - Clear `lsfLoanImpaired` flag.
     - `NextPaymentDueDate`:
       - `Before fixCleanup3_4_0`: Rewrite `Loan.NextPaymentDueDate` to `max(Loan.PreviousPaymentDueDate, Loan.StartDate) + Loan.PaymentInterval` when that value is still greater than the current ledger close time; otherwise to the current ledger close time plus `Loan.PaymentInterval`.
       - `fixCleanup3_4_0`: `Loan.NextPaymentDueDate` is unchanged.

#### 3.10.6. Invariants

The `Loan` invariants of [§3.2.7](#327-invariants) and the `LoanBroker` invariants of [§3.1.8](#318-invariants) apply. In addition:

1. `Vault.LossUnrealized` changes only in `LoanManage` and `LoanPay`. This Vault invariant is enforced under `SingleAssetVault`.
2. `LendingProtocolV1_1`: `lsfLoanDefault` changes only in `LoanManage` and is never cleared, and `lsfLoanImpaired` changes only in `LoanManage` or `LoanPay`. See [XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md).
3. `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, `Vault.AssetsDeployed` and `Vault.YieldUnrealized` change only in `LoanSet`, `LoanPay` and `LoanManage`. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).
4. `fixCleanup3_4_0`: The freeze and lock invariants exempt the First-Loss Capital transfer of a default. See [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).
5. `fixCleanup3_5_0`: When `fixCleanup3_4_0` is also enabled, the MPT transfer invariant does not require `lsfMPTCanTransfer` for the First-Loss Capital transfer of a default. See [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md).

#### 3.10.7. Example JSON

```json
{
  "TransactionType": "LoanManage",
  "Account": "rMXpwfCWRGe8L9MCmF1zur9JRKzEJUNFBZ",
  "LoanID": "4879266F80767AEB8BC899AC98CA85C74563647F71E974ACC6207102EC629587",
  "Flags": 65536,
  "Fee": "1",
  "Sequence": 3964251
}
```

### 3.11. Transaction: `LoanPay`

The Borrower submits a `LoanPay` transaction to make a Payment on the Loan. For complete payment processing logic, formulas, and implementation pseudo-code, see [Appendix C](#appendix-c-loanpay-implementation-reference).

#### 3.11.1. Fields

| Field Name        | Required |      JSON Type       | Internal Type | Default Value | Description                                                                                                                                               |
| ----------------- | :------: | :------------------: | :-----------: | :-----------: | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransactionType` |   Yes    |       `string`       |   `UINT16`    |     `84`      | The transaction type.                                                                                                                                     |
| `LoanID`          |   Yes    |       `string`       |   `HASH256`   |     `N/A`     | The ID of the Loan object to be paid to.                                                                                                                  |
| `Amount`          |   Yes    | `string` or `object` |   `AMOUNT`    |     `N/A`     | The maximum amount the borrower can be charged. The amount actually charged can be lower; see [Appendix C](#appendix-c-loanpay-implementation-reference). |
| `Flags`           |    No    |       `number`       |   `UINT32`    |       0       | Specifies the flags for the Loan Payment.                                                                                                                 |

#### 3.11.2. Flags

| Flag Name           |  Flag Value  | Description                                                                  |
| ------------------- | :----------: | :--------------------------------------------------------------------------- |
| `tfLoanOverpayment` | `0x00010000` | Indicates that remaining payment amount should be treated as an overpayment. |
| `tfLoanFullPayment` | `0x00020000` | Indicates that the borrower is making a full early repayment.                |
| `tfLoanLatePayment` | `0x00040000` | Indicates that the borrower is making a late loan payment.                   |

Any other flag, other than the universal flags, fails with `temINVALID_FLAG`.

For detailed processing logic for each flag, see: [Late Payment](#c22-late-payment), [Full Payment](#c24-early-full-repayment), and [Overpayment](#c23-loan-overpayment).

#### 3.11.3. Transaction Fee

The transaction fee depends on the number of periodic payments the `Amount` can cover. Let `baseFee` be the standard transaction fee.

1. The fee is `baseFee` if any of the following holds:
   - `tfLoanFullPayment` or `tfLoanLatePayment` is set.
   - `LoanID` is zero; the `Loan`, its `LoanBroker` or its `Vault` does not exist; or `Amount` is not in the `Vault.Asset`.
   - `Loan.PaymentRemaining <= 5`.
   - The payment is late: the current ledger close time is at or past `Loan.NextPaymentDueDate` (the boundary is exclusive under `fixCleanup3_4_0`; see [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md)).
2. Otherwise, let `regularPayment = Loan.PeriodicPayment` rounded up to `Loan.LoanScale`, plus `Loan.LoanServiceFee`. Let `N = Amount / regularPayment`, rounded up to an integer if `tfLoanOverpayment` is set and down otherwise. The fee is `max(1, ceil(N / 5)) × baseFee`.

`fixCleanup3_1_3` caps the fee at `20 × baseFee`; see [XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md).

#### 3.11.4. Failure Conditions

##### 3.11.4.1. Data Verification

1. `LoanID` is zero. (`temINVALID`)
2. `Amount <= 0`. (`temBAD_AMOUNT`)
3. More than one of `tfLoanLatePayment`, `tfLoanFullPayment`, or `tfLoanOverpayment` flags are set (flags are mutually exclusive). (`temINVALID_FLAG`)

##### 3.11.4.2. Protocol-Level Failures

1. `Loan` object with the specified `LoanID` does not exist on the ledger. (`tecNO_ENTRY`)
2. The submitter is not the `Loan.Borrower`. (`tecNO_PERMISSION`)
3. `tfLoanOverpayment` flag is set on the transaction, but `lsfLoanOverpayment` flag is not set on the `Loan` object.
   - Before `fixCleanup3_1_3`: (`temINVALID_FLAG`)
   - `fixCleanup3_1_3`: (`tecNO_PERMISSION`) See [XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md).
4. `Loan.PaymentRemaining == 0` or `Loan.PrincipalOutstanding == 0` (loan is already fully paid). (`tecKILLED`)
5. `Amount.asset` does not match `Vault.Asset`. (`tecWRONG_ASSET`)
6. The Borrower is frozen for the asset.
   1. For IOUs. (`tecFROZEN`)
   2. For MPTs. (`tecLOCKED`)
7. The Vault _pseudo-account_ is deep frozen for the asset.
   1. For IOUs. (`tecFROZEN`)
   2. For MPTs. (`tecLOCKED`)
8. The Borrower is not authorized for the asset. The `Issuer` is always authorized and needs no holding. See the MPT `DomainID` rule in [§3](#mpt-domain-authorization).
   1. For IOUs, the `Issuer` requires authorization and the Borrower has no trust line (`tecNO_LINE`) or its trust line is not authorized (`tecNO_AUTH`).
   2. For MPTs, the Borrower has no `MPToken`, or the `MPTokenIssuance` requires authorization and the `MPToken` is not authorized. (`tecNO_AUTH`)
9. The Borrower has insufficient funds to pay `Amount`. A frozen or unauthorized balance counts as zero. (`tecINSUFFICIENT_FUNDS`)
10. The fee is directed to the `LoanBroker` _pseudo-account_ (see [State Changes](#3115-state-changes) step 1: the cover is below the minimum, or the `LoanBroker.Owner` is deep frozen or not authorized for the asset) and the _pseudo-account_ is deep frozen for the asset (no valid fee destination).
    1. For IOUs. (`tecFROZEN`)
    2. For MPTs. (`tecLOCKED`)
11. Late payment without `tfLoanLatePayment` (`tecEXPIRED`):
    - `Before fixCleanup3_4_0`: The `tfLoanLatePayment` flag is not specified and `currentTime >= Loan.NextPaymentDueDate`.
    - `fixCleanup3_4_0`: The `tfLoanLatePayment` flag is not specified and `currentTime > Loan.NextPaymentDueDate`.
12. The payment is late and the `Amount` is less than the calculated `totalDue` for a late payment (`periodicPayment + loanServiceFee + latePaymentFee + latePaymentInterest`). (`tecINSUFFICIENT_PAYMENT`)
13. The payment is on-time and the `Amount` is less than the calculated `totalDue` for a periodic payment (`periodicPayment + loanServiceFee`). (`tecINSUFFICIENT_PAYMENT`)
14. The `tfLoanFullPayment` flag is specified and `Loan.PaymentRemaining == 1` (use regular payment for the final payment). (`tecKILLED`)
15. The `tfLoanFullPayment` flag is specified and the `Amount` is less than the calculated `totalDue` for a full early payment (`principalOutstanding + accruedInterest + prepaymentPenalty + ClosePaymentFee`). (`tecINSUFFICIENT_PAYMENT`)
16. The `tfLoanLatePayment` flag is specified and the payment is not late. (`tecTOO_SOON`)
    - Before `fixCleanup3_4_0`: The payment is not late if `currentTime < Loan.NextPaymentDueDate`.
    - `fixCleanup3_4_0`: The payment is not late if `currentTime <= Loan.NextPaymentDueDate`. See [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).
17. The amount credited to the Vault, after rounding, does not change `Vault.AssetsAvailable`. (`tecPRECISION_LOSS`)
    - `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, a payment that closes the Loan is exempt. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).
18. `Loan.NextPaymentDueDate` is `0` on a Loan with payments remaining. This is a defensive check. (`tecINTERNAL`)

Checks 1 to 9 run first, in number order. Then check 10, then the unimpairment of the Loan, then check 18, then check 11. Then, for `tfLoanFullPayment`: checks 14 and 15. For `tfLoanLatePayment`: checks 16 and 12. Otherwise: check 13. Check 17 runs last.

Before `fixCleanup3_4_0`, the payment also fails if the Vault _pseudo-account_ (when it receives a non-zero amount) or the account receiving a non-zero fee fails the asset authorization check. `fixCleanup3_4_0` removes these checks; see [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md).

#### 3.11.5. State Changes

Upon successful validation, the `LoanPay` transaction is processed according to the logic defined in [Appendix C](#appendix-c-loanpay-implementation-reference). This process yields four key results: `principalPaid`, `interestPaid`, `feePaid`, and `valueChange`. These values are then used to apply the following state changes.

**1. High-Level Accounting**

First, the system determines the final destination of all funds.

1. **Determine Fee Destination**: All collected fees are directed to one of two places:
   - **If ALL of the following conditions are met**, fees are paid to the `LoanBroker.Owner`:
     - First-Loss Capital is sufficient: `LoanBroker.CoverAvailable >= LoanBroker.DebtTotal * LoanBroker.CoverRateMinimum`, where the product is rounded up to `Loan.LoanScale`. [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md) changes this rounding.
     - The `LoanBroker.Owner` is NOT deep frozen for the asset.
     - The `LoanBroker.Owner` is authorized for the asset. An IOU requires a trust line, and an MPT requires an `MPToken` (strong authorization). The asset `Issuer` is always authorized and needs no holding.
   - **Otherwise**: The fees are added to the `LoanBroker` pseudo-account's first-loss pool (`CoverAvailable`).
2. **Define Final Fund Flows**:
   - `totalPaidByBorrower = principalPaid + interestPaid + feePaid`
   - `totalToVault = principalPaid + interestPaid`, rounded down to the scale of `Vault.AssetsTotal`
   - `totalToBroker = feePaid`, directed to either the `LoanBroker.Owner` or the `LoanBroker` pseudo-account's cover pool.

**2. `Loan` Object State Changes**

The `Loan` object is updated to reflect the payment.

3. If the loan was impaired (`lsfLoanImpaired` flag was set), the loan is unimpaired before the payment is processed (see [LoanManage tfLoanUnimpair](#3105-state-changes) for details).
4. **For a Full Repayment**:
   - All outstanding balance fields (`PrincipalOutstanding`, `TotalValueOutstanding`, `ManagementFeeOutstanding`) are set to `0`.
   - `PaymentRemaining` is set to `0`.
5. **For Other Payments**:
   - `PrincipalOutstanding` is decreased by the `principal` portion of each periodic payment settled.
   - `ManagementFeeOutstanding` is decreased by the `managementFee` portion of each periodic payment settled.
   - `TotalValueOutstanding` is decreased by the sum of the `principal`, `interest`, and `managementFee` portions of each periodic payment settled.
   - If an overpayment occurred, `TotalValueOutstanding` is further adjusted by the `valueChange` resulting from re-amortization. It is **not** adjusted for `valueChange` from late payment interest, as that interest was not part of the original loan value.
   - `PaymentRemaining` is decreased by `1` for each full periodic payment cycle covered.
   - `NextPaymentDueDate` is advanced by `Loan.PaymentInterval` for each periodic payment cycle covered.
   - `PreviousPaymentDueDate` is updated.
   - If an overpayment was made:
     - `PeriodicPayment` is recalculated based on the new outstanding principal and remaining term.

**3. `LoanBroker` and `Vault` Object State Changes**

The `LoanBroker` and `Vault` objects are updated to reflect the new accounting state. The `valueChange`—representing the net change in the loan's total future interest—is applied to both the `LoanBroker` and the `Vault`, but with an important distinction for late payments.

6. **`LoanBroker` Updates**:
   - `LendingProtocol (parent)`: `LoanBroker.DebtTotal` is decreased by `totalToVault - valueChange` (the principal and interest paid back, adjusted for any value change).
     - For late payments, `valueChange > 0`, so the debt reduction is less than `totalToVault`.
     - For overpayments/early full repayments, `valueChange` is typically negative, so the debt reduction is greater than `totalToVault`.
   - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1 or later, `LoanBroker.DebtTotal` is decreased by `principalPaid`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - If fees were directed to the cover pool, `LoanBroker.CoverAvailable` increases by `totalToBroker`.
7. **`Vault` Updates**:
   - `Vault.AssetsAvailable` increases by `totalToVault`.
   - `LendingProtocol (parent)`: `Vault.AssetsTotal` is adjusted by `valueChange`, reflecting the net change in the vault's expected future earnings from the loan.
   - `LendingProtocolV1_1`: For a Vault with `LEVersion` 1, `Vault.AssetsTotal` increases by `interestPaid`. See [XLS-66.4.1](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md).
   - `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, the Vault fields change as specified in [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).

**4. Asset Transfers**

Finally, the actual asset transfers are executed on the ledger. All transfers are performed with **transfer fees waived**.

8. The borrower's balance is **decreased** by `totalToVault + totalToBroker`.
9. The `Vault` pseudo-account's balance is **increased** by `totalToVault`.
10. The `LoanBroker.Owner`'s balance OR the `LoanBroker` pseudo-account's balance is **increased** by `totalToBroker`, depending on the fee destination. If the fee goes to the `LoanBroker.Owner` and the `LoanBroker.Owner` is the Borrower, a missing holding is created first.

These transfers are performed according to the asset type:

- **If the asset is XRP**:
  - The `Balance` of the borrower's `AccountRoot` is decreased.
  - The `Balance` of the `Vault` pseudo-account's `AccountRoot` is increased.
  - The `Balance` of the destination account for fees (`LoanBroker.Owner` or `LoanBroker` pseudo-account) is increased.
- **If the asset is an IOU**:
  - The `RippleState` balance between the borrower and the `Issuer` is decreased.
  - The `RippleState` balance between the `Vault` pseudo-account and the `Issuer` is increased.
  - The `RippleState` balance between the destination account for fees and the `Issuer` is increased.
- **If the asset is an MPT**:
  - The `MPTAmount` in the borrower's `MPToken` object is decreased.
  - The `MPTAmount` in the `Vault` pseudo-account's `MPToken` object is increased.
  - The `MPTAmount` in the destination account for fees' `MPToken` object is increased.

#### 3.11.6. Invariants

The `Loan` invariants of [§3.2.7](#327-invariants) and the `LoanBroker` invariants of [§3.1.8](#318-invariants) apply. In addition:

1. `Vault.LossUnrealized` changes only in `LoanManage` and `LoanPay`; `LoanPay` changes it when it unimpairs the Loan.
2. `LendingProtocolV1_1`: A successful `LoanPay` that leaves payments remaining must reduce `Loan.PrincipalOutstanding` or `Loan.TotalValueOutstanding`, must not increase either, must reduce `Loan.PaymentRemaining`, and must advance `Loan.NextPaymentDueDate` by a positive multiple of `Loan.PaymentInterval`. See [XLS-66.4.3](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md).
3. `LendingProtocolV1_2`: For a Vault with `LEVersion` 2, `Vault.AssetsDeployed` and `Vault.YieldUnrealized` change only in `LoanSet`, `LoanPay` and `LoanManage`. See [XLS-66.7.1](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md).
4. `fixCleanup3_2_0`: The MPT transfer invariant does not require `lsfMPTCanTransfer` for this transaction. See [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md).

#### 3.11.7. Example JSON

```json
{
  "TransactionType": "LoanPay",
  "Account": "rEY12QsZrCoCPJuRiVz2XDWdmFDXhwH8Ws",
  "LoanID": "4879266F80767AEB8BC899AC98CA85C74563647F71E974ACC6207102EC629587",
  "Amount": {
    "currency": "USD",
    "issuer": "r9mLxFVg2C6vyEeUYuUe4xfibfsM9imY4B",
    "value": "100"
  },
  "Flags": 0,
  "Fee": "24",
  "Sequence": 3964246
}
```

## 4. Rationale

### 4.1. Uncollateralized Lending

Most DeFi lending protocols (e.g., Aave, Compound) require on-chain collateral and automated liquidation mechanisms. This protocol deliberately omits these in favor of uncollateralized loans with off-chain underwriting. The rationale is as follows: the real-world lending market is predominantly uncollateralized, and providing on-chain primitives for this use case enables a much broader set of financial applications. Off-chain credit assessment allows loan brokers to leverage existing credit infrastructure while benefiting from on-chain settlement and transparency.

### 4.2. Fixed-Term Amortized Loans

Fixed-term loans are simpler to reason about on-chain, provide predictable cash flows for vault depositors, and have well-understood amortization mathematics. This design also avoids the complexity of variable-rate adjustments and utilization-based pricing, keeping the on-chain logic minimal while still supporting the most common loan structure in traditional finance.

### 4.3. LoanBroker as Intermediary

The `LoanBroker` object serves as an intermediary between the `Vault` (liquidity source) and the `Loan` (borrower agreement). An alternative design would have loans reference the Vault directly. The LoanBroker was introduced to separate protocol management concerns (fees, first-loss capital, debt tracking) from the Vault's asset custody role. This separation allows a single Vault to serve multiple lending protocols with different terms, and enables the LoanBroker to maintain its own accounting independent of the Vault's share-based accounting.

### 4.4. First-Loss Capital Design

The First-Loss Capital mechanism is optional rather than mandatory. This allows loan brokers to choose whether to provide additional depositor protection based on their market and risk profile.

### 4.5. Dual-Signature Loan Creation

The `LoanSet` transaction requires signatures from both parties (borrower and loan broker) via the `CounterpartySignature` field, rather than using a two-step propose/accept flow. This design was chosen because a two-transaction approach would require an intermediate on-chain state (a pending loan offer), adding ledger bloat and reserve costs. The dual-signature approach settles the loan atomically in a single transaction, ensuring both parties have agreed to the exact same terms before any funds are transferred.

### 4.6. Fee Redirection When Cover is Insufficient

When the First-Loss Capital falls below the required minimum, broker fees are redirected to the cover pool rather than blocking loan payments entirely. This ensures that borrowers can always make payments regardless of the broker's capital position, while simultaneously rebuilding the cover pool. Blocking payments would harm borrowers who have no control over the broker's capital management, and could cascade into unnecessary defaults.

### 4.7. Pseudo-Accounts for Asset Custody

The LoanBroker uses a pseudo-account to hold First-Loss Capital to separate Single Asset Vault funds and LoanBroker funds.

### 4.8. Precision Handling and Rounding

The protocol mandates specific rounding strategies: `TotalValueOutstanding` is rounded up (ensuring borrowers never underpay), while `PrincipalOutstanding` and `ManagementFeeOutstanding` are rounded as [§3.2.8](#328-loan-total-value) specifies. Stored ledger values are authoritative over theoretical formulas because rounding errors accumulate differently in practice than in theory. Recalculating from formulas mid-loan could cause discrepancies that prevent the loan from settling cleanly on the final payment.

### 4.9. Management Fee as Interest Percentage

The management fee is calculated as a percentage of interest earned rather than as a flat fee or percentage of principal. This aligns the broker's incentives with the depositors' returns — the broker only earns when the depositors earn. A flat fee would not scale with loan size or duration, while a principal-based fee would incentivize brokers to issue larger loans regardless of interest terms. The interest-percentage model ensures that the broker's compensation is proportional to the value they generate for the liquidity pool.

## 5. Security Considerations

The protocol makes strong trust assumptions between Vault Depositors, LoanBrokers, and Borrowers. The protocol does not offer on-chain algorithmic protection against default, thus all protocol participants must perform their due diligence and necessary off-chain checks.

# Appendix

## Appendix A: F.A.Q.

### A.1. What is the `LoanBroker.LoanSequence` field?

A sequential identifier for Loans associated with a LoanBroker object. This value increments with each new Loan created by the broker. Unlike `LoanBroker.OwnerCount`, which tracks the number of currently active Loans, `LoanBroker.LoanSequence` reflects the total number of Loans ever created. It guarantees that every `Loan` has a unique identifier.

### A.2. Why can't the `LoanBrokerCoverClawback` clawback the full LoanBroker.CoverAvailable amount?

The `LoanBrokerCoverClawback` transaction allows the Issuer to clawback the `LoanBroker` First-Loss Capital, specifically the `LoanBroker.CoverAvailable` amount. The transaction cannot claw back the full CoverAvailable amount because the LoanBroker must maintain a minimum level of first-loss capital to protect depositors. This minimum is calculated as `LoanBroker.DebtTotal * LoanBroker.CoverRateMinimum`. When a `LoanBroker` has active loans, a complete clawback would leave depositors vulnerable to unexpected losses. Therefore, the system ensures that a minimum amount of first-loss capital is always maintained.

## Appendix B: Equation Glossary

Throughout the specification we use numerous equations to calculate various Loan properties. This consolidated reference groups related formulas by financial concept.

**All time values are expressed in seconds unless otherwise noted.**

### 1. Interest Rate Conversions

All interest rate calculations convert annual rates to period-specific rates.

#### 1.1 Periodic Rate (Regular Payments)

$$
periodicRate = \frac{interestRate \times paymentInterval}{secondsPerYear} \quad \text{(1)}
$$

**Where:**

- `periodicRate` = Interest rate for one payment period
- `interestRate` = Annual interest rate (from `Loan.InterestRate`)
- `paymentInterval` = `Loan.PaymentInterval` (seconds between payments)
- `secondsPerYear` = 31,536,000 (365 × 24 × 60 × 60)

#### 1.2 Late Periodic Rate (Penalty Interest)

$$
latePeriodicRate = \frac{lateInterestRate \times secondsOverdue}{secondsPerYear} \quad \text{(2)}
$$

$$
secondsOverdue = lastLedgerCloseTime - Loan.NextPaymentDueDate \quad \text{(3)}
$$

**Where:**

- `latePeriodicRate` = Penalty interest rate for overdue period
- `lateInterestRate` = `Loan.LateInterestRate` (annual penalty rate)
- `secondsOverdue` = Duration payment is late (in seconds)

#### 1.3 Time Since Last Payment

$$
secondsSinceLastPayment = lastLedgerCloseTime - \max(Loan.PreviousPaymentDueDate, Loan.StartDate) \quad \text{(4)}
$$

**Usage:** Calculates the time elapsed since the last payment was due (or since loan origination, whichever is later). Used in early full payment calculations ([Section 6.1](#61-total-due-components)).

**Why `max()`?**

- For the first payment period, `PreviousPaymentDueDate = 0` (undefined)
- Taking `max(0, StartDate)` ensures we use `StartDate` for the first calculation
- For subsequent payments, `PreviousPaymentDueDate > StartDate`, so it's used instead

### 2. Standard Amortization

These formulas calculate the regular payment schedule and breakdown.

#### 2.1 Periodic Payment Amount

$$
raisedRate = (1 + periodicRate)^{paymentsRemaining} \quad \text{(5)}
$$

$$
factor = \frac{periodicRate \times raisedRate}{raisedRate - 1} \quad \text{(6)}
$$

$$
periodicPayment = PrincipalOutstanding \times factor \quad \text{(7)}
$$

**Note**: The calculation is split into `raisedRate` and `factor` for numerical stability and to enable the reverse calculation in [Section 2.3](#23-reverse-calculation-principal-from-payment).

**Special Cases:**

- **Final Payment:** When `paymentsRemaining = 1`, or `TotalValueOutstanding` is not greater than the periodic payment rounded up to `Loan.LoanScale`, the payment is the whole remaining principal, interest and management fee.
- **Zero Interest:** When `periodicRate = 0`, simplify to `periodicPayment = PrincipalOutstanding / paymentsRemaining`

#### 2.2 Payment Breakdown

From the periodic payment, derive the principal and interest portions:

$$
interest = PrincipalOutstanding \times periodicRate \quad \text{(8)}
$$

$$
principal = periodicPayment - interest \quad \text{(9)}
$$

**Note:** For zero-interest loans, `principal = PrincipalOutstanding / paymentsRemaining` and `interest = 0`.

#### 2.3 Reverse Calculation: Principal from Payment

Used in every periodic, full and overpayment computation to find the theoretical principal:

$$
PrincipalOutstanding = \frac{periodicPayment}{factor} \quad \text{(10)}
$$

**Where:**

- `factor` is defined by formula (6)

**Usage:** This inverse formula is used in the pseudo-code to calculate the "true" principal outstanding before applying rounding adjustments. See [Appendix C.3](#c3-pseudo-code) `principal_outstanding_from_periodic()` function.

**Special Cases:**

- **Zero Interest:** When `periodicRate = 0`, simplify to:
  $$PrincipalOutstanding = periodicPayment \times paymentsRemaining \quad \text{(11)}$$

### 3. Management Fee Calculations

The Loan Broker charges a management fee as a percentage of the interest earned. This fee is calculated differently depending on the payment scenario.

#### 3.1 Regular Payment Management Fee

For standard periodic payments:

$$
managementFee = interest \times managementFeeRate \quad \text{(12)}
$$

**Where:**

- `interest` = Interest portion of a payment (from formula 8)
- `managementFeeRate` = `LoanBroker.ManagementFeeRate`

#### 3.2 Late Payment Management Fee

For late payments, the management fee applies to the penalty interest:

$$
managementFee_{late} = latePaymentInterest_{gross} \times managementFeeRate \quad \text{(13)}
$$

**Where:**

- $latePaymentInterest_{gross}$ = Gross late payment interest (from formula 16)
- `managementFeeRate` = `LoanBroker.ManagementFeeRate`

#### 3.3 Overpayment Management Fee

For overpayments, the management fee applies to the interest charged on the overpayment amount:

$$
managementFee_{overpayment} = overpaymentInterest_{gross} \times managementFeeRate \quad \text{(14)}
$$

**Where:**

- $overpaymentInterest_{gross}$ = Gross overpayment interest (from formula 20)
- `managementFeeRate` = `LoanBroker.ManagementFeeRate`

**Note:** In all cases, the management fee is deducted from the gross interest before calculating the net interest that accrues to the vault.

### 4. Late Payment

A late payment adds penalty charges to the standard periodic payment.

#### 4.1 Late Payment Components

$$
totalDue = periodicDue + loanServiceFee + latePaymentFee + latePaymentInterest_{gross} \quad \text{(15)}
$$

**Where:**

$$
latePaymentInterest_{gross} = PrincipalOutstanding \times latePeriodicRate \quad \text{(16)}
$$

$$
latePaymentInterest_{net} = latePaymentInterest_{gross} - managementFee_{late} \quad \text{(17)}
$$

- `periodicDue` is the principal, interest and management fee of the periodic payment, as `compute_payment_due` in [Appendix C.3](#c3-pseudo-code) returns them
- `latePeriodicRate` is defined by formula (2)
- $managementFee_{late}$ is defined by formula (13)
- $latePaymentInterest_{gross}$ is rounded to nearest at `Loan.LoanScale`, and $managementFee_{late}$ is rounded down at `Loan.LoanScale`

#### 4.2 Value Impact

$$
valueChange = latePaymentInterest_{net} \quad \text{(18)}
$$

**Note:**

- `valueChange > 0` (always positive for late payments)
- Not reflected in `Loan.TotalValueOutstanding` (unanticipated value increase)
- Added to `Vault.AssetsTotal`. `LoanBroker.DebtTotal` decreases by `principalPaid + interestPaid - valueChange`, so the late interest does not change `LoanBroker.DebtTotal`

### 5. Overpayment Processing

An overpayment is an early repayment of principal. `OverpaymentInterestRate` and `OverpaymentFee` are prepayment penalties that compensate the lender for foregone interest. They are deducted from the overpayment amount, and the remainder reduces principal and triggers re-amortization (formulas 19-23). If the principal portion is zero after rounding to the loan's precision, the overpayment is skipped: it is not applied and the borrower is not charged for it. This usually happens when `OverpaymentInterestRate + OverpaymentFee` is 100% (`100000`) or more, and can also happen for small overpayments. Each part is rounded on its own, so a small overpayment can still have a positive principal portion.

After re-amortization, the new Loan state must pass the same validity guards as a new Loan (`LoanSet` [failure conditions](#3852-protocol-level-failures) 15-18), evaluated on the new rounded state with `Loan.PaymentRemaining` as the number of payments:

1. If interest is still outstanding (`newTotalValueOutstanding != newPrincipalOutstanding`), the new total value must exceed the new principal. Unlike `LoanSet` check 15, which expects interest whenever `InterestRate` is non-zero, a Loan whose interest has already been paid off is not required to have interest.
2. The principal part of the first re-amortized payment must be greater than zero (`LoanSet` check 16).
3. The new periodic payment, rounded up to `Loan.LoanScale`, must not be zero (`LoanSet` check 17).
4. The new total value divided by the rounded periodic payment, rounded up, must equal `Loan.PaymentRemaining` (`LoanSet` check 18).

The new periodic payment and total value must also be positive, and the new management fee must not be negative. The overpayment is also ignored if it would increase the Loan's interest due (`valueChange_{re-amortization} > 0`), or if the new rounded principal is not lower than the old one. If any of these fail, the overpayment is ignored: it is not applied, the borrower is not charged for it, and the transaction still succeeds with the periodic payments it made. These checks are not gated by an amendment.

#### 5.1 Overpayment Fees and Interest

$$
overpaymentAmount = \min(amount - totalPaid, TotalValueOutstanding) \quad \text{(19)}
$$

**Where:**

- `amount` = `LoanPay.Amount`, the maximum the borrower can be charged
- `totalPaid` = The sum charged for the periodic payments (principal, interest, management fee and service fee of each). It can be less than the rounded periodic payment times the number of payments.
- `TotalValueOutstanding` = `Loan.TotalValueOutstanding` after the periodic payments
- Formula applies only after all full periodic cycles are paid
- If `periodicPaymentsCovered = 0`, the payment is rejected as insufficient

$$
overpaymentInterest_{gross} = overpaymentAmount \times overpaymentInterestRate \quad \text{(20)}
$$

$$
overpaymentInterest_{net} = overpaymentInterest_{gross} - managementFee_{overpayment} \quad \text{(21)}
$$

$$
overpaymentFee = overpaymentAmount \times overpaymentFeeRate \quad \text{(22)}
$$

**Where:**

- $managementFee_{overpayment}$ is defined by formula (14)
- $overpaymentInterest_{gross}$ and `overpaymentFee` are rounded to nearest at `Loan.LoanScale`, and $managementFee_{overpayment}$ is rounded down at `Loan.LoanScale`

#### 5.2 Principal Reduction

$$
principalPortion = overpaymentAmount - overpaymentInterest_{net} - managementFee_{overpayment} - overpaymentFee \quad \text{(23)}
$$

**Where:**

- `overpaymentAmount` = The excess funds after all periodic payments are settled (formula 19)
- $overpaymentInterest_{net}$ = Net overpayment interest owed to the Vault (formula 21)
- $managementFee_{overpayment}$ = Management fee on the overpayment interest (formula 14)
- `overpaymentFee` = Prepayment penalty paid to the `LoanBroker`, as a rate of the overpayment amount (formula 22)

#### 5.3 Re-amortization Value Change

The pseudo-code in [Appendix C.3](#c3-pseudo-code) handles re-amortization by preserving historical rounding errors while applying the overpayment to reduce the principal. The process follows these logical steps:

**1. Calculate the "true" pre-overpayment state** (using formulas 10, 30-33):

The system first determines what the loan state should be based on pure mathematical formulas, without rounding:

```
truePrincipalOutstanding = periodicPayment / factor
trueTotalValue = periodicPayment × paymentsRemaining
trueInterest = trueTotalValue - truePrincipalOutstanding
trueManagementFee = trueInterest × managementFeeRate
trueInterest = trueInterest - trueManagementFee
```

**2. Capture the rounding discrepancy** for each component:

$$
errors = (PrincipalOutstanding, InterestOutstanding_{net}, ManagementFeeOutstanding)_{ledger} - (truePrincipalOutstanding, trueInterest, trueManagementFee) \quad \text{(24a)}
$$

These `errors` are the cumulative effect of rounding across all previous payments. They must be preserved to maintain numerical stability.

**3. Apply the overpayment:**

$$
newTruePrincipalOutstanding = \max(truePrincipalOutstanding - principalPortion, 0) \quad \text{(24b)}
$$

**4. Re-calculate with reduced principal** (using formulas 5-7, 30):

The system computes a new amortization schedule based on the reduced principal, and the new theoretical principal, interest and management fee from the new periodic payment:

```
newPeriodicPayment = compute_periodic_payment(newTruePrincipalOutstanding)
newTrueState = calculate_true_loan_state(paymentsRemaining) with newPeriodicPayment
```

**5. Preserve the rounding discrepancy:**

$$
newState = newTrueState + errors \quad \text{(24c)}
$$

Then round each part to `Loan.LoanScale` and limit it to the range from `0` to its old value: the principal is rounded up, `TotalValueOutstanding` (the new principal plus the new gross interest) is rounded up, and the management fee is rounded to nearest.

**6. Calculate the value change:**

$$
valueChange_{re-amortization} = (newTotalValueOutstanding - newPrincipalOutstanding - newManagementFeeOutstanding) - (oldTotalValue - oldPrincipalOutstanding - oldManagementFeeOutstanding) \quad \text{(24)}
$$

**Where:**

- `oldTotalValue`, `oldPrincipalOutstanding` and `oldManagementFeeOutstanding` = The `Loan` values before the overpayment
- `newTotalValueOutstanding`, `newPrincipalOutstanding` and `newManagementFeeOutstanding` = The rounded values from step 5

[XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md) changes how step 5 computes the new principal.

**Note on Formula Numbering**: Formulas 24a-24c represent intermediate calculation steps in the re-amortization process. The final result is formula (24). This sub-numbering preserves the sequential formula count while showing the logical flow.

**Why This Matters**: The `errors` ensure that historical rounding errors are preserved across re-amortization, maintaining numerical stability. Without this adjustment, repeated overpayments could cause the loan's on-ledger values to drift from their theoretical equivalents, potentially leaving small "dust" amounts at the end of the loan term.

**Note:** The `valueChange` from re-amortization is typically negative, as reducing principal early decreases future interest.

#### 5.4 Total Value Change from Overpayment

$$
valueChange_{total} = overpaymentInterest_{net} + valueChange_{re-amortization} \quad \text{(25)}
$$

**Where:**

- $overpaymentInterest_{net}$ from formula (21)
- $valueChange_{re-amortization}$ from formula (24)

**Note:** Typically `valueChange_{total} < 0` because the reduction in future interest from re-amortization outweighs the interest charged on the overpayment itself.

### 6. Early Full Repayment

Closes the loan before maturity with potential prepayment penalty.

#### 6.1 Total Due Components

$$
totalDue = PrincipalOutstanding + accruedInterest + prepaymentPenalty + ClosePaymentFee \quad \text{(26)}
$$

**Where:**

$$
accruedInterest = truePrincipalOutstanding \times periodicRate \times \frac{secondsSinceLastPayment}{paymentInterval} \quad \text{(27)}
$$

$$
prepaymentPenalty = truePrincipalOutstanding \times closeInterestRate \quad \text{(28)}
$$

- `truePrincipalOutstanding` is defined by formula (10)
- `periodicRate` is defined by formula (1)
- `secondsSinceLastPayment` is defined by formula (4). If `secondsSinceLastPayment` is not positive, or `periodicRate` is `0`, `accruedInterest = 0`.
- `accruedInterest + prepaymentPenalty` is rounded down to `Loan.LoanScale`, and the management fee on it is rounded down. `ClosePaymentFee` is rounded to nearest.

#### 6.2 Value Impact

$$
valueChange = fullInterest_{net} - InterestOutstanding_{net} \quad \text{(29)}
$$

**Where:**

- $fullInterest_{net}$ = `accruedInterest + prepaymentPenalty`, rounded down to `Loan.LoanScale`, minus its management fee
- $InterestOutstanding_{net}$ = `Loan.TotalValueOutstanding - Loan.PrincipalOutstanding - Loan.ManagementFeeOutstanding`

**Note:**

- Can be positive or negative depending on penalty size
- Negative if $fullInterest_{net} < InterestOutstanding_{net}$ (vault loses future interest)
- Positive if $fullInterest_{net} > InterestOutstanding_{net}$ (penalty exceeds forgiven interest)

### 7. Theoretical Loan Value

#### 7.1 Total Value Outstanding

$$
totalValueOutstanding = periodicPayment \times paymentsRemaining \quad \text{(30)}
$$

#### 7.2 Interest and Fee Breakdown

$$
totalInterestOutstanding_{gross} = totalValueOutstanding - PrincipalOutstanding \quad \text{(31)}
$$

$$
managementFeeOutstanding = totalInterestOutstanding_{gross} \times managementFeeRate \quad \text{(32)}
$$

$$
totalInterestOutstanding_{net} = totalInterestOutstanding_{gross} - managementFeeOutstanding \quad \text{(33)}
$$

### 8. First-Loss Capital (Default Coverage)

Applied when a loan defaults.

#### 8.1 Default Amounts

$$
DefaultAmount = PrincipalOutstanding + InterestOutstanding_{net} \quad \text{(34)}
$$

$$
DefaultCovered = \min(round_{up}(\min((DebtTotal \times CoverRateMinimum) \times CoverRateLiquidation, DefaultAmount), LoanScale), CoverAvailable) \quad \text{(35)}
$$

$$
Loss = DefaultAmount - DefaultCovered \quad \text{(36)}
$$

$$
FundsReturned = DefaultCovered \quad \text{(37)}
$$

**Where:**

- `PrincipalOutstanding` = Outstanding principal balance (`Loan.PrincipalOutstanding`)
- $InterestOutstanding_{net}$ = Remaining net interest excluding management fee (formula 33 applied to ledger values)
- `DebtTotal` = Total debt owed to vault (`LoanBroker.DebtTotal`)
- `CoverRateMinimum` = Required coverage percentage (`LoanBroker.CoverRateMinimum`)
- `CoverRateLiquidation` = Portion of minimum cover to liquidate (`LoanBroker.CoverRateLiquidation`)

**Process:**

1. Calculate coverage with formula (35). The products are rounded up, and the result is limited to `LoanBroker.CoverAvailable`.
2. Determine loss: `Loss = DefaultAmount - DefaultCovered` using formula (36)
3. Return covered amount to vault: `FundsReturned = DefaultCovered` using formula (37)
4. Decrease first-loss capital: `CoverAvailable -= DefaultCovered`

## Appendix C: LoanPay Implementation Reference

This appendix provides the complete payment processing logic and implementation pseudo-code for the `LoanPay` transaction.

The rippled implementation is authoritative for `LoanPay` behavior. The prose in this specification and the pseudo-code in this appendix describe that implementation. Where either disagrees with rippled, rippled's behavior applies and the specification is in error.

### C.1. Conceptual Loan Value

The value of a loan is based on the present value of its future payments. Conceptually, this can be understood through the standard amortization formulas.

The `periodicPayment` is the constant amount required to pay off the `principalOutstanding` over the `PaymentRemaining` intervals at the given `periodicRate`.

$$
periodicPayment = principalOutstanding \times \frac{periodicRate \times (1 + periodicRate)^{PaymentRemaining}}{(1 + periodicRate)^{PaymentRemaining} - 1}
$$

From this, the theoretical `totalValueOutstanding` is the sum of all remaining payments.

$$
\text{Theoretical } totalValueOutstanding = periodicPayment \times PaymentRemaining
$$

And the theoretical `totalInterestOutstanding` is the portion of that total value that is not principal.

$$
\text{Theoretical } totalInterestOutstanding = \text{Theoretical } totalValueOutstanding - principalOutstanding
$$

And the theoretical `managementFeeOutstanding` is the portion of the interest that is due to the loan broker.

$$
\text{Theoretical } managementFeeOutstanding = \text{Theoretical } totalInterestOutstanding \times managementFeeRate
$$

The true `totalInterestOutstanding` is then updated to reflect this.

$$
\text{Theoretical } totalInterestOutstanding = \text{Theoretical } totalInterestOutstanding - managementFeeOutstanding
$$

**Important Note**: These formulas describe the theoretical financial model. The actual values stored on the `Loan` ledger object (`TotalValueOutstanding`, `PrincipalOutstanding`, `ManagementFeeOutstanding`) are continuously adjusted during payment processing to account for asset-specific rounding rules. Therefore, implementations **must not** rely on these formulas to derive the live state of a loan. The stored ledger fields are the single source of truth.

### C.2. Payment Processing

A `LoanPay` transaction is processed according to a defined workflow that evaluates the payment's timing, amount, and any specified flags. This determines how the funds are applied to the loan's principal, interest, and associated fees.

**Source of Truth**: The formulas in this section describe the financial theory for a conceptual understanding. The [pseudo-code](#c3-pseudo-code) describes the implementation logic, which includes critical adjustments for rounding. Where the pseudo-code disagrees with rippled, rippled applies (see [Appendix C](#appendix-c-loanpay-implementation-reference)).

**Payment Rounding**: The `Loan.PeriodicPayment` field stores a high-precision value. However, payments must be made in the discrete, indivisible units of the loan's asset (e.g., XRP drops, whole MPTs, or the smallest unit of an IOU). Therefore, the borrower is expected to make a periodic payment that is rounded **up** to the asset's scale.

For example:

- If a loan is denominated in an asset that only supports whole numbers (like an MPT) and the calculated `Loan.PeriodicPayment` is `10.12345`, the borrower is expected to pay `11`.
- If a loan is denominated in a USD IOU with two decimal places of precision and the `Loan.PeriodicPayment` is `25.54321`, the borrower is expected to pay `25.55`.

The amount due for one period is the principal, interest and management fee that `compute_payment_due` returns, plus the service fee. For a payment that is not the final payment, this is at most the rounded-up periodic payment plus the service fee. The final payment charges all remaining balances, plus the service fee.

Each payment consists of four components:

- **Principal**: The portion that reduces the outstanding loan principle.
- **Interest**: The portion that covers the cost of borrowing for the period.
- **Fees**: The portion that covers any applicable `serviceFee`, `managementFee`, `latePaymentFee`, or other charges.
- **ValueChange**: The amount by which the payment changed the value of the Loan.

The system follows these steps to process a payment:

1.  **Timing Verification**: The transaction is first classified as either **On-time** or **Late** by comparing the ledger's close time to the `Loan.NextPaymentDueDate`.

2.  **Minimum Amount Validation**: The payment is checked against the minimum amount required for its timing classification. If the amount is insufficient, the transaction is rejected.
    - **Late Minimum**: `periodicPayment + serviceFee + latePaymentFee + lateInterest`
    - **On-time Minimum**: `periodicPayment + serviceFee`

3.  **Scenario Handling**: Based on the timing and transaction flags, the system proceeds with one of the following paths:
    - **A) Late Payment Processing**: If the payment is late, it must be for at least the amount calculated by the [late payment formula](#c22-late-payment).
      - **Constraint**: Overpayments are not permitted on late payments. Any amount beyond the exact total due is not charged.

    - **B) On-Time Payment Processing**: If the payment is on-time, the system checks for special repayment scenarios before handling standard periodic payments.
      - **i. Full Early Repayment**: If the `tfLoanFullPayment` flag is set, the loan is closed by the [full payment formula](#c24-early-full-repayment). The transaction fails with `tecKILLED` if only one payment remains, and with `tecINSUFFICIENT_PAYMENT` if the amount does not cover the full payment. It does not fall back to periodic payments. A full payment on a late Loan fails with `tecEXPIRED`, because `tfLoanFullPayment` and `tfLoanLatePayment` cannot both be set.
      - **ii. Sequential Periodic Payments**: If it is not a full repayment, the system applies the funds to as many complete periodic payment cycles as possible. A single cycle consists of the `periodicPayment` plus the `serviceFee`.
      - **iii. Overpayment Application**: After all possible full periodic cycles are paid, any remaining amount is treated as an overpayment and applied to the principal.
        - **Constraint**: This step only occurs for on-time payments and requires two flags to be set: `lsfLoanOverpayment` on the `Loan` object and `tfLoanOverpayment` on the `LoanPay` transaction. If `tfLoanOverpayment` is not set, the excess is not charged. If `tfLoanOverpayment` is set and the Loan does not have `lsfLoanOverpayment`, the transaction fails (§3.11.4.2 check 3).

**Note on `Amount` and Excess Funds**: `LoanPay.Amount` is the maximum the protocol can charge the borrower, for every `LoanPay`, not only overpayments. The borrower is charged only the amount applied to the loan. Funds that are not applied are not taken, and the transaction still returns `tesSUCCESS`. This covers excess sent without `tfLoanOverpayment`, an overpayment on a late payment, an overpayment whose principal portion is zero, and an overpayment whose re-amortized Loan would fail the [validity check](#5-overpayment-processing). In the last case the overpayment is ignored, the transaction returns `tesSUCCESS`, and only the periodic payments are charged. A typical example is an overpayment that would retire all remaining principal while a payment is still scheduled: the re-amortized periodic payment is zero, so the guards fail. A larger `Amount` can therefore result in less being applied to the Loan than a smaller one. Use the transaction metadata, not `Amount`, to determine the amount actually paid.

**The `valueChange` Concept**

The `valueChange` is a critical accounting mechanism that represents the change in the _total future interest_ the vault expects to earn from the loan. It is triggered by events that alter the original amortization schedule.

- **Late Payment**: Adds new penalty interest, so `valueChange` is positive.
- **Overpayment**: Overpayment reduces principal and the future interest, so `valueChange` is usually negative. It can be positive if the overpayment interest is larger than the interest that re-amortization removes.
- **Early Full Payment**: The `valueChange` for an early repayment can be either positive or negative, depending on the size of the early full payment configuration.

The `valueChange` is net of the management fee and goes to the Vault. The Loan Broker's management fee is paid separately, in `feePaid`.

#### C.2.1. Regular Payment

For a standard, on-time payment, the total amount due from the borrower is the sum of the calculated periodic payment and applicable service fee.

$$
totalDue = periodicPayment + loanServiceFee
$$

The `periodicPayment` is calculated using the standard amortization formula, which ensures a constant payment amount over the life of the loan. This payment covers both the interest accrued for the period and a portion of the principal.

$$
periodicPayment = principalOutstanding \times \frac{periodicRate \times (1 + periodicRate)^{PaymentRemaining}}{(1 + periodicRate)^{PaymentRemaining} - 1}
$$

The `periodicRate` is the interest rate applied for each payment interval, derived from the annual rate:

$$
periodicRate = \frac{interestRate \times paymentInterval}{365 \times 24 \times 60 \times 60}
$$

From the calculated `periodicPayment`, the specific `interest` and `principal` portions for that period can be derived as follows:

$$
interest = principalOutstanding \times periodicRate
$$

$$
principal = periodicPayment - interest
$$

**Special Handling for the Final Payment**

When only a single payment remains (`PaymentRemaining = 1`), or when `TotalValueOutstanding` is not greater than the periodic payment rounded up to `Loan.LoanScale`, the standard amortization formula is overridden. Instead, the final `periodicPayment` is set to the exact `TotalValueOutstanding` (which is the sum of the remaining `principalOutstanding`, `interestOutstanding`, and `managementFeeOutstanding`).

This crucial adjustment prevents "residual dust", small leftover amounts caused by the cumulative effect of rounding individual payments over the loan's term (e.g., truncating fractions for XRP drops or MPTs). Without this override, the final formula-calculated payment might not perfectly match the remaining balance, making it impossible to fully clear the debt.

Formally:

```
If PaymentRemaining > 1 and TotalValueOutstanding > roundUp(PeriodicPayment):
  periodicPayment = result from amortization formula (rounded per asset rules)
Otherwise:
  periodicPayment = TotalValueOutstanding (the sum of all remaining balances)
```

Example (integer-only MPT, illustrative): a Loan has `TotalValueOutstanding` = 11 MPT, 6 payments remaining and zero interest. The periodic payment is 1.8 MPT and the rounded periodic payment is 2 MPT. The payments charge 1, 2, 2, 2, 2 and 2 MPT, because each charge is the difference between the outstanding balance and the rounded target balance. The 6th payment is the final payment and charges the remaining 2 MPT, which clears the Loan.

`LoanSet` rejects a Loan whose rounded periodic payment cannot complete the Loan in exactly `PaymentTotal` payments (check 18 of [§3.8.5.2](#3852-protocol-level-failures)). For example, a total value of 11 MPT over 10 payments needs 2 MPT per payment, which completes the Loan in 6 payments, so `LoanSet` fails with `tecPRECISION_LOSS`.

Therefore, implementations must detect the single remaining payment case and substitute the outstanding value to guarantee full extinguishment of the debt.

#### C.2.2. Late Payment

When a Borrower makes a payment after `NextPaymentDueDate`, they must pay the standard `periodicPayment` plus a nominal `latePaymentFee` and additional penalty interest (`latePaymentInterest`) for the overdue period.

The total amount due is calculated as:

$$
totalDue = periodicPayment + loanServiceFee + latePaymentFee + latePaymentInterest
$$

The penalty interest is calculated based on the number of seconds the payment is overdue:

$$
secondsOverdue = lastLedgerCloseTime - Loan.NextPaymentDueDate
$$

$$
latePeriodicRate = \frac{lateInterestRate \times secondsOverdue}{365 \times 24 \times 60 \times 60}
$$

$$
latePaymentInterest_{gross} = principalOutstanding \times latePeriodicRate
$$

A portion of this gross late interest is allocated to the Loan Broker as a management fee. The remaining net interest increases the total value of the loan.

$$
managementFee_{late} = latePaymentInterest_{gross} \times managementFeeRate
$$

The change in the total loan value is equal to the late payment interest, excluding any fees.

$$
valueChange = latePaymentInterest_{gross} - managementFee_{late}
$$

This `valueChange` represents the net increase in the loan's value, which must be reflected in `Vault.AssetsTotal`. However, this value change is not reflected in `Loan.TotalValueOutstanding` and `LoanBroker.DebtTotal` fields. It is an unanticipated increase in value. Note that `valueChange > 0` for late payments.

#### C.2.3. Loan Overpayment

An overpayment occurs when an on-time payment exceeds the amount required for one or more periodic payments. The excess amount is used to pay down the principal early, which reduces the total future interest owed. This process involves two key calculations: charging fees on the overpayment itself and re-amortizing the loan.

**1. Processing the Overpayment Amount**

First, fees and interest are calculated on the `overpaymentAmount` (the funds remaining after all full periodic payments are settled).

$$
overpaymentInterest_{gross} = overpaymentAmount \times overpaymentInterestRate
$$

A management fee is taken from this interest:

$$
managementFee_{overpayment} = overpaymentInterest_{gross} \times managementFeeRate
$$

$$
overpaymentInterest_{net} = overpaymentInterest_{gross} - managementFee_{overpayment}
$$

A prepayment penalty fee is also charged:

$$
overpaymentFee = overpaymentAmount \times overpaymentFee
$$

The portion of the overpayment that will be applied directly to the principal is:

$$
principalPortion = overpaymentAmount - overpaymentInterest_{net} - managementFee_{overpayment} - overpaymentFee
$$

If `principalPortion` is zero, the overpayment is skipped and the borrower is not charged for it (see [Overpayment Processing](#5-overpayment-processing)).

**2. Re-Amortizing the Loan and Calculating `valueChange`**

Applying the `principalPortion` to the loan reduces the `PrincipalOutstanding`, which in turn changes the amortization schedule and the total interest that will be paid over the remainder of the loan's term. This change in total future interest is the primary `valueChange`.

The system performs the following logical steps (as detailed in the `try_overpayment` [pseudo-code](#c3-pseudo-code)):

1.  The `principalPortion` is subtracted from the theoretical principal (formula 10) to get a `newPrincipalOutstanding`. [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md) does not change this step. It sets the principal of the new tracked state, after the rounding errors are added, to the exact principal.
2.  A `newPeriodicPayment` is calculated using the standard amortization formula based on the `newPrincipalOutstanding` and the `paymentsRemaining`.
3.  A `newTotalValueOutstanding` is calculated based on the `newPeriodicPayment` and `paymentsRemaining`.
4.  The `valueChange` is the difference between the old and new total future interest, adjusted for any existing rounding discrepancies to ensure numerical stability.

The total change in the loan's value from an overpayment is the sum of the net interest charged on the overpayment and the value change from re-amortization.

$$
valueChange = overpaymentInterest_{net} + valueChange_{re-amortization}
$$

**3. Validity Check**

After re-amortization, the new Loan state must pass the same validity guards as a new Loan (`LoanSet` failure conditions 15-18; see [Overpayment Processing](#5-overpayment-processing)), evaluated on the new rounded state with `Loan.PaymentRemaining` as the number of payments:

1. If interest is still outstanding (`newTotalValueOutstanding != newPrincipalOutstanding`), the new total value must exceed the new principal. Unlike `LoanSet` check 15, which expects interest whenever `InterestRate` is non-zero, a Loan whose interest has already been paid off is not required to have interest.
2. The principal part of the first re-amortized payment must be greater than zero (`LoanSet` check 16).
3. The new periodic payment, rounded up to `Loan.LoanScale`, must not be zero (`LoanSet` check 17).
4. The new total value divided by the rounded periodic payment, rounded up, must equal `Loan.PaymentRemaining` (`LoanSet` check 18).

The new periodic payment and total value must also be positive, and the new management fee must not be negative. The overpayment is also ignored if it would increase the Loan's interest due (`valueChange_{re-amortization} > 0`), or if the new rounded principal is not lower than the old one. If any of these fail, the overpayment is ignored: it is not applied, the borrower is not charged for it, and the transaction still succeeds with the periodic payments it made. These checks are not gated by an amendment.

Note, that an overpayment typically decreases the overall value of the loan, as the reduction in future interest from re-amortization outweighs interest charged on the overpayment amount itself. However, it is possible for an overpayment to increase the value, if the overpayment interest portion is greater than the value change caused by re-amortization.

#### C.2.4. Early Full Repayment

A Borrower can close a Loan early by submitting the total amount needed to do so. This amount is the sum of the outstanding principal, any interest accrued since the last payment, a prepayment penalty, and a fixed prepayment fee.

$$
totalDue = principalOutstanding + accruedInterest + prepaymentPenalty + ClosePaymentFee
$$

The interest accrued since the last payment is calculated pro-rata:

$$
secondsSinceLastPayment = lastLedgerCloseTime - max(Loan.PreviousPaymentDueDate, Loan.startDate)
$$

$$
accruedInterest = truePrincipalOutstanding \times periodicRate \times \frac{secondsSinceLastPayment}{paymentInterval}
$$

where `truePrincipalOutstanding` is formula (10). If `secondsSinceLastPayment` is not positive, `accruedInterest = 0`.

The Lender may also charge a prepayment penalty, calculated as a percentage of the outstanding principal:

$$
prepaymentPenalty = truePrincipalOutstanding \times closeInterestRate
$$

Because the borrower is not paying all of the originally scheduled future interest, the total value of the loan asset changes. This `valueChange` is the difference between the interest and penalties the vault _will receive_ versus the interest it _expected_ to receive.

The total interest and penalties collected are `accruedInterest + prepaymentPenalty`, rounded down to `Loan.LoanScale`, minus the management fee on it (rounded down): `fullInterest_net`. The total interest that was expected is `interestOutstanding = Loan.TotalValueOutstanding - Loan.PrincipalOutstanding - Loan.ManagementFeeOutstanding`.

Therefore, the change in the loan's value is calculated as:

$$
valueChange = fullInterest_{net} - interestOutstanding
$$

The `valueChange` for an early repayment can be either positive or negative, depending on the size of the `prepaymentPenalty` relative to the `interestOutstanding`.

- If `fullInterest_net < interestOutstanding`, the `valueChange` will be negative, reflecting a decrease in the total value of the loan asset because the vault receives less interest than originally scheduled.
- If `fullInterest_net > interestOutstanding`, the `valueChange` will be positive. This can occur if the lender imposes a significant prepayment penalty that exceeds the forgiven future interest.

This change in value must be reflected in `Vault.AssetsTotal` and `LoanBroker.DebtTotal`, accounting for the corresponding change in the `managementFee`.

### C.3. Pseudo-code

The following is the pseudo-code for handling a Loan payment transaction.

```
function get_periodic_rate() -> (periodicRate):
  # Convert annual rate to rate per payment interval
  let SECONDS_PER_YEAR = 365 * 24 * 60 * 60
  let periodicRate = (loan.interestRate * loan.paymentInterval) / SECONDS_PER_YEAR

  return periodicRate

function compute_periodic_payment(principalOutstanding) -> (periodicPayment):
    if principalOutstanding == 0 or loan.paymentsRemaining == 0:
        return 0

    let periodicRate = get_periodic_rate()
    if periodicRate == 0:
        return principalOutstanding / loan.paymentsRemaining

    let raisedRate = (1 + periodicRate)^loan.paymentsRemaining

    return principalOutstanding * (periodicRate * raisedRate) / (raisedRate - 1)

function compute_late_payment_interest(currentTime) -> (lateInterest, managementFee):
    let secondsOverdue = lastLedgerCloseTime() - loan.nextPaymentDueDate
    let latePeriodicRate = (loan.lateInterestRate * secondsOverdue) / (365 * 24 * 60 * 60)
    let latePaymentInterest = (loan.principalOutstanding * latePeriodicRate).round(loan.loanScale, HALF_EVEN)

    let fee = (latePaymentInterest * loan.loanbroker.managementFeeRate).round(loan.loanScale, DOWN)

    return (latePaymentInterest - fee, fee)

function compute_full_payment(currentTime) -> (principal, interest, fee):
    let truePrincipalOutstanding = principal_outstanding_from_periodic(loan.paymentsRemaining)
    let periodicRate = get_periodic_rate()
    let secondsSinceLastPayment = lastLedgerCloseTime() - max(loan.PreviousPaymentDueDate, loan.startDate)

    let accruedInterest = 0
    if secondsSinceLastPayment > 0:
        accruedInterest = truePrincipalOutstanding * periodicRate * (secondsSinceLastPayment / loan.paymentInterval)
    let prepaymentPenalty = truePrincipalOutstanding * loan.closeInterestRate
    let interest = (accruedInterest + prepaymentPenalty).round(loan.loanScale, DOWN)

    let managementFee = (interest * loan.loanbroker.managementFeeRate).round(loan.loanScale, DOWN)
    interest = interest - managementFee

    return (loan.principalOutstanding, interest, managementFee)

function principal_outstanding_from_periodic(paymentsRemaining) -> (principalOutstanding):
    # Given the outstanding principal we can calculate the periodic payment
    # Equally, given the periodic payment we can calculate the principal outstanding at the current time
    let periodicRate = get_periodic_rate()

    # If the loan is zero-interest, the outstanding principal is simply periodicPayment * paymentsRemaining
    if periodicRate == 0:
        return loan.periodicPayment * paymentsRemaining

    let raisedRate = (1 + periodicRate)^paymentsRemaining
    let factor = (periodicRate * raisedRate) / (raisedRate - 1)

    return loan.periodicPayment / factor

# This function calculates what the loan state should be given the periodic payment and remaining payments
function calculate_true_loan_state(paymentsRemaining) -> (principalOutstanding, interestOutstanding, managementFeeOutstanding):
    let truePrincipalOutstanding = principal_outstanding_from_periodic(paymentsRemaining)
    let trueInterestOutstanding = (loan.periodicPayment * paymentsRemaining) - truePrincipalOutstanding
    let trueManagementFeeOutstanding = (trueInterestOutstanding * loan.loanbroker.managementFeeRate)

    # Exclude the management fee from the interest rate
    trueInterestOutstanding = trueInterestOutstanding - trueManagementFeeOutstanding

    return (truePrincipalOutstanding, trueInterestOutstanding, trueManagementFeeOutstanding)

# Conceptual only (formulas 8 and 9). The payment functions below do not call it.
function calculate_payment_breakdown(principalOutstanding) -> (principal, interest):
    let periodicRate = get_periodic_rate()

    if periodicRate == 0:
        return (principalOutstanding / paymentsRemaining, 0)

    let interest = principalOutstanding * periodicRate
    let principal = loan.periodicPayment - interest

    return (principal, interest)

function compute_payment_due(roundedPeriodicPayment) -> (principal, interest, managementFee):
    let loanInterestOutstanding = loan.totalValueOutstanding - loan.principalOutstanding - loan.managementFeeOutstanding

    # If this is the final payment, or the remaining value fits in one payment, settle any outstanding amounts
    if loan.paymentsRemaining == 1 or loan.totalValueOutstanding <= roundedPeriodicPayment:
        return (loan.principalOutstanding, loanInterestOutstanding, loan.managementFeeOutstanding)

    # Determine the true state of the loan after this payment, excluding rounding errors.
    # This calculation gives where the loan state is meant to be.
    let (
      truePrincipalOutstanding,
      trueInterestOutstanding,
      trueManagementFeeOutstanding
    ) = calculate_true_loan_state(loan.paymentsRemaining - 1)
    let trueValueOutstanding = loan.periodicPayment * (loan.paymentsRemaining - 1)

    # Round the target state to the loan scale.
    # LendingProtocol (parent): every component is rounded to nearest (HALF_EVEN).
    # fixCleanup3_2_0 changes the rounding of the principal and interest; see XLS-66.2.
    let targetValue = trueValueOutstanding.round(loan.loanScale, HALF_EVEN)
    let targetPrincipal = truePrincipalOutstanding.round(loan.loanScale, HALF_EVEN)
    let targetInterest = trueInterestOutstanding.round(loan.loanScale, HALF_EVEN)
    let targetManagementFee = trueManagementFeeOutstanding.round(loan.loanScale, HALF_EVEN)

    # The payment components are the difference between the current state and the target state.
    # Rounding can make a difference negative; such a difference is set to zero.
    let principal = max(0, loan.principalOutstanding - targetPrincipal)
    let interest = max(0, loanInterestOutstanding - targetInterest)
    let managementFee = max(0, loan.managementFeeOutstanding - targetManagementFee)

    # Cap each component at its outstanding amount and at the part of the periodic payment that is left.
    principal = min(principal, loan.principalOutstanding)
    interest = min(interest, max(0, roundedPeriodicPayment - principal), loanInterestOutstanding)
    managementFee = min(managementFee, roundedPeriodicPayment - (principal + interest), loan.managementFeeOutstanding)

    # --- Final Safety Check ---
    # If the sum of the components exceeds the periodic payment, reduce the components,
    # first the interest, then the management fee, then the principal.
    let excess = (principal + interest + managementFee) - roundedPeriodicPayment

    if excess > 0:
        let part = min(interest, excess)
        interest = interest - part
        excess = excess - part

    if excess > 0:
        let part = min(managementFee, excess)
        managementFee = managementFee - part
        excess = excess - part

    if excess > 0:
        let part = min(principal, excess)
        principal = principal - part
        excess = excess - part

    return (principal, interest, managementFee)

function loan_guards_pass(properties, principal, expectInterest, paymentTotal) -> bool:
    # properties = { periodicPayment, loanState, loanScale, firstPaymentPrincipal }
    # firstPaymentPrincipal is the unrounded principal part of the first payment:
    #   theoretical principal with paymentTotal payments left
    #   minus theoretical principal with paymentTotal - 1 payments left,
    #   both computed from properties.periodicPayment.
    let totalInterest = properties.loanState.valueOutstanding - principal

    # Guard 1: a loan that expects interest must have some interest
    if expectInterest and totalInterest <= 0:
        return false
    # Guard 1a: a loan that expects no interest must have none
    if not expectInterest and totalInterest > 0:
        return false

    # Guard 2: the first payment must pay some principal
    if properties.firstPaymentPrincipal <= 0:
        return false

    # Guard 3: the periodic payment must not round to zero
    let roundedPayment = properties.periodicPayment.round(properties.loanScale, UP)
    if roundedPayment == 0:
        return false

    # Guard 4: the rounded payment must complete the loan in exactly paymentTotal payments
    if ceil(properties.loanState.valueOutstanding / roundedPayment) != paymentTotal:
        return false

    return true

function try_overpayment(overpaymentComponents) -> (paymentParts, newLoanProperties) or error:
    # Loan state is composed of three tracked variables:
    #   - valueOutstanding (total amount owed)
    #   - principalOutstanding (original borrowed amount still owed)
    #   - managementFeeOutstanding (fee owed to broker)
    # Interest is derived: interestOutstanding = valueOutstanding - principalOutstanding - managementFeeOutstanding

    # Calculate the theoretical (full precision) loan state before the overpayment.
    let theoreticalState = compute_theoretical_loan_state(
        loan.periodicPayment,
        loan.periodicRate,
        loan.paymentsRemaining,
        loan.loanbroker.managementFeeRate
    )
    # theoreticalState contains: { valueOutstanding, principalOutstanding, managementFeeOutstanding }
    # theoreticalState.interestOutstanding() = valueOutstanding - principalOutstanding - managementFeeOutstanding

    # Calculate accumulated rounding errors. These need to be preserved across the
    # re-amortization to maintain consistency with the loan's payment history.
    # Without preserving these errors, the loan could end up with a different total
    # value than what the borrower has actually paid.
    # Errors are tracked for principal, interest (derived), and management fee.
    let theoreticalInterest = theoreticalState.valueOutstanding - theoreticalState.principalOutstanding - theoreticalState.managementFeeOutstanding
    let loanInterest = loan.valueOutstanding - loan.principalOutstanding - loan.managementFeeOutstanding
    let errors = {
        principalOutstanding: loan.principalOutstanding - theoreticalState.principalOutstanding,
        interestOutstanding: loanInterest - theoreticalInterest,
        managementFeeOutstanding: loan.managementFeeOutstanding - theoreticalState.managementFeeOutstanding
    }

    # Compute the new principal by applying the overpayment to the theoretical principal.
    # Use max with 0 to ensure we never go negative.
    let newTheoreticalPrincipal = max(
        theoreticalState.principalOutstanding - overpaymentComponents.trackedPrincipalDelta,
        0
    )

    # Compute new loan properties based on the reduced principal. This recalculates
    # the periodic payment, total value, and management fees for the remaining payment schedule.
    let newLoanProperties = compute_loan_properties(
        newTheoreticalPrincipal,
        loan.periodicRate,
        loan.paymentsRemaining,
        loan.loanbroker.managementFeeRate,
        loan.loanScale
    )

    # Calculate what the new loan state should be with the new periodic payment,
    # including preserved rounding errors.
    let newTheoreticalStateBase = compute_theoretical_loan_state(
        newLoanProperties.periodicPayment,
        loan.periodicRate,
        loan.paymentsRemaining,
        loan.loanbroker.managementFeeRate
    )
    # Add preserved rounding errors to each component (principal, interest, management fee)
    let newTheoreticalInterestBase = newTheoreticalStateBase.valueOutstanding - newTheoreticalStateBase.principalOutstanding - newTheoreticalStateBase.managementFeeOutstanding
    let newTheoreticalState = {
        principalOutstanding: newTheoreticalStateBase.principalOutstanding + errors.principalOutstanding,
        interestOutstanding: newTheoreticalInterestBase + errors.interestOutstanding,
        managementFeeOutstanding: newTheoreticalStateBase.managementFeeOutstanding + errors.managementFeeOutstanding
    }
    # fixCleanup3_2_0 replaces the principal and management fee of newTheoreticalState; see XLS-66.2.

    # Update the loan state variables with the new values that include the preserved
    # rounding errors. This ensures the loan's tracked state remains consistent with
    # its payment history. Clamp values to valid ranges.
    let principalOutstanding = clamp(
        newTheoreticalState.principalOutstanding.round(loan.loanScale, UP),
        0,
        loan.principalOutstanding
    )
    # Use the interest error directly (already computed with errors)
    let totalValueOutstanding = clamp(
        (principalOutstanding + newTheoreticalState.interestOutstanding).round(loan.loanScale, UP),
        0,
        loan.valueOutstanding
    )
    let managementFeeOutstanding = clamp(
        newTheoreticalState.managementFeeOutstanding.round(loan.loanScale, HALF_EVEN),
        0,
        loan.managementFeeOutstanding
    )

    # Construct the new rounded state from the three tracked components
    let roundedNewState = {
        valueOutstanding: totalValueOutstanding,
        principalOutstanding: principalOutstanding,
        managementFeeOutstanding: managementFeeOutstanding
    }
    # Interest is derived: roundedNewState.interestOutstanding() = valueOutstanding - principalOutstanding - managementFeeOutstanding
    newLoanProperties.loanState = roundedNewState

    # Validity check: the re-amortized loan must still be a valid loan. These are the
    # LoanSet guards (LoanSet failure conditions 15-18), applied to the new state.
    # If any guard fails, the overpayment is ignored (the transaction is not failed).
    if not loan_guards_pass(
        newLoanProperties,
        roundedNewState.principalOutstanding,
        # Guard 1 expects interest only if interest is still outstanding
        expectInterest = (roundedNewState.valueOutstanding - roundedNewState.principalOutstanding) != 0,
        paymentTotal = loan.paymentsRemaining
    ):
        return error

    # Defensive check on the computed properties
    if newLoanProperties.periodicPayment <= 0 or roundedNewState.valueOutstanding <= 0 or roundedNewState.managementFeeOutstanding < 0:
        return error

    # Calculate deltas between old and new state for each tracked component
    let deltas = {
        principal: loan.principalOutstanding - roundedNewState.principalOutstanding,
    }
    # Derive interest delta from the state components
    let oldInterest = loan.valueOutstanding - loan.principalOutstanding - loan.managementFeeOutstanding
    let newInterest = roundedNewState.valueOutstanding - roundedNewState.principalOutstanding - roundedNewState.managementFeeOutstanding
    deltas.interest = oldInterest - newInterest

    # Calculate value change as the negative of interest delta.
    # A principal overpayment should never increase the loan's value.
    let valueChange = -deltas.interest
    if valueChange > 0:
        # Principal overpayment would increase the value of the loan, ignore the overpayment
        return error

    # The principal must decrease. If rounding leaves it unchanged, skip the
    # overpayment so the borrower is not charged penalties for nothing.
    # rippled checks this after try_overpayment returns, in doOverpayment.
    if roundedNewState.principalOutstanding >= loan.principalOutstanding:
        return error

    # Return the payment parts and new loan properties
    return (
        {
            principalPaid: deltas.principal,
            interestPaid: overpaymentComponents.untrackedInterest,
            valueChange: valueChange + overpaymentComponents.untrackedInterest,
            feePaid: overpaymentComponents.untrackedManagementFee + overpaymentComponents.trackedManagementFeeDelta
        },
        newLoanProperties
    )

function is_payment_late(currentTime):
    # fixCleanup3_4_0: Exclusive (currentTime > due). Otherwise Inclusive (currentTime >= due).
    if is_enabled(fixCleanup3_4_0):
        return currentTime > loan.nextPaymentDueDate
    return currentTime >= loan.nextPaymentDueDate

function make_payment(amount, currentTime) -> (principalPaid, interestPaid, valueChange, feePaid):
    if loan.paymentsRemaining == 0 || loan.principalOutstanding == 0:
        return "loan complete" error   # tecKILLED

    if loan.nextPaymentDueDate == 0:
        return "next payment due date not set" error   # tecINTERNAL

    if is_payment_late(currentTime) and not is_set(tfLoanLatePayment):
        return "loan payment is late" error   # tecEXPIRED

    if not is_payment_late(currentTime) and is_set(tfLoanLatePayment):
        return "loan payment is not late" error   # tecTOO_SOON

    # ======== STEP 1: Process Late Payment ======== #
    if is_payment_late(currentTime) and is_set(tfLoanLatePayment):
        let (principal, interest, managementFee) = compute_payment_due(loan.periodicPayment.round(loan.loanScale, UP))
        let (lateInterest, lateManagementFee) = compute_late_payment_interest(currentTime)

        # totalDue for late payment is the sum of expected periodic payment, and the accrued late interest and charges
        let totalDue = (principal + interest + managementFee + loan.serviceFee) + (lateInterest + lateManagementFee + loan.latePaymentFee)

        # Insufficient funds
        if amount < totalDue:
            return "insufficient amount paid" error   # tecINSUFFICIENT_PAYMENT

        # Final payment: the last scheduled payment, or the remaining value fits in one payment (see compute_payment_due)
        let isFinal = loan.paymentsRemaining == 1 or loan.totalValueOutstanding <= loan.periodicPayment.round(loan.loanScale, UP)

        if isFinal:
            loan.paymentsRemaining = 0
            loan.PreviousPaymentDueDate = loan.nextPaymentDueDate
            loan.nextPaymentDueDate = 0
            loan.principalOutstanding = 0
            loan.managementFeeOutstanding = 0
            loan.totalValueOutstanding = 0
        else:
            loan.paymentsRemaining = loan.paymentsRemaining - 1
            loan.PreviousPaymentDueDate = loan.nextPaymentDueDate
            loan.nextPaymentDueDate = loan.nextPaymentDueDate + loan.paymentInterval
            loan.principalOutstanding = loan.principalOutstanding - principal
            loan.managementFeeOutstanding = loan.managementFeeOutstanding - managementFee

            # we do not adjust the total value by late interst or late managementFee as these were not included in the initial total value
            loan.totalValueOutstanding = loan.totalValueOutstanding - (principal + interest + managementFee)

        return (
            principal,                                                    # A late payment does not affect the principal portion due
            interest + lateInterest,                                      # A late payment incorporates both periodic interest and the late interest
            lateInterest,                                                 # The value of the loan increases by the lateInterest amount
            managementFee + lateManagementFee + loan.serviceFee + loan.latePaymentFee    # The total fee paid for a loan payment
        )
    # ======== STEP 2: Process Full Payment ======== #
    if is_set(tfLoanFullPayment):
        # A full payment must be made before the final scheduled payment
        if loan.paymentsRemaining <= 1:
            return "last payment cannot be a full payment" error   # tecKILLED

        let (fullPrincipal, fullInterest, fullManagementFee) = compute_full_payment(currentTime)
        let closePaymentFee = loan.closePaymentFee.round(loan.loanScale, HALF_EVEN)
        let fullPaymentAmount = fullPrincipal + fullInterest + fullManagementFee + closePaymentFee

        if amount < fullPaymentAmount:
            return "insufficient amount paid" error   # tecINSUFFICIENT_PAYMENT

        let totalInterestOutstanding = loan.totalValueOutstanding - loan.principalOutstanding - loan.managementFeeOutstanding
        let loanValueChange = fullInterest - totalInterestOutstanding

        loan.paymentsRemaining = 0
        loan.PreviousPaymentDueDate = loan.nextPaymentDueDate
        loan.nextPaymentDueDate = 0
        loan.principalOutstanding = 0
        loan.managementFeeOutstanding = 0
        loan.totalValueOutstanding = 0

        return (
            fullPrincipal,                      # Full payment repays the entire outstanding principal
            fullInterest,                       # Full payment repays any accrued interest since the last payment and additional full payment interest
            loanValueChange,                    # A full payment changes the total value of the loan
            fullManagementFee + closePaymentFee   # An early payment pays a specific closePaymentFee
        )

    # ======== STEP 3: Process Regular Payment(s) ======== #
    # Handle regular payments and overpayments
    let totalPaid = 0
    let (totalPrincipalPaid, totalInterestPaid, totalFeePaid) = (0, 0, 0)

    let numPayments = 0
    # At most 100 periodic payments are made in one transaction
    while totalPaid < amount && loan.paymentsRemaining > 0 && numPayments < 100:
        # calculate the payment principal, interest and fee
        let (principal, interest, managementFee) = compute_payment_due(loan.periodicPayment.round(loan.loanScale, UP))
        let paymentAmount = principal + interest + managementFee + loan.serviceFee

        # Check if we have enough funds for this payment
        if totalPaid + paymentAmount > amount:
            break

        # Apply the payment
        # Final payment: the last scheduled payment, or the remaining value fits in one payment (see compute_payment_due)
        let isFinal = loan.paymentsRemaining == 1 or loan.totalValueOutstanding <= loan.periodicPayment.round(loan.loanScale, UP)

        if isFinal:
            loan.PreviousPaymentDueDate = loan.nextPaymentDueDate
            loan.nextPaymentDueDate = 0
            loan.paymentsRemaining = 0
            loan.principalOutstanding = 0
            loan.managementFeeOutstanding = 0
            loan.totalValueOutstanding = 0
        else:
            loan.totalValueOutstanding = loan.totalValueOutstanding - (principal + interest + managementFee)
            loan.principalOutstanding = loan.principalOutstanding - principal
            loan.managementFeeOutstanding = loan.managementFeeOutstanding - managementFee
            loan.paymentsRemaining = loan.paymentsRemaining - 1

            loan.nextPaymentDueDate = loan.nextPaymentDueDate + loan.paymentInterval
            loan.PreviousPaymentDueDate = loan.nextPaymentDueDate - loan.paymentInterval

        totalPaid = totalPaid + paymentAmount
        numPayments = numPayments + 1
        totalPrincipalPaid = totalPrincipalPaid + principal
        totalInterestPaid = totalInterestPaid + interest
        totalFeePaid = totalFeePaid + managementFee + loan.serviceFee

    if numPayments == 0:
        return "insufficient amount paid" error   # tecINSUFFICIENT_PAYMENT

    # ======== STEP 4: Process Overpayment ======== #
    let loanValueChange = 0
    # Handle overpayment if there are remaining payments, the loan supports overpayments, and there are funds remaining
    # fixCleanup3_1_3 and fixCleanup3_2_0 round the amounts in this step; see XLS-66.1 and XLS-66.2.
    if loan.paymentsRemaining > 0 && is_set(loan.lsfLoanOverpayment) && is_set(tfLoanOverpayment) && totalPaid < amount && numPayments < 100:
        let overpaymentAmount = min(loan.totalValueOutstanding, amount - totalPaid)

        # ======== STEP 4.1: Determine Interest and Fee on Overpayment ======== #

        # overpayment amount is charged an interest that goes to the vault
        let overpaymentInterest = (overpaymentAmount * loan.overpaymentInterestRate).round(loan.loanScale, HALF_EVEN)
        # and a management fee that goes to the broker charged on the interest

        let overpaymentManagementFee = (overpaymentInterest * loan.loanbroker.managementFeeRate).round(loan.loanScale, DOWN)
        overpaymentInterest = overpaymentInterest - overpaymentManagementFee

        # there is a second overpayment fee that goes to the broker
        let overpaymentFee = (overpaymentAmount * loan.overpaymentFee).round(loan.loanScale, HALF_EVEN)

        let overpaymentPrincipal = overpaymentAmount - overpaymentInterest - overpaymentManagementFee - overpaymentFee

        # ======== STEP 4.2: Determine how the overpayment changes the value of the Loan ======== #
        # if the overpayment was not eaten by fees and interest, then apply it
        if overpaymentPrincipal > 0:
            # Build overpayment components for try_overpayment
            let overpaymentComponents = {
                trackedPrincipalDelta: overpaymentPrincipal,
                trackedManagementFeeDelta: overpaymentManagementFee,
                untrackedInterest: overpaymentInterest,
                untrackedManagementFee: overpaymentFee
            }

            # Try to apply the overpayment; returns error if it would cause invalid loan state
            let result = try_overpayment(overpaymentComponents)
            # If result is an error, the overpayment would cause an invalid loan state.
            # It is ignored, and only the periodic payments are applied.
            if result is not error:
                let (paymentParts, newLoanProperties) = result

                # Update loan properties with re-amortized values
                loan.periodicPayment = newLoanProperties.periodicPayment
                loan.roundedState = newLoanProperties.loanState

                # Adjust the total loanValueChange
                loanValueChange = loanValueChange + paymentParts.valueChange

                totalPaid = totalPaid + overpaymentAmount
                totalPrincipalPaid = totalPrincipalPaid + paymentParts.principalPaid
                totalInterestPaid = totalInterestPaid + paymentParts.interestPaid
                totalFeePaid = totalFeePaid + paymentParts.feePaid

    return (
        totalPrincipalPaid,     # This will include the periodicPayment principal and any overpayment
        totalInterestPaid,      # This will include the periodicPayment interest and any overpayment
        loanValueChange,        # Value change in loan total value by overpayment
        totalFeePaid            # The total fee
    )
```

## Appendix D: Changelog

- [XLS-66.1](./66.1-fix-cleanup-3_1_3/README.md): `fixCleanup3_1_3`: `LoanPay` fee cap, overpayment error code and amount truncation, and a `LoanBroker` cover invariant.
- [XLS-66.2](./66.2-fix-cleanup-3_2_0/README.md): `fixCleanup3_2_0`: first-loss capital precision, minimum cover rounding, cover withdrawal transferability, `LoanBrokerDelete` freeze check, and amortization rounding.
- [XLS-66.3](./66.3-fix-cleanup-3_3_0/README.md): `fixCleanup3_3_0`: freeze checks for first-loss capital deposits and withdrawals.
- [XLS-66.4](./66.4-lending-protocol-v1_1/README.md): `LendingProtocolV1_1` Lending changes: [66.4.1 Cash-Basis Loans](./66.4-lending-protocol-v1_1/66.4.1-cash-basis-loans.md), [66.4.2 Closed-Ended Loan Gates](./66.4-lending-protocol-v1_1/66.4.2-closed-ended-loan-gates.md), [66.4.3 Loan Invariants](./66.4-lending-protocol-v1_1/66.4.3-loan-invariants.md).
- [XLS-66.5](./66.5-fix-cleanup-3_4_0/README.md): `fixCleanup3_4_0`: stops early impairment and due-date rewrites on `LoanManage`, makes the payment due-date and default grace-period boundaries exclusive, and relaxes authorization, holding and freeze-invariant checks.
- [XLS-66.6](./66.6-fix-cleanup-3_5_0/README.md): `fixCleanup3_5_0`: range checks on value fields and the `LoanBrokerDelete` cover payout.
- [XLS-66.7](./66.7-lending-protocol-v1_2/README.md): `LendingProtocolV1_2` Lending changes: [66.7.1 Fixed-Precision Loans](./66.7-lending-protocol-v1_2/66.7.1-fixed-precision-loans.md), [66.7.2 Private Loan Broker](./66.7-lending-protocol-v1_2/66.7.2-private-loan-broker.md), [66.7.3 Lending Transactions in Batch](./66.7-lending-protocol-v1_2/66.7.3-lending-transactions-in-batch.md).
- [XLS-66.8](./66.8-cosign/README.md): `Cosign`: a `LoanSet` can be the proposed transaction of an XLS-103 `TransactionProposal`.
