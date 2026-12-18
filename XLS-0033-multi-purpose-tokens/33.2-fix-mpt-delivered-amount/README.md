<pre>
  xls: 33.2
  title: MPT Delivered Amount
  description: Records DeliveredAmount in the metadata of a direct MPT Payment that delivers less than Amount
  implementation: https://github.com/XRPLF/rippled/pull/5569
  author: Shawn Xie <shawnxie@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-04
  updated: 2026-12-18
</pre>

# 33.2 MPT Delivered Amount

## 1. Abstract

Under the `fixMPTDeliveredAmount` amendment, a direct MPT `Payment` that delivers less than `Amount` records the delivered amount in the `DeliveredAmount` field of the transaction metadata. A direct MPT payment can deliver less than `Amount` when `tfPartialPayment` is set and `SendMax` (or `Amount`, if `SendMax` is absent) does not cover `Amount` plus the transfer fee. `DeliveredAmount` is present only if the delivered amount is different from `Amount`.

This patch changes the parent [XLS-33](../README.md) §3.6.4 State Changes of `Payment` only. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, a direct MPT payment did not set `DeliveredAmount`, also when it delivered less than `Amount`. The `delivered_amount` field of the API is derived from `DeliveredAmount`, and if that field is absent, from `Amount`. A client that read `delivered_amount` for a partial MPT payment therefore saw `Amount`, which is more than the destination received.

## 3. Specification

### 3.1. Transaction: `Payment`

#### 3.1.1. Fields

No fields are added or removed.

#### 3.1.2. State Changes

This changes parent [§3.6.4](../README.md#364-state-changes) item 5:

- `MPTokensV1`: the metadata of a direct MPT payment does not contain `DeliveredAmount`.
- `fixMPTDeliveredAmount`: if the transaction succeeds and the delivered amount is different from `Amount`, the metadata contains `DeliveredAmount`, set to the delivered amount.

#### 3.1.3. Metadata Fields

| Field Name        | Validated | Always Present? | Type   | Description                                                                                  |
| ----------------- | --------- | --------------- | ------ | -------------------------------------------------------------------------------------------- |
| `DeliveredAmount` | Yes       | Conditional     | object | The MPT amount that the destination received. Present only if it is different from `Amount`. |

## 4. Rationale

The fix uses the existing `DeliveredAmount` field, which IOU and XRP payments already set when they deliver less than `Amount`. Clients therefore read the delivered amount of every payment in the same way.

## 5. Security Considerations

Before the amendment, a client that trusted `delivered_amount` could credit a user with more MPTs than the destination received. The amendment removes that difference. It does not change any balance.
