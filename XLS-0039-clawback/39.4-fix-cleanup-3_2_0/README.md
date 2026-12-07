<pre>
  xls: 39.4
  title: Clawback Amount Check
  description: Makes a Clawback with an invalid XRP or MPT Amount fail with temBAD_AMOUNT before the Clawback checks run
  implementation: https://github.com/XRPLF/rippled/pull/7117
  author: Gregory Tsipenyuk <gtsipenyuk@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-06
  updated: 2026-12-07
</pre>

# 39.4 Clawback Amount Check

## 1. Abstract

Under the `fixCleanup3_2_0` amendment:

- **Common amount check.** A check runs in the common preflight of every transaction. It fails the transaction with `temBAD_AMOUNT` if an amount field holds an XRP amount of more than 10<sup>17</sup> drops, or an MPT amount that is negative or more than `0x7FFFFFFFFFFFFFFF`. For `Clawback`, the check runs after the `Flags` check and before the checks of parent [XLS-39 §3.3.4.1](../README.md#3341-data-verification).
- **`ValidAmounts` invariant.** The invariant fails the transaction if a ledger entry that the transaction creates or modifies holds an XRP or MPT amount that is not valid by the same rule. Without the amendment, the violation is only logged.

This patch changes parent XLS-39 §3.3.4.1 only. All other parent behavior is unchanged.

## 2. Motivation

The binary format of an amount can hold an XRP or MPT value that the ledger cannot store. Each transactor checked its own amounts, and the result code depended on the order of the transactor's checks. One common check gives the same result for all transactions.

## 3. Specification

### 3.1. Transaction: `Clawback`

#### 3.1.1. Failure Conditions

This adds a check to parent [§3.3.4.1](../README.md#3341-data-verification), after check 1:

- `fixCleanup3_2_0`: `Amount` is an XRP amount of more than 10<sup>17</sup> drops, or an MPT amount that is negative or more than `0x7FFFFFFFFFFFFFFF` (`temBAD_AMOUNT`).

Without the amendment, parent checks 2 to 9 still reject these amounts, but a different check can fail first:

- An MPT `Amount` with no `Holder`, or with `Holder` equal to `Account`, fails with `temMALFORMED` (checks 7 and 8).
- An MPT `Amount` fails with `temDISABLED` if `MPTokensV1` is not enabled (check 6).
- An XRP `Amount` with `Holder` fails with `temMALFORMED` (check 2).

With the amendment, these transactions fail with `temBAD_AMOUNT`.

#### 3.1.2. Invariants

The `ValidAmounts` invariant checker tests each ledger entry that a transaction creates or modifies. If an entry holds an XRP or MPT amount that is not valid by the rule in §3.1.1, the invariant fails. Under `fixCleanup3_2_0`, a violation fails the transaction. Without the amendment, the violation is logged and the transaction does not fail.

## 4. Rationale

The check is in the common preflight so that every transaction, and each new transaction, rejects these amounts in the same way.

## 5. Security Considerations

An amount that the ledger cannot store must not reach the transactor. The check removes the dependence on each transactor's own check, and the invariant stops such an amount from being written to the ledger.
