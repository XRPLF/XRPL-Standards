<pre>
  xls: 81.2
  title: Permissioned DEX Zero Domain and Hybrid Quality
  description: Rejects a zero DomainID, places hybrid offers in the open book at the original quality, and adds book directory checks
  implementation: https://github.com/XRPLF/rippled/pull/7362; https://github.com/XRPLF/rippled/pull/7087; https://github.com/XRPLF/rippled/pull/7118
  author: Shawn Xie <shawnxie@ripple.com>, Peter Chen <ychen@ripple.com>, Yinyi Qian <yqian@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 81.2 Permissioned DEX Zero Domain and Hybrid Quality

## 1. Abstract

The `fixCleanup3_2_0` amendment makes four changes to [XLS-81](../README.md):

- **Deleted open offers.** The `Offer` invariant does not count an open offer that a domain transaction deletes.
- **`ExchangeRate` invariant.** A new invariant checks that the first page of a new domain book directory, or of the open book directory of a hybrid offer, has an `ExchangeRate` that matches its ID.
- **Zero `DomainID`.** `OfferCreate` and `Payment` fail with `temMALFORMED` if `DomainID` is zero.
- **Hybrid open-book quality.** A hybrid offer goes into the open book directory at the original quality of the offer, the same quality as its domain book directory.

## 2. Motivation

The ID of a `PermissionedDomain` object is its `DomainID`. A zero `DomainID` cannot identify a domain, so the transaction is malformed.

Without this amendment, `OfferCreate` computes the quality of the open book directory of a hybrid offer from the amounts that remain after crossing. Rounding can make that quality differ from the original quality. The offer then is in an open directory whose `ExchangeRate` does not match its key, and it can be at the wrong position in the open order book.

A domain transaction can delete an open offer, for example an unfunded hybrid offer that it finds in the domain book. Without this amendment, the invariant counts the deleted open offer, and the transaction fails with `tecINVARIANT_FAILED`.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Invariants

Replaces check 4 in [XLS-81](../README.md) §3.1.7:

- Without `fixCleanup3_2_0`: a transaction with a `DomainID` does not create, modify, or delete an open offer.
- With `fixCleanup3_2_0`: a transaction with a `DomainID` does not create or modify an open offer. It can delete one.

### 3.2. Ledger Entry: `DirectoryNode`

#### 3.2.1. Invariants

Adds to [XLS-81](../README.md#326-invariants) §3.2.6. With `fixCleanup3_2_0`, the invariant checks each `DirectoryNode` page that a transaction creates, and each page whose `RootIndex` the transaction changes:

- If the ID of the page is its `RootIndex`, the page is the first page of its directory. If it is a book directory page, its `ExchangeRate` is present and equal to the quality in the lower 64 bits of its ID. This includes the first page of a domain book directory and of the open book directory of a hybrid offer. A page is a book directory page if it has an `ExchangeRate`, a `TakerPays` or `TakerGets` asset field, or a `DomainID`.
- If the ID of the page is not its `RootIndex`, its `RootIndex` names a `DirectoryNode` that exists after the transaction.

A transaction that breaks one of these rules fails with `tecINVARIANT_FAILED`, also with a `tec` result.

The invariant checker is `ValidBookDirectory`. The `ExchangeRate` check applies to every book directory, not only domain book directories. The `RootIndex` check applies to every directory. Without `fixCleanup3_2_0`, it does not fail any transaction.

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

## 4. Rationale

The domain book and the open book of a hybrid offer must order the offer at the same quality. The original quality is the quality that the domain book uses.

The invariant stops a new hybrid offer directory with a wrong `ExchangeRate`, which is the error that change 2 fixes. Directories that were made before this amendment can have a wrong `ExchangeRate`, so the invariant does not check a page that a transaction modifies without a change to its `RootIndex`.

## 5. Security Considerations

A wrong `ExchangeRate` does not change which offers a transaction crosses, because the payment engine reads the quality from the directory ID. It can mislead a client that reads `ExchangeRate`.
