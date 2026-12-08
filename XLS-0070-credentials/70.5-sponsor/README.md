<pre>
  xls: 70.5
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

# 70.5 Sponsored Fees and Reserves

## 1. Abstract

The `Sponsor` amendment lets a sponsor carry the owner reserve of a `Credential` object or a `DepositPreauth` object. [XLS-68](../../XLS-0068-sponsored-fees-and-reserves/README.md) holds the full specification. This patch lists the parts of [XLS-70](../README.md) that it changes.

## 2. Motivation

XLS-68 changes the reserve rules of the objects in XLS-70. A reader of XLS-70 must know where those rules are.

## 3. Specification

### 3.1. Ledger Entry: `Credential`

#### 3.1.1. Fields

The common `Sponsor` field ([XLS-68 §3.2.1](../../XLS-0068-sponsored-fees-and-reserves/README.md#321-fields)) can be present. It names the account that carries the object's reserve ([XLS-70 §3.1.2](../README.md#312-fields)).

#### 3.1.2. Reserves

The account that carries the reserve ([XLS-70 §3.1.5](../README.md#315-reserves)) is the issuer before acceptance, and the subject after acceptance. With a sponsor, the sponsor carries that reserve in place of the account.

#### 3.1.3. Deletion

`CredentialDelete` and the deletion of an expired credential ([XLS-70 §3.1.6](../README.md#316-deletion)) release the reserve from the account or sponsor that carries it. `DepositPreauth` with `Unauthorize` or `UnauthorizeCredentials` does the same for a `DepositPreauth` object. `AccountDelete` releases the reserve of each `Credential` and `DepositPreauth` object that it deletes ([XLS-68 §3.10.4](../../XLS-0068-sponsored-fees-and-reserves/README.md#3104-state-changes)).

### 3.2. Ledger Entry: `DepositPreauth`

#### 3.2.1. Fields

The common `Sponsor` field can be present on a `DepositPreauth` object, for both the `Authorize` and the `AuthorizeCredentials` kinds ([XLS-70 §3.2.2](../README.md#322-fields)).

### 3.3. Transaction: `CredentialCreate`

#### 3.3.1. State Changes

If the transaction is reserve-sponsored, the new `Credential` object gets the `Sponsor` field ([XLS-70 §3.3.4](../README.md#334-state-changes)).

### 3.4. Transaction: `CredentialAccept`

#### 3.4.1. State Changes

The reserve moves from the issuer to the subject ([XLS-70 §3.4.4](../README.md#344-state-changes)). The issuer side releases the creation sponsor, and the `Sponsor` field is removed. If the `CredentialAccept` transaction is reserve-sponsored, the `Sponsor` field is then set to that transaction's sponsor. The reserve check uses that sponsor ([XLS-68 §3.6.4.2](../../XLS-0068-sponsored-fees-and-reserves/README.md#3642-reserve-sponsorship-state-changes)).

### 3.5. Transaction: `DepositPreauth`

#### 3.5.1. State Changes

If the transaction is reserve-sponsored, the new `DepositPreauth` object gets the `Sponsor` field ([XLS-70 §3.6.4](../README.md#364-state-changes)), for both `Authorize` and `AuthorizeCredentials`.

`CredentialCreate`, `CredentialAccept`, `CredentialDelete`, and `DepositPreauth` are in the list of transactions that can be reserve-sponsored ([XLS-68 §3.6.3.4](../../XLS-0068-sponsored-fees-and-reserves/README.md#3634-transactions-that-cannot-be-sponsored)).

## 4. Rationale

The rules are in XLS-68 so that sponsorship has one definition for all the object types that it supports.

## 5. Security Considerations

See [XLS-68 §8](../../XLS-0068-sponsored-fees-and-reserves/README.md#8-security-considerations).
