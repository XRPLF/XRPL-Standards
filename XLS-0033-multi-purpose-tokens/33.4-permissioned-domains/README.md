<pre>
  xls: 33.4
  title: Permissioned Domains for MPTs
  description: Allow MPT issuers to authorize holders through credentials accepted by a permissioned domain.
  implementation: https://github.com/XRPLF/rippled/pull/5509
  author: Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/267
  created: 2025-02-18
  updated: 2026-12-18
</pre>

# 33.4 Permissioned Domains for MPTs

## 1. Abstract

When both the `PermissionedDomains` and `SingleAssetVault` amendments are enabled, an `MPTokenIssuance` can have a `DomainID`. An account that holds an accepted credential of that permissioned domain is authorized to hold the MPT, without an `MPTokenAuthorize` from the issuer. [XLS-90](../../XLS-0090-multi-purpose-token-domain/README.md) is the full specification. This patch lists the parts of [XLS-33](../README.md) that the change affects.

## 2. Motivation

Under `MPTokensV1`, an issuer that sets `lsfMPTRequireAuth` must submit one `MPTokenAuthorize` for each holder. A permissioned domain lets the issuer authorize every account that has an accepted credential.

## 3. Specification

### 3.1. Ledger Entry: `MPTokenIssuance`

#### 3.1.1. Fields

Adds the optional `DomainID` field ([XLS-90 §3.1.2](../../XLS-0090-multi-purpose-token-domain/README.md#312-fields) and [§3.1.2.1](../../XLS-0090-multi-purpose-token-domain/README.md#3121-domainid)). Changes parent [§3.1.2](../README.md#312-fields).

### 3.2. Transaction: `MPTokenIssuanceCreate`

#### 3.2.1. Fields

Adds the optional `DomainID` field. A `DomainID` requires `tfMPTRequireAuth`. Changes parent [§3.3.1](../README.md#331-fields) and [§3.3.4.1](../README.md#3341-data-verification). The field moves from [XLS-90 §3.2.1](../../XLS-0090-multi-purpose-token-domain/README.md#321-fields). The data checks that move are items 1 to 3 of [XLS-90 §3.2.3.1](../../XLS-0090-multi-purpose-token-domain/README.md#3231-data-verification).

### 3.3. Transaction: `MPTokenIssuanceSet`

#### 3.3.1. Fields

Adds the optional `DomainID` field, which sets, replaces or removes the domain. Changes parent [§3.5.1](../README.md#351-fields), [§3.5.4](../README.md#354-failure-conditions) and [§3.5.5](../README.md#355-state-changes). The field moves from [XLS-90 §3.3.1](../../XLS-0090-multi-purpose-token-domain/README.md#331-fields). The failure conditions that move are items 1 and 2 of [XLS-90 §3.3.3.1](../../XLS-0090-multi-purpose-token-domain/README.md#3331-data-verification) and items 3 and 4 of [§3.3.3.2](../../XLS-0090-multi-purpose-token-domain/README.md#3332-protocol-level-failures).

### 3.4. Transaction: `Payment`

#### 3.4.1. Failure Conditions

Changes parent [§3.6.3.2](../README.md#3632-protocol-level-failures) items 4 and 5: if the issuance has a `DomainID`, an account with a valid credential of the domain is authorized. The issuer is always authorized. A _pseudo-account_ needs neither `lsfMPTAuthorized` nor a credential ([XLS-64 §3.2.3](../../XLS-0064-pseudo-account/README.md#323-authorization)). Every account other than the issuer must still hold an `MPToken`: if it has none, the payment fails with `tecNO_AUTH`, and the payment does not create one. With an `MPToken`, a domain check failure is ignored, and the payment fails with `tecNO_AUTH` unless the `MPToken` has `lsfMPTAuthorized`. These two cases are items 1 and 2 of [XLS-90 §3.4.3.2](../../XLS-0090-multi-purpose-token-domain/README.md#3432-protocol-level-failures).

## 4. Rationale

The feature needs both amendments because the domain check uses the permissioned domain entry (`PermissionedDomains`) and the authorization model of vault shares (`SingleAssetVault`). Its rules are in [XLS-90 §3](../../XLS-0090-multi-purpose-token-domain/README.md#3-specification). This patch records only where XLS-33 changes.

## 5. Security Considerations

An issuer that sets a `DomainID` gives authorization decisions to the owner of the domain and to the credential issuers it accepts. See [XLS-90 §8](../../XLS-0090-multi-purpose-token-domain/README.md#8-security-considerations).
