<pre>
  xls: 39.5
  title: Permission Delegation
  description: Authorization delegation mechanism to enhance flexibility and usability of XRPL accounts
  implementation: https://github.com/XRPLF/rippled/pull/5354; https://github.com/XRPLF/rippled/pull/5825
  author: Mayukha Vadari <mvadari@ripple.com>, Yinyi Qian <yqian@ripple.com>, Ed Hennis <ed@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/218
  created: 2024-08-21
  updated: 2026-12-07
</pre>

# 39.5 Permission Delegation

## 1. Abstract

The `PermissionDelegationV1_1` amendment lets an account give another account permission to send some transactions for it ([XLS-75](../../XLS-0075-permission-delegation/README.md)). XLS-75 holds the full specification. This patch lists the parts of [XLS-39](../README.md) that it changes:

- `Clawback` is delegable. A delegate that holds the `Clawback` permission can claw back for the issuer.
- `AccountSet` is not delegable, and no granular permission allows `SetFlag`. Thus a delegate cannot set `asfAllowTrustLineClawback`.

## 2. Motivation

An issuer can keep its master key offline and let an operations account do clawbacks. The decision to enable clawback stays with the issuer, because it is permanent.

## 3. Specification

### 3.1. Transaction: `AccountSet`

#### 3.1.1. Failure Conditions

This adds to parent [§3.2.4](../README.md#324-failure-conditions). An `AccountSet` with a `Delegate` field and `SetFlag` set to `asfAllowTrustLineClawback` fails:

1. `PermissionDelegationV1_1` is not enabled (`temDISABLED`).
2. `Delegate` is the same as `Account` (`temBAD_SIGNER`).
3. No `Delegate` entry exists for `Account` and the delegate, or the entry does not hold a granular permission that allows the `SetFlag` field. The `AccountSet` granular permissions ([XLS-74 §3.5](../../XLS-0074-account-permissions/README.md#35-permission-granular-permissions)) allow only `Domain`, `EmailHash`, `MessageKey`, `TransferRate`, and `TickSize` (`terNO_DELEGATE_PERMISSION`).

### 3.2. Transaction: `Clawback`

#### 3.2.1. Fields

`Clawback` can have the common `Delegate` field ([XLS-75 §3.3.1.1](../../XLS-0075-permission-delegation/README.md#3311-delegate)). `Account` is the issuer, and the delegate signs the transaction. The delegate pays the fee, unless a sponsor pays it ([XLS-39.4](../39.4-sponsor/README.md)).

#### 3.2.2. Failure Conditions

This adds to parent [§3.3.4](../README.md#334-failure-conditions). A `Clawback` with a `Delegate` field fails:

1. `PermissionDelegationV1_1` is not enabled (`temDISABLED`). This check runs before parent check 1.
2. `Delegate` is the same as `Account` (`temBAD_SIGNER`). This check runs before parent check 1.
3. No `Delegate` entry exists for `Account` and the delegate, or the entry does not hold the `Clawback` permission. `Clawback` has no granular permissions (`terNO_DELEGATE_PERMISSION`). This check runs before the parent protocol-level checks.

All parent checks apply to `Account`, not to the delegate.

## 4. Rationale

`Clawback` acts only on balances of tokens that `Account` issues, and only if `Account` has already enabled clawback. A delegate gets no power that the issuer has not already chosen to have.

## 5. Security Considerations

A delegate with the `Clawback` permission can claw back any amount from any holder of the issuer's tokens. The issuer must trust the delegate to the same level as its own key. See [XLS-75 §5](../../XLS-0075-permission-delegation/README.md#5-security-considerations).
