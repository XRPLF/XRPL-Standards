<pre>
  xls: 81.3
  title: Permissioned DEX Zero Domain and Hybrid Quality
  description: Rejects a zero DomainID, places hybrid offers in the open book at the original quality, and adds book directory checks
  implementation: https://github.com/XRPLF/rippled/pull/7362; https://github.com/XRPLF/rippled/pull/7087; https://github.com/XRPLF/rippled/pull/7118
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 81.3 Permissioned DEX Zero Domain and Hybrid Quality

## 1. Abstract

The `fixCleanup3_2_0` amendment makes four changes to [XLS-81](../README.md):

1. `OfferCreate` and `Payment` fail with `temMALFORMED` if `DomainID` is zero.
2. A hybrid offer goes into the open book directory at the original quality of the offer, the same quality as its domain book directory.
3. A new invariant checks the `ExchangeRate` and `RootIndex` of book directories, and `LedgerStateFix` gets type 2, which repairs a wrong `ExchangeRate`.
4. The `Offer` invariant does not count an open offer that a domain transaction deletes.

## 2. Motivation

The ID of a `PermissionedDomain` object is its `DomainID`. A zero `DomainID` cannot identify a domain, so the transaction is malformed.

Without this amendment, `OfferCreate` computes the quality of the open book directory of a hybrid offer from the amounts that remain after crossing. Rounding can make that quality differ from the original quality. The offer then is in an open directory whose `ExchangeRate` does not match its key, and it can be at the wrong position in the open order book.

A domain transaction can delete an open offer, for example an unfunded hybrid offer that it finds in the domain book. Without this amendment, the invariant counts the deleted open offer, and the transaction fails with `tecINVARIANT_FAILED`.

## 3. Specification

No fields are added or removed. `LedgerStateFix` uses the existing `BookDirectory` field.

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Invariants

Replaces check 4 in [XLS-81](../README.md) §3.1.7:

- Without `fixCleanup3_2_0`: a transaction with a `DomainID` does not create, modify, or delete an open offer.
- With `fixCleanup3_2_0`: a transaction with a `DomainID` does not create or modify an open offer. It can delete one.

### 3.2. Ledger Entry: `DirectoryNode`

#### 3.2.1. Invariants

Adds to [XLS-81](../README.md) §3.2.6. With `fixCleanup3_2_0`, these rules apply to every transaction:

1. A new first page of a book directory has an `ExchangeRate` that is equal to the quality in the lower 64 bits of its ID.
2. A new `DirectoryNode` page that is not a first page, or a page whose `RootIndex` changes, has a `RootIndex` that names an existing `DirectoryNode`.

A page is a first page of a book directory if its ID is its `RootIndex` and it has one of these fields: `ExchangeRate`, `TakerPaysCurrency`, `TakerPaysIssuer`, `TakerPaysMPT`, `TakerGetsCurrency`, `TakerGetsIssuer`, `TakerGetsMPT`, or `DomainID`. A page that is not new and whose `RootIndex` does not change is not checked. A transaction that breaks one of these rules fails with `tecINVARIANT_FAILED`.

### 3.3. Transaction: `OfferCreate`

#### 3.3.1. Failure Conditions

##### 3.3.1.1. Data Verification

Adds check 3 in [XLS-81](../README.md) §3.3.4.1: with `fixCleanup3_2_0`, if `DomainID` is zero, the transaction fails with `temMALFORMED`.

#### 3.3.2. State Changes

Changes state change 4 in [XLS-81](../README.md) §3.3.5:

- Without `fixCleanup3_2_0`: the quality of the open book directory of a hybrid offer comes from the `TakerPays` and `TakerGets` that remain after crossing.
- With `fixCleanup3_2_0`: the quality of the open book directory is the original quality of the offer, which is also the quality of its domain book directory.

### 3.4. Transaction: `Payment`

#### 3.4.1. Failure Conditions

##### 3.4.1.1. Data Verification

Adds check 2 in [XLS-81](../README.md) §3.4.3.1: with `fixCleanup3_2_0`, if `DomainID` is zero, the transaction fails with `temMALFORMED`.

### 3.5. Transaction: `LedgerStateFix`

`LedgerStateFix` exists on the XRPL under `fixNFTokenPageLinks` (see [XLS-20](../../XLS-0020-non-fungible-tokens/README.md)), with `LedgerFixType` 1. With `fixCleanup3_2_0`, it has a second repair type, which corrects the `ExchangeRate` of a book directory that `OfferCreate` placed at the wrong quality before this amendment.

#### 3.5.1. Fields

| Field Name    | Required    | JSON Type | Internal Type | Default Value | Description                                                                                                   |
| ------------- | ----------- | --------- | ------------- | ------------- | ------------------------------------------------------------------------------------------------------------- |
| LedgerFixType | Yes         | number    | UINT16        | N/A           | The repair to do. `2` repairs the `ExchangeRate` of a book directory.                                         |
| BookDirectory | Conditional | string    | UINT256       | N/A           | The ID of the first page of the book directory to repair. Required if `LedgerFixType` is 2. Not allowed if 1. |

#### 3.5.2. Transaction Fee

The fee is one owner reserve, the same as for `LedgerFixType` 1.

#### 3.5.3. Failure Conditions

##### 3.5.3.1. Data Verification

1. `LedgerFixType` is 2 and `fixCleanup3_2_0` is not enabled. (`temDISABLED`)
2. `LedgerFixType` is 2 and `BookDirectory` is absent. (`temINVALID`)
3. `LedgerFixType` is 2 and `Owner` is present. (`temINVALID`)

##### 3.5.3.2. Protocol-Level Failures

1. No `DirectoryNode` object has the ID `BookDirectory`. (`tecOBJECT_NOT_FOUND`)
2. The `DirectoryNode` does not have an `ExchangeRate`, so it is not the first page of a book directory. (`tecNO_PERMISSION`)
3. The `ExchangeRate` is already equal to the quality in the lower 64 bits of the ID. (`tecNO_PERMISSION`)

#### 3.5.4. State Changes

If `LedgerFixType` is 2, the transaction sets the `ExchangeRate` of the `DirectoryNode` to the quality in the lower 64 bits of its ID. It does not move offers.

#### 3.5.5. Example JSON

```json
{
  "TransactionType": "LedgerStateFix",
  "Account": "rANYACCOUNT......",
  "LedgerFixType": 2,
  "BookDirectory": "OPENBOOKDIR......",
  "Fee": "2000000",
  "Sequence": 10
}
```

## 4. Rationale

The domain book and the open book of a hybrid offer must order the offer at the same quality. The original quality is the quality that the domain book uses.

The book directory invariant stops a new directory with a wrong `ExchangeRate`. Directories that were made before this amendment can have a wrong `ExchangeRate`, so the invariant does not check a page that a transaction only modifies, and `LedgerStateFix` lets any account repair it.

## 5. Security Considerations

A wrong `ExchangeRate` does not change which offers a transaction crosses, because the payment engine reads the quality from the directory ID. It can mislead a client that reads `ExchangeRate`. The `LedgerStateFix` fee of one owner reserve limits spam.
