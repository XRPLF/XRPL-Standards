<pre>
  xls: 20.1
  title: Remove NFToken Automatic Trust Line
  description: NFTokenMint rejects the tfTrustLine flag, so a sale cannot create a trust line for the NFT issuer
  implementation: https://github.com/XRPLF/rippled/commit/e40e38e8d3ce447668215fd8dfb37a1a2b5504e9
  author: David J. Schwartz <david@ripple.com>, Aanchal Malhotra <amalhotra@ripple.com>, Nikolaos D. Bougalis <nikb@bougalis.net>
  category: Amendment
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/46
  created: 2026-12-04
  updated: 2026-12-06
</pre>

# 20.1 Remove NFToken Automatic Trust Line

## 1. Abstract

With the `fixRemoveNFTokenAutoTrustLine` amendment, `NFTokenMint` fails with `temINVALID_FLAG` if the `tfTrustLine` flag is set. An NFT minted before the amendment keeps its `lsfTrustLine` flag, and that flag keeps its meaning.

## 2. Motivation

An NFT with `lsfTrustLine` lets a sale for an IOU create a trust line for the NFT issuer, so that the issuer can receive the transfer fee. Two accounts can trade such an NFT back and forth in different IOUs. Each trade can add a trust line to the issuer without its consent, and each trust line increases the reserve of the issuer.

## 3. Specification

### 3.1. Transaction: `NFTokenMint`

No fields are added or removed.

#### 3.1.1. Flags

This changes parent [§3.4.2 Flags](../README.md#342-flags). With the amendment, `tfTrustLine` (`0x00000004`) is not a valid flag. Before the amendment, it is valid.

#### 3.1.2. Failure Conditions

##### 3.1.2.1. Data Verification

This changes check 1 of parent [§3.4.4.1 Data Verification](../README.md#3441-data-verification):

1. `fixRemoveNFTokenAutoTrustLine`: The `Flags` field has `tfTrustLine` set. (`temINVALID_FLAG`)

## 4. Rationale

An issuer that wants a transfer fee in an IOU can create the trust line itself. The amendment removes only the flag of new NFTs, because an existing NFT ID contains its flags and cannot change.

## 5. Security Considerations

The amendment removes a way for other accounts to increase the reserve of an NFT issuer. NFTs minted with `lsfTrustLine` before the amendment keep that behavior.
