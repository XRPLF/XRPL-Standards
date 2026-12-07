<pre>
  xls: 77.2
  title: Deep Freeze Flag Invariant
  description: The deep-freeze flag invariant checks every changed trust line
  implementation: https://github.com/XRPLF/rippled/pull/6609
  author: Vito Tumas <vtumas@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/220
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 77.2 Deep Freeze Flag Invariant

## 1. Abstract

Under the `fixCleanup3_1_3` amendment, the deep-freeze flag invariant of the parent [XLS-77](../README.md) fails if any trust line that the transaction changes has a deep-freeze flag without the regular freeze flag of the same side. Without the amendment, the invariant uses only the result for the last trust line that it visits. All other parent behavior is unchanged.

## 2. Motivation

A transaction that changes more than one trust line could leave a bad trust line, and the invariant could miss it if a good trust line came later.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `RippleState`

#### 3.1.1. Invariants

Changes parent [§3.1.8 Invariants](../README.md#318-invariants) invariant 1:

1. `fixCleanup3_1_3`: the invariant fails if at least one changed, created, or deleted trust line has `lsfLowDeepFreeze` without `lsfLowFreeze`, or `lsfHighDeepFreeze` without `lsfHighFreeze`.
2. Before `fixCleanup3_1_3`: the invariant fails only if the last changed, created, or deleted trust line that it visits has one of these flag combinations.

The invariant fails the transaction with `tecINVARIANT_FAILED`. The amendment is read from the rules of the current transaction. When there are no transaction rules, the invariant uses the `fixCleanup3_1_3` rule.

## 4. Rationale

An invariant must hold for every entry that a transaction changes, not only the last one.

## 5. Security Considerations

The `TrustSet` checks of the parent stop a deep freeze without a regular freeze. This invariant is a backstop for other code that writes trust line flags. With the amendment, the backstop covers every trust line.
