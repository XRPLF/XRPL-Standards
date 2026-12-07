<pre>
  xls: 81.2
  title: Permissioned DEX Hybrid Offer Checks
  description: Requires exactly one AdditionalBooks entry on a hybrid offer, in the invariant and in the domain offer check
  implementation: https://github.com/XRPLF/rippled/pull/6716
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 81.2 Permissioned DEX Hybrid Offer Checks

## 1. Abstract

The `fixCleanup3_1_3` amendment requires that a hybrid offer has exactly one `AdditionalBooks` entry. This applies to the `Offer` invariant and to the check that the payment engine makes on each domain offer.

## 2. Motivation

A hybrid offer is in two book directories: its domain directory, and one open directory in `AdditionalBooks`. Without this amendment, the invariant accepts a hybrid offer with an empty `AdditionalBooks` array, and the domain offer check accepts any number of entries. Such an offer is not in the open order book, or is in more books than the protocol defines.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `Offer`

#### 3.1.1. Deletion

Replaces condition 3 in [XLS-81](../README.md) §3.1.6:

- Without `fixCleanup3_1_3`: a hybrid offer is invalid if it does not have the `AdditionalBooks` field.
- With `fixCleanup3_1_3`: a hybrid offer is invalid if it does not have the `AdditionalBooks` field, or if `AdditionalBooks` does not have exactly 1 entry.

The payment engine does not use an invalid offer, and marks it for removal (see [XLS-81 §3.1.6](../README.md#316-deletion)).

#### 3.1.2. Invariants

Replaces check 1 in [XLS-81](../README.md) §3.1.7:

- Without `fixCleanup3_1_3`: an `OfferCreate` does not create, modify, or delete a hybrid offer that has no `DomainID`, has no `AdditionalBooks`, or has more than 1 entry in `AdditionalBooks`.
- With `fixCleanup3_1_3`: an `OfferCreate` does not create, modify, or delete a hybrid offer that has no `DomainID`, has no `AdditionalBooks`, or does not have exactly 1 entry in `AdditionalBooks`.

## 4. Rationale

`OfferCreate` always writes exactly 1 entry. The checks match what `OfferCreate` writes, so a malformed hybrid offer is not used.

## 5. Security Considerations

On a ledger that `OfferCreate` keeps consistent, no hybrid offer has an empty `AdditionalBooks` array, so no transaction fails because of the invariant change.
