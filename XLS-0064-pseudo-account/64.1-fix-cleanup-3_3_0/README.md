<pre>
  xls: 64.1
  title: Pseudo-Account Freeze and Account Checks
  description: Adds common freeze checks for pseudo-account transfers, and refuses pseudo-accounts in credentials and preauthorization
  implementation: https://github.com/XRPLF/rippled/pull/7382; https://github.com/XRPLF/rippled/pull/7445; https://github.com/XRPLF/rippled/commit/d569f7db9e5869df2cfa7d365275ac25ef2852b2; https://github.com/XRPLF/rippled/commit/a12ab0496cb450fa6ea235a612cd15d2dc4937bc; https://github.com/XRPLF/rippled/pull/6446
  author: Vito Tumas <vtumas@ripple.com>, Ayaz Salikhov <asalikhov@ripple.com>, Pratik Mankawde <pmankawde@ripple.com>, Shawn Xie <shawnxie@ripple.com>, Mayukha Vadari <mvadari@ripple.com>, Denis Angell (@dangell7)
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/191
  created: 2026-09-04
  updated: 2026-12-07
</pre>

# 64.1 Pseudo-Account Freeze and Account Checks

## 1. Abstract

Under the `fixCleanup3_3_0` amendment, every transaction that moves an asset into or out of a pseudo-account applies the same freeze and lock checks, instead of the transaction-specific checks each protocol defines for itself. A deposit is rejected when the asset is globally frozen, when the depositor is locally frozen for it and is not its issuer, or when the pseudo-account is locally frozen for it. A withdrawal is rejected when the asset is globally frozen, when the pseudo-account is locally frozen for it, when the submitter is locally frozen for it and is not the destination, or when the destination is deep frozen for it; a withdrawal to the issuer of the asset is always allowed.

The amendment also:

- authorizes a pseudo-account for an MPT before the authorization of the underlying asset of a Vault share is checked;
- refuses a pseudo-account as the `Subject` of a `CredentialCreate` and as the `Authorize` account of a `DepositPreauth`;
- requires that a transaction that deletes an `AMM`, `Vault` or `LoanBroker` also deletes its pseudo-account;
- is one of the three amendments that make a signature from a pseudo-account fail with `tefBAD_AUTH`.

Stating the checks this way names each of the three accounts involved in a transfer — the submitter, the pseudo-account, and the destination — exactly once, so that a freeze on the pseudo-account blocks the transfer in both directions while a regular freeze does not stop an account from recovering its own funds.

## 2. Motivation

A pseudo-account holds assets on behalf of an object rather than a person, so it sits between the two parties of a transfer: a deposit is a transfer from the submitter to the pseudo-account, and a withdrawal is a transfer from the pseudo-account to a destination. A freeze check written for a single transfer does not say which of the three accounts it applies to.

The consequences of getting that wrong run in both directions. Omitting the pseudo-account from the checks lets assets move into or out of a frozen holding. Applying a local freeze on the submitter to a self-withdrawal blocks a depositor from recovering their own funds, which a regular freeze is not meant to do. The issuer exemption also needs to be explicit because an issuer can always receive its own asset back.

## 3. Specification

Throughout this section, an asset is _globally frozen_ when its issuance is frozen or locked, and an account is _locally frozen_ for an asset when it is individually frozen for that asset. A local freeze is a regular freeze; deep freeze is called out explicitly where it applies. For a Multi-Purpose Token, `lsfMPTLocked` on the `MPTokenIssuance` is a global freeze/lock of the issuance. `lsfMPTLocked` on the holder's `MPToken` satisfies both a local-freeze check and a deep-freeze check for that holder, so the “locally frozen” rows in the tables below include a locked MPT holder and return `tecLOCKED`.

The checks operate on the asset transferred into or out of the pseudo-account. For `VaultDeposit` and `VaultWithdraw`, that asset is the Vault's underlying asset. When the amendment is enabled, those transactions do not check the Vault Share freeze or lock. The Vault pseudo-account issues the shares and cannot lock the `MPToken` of a holder, so a share is locked only through its underlying asset, and these checks cover that asset. When the amendment is not enabled, they check the Vault Share as parent §3.1.7 describes.

When the amendment is enabled, these rules take precedence over conflicting freeze or lock rules in a transaction specification that moves an asset into or out of a pseudo-account, including [XLS-30 §3.6](../../XLS-0030-automated-market-maker/README.md#36-transaction-ammdeposit) and [§3.7](../../XLS-0030-automated-market-maker/README.md#37-transaction-ammwithdraw), [XLS-65 §3.5](../../XLS-0065-single-asset-vault/README.md#35-transaction-vaultdeposit) and [§3.6](../../XLS-0065-single-asset-vault/README.md#36-transaction-vaultwithdraw), and [XLS-66 §3.5](../../XLS-0066-lending-protocol/README.md#35-transaction-loanbrokercoverdeposit) and [§3.6](../../XLS-0066-lending-protocol/README.md#36-transaction-loanbrokercoverwithdraw). Transaction-specific checks continue to apply and can reject a transaction before or after these checks pass; an “allowed” result in this section therefore means that these checks pass, not that the complete transaction must succeed. When the amendment is not enabled, the pre-amendment, transaction-specific checks recorded in the parent specification continue to apply.

### 3.1. Ledger Entry: `AccountRoot`

#### 3.1.1. Freeze/Lock

##### 3.1.1.1. Deposit Failure Conditions

A deposit into a pseudo-account must be rejected if any of the following holds, evaluated in order:

| Condition                                                                               | Code                      |
| :-------------------------------------------------------------------------------------- | :------------------------ |
| The asset is globally frozen                                                            | `tecFROZEN` / `tecLOCKED` |
| The depositor is locally frozen for the asset, unless the depositor is the asset issuer | `tecFROZEN` / `tecLOCKED` |
| The pseudo-account is locally frozen for the asset                                      | `tecFROZEN` / `tecLOCKED` |

##### 3.1.1.2. Withdrawal Failure Conditions

If the destination is the issuer of the asset, the withdrawal is allowed and none of the conditions below are evaluated: the issuer can always receive its own token. This applies to MPTs in the same way as to IOUs, so a withdrawal to the issuer bypasses the lock checks as well.

Otherwise, a withdrawal must be rejected if any of the following holds, evaluated in order:

| Condition                                                                                  | Code                      |
| :----------------------------------------------------------------------------------------- | :------------------------ |
| The asset is globally frozen                                                               | `tecFROZEN` / `tecLOCKED` |
| The pseudo-account, as the source, is locally frozen for the asset                         | `tecFROZEN` / `tecLOCKED` |
| The submitter is locally frozen for the asset **and** the submitter is not the destination | `tecFROZEN` / `tecLOCKED` |
| The destination is deep frozen for the asset                                               | `tecFROZEN` / `tecLOCKED` |

The submitter check is skipped when the submitter and the destination are the same account, that is on a self-withdrawal, because a regular freeze must not stop an account from recovering its own funds from a pool. For an MPT this exemption has no practical effect: a locked holder is always blocked, because locked and deep frozen are the same state.

The destination is checked for a deep freeze rather than a regular freeze, because a regular freeze on the destination does not prevent it from receiving.

#### 3.1.2. MPT Authorization

This changes the order of the check in parent §3.2.3.

When the amendment is enabled, a pseudo-account is authorized for an MPT immediately after the issuer check. The authorization of the underlying asset of a Vault share, the `DomainID` of the issuance, and the `MPToken` of the pseudo-account are not checked.

When the amendment is not enabled and `SingleAssetVault` is enabled, the pseudo-account exemption applies only after those checks pass. A strong authorization check can therefore fail for a pseudo-account that has no `MPToken`, or that does not hold the underlying asset of a Vault share that requires authorization.

#### 3.1.3. Invariants

The following invariant is added to parent §3.1.8 as invariant 9:

9. A transaction that deletes an `AMM`, `Vault` or `LoanBroker` entry must also delete the `AccountRoot` that the `Account` field of that entry names. The deleted entry must have an `Account` field.

When the amendment is not enabled, this invariant is not checked.

### 3.2. Transaction: `CredentialCreate`

#### 3.2.1. Failure Conditions

When the amendment is enabled, this failure condition is added. It is item 11 of [parent §3.2.2](../README.md#322-failure-conditions):

1. The `Subject` account is a _pseudo-account_. (`tecPSEUDO_ACCOUNT`)

### 3.3. Transaction: `DepositPreauth`

#### 3.3.1. Failure Conditions

When the amendment is enabled, this failure condition is added. It is item 12 of [parent §3.2.2](../README.md#322-failure-conditions):

1. `Authorize` is present and names a _pseudo-account_. (`tecPSEUDO_ACCOUNT`)

### 3.4. Signing

The parent §3.2.1 lists the amendments that make the signature check of a pseudo-account fail with `tefBAD_AUTH` before the keys are examined. `fixCleanup3_3_0` is one of them. When any one of `LendingProtocol`, `BatchV1_1` or `fixCleanup3_3_0` is enabled, the early check applies.

## 4. Rationale

The checks are stated as an ordered list of conditions rather than as a single predicate so that each account involved is named exactly once, and so that the code returned for each case is unambiguous.

Naming the two cases where a check is skipped — the issuer as destination, and the submitter as their own destination — was preferred to expressing them as additional freeze conditions. Both are exemptions from an otherwise general rule, and writing them as such keeps the general rule short.

A pseudo-account cannot hold or present a credential, and it cannot send a payment that a preauthorization would admit. A `Credential` or `DepositPreauth` entry that names a pseudo-account has no use, and it can stay in the ledger with no way to remove it.

An object and its pseudo-account form one unit. If the object is deleted and the pseudo-account stays, the account and any balance it holds can never be reached.

## 5. Backwards Compatibility

When the amendment is not enabled, the transaction-specific freeze and lock checks in the parent specification continue to apply. In particular, a regularly frozen Loan Broker _pseudo-account_ still accepts cover deposits. After activation, the common deposit rule rejects that transfer because the pseudo-account is locally frozen. Implementations that replay pre-activation ledgers, or that run on a network without the amendment, must use the parent checks.

A `CredentialCreate` or `DepositPreauth` that names a pseudo-account succeeds before activation and fails after it. Entries created before activation are not changed.

## 6. Test Plan

The reference implementation tests IOU and MPT deposits and withdrawals for AMMs, Vaults, and Loan Brokers with the amendment both enabled and disabled. The cases cover global freeze, regular and deep local freeze, MPT locks, pseudo-account freeze, the issuer-destination exemption, and self-withdrawal.

## 7. Reference Implementation

- [XRPLF/rippled#7382](https://github.com/XRPLF/rippled/pull/7382): common freeze checks and MPT authorization order.
- [XRPLF/rippled#7445](https://github.com/XRPLF/rippled/pull/7445): invariant that the pseudo-account is deleted with its object.
- Commit [d569f7db9e5](https://github.com/XRPLF/rippled/commit/d569f7db9e5869df2cfa7d365275ac25ef2852b2): `CredentialCreate` refuses a pseudo-account `Subject`.
- Commit [a12ab0496cb](https://github.com/XRPLF/rippled/commit/a12ab0496cb450fa6ea235a612cd15d2dc4937bc): `DepositPreauth` refuses a pseudo-account `Authorize`.
- [XRPLF/rippled#6446](https://github.com/XRPLF/rippled/pull/6446): `fixCleanup3_3_0` as a gate of the early `tefBAD_AUTH` check.

## 8. Security Considerations

The pseudo-account must be checked on both paths. Omitting it lets a deposit add to, or a withdrawal draw from, a holding that an issuer has frozen, which defeats the freeze on assets that a protocol holds on behalf of its participants.

The self-withdrawal exemption is deliberately limited to a regular freeze. A deep freeze, and the equivalent lock on an MPT, continue to block a self-withdrawal; an implementation that widened the exemption to cover deep freeze would let a deep-frozen holder exit through a pool.
