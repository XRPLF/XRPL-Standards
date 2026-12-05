<pre>
  xls: 75.4
  title: PaymentBurn Balance Limit
  description: Rejects a delegated PaymentBurn payment that is larger than the balance the account holds
  implementation: https://github.com/XRPLF/rippled/commit/c8e767afa4f8d4dc795ef74afe3dda636361888b
  author: Mayukha Vadari <mvadari@ripple.com>, Yinyi Qian <yqian@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2026-12-05
  updated: 2026-12-05
</pre>

# 75.4 PaymentBurn Balance Limit

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, a delegated `Payment` of a trust line token that is permitted only by the `PaymentBurn` granular permission must not be larger than the balance that `Account` holds on the trust line. If it is larger, the transaction fails with `terNO_DELEGATE_PERMISSION`.

## 2. Motivation

`PaymentBurn` lets a delegate send tokens back to their issuer. When the `Account` holds less than `Amount`, the payment redeems the full balance and then goes past zero. The rest of the payment issues new tokens of the `Account` to the issuer. That is a mint, which `PaymentBurn` does not permit.

## 3. Specification

No fields are added or removed. MPT payments are not affected, because the MPT issuance names its issuer.

### 3.1. Transaction: Common Fields

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Changes the `PaymentBurn` rule of the `Payment` semantic check in [XLS-75](../README.md) §3.3.1.2:

- Without `fixCleanup3_4_0`: for a trust line token, `PaymentBurn` permits the payment if `Account` holds a positive balance on the trust line.
- With `fixCleanup3_4_0`: for a trust line token, `PaymentBurn` permits the payment if `Account` holds a positive balance on the trust line and `Amount` is not more than that balance. If `Amount` is more than the balance, the payment is permitted only if the delegate also holds `PaymentMint` and the `Destination` limit on the trust line is more than zero. Otherwise the transaction fails. (`terNO_DELEGATE_PERMISSION`)

## 4. Rationale

The `PaymentBurn` template does not allow `Paths` or `tfPartialPayment`, and does not allow a `SendMax` of a different asset. So the payment is one direct step, and `Amount` is the amount that the trust line is debited. A comparison of `Amount` with the balance is enough to keep the payment a redemption.

## 5. Security Considerations

Without this amendment, a delegate with only `PaymentBurn` can mint trust line tokens of `Account`. Account holders should not delegate `PaymentBurn` until this amendment is active (XLS-75 §5).
