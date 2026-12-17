<pre>
  xls: 39.1
  title: Multi-Purpose Tokens (MPTs)
  description: Extensions to the XRP Ledger to support a more multi-purpose token type as an alternative to trust lines
  implementation: https://github.com/XRPLF/rippled/pull/5143
  author: David Fuelling <fuelling@ripple.com>, Nikolaos Bougalis <nikb@bougalis.net>, Greg Weisbrod <gweisbrod@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/82
  created: 2022-08-05
  updated: 2026-12-07
</pre>

# 39.1 Multi-Purpose Tokens (MPTs)

## 1. Abstract

The `MPTokensV1` amendment, specified in [XLS-33](../../XLS-0033-multi-purpose-tokens/README.md), lets the `Clawback` transaction claw back a Multi-Purpose Token (MPT). The `Amount` field can hold an MPT amount, and the new `Holder` field names the account to claw back from.

[XLS-33 §3.9](../../XLS-0033-multi-purpose-tokens/README.md#39-transaction-clawback) holds the full specification. This patch lists the parent [XLS-39](../README.md) sections that the amendment changes. All other parent behavior is unchanged.

## 2. Motivation

An MPT issuer needs the same recovery tool as a trust-line token issuer. An MPT amount has no `issuer` sub-field that can name the holder, so the holder goes in a separate field.

## 3. Specification

### 3.1. Transaction: `Clawback`

The amendment changes these parent sections:

- [§3.3.1 Fields](../README.md#331-fields): adds `Holder`. It is required for an MPT `Amount` and must be absent otherwise.
- [§3.3.1.2 `Amount`](../README.md#3312-amount): `Amount` can be an MPT amount.
- [§3.3.4.1 Data Verification](../README.md#3341-data-verification): checks 6 to 9.
- [§3.3.4.2 Protocol-Level Failures](../README.md#3342-protocol-level-failures): checks 8 to 12. Clawback of an MPT needs `lsfMPTCanClawback` on the `MPTokenIssuance`, not `lsfAllowTrustLineClawback` on the issuer.
- [§3.3.5 State Changes](../README.md#335-state-changes): state change 4.

When the amendment is not enabled, a `Clawback` with an MPT `Amount` fails with `temDISABLED`.

## 4. Rationale

MPTs are a new primitive with their own XLS. The `Clawback` changes are part of that design, so XLS-33 holds the full specification.

## 5. Security Considerations

See [XLS-33 §5](../../XLS-0033-multi-purpose-tokens/README.md#5-security-considerations). Without `DynamicMPT`, the issuer opts in to MPT clawback only when it creates the issuance (`tfMPTCanClawback`), so holders can see that the issuer can claw back before they hold the MPT. Under `DynamicMPT`, an issuer can set `lsfMPTCanClawback` after it creates the issuance, unless `lsifMPTCanClawback` is set in `ImmutableFlags`. A holder can then already hold the MPT when clawback becomes possible. See [XLS-94 §3.1.2.1](../../XLS-0094-dynamic-MPT/README.md#3121-immutableflags) and [XLS-94 §3.3](../../XLS-0094-dynamic-MPT/README.md#33-transaction-mptokenissuanceset).
