<pre>
  xls: 90
  title: Permissioned Domains for MPTs
  description: Allow MPT issuers to authorize holders through credentials accepted by a permissioned domain.
  implementation: https://github.com/XRPLF/rippled/pull/5509
  author: Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/267
  requires: XLS-33, XLS-65, XLS-80
  created: 2025-02-18
  updated: 2026-12-07
</pre>

# Permissioned Domains for MPTs

## 1. Abstract

An issuer can require explicit authorization for accounts to hold a Multi-Purpose Token (MPT). This proposal additionally lets the issuer associate the issuance with an [XLS-80 Permissioned Domain](../XLS-0080-permissioned-domains/README.md#31-ledger-entry-permissioneddomain). An account is then authorized if it has credentials accepted by the domain or has explicit authorization from the MPT issuer.

## 2. Motivation

Authorizing every holder individually requires the MPT issuer to submit and maintain one authorization per account. A permissioned domain lets the issuer define accepted credential issuer-and-type pairs once and lets accounts prove eligibility with accepted credentials.

## 3. Specification

The `DomainID` functionality described by this specification is available only when both the `SingleAssetVault` and `PermissionedDomains` amendments are enabled. Before then, a transaction that includes `DomainID` in `MPTokenIssuanceCreate` or `MPTokenIssuanceSet` fails with `temDISABLED`.

[XLS-33.4](../XLS-0033-multi-purpose-tokens/33.4-permissioned-domains/README.md) lists the sections of [XLS-33](../XLS-0033-multi-purpose-tokens/README.md) that this feature changes.

An `MPTokenIssuance` with a `DomainID` must also have `lsfMPTRequireAuth` set. When authorization for such an issuance is checked, an account is authorized if any of the following is true:

1. The account is the MPT issuer.
2. The account has a valid credential that the referenced permissioned domain accepts.
3. The account has an `MPToken` object with `lsfMPTAuthorized` set.

Permissioned-domain and explicit issuer authorization therefore form a union. Authorization is evaluated against the current `MPTokenIssuance.DomainID`; no domain-related flag is added to individual `MPToken` objects.

A valid credential is a `Credential` entry whose `Subject` is the account, whose `Issuer` and `CredentialType` match an entry of the domain's `AcceptedCredentials`, that has `lsfAccepted` set, and that has no `Expiration`, or whose `Expiration` is not less than the parent ledger close time. This is domain membership as [XLS-80 §3.1.2.2](../XLS-0080-permissioned-domains/README.md#3122-domain-membership) defines it. The domain owner has no exemption: it is authorized only through a credential or an authorized `MPToken`.

The authorization check does not change the ledger. It does not delete expired credentials and does not create an `MPToken`. Its result depends on whether the account has an `MPToken`:

- **The account has an `MPToken`.** If the domain check passes, the account is authorized. If not (the domain does not exist, or the account has no valid credential), the domain error is ignored, and the account is authorized only if its `MPToken` has `lsfMPTAuthorized` set. If not, the result is `tecNO_AUTH`.
- **The account has no `MPToken`.** A check that requires an `MPToken`, for example the check of a direct MPT `Payment` (§3.4), fails with `tecNO_AUTH` before the domain is checked. A check that does not require an `MPToken` returns the result of the domain check: `tesSUCCESS` for a valid credential, `tecOBJECT_NOT_FOUND` if the domain does not exist, `tecEXPIRED` if a matching credential (accepted or not) is expired and no matching credential is valid, and `tecNO_AUTH` otherwise.

These checks do not require an `MPToken`:

- `EscrowCreate` (source and destination), `EscrowFinish` (destination) and `EscrowCancel` (source), under `TokenEscrow` ([XLS-85 §2.5.3.2](../XLS-0085-token-escrow/README.md#2532-protocol-level-failures), [§2.6.3.2](../XLS-0085-token-escrow/README.md#2632-protocol-level-failures), [§2.7.3.2](../XLS-0085-token-escrow/README.md#2732-protocol-level-failures)).
- `VaultWithdraw` and `LoanBrokerCoverWithdraw` when the destination is the submitter ([XLS-65 §3.6.3.2](../XLS-0065-single-asset-vault/README.md#3632-protocol-level-failures), [XLS-66 §3.6.3.2](../XLS-0066-lending-protocol/README.md#3632-protocol-level-failures)).
- The cover payout of `LoanBrokerDelete` to the broker owner, under `fixCleanup3_5_0` ([XLS-66 §3.4.3.2](../XLS-0066-lending-protocol/README.md#3432-protocol-level-failures)).
- `CheckCash` for an MPT, for the destination, under `MPTokensV2` ([XLS-82 §2.8](../XLS-0082-mpt-dex/README.md#28-transaction-checkcash)). The check is a weak authorization check: a destination that passes a domain credential check has no `MPToken` yet, and the transaction creates one.
- The MPT checks of the DEX and AMM ([XLS-82](../XLS-0082-mpt-dex/README.md)): `AMMDeposit` and `AMMWithdraw` for an MPT pool asset, `OfferCreate` for an MPT asset, the owner of an offer that the payment engine consumes, and the LP token authorization check for the MPT assets of a pool.

All other checks of MPT authorization require an `MPToken`. Other specifications define the cases where a _pseudo-account_ or a vault share changes the check. See [XLS-65 §3.1.10](../XLS-0065-single-asset-vault/README.md#3110-vault-shares) for vault shares, [XLS-65 §3.5.3.2](../XLS-0065-single-asset-vault/README.md#3532-protocol-level-failures) for the `VaultDeposit` check that deletes expired credentials and creates the depositor's `MPToken`, and [XLS-64 §3.2.3](../XLS-0064-pseudo-account/README.md#323-authorization) for pseudo-accounts.

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Object Identifier

The object identifier of this ledger entry does not change.

#### 3.1.2. Fields

This proposal adds the optional `DomainID` field to the existing `MPTokenIssuance` ledger entry. The table also shows the required fields of the entry, so that the example is self-contained. The other optional fields are in [XLS-33 §3.1.2](../XLS-0033-multi-purpose-tokens/README.md#312-fields).

| Field Name          | Constant | Required | Internal Type | Default Value | Description                                                               |
| ------------------- | -------- | -------- | ------------- | ------------- | ------------------------------------------------------------------------- |
| `LedgerEntryType`   | Yes      | Yes      | `UINT16`      | `0x007e`      | Identifies this as an `MPTokenIssuance` object.                           |
| `Flags`             | No       | Yes      | `UINT32`      | `0`           | A set of flags controlling the issuance.                                  |
| `Issuer`            | Yes      | Yes      | `ACCOUNT`     | N/A           | The account that issued the MPT.                                          |
| `Sequence`          | Yes      | Yes      | `UINT32`      | N/A           | The issuer sequence used to derive the issuance ID.                       |
| `OwnerNode`         | No       | Yes      | `UINT64`      | N/A           | A hint to the issuance's page in the issuer's owner directory.            |
| `OutstandingAmount` | No       | Yes      | `UINT64`      | `0`           | The total amount of this MPT currently held by non-issuer accounts.       |
| `PreviousTxnID`     | No       | Yes      | `HASH256`     | N/A           | The transaction that most recently modified this entry.                   |
| `PreviousTxnLgrSeq` | No       | Yes      | `UINT32`      | N/A           | The ledger index of the most recent transaction that modified this entry. |
| `DomainID`          | No       | No       | `HASH256`     | N/A           | The associated `PermissionedDomain` object ID.                            |

##### 3.1.2.1. `DomainID`

If present, `DomainID` identifies the permissioned domain used to authorize MPT holders. The field is mutable and can be added, replaced, or removed with `MPTokenIssuanceSet`. On the share issuance of a private Vault, `VaultCreate` sets it, and `VaultSet` adds, replaces, or removes it ([XLS-65 §3.2.5](../XLS-0065-single-asset-vault/README.md#325-state-changes), [§3.3.4](../XLS-0065-single-asset-vault/README.md#334-state-changes)).

The referenced `PermissionedDomain` can be deleted while an issuance names it. The issuance keeps the `DomainID`, and the domain check then fails as described in §3.

#### 3.1.3. Flags

This proposal does not add a ledger-entry flag. An issuance with `DomainID` uses the existing `lsfMPTRequireAuth` flag (`0x00000004`).

#### 3.1.4. Ownership

The ownership of this ledger entry does not change.

#### 3.1.5. Reserves

The reserves of this ledger entry do not change.

#### 3.1.6. Deletion

The deletion rules of this ledger entry do not change.

#### 3.1.7. Invariants

1. If `<MPTokenIssuance>.DomainID` is present, `<MPTokenIssuance>.Flags & lsfMPTRequireAuth != 0`.

No invariant checker tests this rule. The transactor checks enforce it: `MPTokenIssuanceCreate` and `MPTokenIssuanceSet` (§3.2.3, §3.3.3), `VaultCreate`, and `VaultSet` add a `DomainID` only to an issuance with `lsfMPTRequireAuth`, and no transaction clears `lsfMPTRequireAuth`. Under `fixCleanup3_5_0`, the `MPTokenIssuance` invariant fails a transaction that clears an `MPTokenIssuance` flag other than `lsfMPTLocked` ([XLS-33.8 §3.2.2](../XLS-0033-multi-purpose-tokens/33.8-fix-cleanup-3_5_0/README.md#322-invariants)). This also keeps `lsfMPTRequireAuth` set.

The MPT transfer invariant of [XLS-33 §3.2.7](../XLS-0033-multi-purpose-tokens/README.md#327-invariants) (invariant 4) uses the authorization check of §3 for each holder whose balance changes. A holder that is authorized only through the domain therefore passes it. That invariant fails the transaction only under `fixCleanup3_4_0` ([XLS-33.7 §3.1.3](../XLS-0033-multi-purpose-tokens/33.7-fix-cleanup-3_4_0/README.md#313-invariants)). Before it, a violation is only logged.

#### 3.1.8. RPC Name

The RPC name of this ledger entry does not change.

#### 3.1.9. Example JSON

```json
{
  "LedgerEntryType": "MPTokenIssuance",
  "Flags": 4,
  "Issuer": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "Sequence": 42,
  "OwnerNode": "0",
  "OutstandingAmount": "0",
  "PreviousTxnID": "C4B1A16F1DF4E2B3D5A8D061C2A30DAB8E84D1B0A7B5F6F4DE2EA1D2E1C113A0",
  "PreviousTxnLgrSeq": 1000000,
  "DomainID": "3B61A239626565A3FBEFC32863AFBF1AD3325BD1669C2C9BC92954197842B564"
}
```

### 3.2. Transaction: `MPTokenIssuanceCreate`

#### 3.2.1. Fields

This proposal adds `DomainID` to the existing transaction. Other fields shown are used by the example.

| Field Name        | Required? | JSON Type | Internal Type | Default Value           | Description                                               |
| ----------------- | --------- | --------- | ------------- | ----------------------- | --------------------------------------------------------- |
| `TransactionType` | Yes       | `string`  | `UINT16`      | `MPTokenIssuanceCreate` | Identifies the transaction.                               |
| `Account`         | Yes       | `string`  | `ACCOUNT`     | N/A                     | The MPT issuer.                                           |
| `Flags`           | No        | `number`  | `UINT32`      | `0`                     | Must include `tfMPTRequireAuth` when `DomainID` is set.   |
| `Fee`             | Yes       | `string`  | `AMOUNT`      | N/A                     | The transaction fee in drops.                             |
| `DomainID`        | No        | `string`  | `HASH256`     | N/A                     | The ID of the permissioned domain used for authorization. |

#### 3.2.2. Transaction Fee

The fee for this transaction does not change.

#### 3.2.3. Failure Conditions

##### 3.2.3.1. Data Verification

1. `DomainID` is present but either `SingleAssetVault` or `PermissionedDomains` is disabled. (`temDISABLED`)
2. `DomainID` is zero. (`temMALFORMED`)
3. `DomainID` is present but `tfMPTRequireAuth` is not set. (`temMALFORMED`)

Failure 1 runs after the `MPTokensV1` check and before the flags check of [XLS-33 §3.3.4.1](../XLS-0033-multi-purpose-tokens/README.md#3341-data-verification). Failures 2 and 3 run after the `TransferFee` checks and before the `MPTokenMetadata` and `MaximumAmount` checks.

`MPTokenIssuanceCreate` does not require the referenced permissioned domain to exist when the issuance is created.

##### 3.2.3.2. Protocol-Level Failures

This proposal adds no protocol-level failure conditions to `MPTokenIssuanceCreate`.

#### 3.2.4. State Changes

**On Success (`tesSUCCESS`):**

1. Create the `MPTokenIssuance` with its `DomainID` set to the transaction's `DomainID`, if provided.

#### 3.2.5. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceCreate",
  "Account": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "Flags": 4,
  "Fee": "10",
  "DomainID": "3B61A239626565A3FBEFC32863AFBF1AD3325BD1669C2C9BC92954197842B564"
}
```

### 3.3. Transaction: `MPTokenIssuanceSet`

#### 3.3.1. Fields

This proposal adds `DomainID` to the existing transaction. Other fields shown are used by the example.

| Field Name          | Required? | JSON Type | Internal Type | Default Value        | Description                                                               |
| ------------------- | --------- | --------- | ------------- | -------------------- | ------------------------------------------------------------------------- |
| `TransactionType`   | Yes       | `string`  | `UINT16`      | `MPTokenIssuanceSet` | Identifies the transaction.                                               |
| `Account`           | Yes       | `string`  | `ACCOUNT`     | N/A                  | The MPT issuer.                                                           |
| `MPTokenIssuanceID` | Yes       | `string`  | `UINT192`     | N/A                  | Identifies the issuance to modify.                                        |
| `Fee`               | Yes       | `string`  | `AMOUNT`      | N/A                  | The transaction fee in drops.                                             |
| `DomainID`          | No        | `string`  | `HASH256`     | N/A                  | A domain ID to set, or all zeroes to remove the current `DomainID` field. |

#### 3.3.2. Transaction Fee

The fee for this transaction does not change.

#### 3.3.3. Failure Conditions

##### 3.3.3.1. Data Verification

1. `DomainID` is present but either `SingleAssetVault` or `PermissionedDomains` is disabled. (`temDISABLED`) This runs after the `MPTokensV1` check and before the flags check.
2. Both `DomainID` and `Holder` are present. (`temMALFORMED`) This runs before the `tfMPTLock` and `tfMPTUnlock` check.

A `DomainID` is a change, so a transaction with `Flags` 0 and only `DomainID` does not fail the "nothing to change" check of [XLS-33 §3.5.4.1](../XLS-0033-multi-purpose-tokens/README.md#3541-data-verification).

##### 3.3.3.2. Protocol-Level Failures

1. The `MPTokenIssuance` does not exist. (`tecOBJECT_NOT_FOUND`)
2. `Account` is not the issuance's `Issuer`. (`tecNO_PERMISSION`)
3. `DomainID` is present and the issuance does not have `lsfMPTRequireAuth` set. (`tecNO_PERMISSION`) This applies also to a zero `DomainID`. The check reads the issuance before the transaction, so `tfMPTSetRequireAuth` in the same transaction does not satisfy it.
4. `DomainID` is non-zero and the referenced `PermissionedDomain` does not exist. (`tecOBJECT_NOT_FOUND`)

Failures 1 and 2 are not specific to `DomainID`. They apply to every `MPTokenIssuanceSet`. The other checks of [XLS-33 §3.5.4.2](../XLS-0033-multi-purpose-tokens/README.md#3542-protocol-level-failures) also apply. The `lsfMPTCanLock` check runs between failures 1 and 2, and the `Holder` checks run between failures 2 and 3. Failures 3 and 4 run before the checks that `DynamicMPT` and `ConfidentialTransfer` add.

#### 3.3.4. State Changes

**On Success (`tesSUCCESS`):**

1. If `DomainID` is non-zero, add or replace `MPTokenIssuance.DomainID`.
2. If `DomainID` is zero, remove `MPTokenIssuance.DomainID` if it is present.

The granular permissions `MPTokenIssuanceLock` and `MPTokenIssuanceUnlock` do not allow the `DomainID` field. A delegate that has only these permissions cannot send an `MPTokenIssuanceSet` with `DomainID`. (`terNO_DELEGATE_PERMISSION`) A delegate with the full `MPTokenIssuanceSet` permission can ([XLS-74 §3.5](../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)).

#### 3.3.5. Example JSON

```json
{
  "TransactionType": "MPTokenIssuanceSet",
  "Account": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "MPTokenIssuanceID": "0000002AB5F762798A53D543A014CAF8B297CFF8F2F937E8",
  "Fee": "10",
  "DomainID": "3B61A239626565A3FBEFC32863AFBF1AD3325BD1669C2C9BC92954197842B564"
}
```

### 3.4. Transaction: `Payment`

#### 3.4.1. Fields

This proposal adds no fields to `Payment`. The relevant existing fields are shown for the example. The optional `DomainID` field of `Payment` ([XLS-81 §3.4.1.1](../XLS-0081-permissioned-dex/README.md#3411-domainid)) is not related to `MPTokenIssuance.DomainID`.

| Field Name        | Required? | JSON Type | Internal Type | Default Value | Description                   |
| ----------------- | --------- | --------- | ------------- | ------------- | ----------------------------- |
| `TransactionType` | Yes       | `string`  | `UINT16`      | `Payment`     | Identifies the transaction.   |
| `Account`         | Yes       | `string`  | `ACCOUNT`     | N/A           | The sending account.          |
| `Destination`     | Yes       | `string`  | `ACCOUNT`     | N/A           | The receiving account.        |
| `Amount`          | Yes       | `object`  | `AMOUNT`      | N/A           | The MPT amount to deliver.    |
| `Fee`             | Yes       | `string`  | `AMOUNT`      | N/A           | The transaction fee in drops. |

#### 3.4.2. Transaction Fee

The fee for this transaction does not change.

#### 3.4.3. Failure Conditions

##### 3.4.3.1. Data Verification

This proposal adds no data-verification failures to `Payment`.

##### 3.4.3.2. Protocol-Level Failures

For a direct MPT payment whose issuance has `DomainID`, authorization (§3) is checked for `Account`, then for `Destination`. The MPT issuer is always authorized. The check requires an `MPToken`.

1. The account has no `MPToken`. (`tecNO_AUTH`) A valid credential does not change this result.
2. The account has an `MPToken`, it has no valid credential that the domain accepts, and the `MPToken` does not have `lsfMPTAuthorized` set. (`tecNO_AUTH`) This includes the cases where the referenced `PermissionedDomain` does not exist and where the matching credentials are expired.

#### 3.4.4. State Changes

This proposal adds no state changes to `Payment`. The authorization check does not delete expired credentials and does not create an `MPToken`.

#### 3.4.5. Example JSON

```json
{
  "TransactionType": "Payment",
  "Account": "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
  "Destination": "rG1QQv2nh2gr7RCZ1P8YYcBUKCCN633jCn",
  "Amount": {
    "mpt_issuance_id": "0000002AB5F762798A53D543A014CAF8B297CFF8F2F937E8",
    "value": "100"
  },
  "Fee": "10"
}
```

## 4. Rationale

A permissioned domain complements explicit per-account authorization: credential policy can be maintained in one domain while the issuer can still authorize exceptional accounts individually. Evaluating the current issuance-level `DomainID` at authorization time avoids adding a redundant domain flag to every `MPToken` object and lets the issuer change or remove a domain without rewriting all holder objects.

The alternative is to use only `MPTokenAuthorize`. That provides finer-grained control but requires an issuer transaction for every account and does not automatically react to credential acceptance, expiration, or deletion.

## 5. Backwards Compatibility

The change is amendment-gated. Before both required amendments are active, the new transaction field is rejected. Existing issuances without `DomainID` retain their prior authorization behavior.

Changing or removing an issuance's domain can immediately change which accounts may transfer or receive the MPT. Existing balances and `MPToken` objects are not rewritten.

## 6. Test Plan

Implementation tests cover amendment gating, zero and missing domain identifiers, the `lsfMPTRequireAuth` requirement, adding, replacing, and removing a domain, issuer authorization, explicit authorization fallback, credential-based payments, and credential deletion.

## 7. Reference Implementation

[XRPLF/rippled#5509](https://github.com/XRPLF/rippled/pull/5509)

## 8. Security Considerations

Issuers must treat a `DomainID` update as an access-control policy change. Replacing or removing it takes effect on subsequent authorization checks and may immediately prevent existing holders from transferring or receiving the MPT.

Credential expiration or deletion removes domain-based authorization. Explicit authorization is independent: an account whose `MPToken` has `lsfMPTAuthorized` set remains authorized even if its credential is invalid or the referenced domain has been deleted.

`MPTokenIssuanceCreate` does not verify that a non-zero `DomainID` identifies an existing object. An issuer that supplies an incorrect or not-yet-created domain can make domain-based authorization fail until the issuer uses `MPTokenIssuanceSet` to select an existing domain or remove the field. `MPTokenIssuanceSet` verifies non-zero domain identifiers before applying them.
