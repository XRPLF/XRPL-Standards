<pre>
  xls: 96.2
  title: Confidential MPToken Deletion Invariant
  description: Stops the confidential MPToken deletion invariant from rejecting the deletion of an MPToken that has only a public balance
  implementation: https://github.com/XRPLF/rippled/pull/8209
  author: Chenna Keshava B S <ckeshavabs@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/372
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 96.2 Confidential MPToken Deletion Invariant

## 1. Abstract

Under the `fixCleanup3_5_0` amendment, the confidential `MPToken` deletion invariant checks only the confidential balance fields of the deleted `MPToken`. It no longer counts a non-zero public `MPTAmount`. A separate `fixCleanup3_5_0` invariant rejects the deletion of any `MPToken` with a non-zero `MPTAmount` ([XLS-33.9 §3.3.2](../../XLS-0033-multi-purpose-tokens/33.9-fix-cleanup-3_5_0/README.md#332-invariants)).

This patch changes parent [XLS-96](../README.md) §3.5.6 only.

## 2. Motivation

Under `ConfidentialTransfer`, the invariant rejects a transaction that deletes an `MPToken` with a non-zero `MPTAmount` before the transaction, while the issuance's `ConfidentialOutstandingAmount` is greater than 0. Some transactions drain a holding and then delete it in the same transaction, for example an `AMMWithdraw` of the whole pool or a `LoanBrokerDelete` that returns the cover. These transactions failed whenever an unrelated holder of the same issuance held a confidential balance.

## 3. Specification

No fields are added or removed.

### 3.1. Ledger Entry: `MPToken`

#### 3.1.1. Invariants

Changes the last item of parent [§3.5.6](../README.md#356-invariants). While the issuance's `ConfidentialOutstandingAmount` is greater than 0, a transaction may not delete an `MPToken` in these cases:

- `ConfidentialTransfer`: before the transaction, the `MPToken` had a non-zero `MPTAmount` or carried any of `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`.
- `fixCleanup3_5_0`: before the transaction, the `MPToken` carried any of `ConfidentialBalanceSpending`, `ConfidentialBalanceInbox`, `IssuerEncryptedBalance`, or `AuditorEncryptedBalance`.

The invariant applies only to a transaction that succeeds.

## 4. Rationale

The ledger cannot tell from the ciphertexts whether a confidential balance is zero, so the check on the confidential fields stays. The public balance is plaintext and is not related to the confidential supply. The check on it belongs to the general MPT invariants, where it applies whether or not any confidential balance exists.

## 5. Security Considerations

The change does not let a transaction delete an `MPToken` that may hold a confidential balance. With `fixCleanup3_5_0`, the general MPT invariant still rejects the deletion of an `MPToken` with a non-zero `MPTAmount`, so the public supply stays correct.
