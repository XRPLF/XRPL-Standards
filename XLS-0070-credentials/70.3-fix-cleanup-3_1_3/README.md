<pre>
  xls: 70.3
  title: Expired Credential Deletion Errors
  description: Makes a transaction stop if it cannot delete an expired credential
  implementation: https://github.com/XRPLF/rippled/pull/6962
  author: Oleksandr Pidskopnyi (@oleks-rip)
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 70.3 Expired Credential Deletion Errors

## 1. Abstract

Under the `fixCleanup3_1_3` amendment, a transaction that deletes expired credentials stops and returns the error if a deletion fails. This applies to the credentials in `CredentialIDs` and to the credentials that a permissioned-domain check deletes. For a domain check, the check returns the error of the failed deletion, and the calling transaction sets the final result (a private `VaultDeposit` returns `tecNO_AUTH`). Without this amendment, the transaction ignores the error and continues.

## 2. Motivation

A deletion fails only if the ledger is not in the state that the transaction expects. If the transaction continues, a credential can stay in one owner directory but not in the other, or an owner count can be wrong.

## 3. Specification

No fields are added or removed.

### 3.1. Transaction: Common Fields

#### 3.1.1. Failure Conditions

##### 3.1.1.1. Protocol-Level Failures

Changes check 4 in [XLS-70 §3.7.3.2](../README.md#3732-protocol-level-failures):

- With `fixCleanup3_1_3`: if the deletion of an expired credential fails, the transaction stops and fails with the result of the deletion (for example `tefBAD_LEDGER` or `tecINTERNAL`). No credential deletion stays in the ledger, because only a `tecEXPIRED` result keeps them.
- Without `fixCleanup3_1_3`: the error is ignored, and the transaction fails with `tecEXPIRED`.

The same rule applies when a domain check deletes expired credentials ([XLS-70.2](../70.2-permissioned-domains/README.md)). The domain check returns the error of the failed deletion. The calling transaction sets the final result: a private `VaultDeposit` returns `tecNO_AUTH`.

`CredentialAccept` and `CredentialDelete` return the result of a failed deletion with or without this amendment.

## 4. Rationale

To stop is safer than to continue with a partial change to an inconsistent ledger.

## 5. Security Considerations

The change has no effect on a consistent ledger.
