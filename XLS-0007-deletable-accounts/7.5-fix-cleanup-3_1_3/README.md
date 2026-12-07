<pre>
  xls: 7.5
  title: Expired Credential Deletion Errors in AccountDelete
  description: Makes an AccountDelete stop if it cannot delete an expired credential
  implementation: https://github.com/XRPLF/rippled/pull/6962; https://github.com/XRPLF/rippled/pull/7128
  author: Oleksandr Pidskopnyi (@oleks-rip), Ed Hennis <ed@ripple.com>, Ayaz Salikhov <asalikhov@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/8
  created: 2026-12-06
  updated: 2026-12-07
</pre>

# 7.5 Expired Credential Deletion Errors in AccountDelete

## 1. Abstract

Under the `fixCleanup3_1_3` amendment, an `AccountDelete` with `CredentialIDs` stops and returns the error if the deletion of an expired credential fails. Without this amendment, the transaction ignores the error and fails with `tecEXPIRED`. The same change applies to every transaction that has `CredentialIDs` ([XLS-70.4 §3.1.1.1](../../XLS-0070-credentials/70.4-fix-cleanup-3_1_3/README.md#3111-protocol-level-failures)).

## 2. Motivation

A deletion fails only if the ledger is not in the state that the transaction expects. If the transaction continues, a credential can stay in one owner directory but not in the other, or an owner count can be wrong.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: `AccountDelete`

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Changes [XLS-7 §3.2.3.2](../README.md#3232-protocol-level-failures) check 14:

- With `fixCleanup3_1_3`: if the deletion of an expired credential fails, the transaction stops and fails with the result of the deletion (for example `tefBAD_LEDGER` or `tecINTERNAL`). No credential deletion stays in the ledger, because only a `tecEXPIRED` result keeps them.
- Without `fixCleanup3_1_3`: the error is ignored. The other expired credentials are deleted, and the transaction fails with `tecEXPIRED`.

## 4. Rationale

To stop is safer than to continue with a partial change to an inconsistent ledger.

## 5. Security Considerations

The change has no effect on a consistent ledger.
