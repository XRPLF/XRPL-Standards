<pre>
  xls: 13.2
  title: Ticket Sequence in Escrow and PayChannel
  description: Escrow and PayChannel entries store the Sequence or TicketSequence of the transaction that created them
  implementation: https://github.com/XRPLF/rippled/pull/5646
  author: Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/18
  created: 2026-12-04
  updated: 2026-12-07
</pre>

# 13.2 Ticket Sequence in Escrow and PayChannel

## 1. Abstract

`EscrowCreate` and `PaymentChannelCreate` use the `Sequence` of the transaction, or its `TicketSequence` if it uses a `Ticket`, to compute the ledger index of the new entry. Before the `fixIncludeKeyletFields` amendment, the `Escrow` and `PayChannel` entries do not store that value. With the amendment, they store it in a `Sequence` field.

## 2. Motivation

Without the stored value, a client cannot compute the ledger index of an `Escrow` or a `PayChannel` from the entry alone. It must find the transaction that created the entry. For an entry that a ticketed transaction created, the client must also read the `TicketSequence` of that transaction.

## 3. Specification

The amendment adds the `Sequence` field to the `Escrow` and `PayChannel` entries. The full field definitions belong to the specifications of those entries. This patch states only the effect on [XLS-13](../README.md).

### 3.1. Transaction: Common Fields

#### 3.1.1. State Changes

This changes state change 8 of parent [§3.3.4 State Changes](../README.md#334-state-changes):

8. Ledger objects that use the transaction's `Sequence` in their ledger index use the `TicketSequence` in its place. `Offer` and `Check` store the `TicketSequence` in their `Sequence` field and use it to build their ledger index. `Escrow` and `PayChannel` use it to build their ledger index. Without `fixIncludeKeyletFields`, they do not store it. With `fixIncludeKeyletFields`, they store it in their `Sequence` field.

The ledger index of each entry does not change.

## 4. Rationale

`Offer` and `Check` store the value that built their ledger index. The amendment makes `Escrow` and `PayChannel` do the same, so that all four entries follow one rule.

## 5. Security Considerations

The new field holds a value that the ledger index already depends on. It does not change which `Ticket`s or sequence values a transaction can use. Because `TicketSequence` values and `Sequence` values of one account do not overlap, the stored value is unique for each `Escrow` or `PayChannel` of an account.
