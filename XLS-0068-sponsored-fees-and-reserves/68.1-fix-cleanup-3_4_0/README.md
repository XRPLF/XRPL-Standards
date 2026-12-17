<pre>
  xls: 68.1
  title: Sponsor Signature Prefixes and End Reserve
  description: Gives SponsorSignature its own signing prefixes, and checks the owner reserve when an object sponsorship ends
  implementation: https://github.com/XRPLF/rippled/pull/8162; https://github.com/XRPLF/rippled/pull/8044
  author: Oleksandr Pidskopnyi (@oleks-rip), Mayukha Vadari <mvadari@ripple.com>
  category: Amendment
  status: Final
  created: 2026-12-05
  updated: 2026-12-07
</pre>

# 68.1 Sponsor Signature Prefixes and End Reserve

## 1. Abstract

The `fixCleanup3_4_0` amendment makes two changes to sponsorship:

- **Signature prefixes.** `SponsorSignature` uses its own hash prefixes: `SPN` for a single signature and `SPM` for a multi-signature. A signature made for another role, or for the account itself, does not verify as a sponsor signature.
- **End reserve for objects.** A `SponsorshipTransfer` with `tfSponsorshipEnd` that ends the sponsorship of an object fails if the owner of the object cannot hold the object reserve on its own.

This patch changes the parent [XLS-68](../README.md) only. It adds no fields. All other parent behavior is unchanged.

## 2. Motivation

Before the amendment, the account signature, `CounterpartySignature`, and `SponsorSignature` all covered the same bytes with the same prefix. A signature from one of these fields was therefore also valid in the other fields. For example, if the same key signs as the account and as the sponsor, the account signature could be copied into `SponsorSignature`. A separate prefix for each role makes each signature valid only for the role that the signer intended.

Before the amendment, ending the sponsorship of an account checked that the sponsee could hold its account reserve, but ending the sponsorship of an object did not. A sponsor could move an object reserve to an owner that could not pay it, and leave the owner below its reserve. The amendment applies the same check to objects.

## 3. Specification

### 3.1. Transactions: Common Fields

#### 3.1.1. Signature Prefixes

This changes parent [§3.6.1.2.2](../README.md#36122-signature-prefixes).

- `Sponsor`: `SponsorSignature` covers the transaction with the prefix of the account's own signature: `STX` (`0x53545800`) for a single signature and `SMT` (`0x534D5400`) for a multi-signature.
- `fixCleanup3_4_0`: `SponsorSignature` covers the transaction with `SPN` (`0x53504E00`) for a single signature and `SPM` (`0x53504D00`) for a multi-signature. The account's own signature does not change.

In both cases, the signed bytes are the prefix followed by the transaction serialized without its non-signing fields (`TxnSignature`, `Signers`, `SponsorSignature`, and the others marked not-signing). For a multi-signature, the account ID of each signer follows, as for an ordinary multi-signed transaction. `SponsorSignature` is one of them, so neither the account nor the sponsor signs it.

A server keeps the signature check results from before and after the amendment apart. A transaction that has a `SponsorSignature` or a `CounterpartySignature` and was found valid with the old prefixes is checked again with the new prefixes after the amendment is enabled.

### 3.2. Transaction: `SponsorshipTransfer`

#### 3.2.1. Failure Conditions

This changes parent [§3.8.5.2](../README.md#3852-protocol-level-failures), item 11.

- `Sponsor`: On the End path, the reserve check applies only when `ObjectID` is not present (account-level sponsorship).
- `fixCleanup3_4_0`: On the End path, the reserve check also applies when `ObjectID` is present. The owner of the object must have a balance that is not less than its reserve with the object's owner count added (`tecINSUFFICIENT_RESERVE`). The owner count of the object is `1` for most entries, and `2 + len(SignerEntries)` for a `SignerList` without `lsfOneOwnerCount`. If the owner is `tx.Account`, the check uses its balance before the transaction fee. Otherwise, the check uses its current balance.

## 4. Rationale

A separate prefix is the smallest change that makes the role signatures independent. It keeps the format of the signature fields, and it does not change the account's own signature, so existing signers for ordinary transactions are not affected.

The object-level reserve check uses the same rule as the account-level check, so that ending a sponsorship has the same effect on the owner for both. A sponsor that must end a sponsorship quickly can first send the owner enough XRP, in the same `Batch` as the `SponsorshipTransfer` (see parent Appendix A.7).

## 5. Security Considerations

Without separate prefixes, an attacker that has a valid signature from an account in one role can use it as that account's signature in another role. With the amendment, a sponsor's signature authorizes only sponsorship, and the account's signature authorizes only the transaction.

The reserve check prevents a sponsor from leaving an owner below its reserve. Such an owner can make no transaction that adds an object until it gets more XRP, but its existing objects and funds are not affected.
