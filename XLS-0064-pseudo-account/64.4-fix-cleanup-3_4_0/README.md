<pre>
  xls: 64.4
  title: Pseudo-Account Trust Line Authorization
  description: Treats a pseudo-account as authorized on an existing trust line for an issuer that requires authorization
  implementation: https://github.com/XRPLF/rippled/pull/8013
  author: Vytautas Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/191
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 64.4 Pseudo-Account Trust Line Authorization

## 1. Abstract

Under the `fixCleanup3_4_0` amendment, a _pseudo-account_ that has a trust line for an IOU is authorized for that IOU, even when the issuer requires authorization and has not authorized the trust line.

This patch adds to parent [XLS-64](../README.md) §3.2.3. All other parent behavior is unchanged.

## 2. Motivation

An issuer with `lsfRequireAuth` must authorize each trust line before it can hold the IOU. A pseudo-account cannot submit a transaction, so it cannot ask for that authorization. The protocol creates the trust line of a pseudo-account when it creates the object. If the issuer does not authorize it, a payment to the pseudo-account fails even though the protocol must be able to make it, for example a `LoanPay` to a Vault pseudo-account.

## 3. Specification

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. IOU Authorization

When the amendment is enabled, the authorization check for an IOU passes for an account that is a _pseudo-account_ if all of these are true:

1. The issuer requires authorization (`lsfRequireAuth`).
2. The pseudo-account has a trust line for the IOU.
3. The issuer has not authorized that trust line.

When the amendment is not enabled, the check fails with `tecNO_AUTH` in this case.

If the issuer requires authorization and the pseudo-account has no trust line for the IOU, the check fails with `tecNO_LINE`, whether or not the amendment is enabled.

## 4. Rationale

The exemption needs an existing trust line. The protocol creates that line for the pseudo-account. The exemption does not let a pseudo-account receive an IOU that the protocol did not set up.

The same rule for MPTs is in parent §3.2.3. This patch extends it to IOUs.

## 5. Security Considerations

An issuer that requires authorization cannot stop a pseudo-account from receiving its IOU by refusing to authorize the trust line. The issuer can still freeze the trust line. The freeze checks of [XLS-64.1 §3.1.1](../64.1-fix-cleanup-3_3_0/README.md#311-freezelock) then block deposits into and withdrawals from the pseudo-account.
