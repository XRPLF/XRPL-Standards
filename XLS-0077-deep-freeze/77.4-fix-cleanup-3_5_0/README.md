<pre>
  xls: 77.4
  title: Frozen Transfer Invariant Issuer Groups
  description: The frozen transfer invariant checks the trust lines of an account only if the account is an issuer on one of them
  implementation: https://github.com/XRPLF/rippled/pull/8174, https://github.com/XRPLF/rippled/commit/f9714cc7474adc12082679d43970b5ec5697e09a
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/220
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 77.4 Frozen Transfer Invariant Issuer Groups

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, the transfer invariant of the parent [XLS-77](../README.md) skips the group of an account that is not an issuer on any trust line of the group. The freeze flags of an account that only holds a token do not restrict how the token moves. All other parent behavior is unchanged.

## 2. Motivation

The invariant puts each changed trust line in the group of both of its accounts. Without the amendment, the group of a holder is checked as if the holder were the issuer. A transfer that is valid can then fail the invariant because of the freeze flags of the holder.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `RippleState`

#### 3.1.1. Invariants

Adds a step before parent [§3.1.8 Invariants](../README.md#318-invariants) invariant 2, step 1:

1. `fixCleanup3_5_0`: an account `X` is an issuer on a line if the balance of `X` on that line is negative before or after the transaction. If `X` is not an issuer on any line of its group, the group passes.

A group in which `X` is an issuer on at least one line keeps all of its lines, including lines where `X` is only a holder. So a transfer that ripples through an issuer is still checked under that issuer.

## 4. Rationale

The rule finds the issuer from the balances, which the transaction changes, and not from the trust line limits. A trust line with a zero balance before and after the transaction has no issuer side, so neither account is an issuer on it.

## 5. Security Considerations

The rule does not change which transfers the transaction checks allow. It only removes false failures of the invariant. A transfer that moves frozen funds out of or into a trust line of an issuer is still in the group of that issuer and is still checked. In the group of the issuer, the invariant checks only the freeze flags of the issuer side. So with the amendment, the invariant does not check a deep freeze that a holder set on its own trust line, unless the holder is an issuer on a line of its group. The transaction checks of the parent still stop these transfers. See [XLS-77](../README.md) for the deep-freeze model.
