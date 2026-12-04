<pre>
  xls: 80.3
  title: Permissioned DEXes
  description: A permissioned DEX system for the XRPL to enable regulated financial institutions to participate while adhering to compliance requirements
  implementation: https://github.com/XRPLF/rippled/pull/5404
  author: Mayukha Vadari <mvadari@ripple.com>, Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/229
  created: 2024-09-12
  updated: 2026-12-04
</pre>

# 80.3 Permissioned DEXes

## 1. Abstract

The `PermissionedDEX` amendment adds offers and payments that are limited to the members of a domain. [XLS-81](../../XLS-0081-permissioned-dex/README.md) holds the full specification. This patch lists the parts of [XLS-80](../README.md) that it changes.

## 2. Motivation

XLS-81 changes who is a member of a domain for its transactions. A reader of XLS-80 must know where that rule is.

## 3. Specification

### 3.1. Ledger Entry: `PermissionedDomain`

#### 3.1.1. Domain Membership

Adds to [XLS-80](../README.md) §3.1.2.2: for an `OfferCreate` or a `Payment` with a `DomainID`, and for an offer in a domain order book, the domain owner is a member of its own domain. It does not need a credential. For all other accounts, the membership rules of XLS-80 apply.

The transactions, the checks that they use, and their result codes are defined in XLS-81. Some of these rules are gated by later amendments, for example the deletion of expired credentials under `fixCleanup3_4_0`.

This rule applies only to the transactions in XLS-81. Other uses of a domain, for example a private Vault ([XLS-65](../../XLS-0065-single-asset-vault/README.md)), use the rules of XLS-80 without this change.

## 4. Rationale

The rules are in XLS-81 so that the permissioned DEX has one definition for all the transactions that use it.

## 5. Security Considerations

See XLS-81.
