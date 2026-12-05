<pre>
  xls: 66.4
  title: LendingProtocolV1_1 Loan Changes
  description: Index of Lending Protocol changes introduced by the LendingProtocolV1_1 amendment
  implementation: https://github.com/XRPLF/rippled/pull/7817; https://github.com/XRPLF/rippled/pull/8143; https://github.com/XRPLF/rippled/pull/7921; https://github.com/XRPLF/rippled/pull/8076; https://github.com/XRPLF/rippled/pull/8151; https://github.com/XRPLF/rippled/pull/7732
  author: Jingchen Wu (@a1q123456), Vito Tumas (@Tapanito), Gregory Tsipenyuk (@gtsipenyuk)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/590
  created: 2026-07-21
  updated: 2026-12-05
</pre>

# 66.4 LendingProtocolV1_1 Loan Changes

## 1. Abstract

This index groups Lending Protocol changes introduced by the `LendingProtocolV1_1` amendment.

## 2. Specifications

| Spec                                                                  | Description                                                                                                 |
| --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| [66.4.1 Cash-Basis Loans](./66.4.1-cash-basis-loans.md)               | Recognizes Loan interest in the Vault when it is paid, and tracks principal only in `LoanBroker.DebtTotal`. |
| [66.4.2 Closed-Ended Loan Gates](./66.4.2-closed-ended-loan-gates.md) | Restricts loan origination and broker creation for the closed-ended Vault lifecycle.                        |
| [66.4.3 Loan Invariants](./66.4.3-loan-invariants.md)                 | Adds `Loan` and `LoanBroker` invariants on creation, deletion, flags and payments.                          |

## 3. Rationale

The amendment covers independent Lending Protocol changes. Keeping each change in a focused specification makes its behavior and motivation explicit while this index records their shared amendment.

## 4. Security Considerations

This index introduces no additional protocol behavior. The security considerations for each change are documented in its linked specification.
