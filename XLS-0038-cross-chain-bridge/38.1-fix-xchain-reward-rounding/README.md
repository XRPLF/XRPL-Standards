<pre>
  xls: 38.1
  title: Cross-Chain Reward Share Rounding
  description: Rounds each witness's share of a cross-chain signature reward down to a whole drop
  implementation: https://github.com/XRPLF/rippled/pull/4933
  author: Scott Determan <determan@ripple.com>
  category: Amendment
  status: Deprecated
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 38.1 Cross-Chain Reward Share Rounding

## 1. Abstract

Under the `fixXChainRewardRounding` amendment, each reward account's share of a `SignatureReward` is rounded down to a whole drop. Without the amendment, the share uses the rounding mode in effect, and a share can round up. The shares can then add up to more than the reward.

This patch changes the reward distribution of the parent [XLS-38](../README.md) `XChainAddClaimAttestation`, `XChainClaim`, and `XChainAddAccountCreateAttestation` transactions. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

The reward is split in equal shares among the reward accounts of the attestations that count toward the quorum. If the division rounds up, the payer must pay more than the `SignatureReward` it agreed to. The implementation also rejects a distribution that pays more than the reward, so a share that rounds up can make the transfer fail.

## 3. Specification

### 3.1. Transaction: `XChainAddClaimAttestation`

#### 3.1.1. State Changes

Replaces the share calculation in parent [§3.9.4](../README.md#394-state-changes), item 5.2:

- With `fixXChainRewardRounding`: each share is `SignatureReward` divided by the number of reward accounts, rounded down to a whole drop.
- Without `fixXChainRewardRounding`: each share is `SignatureReward` divided by the number of reward accounts, rounded with the rounding mode in effect.

The payer keeps the part of the reward that the shares do not pay.

Without `fixXChainRewardRounding`, if the shares that are paid add up to more than the `SignatureReward`, the transaction fails with `tecINTERNAL`.

### 3.2. Transaction: `XChainClaim`

#### 3.2.1. State Changes

Replaces the share calculation in parent [§3.10.4](../README.md#3104-state-changes), item 2, with the rule in §3.1.1. Without `fixXChainRewardRounding`, the `tecINTERNAL` rule of §3.1.1 also applies.

### 3.3. Transaction: `XChainAddAccountCreateAttestation`

#### 3.3.1. State Changes

Replaces the share calculation in parent [§3.12.4](../README.md#3124-state-changes), item 6.2, with the rule in §3.1.1. The door account keeps the part of the reward that the shares do not pay. Without `fixXChainRewardRounding`, the `tecINTERNAL` rule of §3.1.1 also applies.

## 4. Rationale

Rounding down makes the sum of the shares at most the `SignatureReward`. The difference is less than one drop for each reward account.

## 5. Security Considerations

With rounding down, the payer never pays more than the `SignatureReward` it agreed to, and a witness cannot gain more than its share by the choice of reward accounts.
