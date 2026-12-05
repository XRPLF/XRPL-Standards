<pre>
  xls: 65.4
  title: LendingProtocolV1_1 Vault Changes
  description: Index of Vault changes introduced by the LendingProtocolV1_1 amendment
  implementation: https://github.com/XRPLF/rippled/pull/6324; https://github.com/XRPLF/rippled/pull/7732; https://github.com/XRPLF/rippled/pull/7817; https://github.com/XRPLF/rippled/pull/7921; https://github.com/XRPLF/rippled/pull/8125
  author: Vytautas Vito Tumas <vtumas@ripple.com>
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/192
  created: 2026-09-04
  updated: 2026-12-05
</pre>

# 65.4 LendingProtocolV1_1 Vault Changes

## 1. Abstract

This index groups the Vault changes introduced by the `LendingProtocolV1_1` amendment.

## 2. Specifications

These specifications are introduced by the `LendingProtocolV1_1` amendment:

| Spec                                                                      | Description                                                                                                               |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| [65.4.1 Unmodifiable Vault Fields](./65.4.1-unmodifiable-vault-fields.md) | Makes `Sequence`, `OwnerNode`, `Owner`, `WithdrawalPolicy`, `Scale` and `LEVersion` immutable on the Vault once set.      |
| [65.4.2 Vault Deletion Memo](./65.4.2-vault-deletion-memo.md)             | Adds an optional `MemoData` field to `VaultDelete` that, if present, must be 1–256 bytes.                                 |
| [65.4.3 Cash-Basis Vault](./65.4.3-cash-basis-vault.md)                   | Adds `LEVersion`. Vaults created under the amendment recognize Loan interest when it is paid.                             |
| [65.4.4 Closed-Ended Vault](./65.4.4-closed-ended-vault.md)               | Adds the `ClosedEnded` vault kind with `SubscriptionDate` and `RedemptionDate`, and phase-gates deposits and withdrawals. |

## 3. Rationale

The amendment covers independent Vault changes. Keeping each change in a focused specification makes its behavior and motivation explicit while this index records their shared amendment.

## 4. Security Considerations

This index introduces no additional protocol behavior. The security considerations for each change are documented in its linked specification.
