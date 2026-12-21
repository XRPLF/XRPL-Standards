<pre>
  xls: 66.1
  title: Lending Protocol Cleanup 3.1.3
  description: Lending Protocol changes of the fixCleanup3_1_3 amendment to LoanPay fees, overpayments and LoanBroker cover invariants
  implementation: https://github.com/XRPLF/rippled/pull/7128; https://github.com/XRPLF/rippled/pull/6678; https://github.com/XRPLF/rippled/pull/6970; https://github.com/XRPLF/rippled/pull/6967
  author: Vito Tumas <vtumas@ripple.com>, Shawn Xie <shawnxie@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  created: 2026-11-25
  updated: 2026-12-07
</pre>

# 66.1 Lending Protocol Cleanup 3.1.3

## 1. Abstract

Under the `fixCleanup3_1_3` amendment:

- **Cover invariant.** A new invariant requires `LoanBroker.CoverAvailable` not to exceed the broker _pseudo-account_ balance.
- **Fee cap.** The `LoanPay` transaction fee is capped at 20 base fees.
- **Overpayment on a Loan that does not allow it.** The transaction fails with `tecNO_PERMISSION` instead of `temINVALID_FLAG`.
- **Amount truncation.** The payment amount is truncated to the Loan scale before an overpayment is computed.
- **LoanManage normalization.** Every successful `LoanManage` normalizes the stored amounts of the `Loan`, `LoanBroker` and `Vault` to the `Vault.Asset` precision.

## 2. Motivation

`LoanPay` processes at most 100 periodic payments per transaction, but the parent fee grows with `Amount` without limit. `temINVALID_FLAG` is a malformed-transaction code, but the failure depends on the `Loan` object, so it is a ledger-state failure. An overpayment computed from an amount finer than the Loan scale can produce components that round to zero.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `LoanBroker`

#### 3.1.1. Invariants

Added to parent §3.1.8: when `fixCleanup3_1_3` is enabled, `LoanBroker.CoverAvailable` is not greater than the broker _pseudo-account_ balance of the `Vault.Asset`, except in a `LoanBrokerDelete` transaction.

### 3.2. Transaction: `LoanPay`

#### 3.2.1. Transaction Fee

In parent §3.11.3 step 2, when `fixCleanup3_1_3` is enabled: if `Amount >= regularPayment × 100`, the fee is `20 × baseFee`. When `fixCleanup3_1_3` is not enabled, the fee is not capped.

#### 3.2.2. Failure Conditions

Parent §3.11.4.2 check 3 (`tfLoanOverpayment` is set and `lsfLoanOverpayment` is not set on the Loan) returns:

- Before `fixCleanup3_1_3`: `temINVALID_FLAG`.
- `fixCleanup3_1_3`: `tecNO_PERMISSION`.

#### 3.2.3. State Changes

When `fixCleanup3_1_3` is enabled, after the periodic payments of a regular payment are made, `Amount` is rounded toward zero to `Loan.LoanScale` before the remaining overpayment amount is computed (Appendix C.3, STEP 4). When `fixCleanup3_1_3` is not enabled, the unrounded `Amount` is used.

### 3.3. Transaction: `LoanManage`

#### 3.3.1. State Changes

When `fixCleanup3_1_3` is enabled, every successful `LoanManage` normalizes the stored amounts of the `Loan`, `LoanBroker` and `Vault` to the `Vault.Asset` precision. When `fixCleanup3_1_3` is not enabled, `LoanManage` does not normalize them.

## 4. Rationale

Each 5 payments cost one base fee, so 100 payments cost 20 base fees; charging more pays for work the transaction does not do. Truncating the amount at the Loan scale avoids processing overpayment dust whose components round to zero.

## 5. Security Considerations

With the parent invariant, the new invariant makes `LoanBroker.CoverAvailable` equal to the _pseudo-account_ balance after every transaction other than `LoanBrokerDelete`, so first-loss capital cannot be reported that the broker does not hold.
