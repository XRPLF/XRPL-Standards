<pre>
  xls: 75
  title: Permission Delegation
  description: Authorization delegation mechanism to enhance flexibility and usability of XRPL accounts
  implementation: https://github.com/XRPLF/rippled/pull/5354; https://github.com/XRPLF/rippled/pull/5825; https://github.com/XRPLF/rippled/pull/6126; https://github.com/XRPLF/rippled/pull/7640
  author: Mayukha Vadari <mvadari@ripple.com>, Yinyi Qian <yqian@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2024-08-21
  updated: 2026-12-15
</pre>

# Permission Delegation

## 1. Abstract

This proposal introduces an authorization delegation mechanism to enhance the flexibility and usability of XRPL accounts.

## 2. Motivation

Currently, critical issuer actions, such as authorizing trustlines, require direct control by the account's keys, hindering operational efficiency and complex use cases. By empowering account holders to selectively delegate specific permissions to other accounts, this proposal aims to enhance account usability without compromising security. This mechanism will unlock new possibilities for XRPL applications, such as multi-party workflows and advanced account management strategies.

This proposal is motivated by the need for account holders, especially issuers and businesses, to safely share day-to-day operational responsibilities, such as issuing tokens, managing trustlines, or authorizing counterparties, with employees, contractors, or external parties, without granting them full control of the account. By letting an account holder delegate narrowly scoped, granular, revocable permissions to other accounts, this mechanism enables separation of duties and better key-management practices while keeping the account holder in ultimate control of what can be delegated.

### 2.1. Basic Flow

Isaac, a token issuer, wants to set up his account to follow security best practices and separation of responsibilities. He wants some of his employees to have some sub-permissions on the account, and manage their own separate keys - Alice to manage token issuing and Bob to manage trustlines. He is also working with Kylie, a KYC provider, who he wants to be able to authorize trustlines but not have any other permissions (as she is an external party).

He can authorize:

- Alice's account for the `Payment` transaction permission.
- Bob's account for the `TrustSet` transaction permission.
- Kylie's account for the `TrustlineAuthorize` granular permission.

The full set of available permissions is listed in [XLS-74 §3.2](../XLS-0074-account-permissions/README.md#32-permissions).

### 2.2. Amendments

- `PermissionDelegationV1_1` (`featurePermissionDelegationV1_1`): the amendment for this feature. It adds the `Delegate` ledger entry, the `DelegateSet` transaction, and the `Delegate` common field. It replaces the earlier `PermissionDelegation` and `fixDelegateV1_1` amendments ([rippled #5825](https://github.com/XRPLF/rippled/pull/5825)). The rules in this document apply under `PermissionDelegationV1_1` unless they name a later amendment.
- `BatchV1_1`, as described in [XLS-75.1](./75.1-batch-v1_1/README.md):
  - a delegated inner transaction of a `Batch` is authorized by the `Delegate` in `BatchSigners` (unless the `Delegate` is the outer `Account`), and `Batch` itself is not delegable
- `Sponsor`, as described in [XLS-75.2](./75.2-sponsor/README.md):
  - a sponsor can carry the reserve of a `Delegate` object and can pay the fee of a delegated transaction; reserve sponsorship of a delegated transaction fails with `temINVALID`, and reserve sponsorship of a transaction type that cannot be reserve-sponsored fails with `temINVALID_FLAG`
- `fixCleanup3_4_0`, as described in [XLS-75.3](./75.3-fix-cleanup-3_4_0/README.md):
  - a delegated trust line `Payment` that uses only `PaymentBurn` fails with `terNO_DELEGATE_PERMISSION` if `Amount` is more than the balance that `Account` holds
- `fixCleanup3_5_0`, as described in [XLS-75.4](./75.4-fix-cleanup-3_5_0/README.md):
  - a transaction cannot add a `Delegate` object to the owner directory of a pseudo-account
- `Cosign` (Draft), as described in [XLS-75.5](./75.5-cosign/README.md):
  - `TransactionProposalCreate` and `TransactionProposalCancel` are not delegable. The full specification is [XLS-103 §3.3.1](../XLS-0103-onchain-cosigner/README.md#331-fields) and [§3.5.1](../XLS-0103-onchain-cosigner/README.md#351-fields).
- `ConfidentialMPTKeyRotation` (Draft), as described in [XLS-75.6](./75.6-confidential-mpt-key-rotation/README.md):
  - `ConfidentialMPTMirrorUpdate` is delegable, and `ConfidentialMPTHolderKeyUpdate` is not delegable. The full specification is [XLS-99 §3.13](../XLS-0099-confidential-mpt-key-rotation/README.md#313-permission-confidentialmptmirrorupdate) and [§3.14](../XLS-0099-confidential-mpt-key-rotation/README.md#314-permission-confidentialmptholderkeyupdate).

## 3. Specification

We propose:

- Creating a `Delegate` ledger object.
- Creating a `DelegateSet` transaction type.

We also propose modifying the transaction common fields.

The amendment for this feature is `PermissionDelegationV1_1` (see [Amendments](#22-amendments)).

**Terminology:**

- **Delegating account**: The main account, which is delegating permissions to another account.
- **Delegate**: The account that is having permissions delegated to it.

### 3.1. Ledger Entry: `Delegate`

This object represents a set of permissions that an account has delegated to another account, and is modeled to be similar to [`DepositPreauth` objects](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/depositpreauth).

#### 3.1.1. Object Identifier

**Key Space:** `0x0045`

**ID Calculation Algorithm:** The ID is the SHA-512Half of the key space `0x0045`, followed by the `Account` and the `Authorize` account IDs, in that order.

The `LedgerEntryType` value of `Delegate` is `0x0083`.

#### 3.1.2. Fields

| Field Name        | Constant | Required | Internal Type | Default Value | Description                                                                                                                          |
| ----------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| LedgerIndex       | Yes      | Yes      | HASH256       | N/A           | The unique ID of the ledger object.                                                                                                  |
| LedgerEntryType   | Yes      | Yes      | UINT16        | `Delegate`    | The ledger object's type (`Delegate`).                                                                                               |
| Flags             | No       | Yes      | UINT32        | `0`           | No flags are defined for this object.                                                                                                |
| Account           | Yes      | Yes      | ACCOUNT       | N/A           | The account that wants to authorize another account.                                                                                 |
| Authorize         | Yes      | Yes      | ACCOUNT       | N/A           | The authorized account.                                                                                                              |
| Permissions       | No       | Yes      | ARRAY         | N/A           | The transaction permissions that the account has access to.                                                                          |
| OwnerNode         | No       | Yes      | UINT64        | N/A           | A hint indicating which page of the sender's owner directory links to this object, in case the directory consists of multiple pages. |
| DestinationNode   | No       | No       | UINT64        | N/A           | A hint indicating which page of the `Authorize` account's owner directory links to this object. `DelegateSet` always sets it.        |
| PreviousTxnID     | No       | Yes      | HASH256       | N/A           | The identifying hash of the transaction that most recently modified this object.                                                     |
| PreviousTxnLgrSeq | No       | Yes      | UINT32        | N/A           | The index of the ledger that contains the transaction that most recently modified this object.                                       |

With the `Sponsor` amendment, the common `Sponsor` field can also be present (see [XLS-75.2](./75.2-sponsor/README.md)).

##### 3.1.2.1. `Permissions`

This field is an array of permissions to delegate to the account, as listed in [XLS-74 §3.2](../XLS-0074-account-permissions/README.md#32-permissions). The array will have a maximum length of 10. Each element is a `Permission` object with one field, `PermissionValue` (`UINT32`).

#### 3.1.3. Ownership

**Owner:** `Account`

**Directory Registration:** The object is in the owner directory of `Account` (`OwnerNode`) and, if the object has `DestinationNode`, in the owner directory of `Authorize`. The second link lets `AccountDelete` find and delete the object when the `Authorize` account is deleted. An object without `DestinationNode` is not deleted with the `Authorize` account.

#### 3.1.4. Reserves

**Reserve Requirement:** Standard

This object will cost 1 reserve, which is charged to the `Account`. The `OwnerCount` of the `Authorize` account does not change.

#### 3.1.5. Deletion

**Deletion Transactions:**

- `DelegateSet` with an empty `Permissions` list (see [State Changes](#324-state-changes)).
- `AccountDelete` of the `Account`, or of the `Authorize` account if the object has `DestinationNode`. `AccountDelete` deletes the object with the other non-obligation objects of the account whose owner directory holds it.

**Account Deletion Blocker:** No

The `Delegate` object is not a [deletion blocker](https://xrpl.org/docs/concepts/accounts/deleting-accounts/#requirements).

#### 3.1.6. Invariants

1. An account should never be able to send a transaction on behalf of another account without a valid `Delegate` object.

The permission checks in [Failure Conditions](#333-failure-conditions) enforce this rule. With `fixCleanup3_5_0`, a transaction cannot add a `Delegate` object to the owner directory of a pseudo-account (see [XLS-75.4](./75.4-fix-cleanup-3_5_0/README.md)).

#### 3.1.7. RPC Name

**RPC Type Name:** `delegate`

The `ledger_entry` RPC accepts `delegate` as the object ID, or as an object with the `account` and `authorize` fields.

The object is in the owner directory of `Account`, and in the owner directory of `Authorize` if it has `DestinationNode`. So `account_objects` returns it for the `Account`, and for the `Authorize` account only if `DestinationNode` is present. `"type": "delegate"` filters for it.

#### 3.1.8. Example JSON

In this example, Isaac is delegating the `Payment` permission to Alice. The addresses, keys, and hashes in the examples in this document are sample values.

```json
{
  "LedgerEntryType": "Delegate",
  "Flags": 0,
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "Payment"
      }
    }
  ],
  "OwnerNode": "0",
  "DestinationNode": "0",
  "PreviousTxnID": "C4C0B5F2B3A56C0B9D4E0B6F3E1A2D7C8B9A0F1E2D3C4B5A69788796A5B4C3D2",
  "PreviousTxnLgrSeq": 95123456,
  "index": "ABB8124473DB83D5A8CB08ADE750F6FA7E628A20929C77C5310972D446A09944"
}
```

### 3.2. Transaction: `DelegateSet`

This transaction allows an account to delegate certain permissions to another account. It is loosely modeled to be similar to the [`DepositPreauth` transaction type](https://xrpl.org/docs/references/protocol/transactions/types/depositpreauth).

#### 3.2.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                    |
| --------------- | -------- | --------- | ------------- | ------------- | -------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `DelegateSet` | The transaction type (`DelegateSet`).                          |
| Account         | Yes      | string    | ACCOUNT       | N/A           | The account that wants to authorize another account.           |
| Authorize       | Yes      | string    | ACCOUNT       | N/A           | The authorized account.                                        |
| Permissions     | Yes      | array     | ARRAY         | N/A           | The transaction permissions that the account has been granted. |

##### 3.2.1.1. `Permissions`

This transaction works slightly differently from the `DepositPreauth` transaction type. Instead of using an `Unauthorize` field, an account is unauthorized by using an empty `Permissions` list. The list of permissions, if included and non-empty, will replace the existing list. Providing an empty list will delete the `Delegate` object.

#### 3.2.2. Transaction Fee

This transaction uses the standard transaction fee.

#### 3.2.3. Failure Conditions

##### 3.2.3.1. Data Verification

1. The amendment for this feature is not enabled. (`temDISABLED`)
2. `Permissions` is too long. (the limit is 10) (`temARRAY_TOO_LARGE`)
3. `Authorize` is the same as `Account`. (`temMALFORMED`)
4. `Permissions` includes duplicates. (`temMALFORMED`)
5. Any of the specified permissions is not a valid tx-level or granular permission. This includes the value `0`, and a tx-level value that does not correspond to an existing transaction type. (`temMALFORMED`)
6. Any of the specified tx-level permissions corresponds to a transaction that is not delegable (see the list below). (`temMALFORMED`)
7. Any of the specified tx-level or granular permissions corresponds to a tx type whose amendment is not enabled. (`temMALFORMED`)

##### 3.2.3.2. Protocol-Level Failures

1. `Authorize` account does not exist. (`tecNO_TARGET`)
2. `Authorize` account is a pseudo-account. (`tecPSEUDO_ACCOUNT`)
3. `Permissions` is empty (trying to delete the `Delegate` object), but the `Delegate` object does not exist. (`tecNO_ENTRY`)
4. The `Delegate` object does not exist, and the `Account` balance before the transaction fee is less than the reserve for one more owned object. (`tecINSUFFICIENT_RESERVE`)
5. The `Delegate` object does not exist, and the owner directory of the `Account` or of the `Authorize` account cannot take another entry. (`tecDIR_FULL`)

##### 3.2.3.3. Non-Delegable Transactions

These transactions are not delegable:

- `AccountSet`, `SetRegularKey`, `SignerListSet`, `DelegateSet`, and `AccountDelete` (see [Security Considerations](#5-security-considerations)).
- `ConfidentialMPTConvert` is also not delegable, because it is used to register the account's ElGamal key used for confidential transactions.
- The system-generated transaction type are not delegable: `EnableAmendment`, `SetFee` and `UNLModify`.
- `Batch` transaction itself is not delegable, but its inner transactions can be delegated (see [XLS-75.1](./75.1-batch-v1_1/README.md)).

Any newly introduced transactions must remain `non-delegable` until they have been fully integrated and tested with the delegation amendment. Currently, the following transactions are not delegable: `VaultCreate`, `VaultSet`, `VaultDelete`, `VaultDeposit`, `VaultWithdraw`, `VaultClawback`, `LoanBrokerSet`, `LoanBrokerDelete`, `LoanBrokerCoverDeposit`, `LoanBrokerCoverWithdraw`, `LoanBrokerCoverClawback`, `LoanSet`, `LoanDelete`, `LoanManage`, `LoanPay`, and `SponsorshipTransfer`.

All other transaction types are delegable. A tx-level permission for a transaction type that has its own amendment is accepted only when that amendment is enabled. For the transaction types of `Cosign` and `ConfidentialMPTKeyRotation`, see [XLS-75.5](./75.5-cosign/README.md) and [XLS-75.6](./75.6-confidential-mpt-key-rotation/README.md).

A granular permission can apply to a transaction type that is not delegable. For example, `AccountDomainSet` applies to `AccountSet`. `DelegateSet` accepts these granular permissions.

#### 3.2.4. State Changes

**On Success (`tesSUCCESS`):**

1. If a `Delegate` object doesn't exist that matches the `Account` and `Authorize` fields, it will be created with the included list of permissions. It is added to the owner directories of `Account` and `Authorize`, and the `OwnerCount` of `Account` increases by 1.
2. If a `Delegate` object exists and the list of `Permissions` is empty, the `Delegate` object will be deleted. It is removed from both owner directories, and the `OwnerCount` of `Account` decreases by 1.
3. If a `Delegate` object exists and the list of `Permissions` is non-empty, the list of `Permissions` in the `Delegate` object will be replaced.

#### 3.2.5. Example JSON

```json
{
  "TransactionType": "DelegateSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "Payment"
      }
    },
    {
      "Permission": {
        "PermissionValue": "NFTokenMint"
      }
    }
  ],
  "Fee": "12",
  "Sequence": 10
}
```

Isaac is delegating the `Payment` and `NFTokenMint` permissions to Alice.
Then later Alice can send a `Payment` or `NFTokenMint` transaction on behalf of Isaac.

`PermissionValue` can use a number as well, the tx-level permission is tx type plus one, and the granular permission value can be found in [XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions). In ledger and transaction JSON output, `rippled` shows a known value by its name.
So the json above is equivalent to:

```json
{
  "TransactionType": "DelegateSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": 1
      }
    },
    {
      "Permission": {
        "PermissionValue": 26
      }
    }
  ],
  "Fee": "12",
  "Sequence": 10
}
```

- `Payment`: Tx type 0 -> Permission value 1
- `NFTokenMint`: Tx type 25 -> Permission value 26

### 3.3. Transaction: Common Fields

#### 3.3.1. Fields

As a reference, [here](https://xrpl.org/docs/references/protocol/transactions/common-fields/) are the fields that all transactions currently have.

We propose these modifications:

| Field Name | Required | JSON Type | Internal Type | Default Value | Description                                           |
| ---------- | -------- | --------- | ------------- | ------------- | ----------------------------------------------------- |
| Delegate   | No       | string    | ACCOUNT       | N/A           | The delegate account that is sending the transaction. |

##### 3.3.1.1. `Delegate`

The way the `Delegate` field works is somewhat akin to `RegularKey`. The `Account` field is the delegating account, the `Delegate` field is the delegate, and the `SigningPubKey` and `TxnSignature` is based on the delegate's keys.

If a `Delegate` has [multisign](https://xrpl.org/docs/concepts/accounts/multi-signing) enabled, they can also use that multisign setup on their delegated transactions. The signer list of the `Delegate` is used, and the `Delegate` account cannot be one of the `Signers`.

The delegate will pay the fees on the transaction, to prevent a delegate from draining an account's XRP via fees. Only the `Account`'s sequence number is incremented, not the `Delegate`'s.

A transaction with a `Delegate` field cannot be held in the transaction queue. If the open ledger does not accept it, it fails with `telCAN_NOT_QUEUE`, unless an earlier check fails first (for example `tefPAST_SEQ`, `terPRE_SEQ`, or a preclaim result).

When the `sign` and `submit` RPCs sign a delegated transaction with a single key, and the request is not `offline`, they check the key against the `Delegate` account, not the `Account`. They fail with `srcActMalformed` if `Delegate` is not a valid address, `delegateActNotFound` if the `Delegate` account does not exist in the open ledger, and `badSecret` or `masterDisabled` if the key is not the master key (if enabled) or the regular key of the `Delegate`.

##### 3.3.1.2. Granular Permission Checks

A delegated transaction is checked in this order:

1. If the `Delegate` object holds the tx-level permission for the transaction type, the transaction is permitted.
2. If not, the `Delegate` object must hold at least one granular permission for the transaction type. The transaction can set only the flags, and include only the fields, that at least one of the held granular permissions allows (see [XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)). The common fields and the universal flags are always allowed.
3. Then the semantic checks of the transaction type apply:
   - `TrustSet`: the trust line must already exist, and `LimitAmount` must be equal to the current limit of `Account` on that trust line.
   - `Payment`: `Amount` must not be XRP, and `SendMax`, if present, must be the same asset as `Amount`. For an MPT, `PaymentMint` requires that `Account` is the issuer, and `PaymentBurn` requires that `Destination` is the issuer. For a trust line token, one of `Account` and `Destination` must be the issuer and the trust line between them must exist. `PaymentMint` requires that the `Destination` limit is more than zero and that `Account` does not hold a positive balance. `PaymentBurn` requires that `Account` holds a positive balance. With `fixCleanup3_4_0`, see [XLS-75.3](./75.3-fix-cleanup-3_4_0/README.md).

#### 3.3.2. Transaction Fee

The fee for transactions does not change. The `Delegate` account pays it (see [`Delegate`](#3311-delegate)). With the `Sponsor` amendment, a sponsor can pay it (see [XLS-75.2](./75.2-sponsor/README.md)).

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. `Delegate` is present, and the amendment for this feature is not enabled. (`temDISABLED`)
2. `Delegate` is the same as `Account`. (`temBAD_SIGNER`)
3. `Delegate` is present, the transaction type is not delegable, and no granular permission applies to the transaction type. (`temINVALID`)

##### 3.3.3.2. Protocol-Level Failures

1. The `Account` hasn't authorized the `Delegate` to send transactions on behalf of it (there is no `Delegate` object for `Account` and `Delegate`). (`terNO_DELEGATE_PERMISSION`)
2. The `Account` hasn't authorized the `Delegate` to send this particular transaction type/granular permission on behalf of it. (`terNO_DELEGATE_PERMISSION`)
3. The `Delegate` holds a granular permission for this tx type, but the transaction sets a flag not permitted by the held granular permission(s). (`terNO_DELEGATE_PERMISSION`)
4. The `Delegate` holds a granular permission for this tx type, but the transaction includes a field not permitted by the held granular permission(s). (`terNO_DELEGATE_PERMISSION`)
5. The transaction fails the semantic checks of the held granular permission(s) (see [Granular Permission Checks](#3312-granular-permission-checks)). (`terNO_DELEGATE_PERMISSION`)
6. The signature does not authorize the `Delegate` account: it is not the master key (if enabled) or the regular key of the `Delegate`, and not a quorum of its signer list. (`tefBAD_AUTH`, `tefMASTER_DISABLED`, or another `tef` code of the standard signature check)
7. The `Delegate` account does not exist. This can happen only for a `Delegate` object that has no `DestinationNode` (see [§3.1.3](#313-ownership)). (`terNO_ACCOUNT`)
8. The XRP balance of the `Delegate` account is less than the `Fee`, and the ledger is open or the balance is zero. The reserve does not count. The transaction is not applied and can be retried. (`terINSUF_FEE_B`)
9. The XRP balance of the `Delegate` account is less than the `Fee`, the ledger is closed, and the balance is more than zero. The transaction claims a fee. (`tecINSUFF_FEE`)

Conditions 8 and 9 apply when the `Delegate` pays the fee. If a sponsor pays the fee, see [XLS-75.2](./75.2-sponsor/README.md).

#### 3.3.4. State Changes

**On Success (`tesSUCCESS`):**

1. The transaction succeeds, and the fee is charged to the `Delegate` account.

#### 3.3.5. Example JSON

```json
{
  "TransactionType": "Payment",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Destination": "rfLWGE3cuXtq2bhDr2h77MT1MwomeNiL2V",
  "Amount": "1000000000",
  "Delegate": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Fee": "12",
  "Sequence": 11,
  "SigningPubKey": "EDDE28C3982C4BC5BD52E1C9BAB77859B2EBC342D3F4CBA6AD4982EF19F907B925"
}
```

Alice is sending a payment to Bob on behalf of Isaac.
If Alice has the `Payment` permission delegated from Isaac, she can send this transaction successfully.
The payment happens from Isaac to Bob. Alice will pay the transaction fee and sign the transaction.

### 3.4. RPC: `account_tx`

The `account_tx` RPC has an optional `delegate` field. It returns only the delegated transactions of the account. Transactions with no `Delegate` field are not returned.

#### 3.4.1. Request Fields

All other request fields of `account_tx` do not change.

| Field Name                 | Required | JSON Type | Description                                                                                                                                                                                      |
| -------------------------- | -------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `delegate`                 | No       | object    | The delegate filter.                                                                                                                                                                             |
| `delegate.delegate_filter` | Yes      | string    | `actor`: transactions where `account` is the `Account` and another account is the `Delegate`. `authorizer`: transactions where `account` is the `Delegate` and another account is the `Account`. |
| `delegate.counter_party`   | No       | string    | With `actor`, return only transactions with this `Delegate`. With `authorizer`, return only transactions with this `Account`.                                                                    |

To get the next page of a filtered query, send the `marker` from the response and the same `delegate` object. With the `delegate` filter, a page can have fewer than `limit` results, or none, and still have a `marker`. Keep requesting pages until the response has no `marker`.

The `authorizer` filter does not return a delegated transaction if the `Delegate` is not in the transaction metadata. This happens, for example, when a co-signing sponsor pays the fee, and for a delegated inner transaction of a `Batch`.

#### 3.4.2. Response Fields

All response fields of `account_tx` do not change. When the request has a `delegate` field, the `marker` object also has the field `delegate` with the value `true`.

| Field Name        | Always Present? | JSON Type | Description                                                      |
| ----------------- | --------------- | --------- | ---------------------------------------------------------------- |
| `marker.delegate` | No              | boolean   | `true` if the marker comes from a query with a `delegate` field. |

#### 3.4.3. Failure Conditions

1. `delegate` is not an object. (`invalidParams`)
2. `delegate_filter` is missing, is not a string, or is not `actor` or `authorizer`. (`invalidParams`)
3. `counter_party` is not a string. (`invalidParams`)
4. `counter_party` is not a valid address. (`actMalformed`)
5. `marker` has `delegate: true` and the request has no `delegate` field, or the request has a `delegate` field and `marker` does not have `delegate: true`. (`invalidParams`)

#### 3.4.4. Example Request

```json
{
  "command": "account_tx",
  "api_version": 2,
  "account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "delegate": {
    "delegate_filter": "actor",
    "counter_party": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf"
  },
  "limit": 1
}
```

#### 3.4.5. Example Response

The example is abridged. With `api_version` 2, each entry in `transactions` also has the usual fields of `account_tx`, such as `hash`, `ledger_index`, `ledger_hash`, `meta`, and `close_time_iso`.

```json
{
  "status": "success",
  "account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "ledger_index_min": 95000000,
  "ledger_index_max": 95123460,
  "limit": 1,
  "marker": {
    "ledger": 95123457,
    "seq": 3,
    "delegate": true
  },
  "transactions": [
    {
      "tx_json": {
        "TransactionType": "Payment",
        "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
        "Destination": "rfLWGE3cuXtq2bhDr2h77MT1MwomeNiL2V",
        "DeliverMax": "1000000000",
        "Delegate": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
        "Fee": "12",
        "Sequence": 11,
        "SigningPubKey": "EDDE28C3982C4BC5BD52E1C9BAB77859B2EBC342D3F4CBA6AD4982EF19F907B925"
      },
      "validated": true
    }
  ],
  "validated": true
}
```

## 4. Rationale

### 4.1. Comparing with [XLS-49](../XLS-0049-multiple-signer-lists/README.md), Multiple Signer Lists

In XLS-49:

- There is multisign support by default.
- The signer list is controlled by the delegating account.
- There may be at most one list per permission, with a maximum of 32 signers.
- There is a total of one object reserve per signer list.
- The delegating account pays the fees.

In this proposal:

- There is no direct multisign support (though permissions can be delegated to an account with a multisign setup).
- The delegate's keys to are self-governed (i.e. the delegating account doesn't control the signer list on its delegate).
- A permission may be delegated to as many accounts/signer lists as one is willing to pay reserve for.
- There is one account reserve per delegated account.
- The delegate pays the fees.

Both are useful for slightly different usecases; XLS-49 is more useful when you want multiple signatures to guard certain features, while this proposal is useful when you want certain parties to have access to certain features. This proposal does support XLS-49-like usage, but it would cost more XRP, as a second account would need to be created.

### 4.2. How does using an `NFTokenMint` permission compare to using the existing `NFTokenMinter` account field?

_Note that the `NFTokenMinter` field provides more permissions than just `NFTokenMint`ing; it provides permissions over offers and burning as well (though of course multiple permissions can be delegated to one account)._

The biggest advantage to using the `NFTokenMint` field is that it's "free" (it doesn't cost any additional reserve). Delegating a permission to an account costs one object reserve (for the `Delegate` object).

On the other hand, with this proposal, you can have as many accounts with the `NFTokenMint` permission as you want, instead of just one. The minting account can also mint NFTs directly into your account, instead of into their own account.

Given the overlap in functionality, the `NFTokenMinter` field could potentially be deprecated in the future.

### 4.3. Why is the process of unauthorizing an account different between the `DepositPreauth` transaction and the `DelegateSet` transaction?

The `DepositPreauth` transaction has an `Unauthorize` field. It seemed more confusing to use such a paradigm here, but it can be changed if there are strong objections.

## 5. Security Considerations

Delegating permissions to other accounts requires a high degree of trust, especially when the delegate can potentially access funds (`Payment`s) or charge reserves (any transaction that can create objects). In addition, any account that has access to the entire `AccountSet`, `SetRegularKey`, `SignerListSet`, or `DelegateSet` transactions can give themselves any permissions even if this was not originally part of the intention. Authorizing users for those transactions should have heavy warnings associated with it in tooling and UIs.

To avoid this issue, those transactions, along with `AccountDelete`, will not be delegable (see [Non-Delegable Transactions](#3233-non-delegable-transactions)).

On the other hand, this mechanism also offers a granular approach to authorization, allowing accounts to selectively grant specific permissions without compromising overall account control. This approach provides a balance between security and usability, empowering account holders to manage their assets and interactions more effectively.

Until the `fixCleanup3_4_0` amendment is active, we recommend not delegating the `PaymentBurn` granular permission. Before the fix, a delegate with the `PaymentBurn` granular permission can also mint new trust line tokens: a `Payment` with an `Amount` larger than the balance that `Account` holds goes past zero and issues the `Account`'s own tokens, if the `Destination` limit on the trust line is more than zero (see [XLS-75.3](./75.3-fix-cleanup-3_4_0/README.md)). Other granular permissions are unaffected. Please check the amendment status [here](https://livenet.xrpl.org/amendments)

Any account can add a `Delegate` object to the owner directory of the `Authorize` account (see [§3.1.3](#313-ownership)). The `Authorize` account cannot remove the object, and each one counts toward the limit of 1000 owner directory entries that `AccountDelete` can delete. `AccountDelete` fails with `tefTOO_BIG` if the account has more than 1000 such entries.

Revoking a delegate with `DelegateSet` stops further transactions submitted on the account's behalf, but it does not affect ledger objects the delegate already created. Escrows, payment channels and checks created by a delegate stay in place after revocation and follow their own rules. A payment channel created with the delegate's key as its `PublicKey` stays under that key: claims the key signs after revocation can still be redeemed by the channel's destination, and while funds remain, a close request from the account takes effect only after the channel's `SettleDelay`, unless the channel's `CancelAfter` or an earlier `Expiration` comes first. An escrow without `CancelAfter` cannot be cancelled by anyone. Accounts should treat `EscrowCreate`, `PaymentChannelCreate` and `CheckCreate` as comparable to `Payment` when deciding whom to trust with them, and after revoking a delegate, review the account's objects (for example with `account_objects`) and cancel or close what they can.

# Appendix

## Appendix A: FAQ

### A.1: Who pays the transaction fees?

The account that sends the transaction pays the transaction fees (not the delegating account, but the delegate).

### A.2: Can a blackholed account have some permissions set?

Yes, in certain cases. For example, an account could still be considered "blackholed" if it has the `AccountDomainSet` permission delegated, but not if it has the `SetRegularKey` permission delegated. The definition of a blackholed account will need to be modified after this amendment.

### A.3: Can I delegate permissions to a `Batch` transaction ([XLS-56](../XLS-0056-batch/README.md))?

No, delegation will not be allowed on `Batch` transactions. Instead, the inner transactions must include the `Delegate` field. The `Delegate` of each delegated inner transaction signs the `Batch` in `BatchSigners`, unless it is the outer `Account` ([XLS-56 §2.2.1.2.1](../XLS-0056-batch/README.md#22121-account); see also [XLS-75.1](./75.1-batch-v1_1/README.md)).

## Appendix B: Examples

### B.1. `Payment` Permission

In this example, Isaac is delegating the `Payment` permission to Alice. The resulting `Delegate` ledger object is the [Example JSON](#318-example-json) of the `Delegate` ledger entry.

#### B.1.1. `DelegateSet` Transaction

```json
{
  "TransactionType": "DelegateSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "Payment"
      }
    }
  ],
  "Fee": "12",
  "Sequence": 10
}
```

_Note: the weird format of `Permissions`, with needing an internal object, is due to peculiarities in the [XRPL's Binary Format](https://xrpl.org/docs/references/protocol/binary-format). It can be cleaned up/simplified in tooling._

#### B.1.2. `Payment` Transaction

```json
{
  "TransactionType": "Payment",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Destination": "rNA8Yj7Dso5yVSNLriHNY7xCRZW8h4s8t",
  "Amount": "1000000000",
  "Delegate": "rKmD7Wufby3xLx8MrcVxoLf1Qh98QVatZf",
  "Fee": "12",
  "Sequence": 11,
  "SigningPubKey": "EDDE28C3982C4BC5BD52E1C9BAB77859B2EBC342D3F4CBA6AD4982EF19F907B925"
}
```

### B.2. `TrustSet` Permission

In this example, Isaac is delegating the `TrustSet` permission to Bob.

#### B.2.1. `DelegateSet` Transaction

```json
{
  "TransactionType": "DelegateSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rfLWGE3cuXtq2bhDr2h77MT1MwomeNiL2V",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "TrustSet"
      }
    }
  ],
  "Fee": "12",
  "Sequence": 12
}
```

#### B.2.2. `Delegate` Ledger Object

```json
{
  "LedgerEntryType": "Delegate",
  "Flags": 0,
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "rfLWGE3cuXtq2bhDr2h77MT1MwomeNiL2V",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "TrustSet"
      }
    }
  ],
  "OwnerNode": "0",
  "DestinationNode": "0",
  "PreviousTxnID": "C4C0B5F2B3A56C0B9D4E0B6F3E1A2D7C8B9A0F1E2D3C4B5A69788796A5B4C3D2",
  "PreviousTxnLgrSeq": 95123456,
  "index": "6A80E45E1249DC80DBEB9BD1EA1EFA55381D293565753697EDD3AD1095A5A227"
}
```

#### B.2.3. `TrustSet` Transaction

In this example, Bob is freezing a trustline from Holden, a USD.Isaac token holder.

```json
{
  "TransactionType": "TrustSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "LimitAmount": {
    "currency": "USD",
    "issuer": "r31NmPtsh35pTBQqF9kUwmGmvd6te7qvE2",
    "value": "0"
  },
  "Flags": 1048576,
  "Delegate": "rfLWGE3cuXtq2bhDr2h77MT1MwomeNiL2V",
  "Fee": "12",
  "Sequence": 13,
  "SigningPubKey": "EDB28ADBAAD9DC13EB1285DA3C5274985045BA2457C07087EBD59CAD3E1A0C9879"
}
```

### B.3. `TrustlineAuthorize` Permission

In this example, Isaac is delegating the `TrustlineAuthorize` permission to Kylie.

#### B.3.1. `DelegateSet` Transaction

```json
{
  "TransactionType": "DelegateSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "r9ngANH5c8fzxrXZeEmKeJswCNQeAc3AFL",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "TrustlineAuthorize"
      }
    }
  ],
  "Fee": "12",
  "Sequence": 14
}
```

#### B.3.2. `Delegate` Object

```json
{
  "LedgerEntryType": "Delegate",
  "Flags": 0,
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "Authorize": "r9ngANH5c8fzxrXZeEmKeJswCNQeAc3AFL",
  "Permissions": [
    {
      "Permission": {
        "PermissionValue": "TrustlineAuthorize"
      }
    }
  ],
  "OwnerNode": "0",
  "DestinationNode": "0",
  "PreviousTxnID": "C4C0B5F2B3A56C0B9D4E0B6F3E1A2D7C8B9A0F1E2D3C4B5A69788796A5B4C3D2",
  "PreviousTxnLgrSeq": 95123456,
  "index": "308FF8BEEE3B391F287BDCCD001B2E3F680D82372117577770D1DBF113263B23"
}
```

#### B.3.3. `TrustSet` Transaction

In this example, Kylie is authorizing Holden's trustline.

```json
{
  "TransactionType": "TrustSet",
  "Account": "r3XDjrSkrgWm18CuPL5hk4968rNo52BiDf",
  "LimitAmount": {
    "currency": "USD",
    "issuer": "r31NmPtsh35pTBQqF9kUwmGmvd6te7qvE2",
    "value": "0"
  },
  "Flags": 65536,
  "Delegate": "r9ngANH5c8fzxrXZeEmKeJswCNQeAc3AFL",
  "Fee": "12",
  "Sequence": 15,
  "SigningPubKey": "EDFD56FF3B3C8C0562DA30AD564D769CD790D768DB9DAC4F53390D1298C5129510"
}
```

Note that this transaction will fail if:

- The trustline with Holden doesn't exist.
- `LimitAmount` is not equal to Isaac's current limit on the trustline (here, `0`).
- Kylie tries to change any trustline setting that isn't just the `tfSetfAuth` flag.
