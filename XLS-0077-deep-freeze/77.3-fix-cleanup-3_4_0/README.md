<pre>
  xls: 77.3
  title: Frozen Transfer Invariant Exemptions
  description: The frozen transfer invariant allows AMMClawback on every frozen AMM trust line and the First-Loss Capital transfer of a loan default
  implementation: https://github.com/XRPLF/rippled/pull/6959, https://github.com/XRPLF/rippled/pull/7932
  author: Zhiyuan Wang (@Kassaking7), Timur Yalymov (@tyalymov)
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 77.3 Frozen Transfer Invariant Exemptions

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, the transfer invariant of the parent [XLS-77](../README.md) allows two more transfers on frozen trust lines:

- **Override freeze on AMM lines.** A transaction with the `OverrideFreeze` privilege (`AMMClawback`, [XLS-73.5 §3.1.3](../../XLS-0073-amm-clawback/73.5-fix-cleanup-3_4_0/README.md#313-invariants)) can move funds on an AMM trust line that is frozen or deep frozen.
- **Loan default through a frozen issuer.** A `LoanManage` transaction with `tfLoanDefault` ([XLS-66.5 §3.1.3](../../XLS-0066-lending-protocol/66.5-fix-cleanup-3_4_0/README.md#313-invariants)) can move First-Loss Capital through the issuer of the Vault asset, even if that asset is frozen.

All other parent behavior is unchanged.

## 2. Motivation

Without the amendment, the invariant fails an `AMMClawback` from an AMM whose trust line the issuer has frozen or deep frozen, although the issuer must be able to claw back from a frozen pool. It also fails a loan default when the Vault asset is frozen, although a broker must be able to default a late loan.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `RippleState`

#### 3.1.1. Invariants

Changes parent [§3.1.8 Invariants](../README.md#318-invariants) invariant 2, step 3. A line that fails step 2 is allowed if one of these is true:

1. The transaction has the `OverrideFreeze` privilege.
   - `fixCleanup3_4_0`: for every line.
   - Before `fixCleanup3_4_0`: only if the line does not have `lsfAMMNode`, or the account of the group has `lsfGlobalFreeze`.
2. `fixCleanup3_4_0`: the transaction is a `LoanManage` with `tfLoanDefault` whose `LoanID` names an existing `Loan`, the asset of the `Vault` of that loan is an IOU of the same currency as the line, and the line is between the issuer of that asset and either the `LoanBroker` _pseudo-account_ or the `Vault` _pseudo-account_.

A line that matches neither rule fails the transaction with `tecINVARIANT_FAILED`.

## 4. Rationale

`AMMClawback` is designed to override a freeze, so an AMM trust line must not be an exception. The default exemption covers only the two lines that the First-Loss Capital transfer uses, so a frozen line of another currency or account in the same transaction still fails the invariant.

## 5. Security Considerations

The exemptions are limited to one privileged transaction type and to the exact trust lines of a loan default. They do not let other transactions move frozen funds. See [XLS-77](../README.md) for the deep-freeze model.
