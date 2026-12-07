<pre>
  xls: 64.2
  title: Sponsored Fees and Reserves
  description: Allow an account to fund fees and reserves on behalf of another account
  implementation: https://github.com/XRPLF/rippled/pull/7350
  author: Mayukha Vadari (@mvadari)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/196
  created: 2024-05-02
  updated: 2026-12-07
</pre>

# 64.2 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment adds sponsored fees and reserves. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) is the full specification, including its rules for _pseudo-accounts_ ([XLS-68 §3.14.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#3143-pseudo-accounts)). This patch lists only the parent [XLS-64](../README.md) sections that `Sponsor` changes.

## 2. Motivation

A pseudo-account cannot sign a transaction, so it cannot agree to sponsor an account or to be sponsored. Its reserve is not charged to any account. Sponsorship fields on a pseudo-account would have no meaning.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Invariants

When `Sponsor` is enabled, parent §3.1.8 invariant 5 applies: a pseudo-account must not have the `Sponsor`, `SponsoredOwnerCount`, `SponsoringOwnerCount` or `SponsoringAccountCount` field.

### 3.2. Transaction: `SponsorshipSet`

#### 3.2.1. Failure Conditions

Parent §3.2.2 item 13: `SponsorshipSet` fails with `tecPSEUDO_ACCOUNT` when the sponsor or the sponsee is a pseudo-account.

[XLS-68 §3.14.3](../../XLS-0068-sponsored-fees-and-reserves/README.md#3143-pseudo-accounts) specifies all other sponsorship rules for pseudo-accounts, including the entries that a reserve sponsor cannot cover.

## 4. Rationale

XLS-68 holds the full specification, so this patch does not copy its text. The parent lists the rules here so that it stays a complete definition of a pseudo-account.

## 5. Security Considerations

This patch adds no behavior. See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations) for the security considerations of sponsorship.
