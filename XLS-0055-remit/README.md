<pre>
  xls: 55
  title: Remit
  description: Atomic Multi-Asset Payments for XRPL Protocol Chains
  author: Richard Holland (@RichardAH)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/156
  created: 2023-12-03
  updated: 2026-12-07
</pre>

# Remit

## 1. Abstract

**_Remit_** is a new payment transactor designed for XRPL Protocol Chains, which allows a sender to send multiple currencies and tokens atomically to a specified destination. It is a push payment that delivers "no matter what" and is designed for retail and Hooks use-cases.

## 2. Specification

XLS-55 depends on the adoption of XLS-35 on the applicable chain: the [`URIToken` ledger entry (XLS-35 §3.1)](../XLS-0035-uritoken/README.md#31-ledger-entry-uritoken) and the [`URITokenMint` fields (XLS-35 §3.2.1)](../XLS-0035-uritoken/README.md#321-fields).

### 2.1. Transaction: `Remit`

#### 2.1.1. Fields

| Field Name      | Required | JSON Type | Internal Type | Default Value | Description                                                                                                                                                                                                           |
| --------------- | -------- | --------- | ------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TransactionType | Yes      | string    | UINT16        | `Remit`       | Identifies this as a `Remit` transaction.                                                                                                                                                                             |
| Account         | Yes      | string    | ACCOUNT       | N/A           | The sender.                                                                                                                                                                                                           |
| Destination     | Yes      | string    | ACCOUNT       | N/A           | The recipient. Does not need to exist. Will be created if doesn't exist.                                                                                                                                              |
| DestinationTag  | No       | number    | UINT32        | N/A           | May be used by the destination to differentiate sub-accounts.                                                                                                                                                         |
| Amounts         | No       | array     | ARRAY         | N/A           | Each of the currencies (if any) to send to the destination, as `AmountEntry` objects with one `Amount` field each. Sender must have funded trustlines for each issued currency. Destination does not need trustlines. |
| URITokenIDs     | No       | array     | VECTOR256     | N/A           | Each of the URITokens (if any) to send to the destination.                                                                                                                                                            |
| MintURIToken    | No       | object    | OBJECT        | N/A           | If included, an inline URIToken to be created and delivered to the destination, for example a receipt. Holds the `URITokenMint` fields `URI`, `Digest`, and `Flags`.                                                  |
| Blob            | No       | string    | BLOB          | N/A           | A hex blob up to 128 KiB to supply to a receiving Hook at the destination.                                                                                                                                            |
| Inform          | No       | string    | ACCOUNT       | N/A           | A third party. If supplied, their Hooks will be weakly executed (but the sender will pay for that execution).                                                                                                         |
| InvoiceID       | No       | string    | HASH256       | N/A           | An arbitrary identifier for this remittance.                                                                                                                                                                          |

Using _Remit_ the sender may send:

- XRP and one or more Issued Currencies (`Amounts`), and/or,
- one or more pre-existing URITokens owned by the sender (`URITokenIDs`) and/or,
- one new URIToken created in-line as part of the transaction (`MintURIToken`).

#### 2.1.2. Transaction Fee

The fee is the standard base fee plus 1 drop for each byte of `Blob`. The sender also pays the execution of the Hooks of the `Inform` account, if present.

#### 2.1.3. Failure Conditions

##### 2.1.3.1. Data Verification

1. `Flags` has a flag other than the universal flags. (`temINVALID_FLAG`)
2. `Destination` is the same as `Account`. (`temREDUNDANT`)
3. `Destination` is the zero account or the "no account" value. (`temMALFORMED`)
4. `Inform` is the same as `Account` or `Destination`. (`temMALFORMED`)
5. `Blob` is larger than 128 KiB (131072 bytes). (`temMALFORMED`)
6. `Amounts` has more than 32 items. (`temMALFORMED`)
7. An item in `Amounts` is not an `AmountEntry` object. (`temMALFORMED`)
8. An `Amount` is zero, negative, or not a valid amount. (`temBAD_AMOUNT`)
9. An `Amount` has a currency code that is not valid (for example `XRP` as an issued currency code). (`temBAD_CURRENCY`)
10. `Amounts` has more than one XRP amount, or more than one amount with the same currency and issuer. (`temMALFORMED`)
11. `MintURIToken` has a field other than `URI`, `Digest`, and `Flags`. (`temMALFORMED`)
12. `MintURIToken` has no `URI`, or `URI` is shorter than 1 byte, longer than 256 bytes, or not valid UTF-8. (`temMALFORMED`)
13. `MintURIToken.Flags` has a flag other than the universal flags and `tfBurnable`. (`temINVALID_FLAG`)
14. `URITokenIDs` is empty, has more than 32 items, or has the same ID more than one time. (`temMALFORMED`)

##### 2.1.3.2. Protocol-Level Failures

1. The `Inform` account does not exist. (`tecNO_TARGET`)
2. The `Inform` account is an AMM account. (`tecNO_PERMISSION`)
3. The destination account has `lsfDisallowIncomingRemit` set. (`tecNO_PERMISSION`)
4. The destination account is an AMM account. (`tecNO_PERMISSION`)
5. The destination account has `lsfDepositAuth` set, and the sender is not preauthorized. (`tecNO_PERMISSION`)
6. The destination account has `lsfRequireDestTag` set, and the transaction has no `DestinationTag`. (`tecDST_TAG_NEEDED`)
7. The sender already issued a `URIToken` with the same `URI` as `MintURIToken`. (`tecDUPLICATE`)
8. The destination owner directory is full. (`tecDIR_FULL`)
9. An item in `URITokenIDs` does not exist, or is not a `URIToken`. (`tecNO_ENTRY`)
10. An item in `URITokenIDs` is not owned by the sender. (`tecNO_PERMISSION`)
11. For an issued currency where the issuer is not the sender or the destination:
    1. The issuer account does not exist. (`tecNO_ISSUER`)
    2. The issuer has a global freeze, or the trust line of the sender or the destination is frozen or deep frozen. (`tecFROZEN`)
    3. The trust line of the sender or the destination has No Ripple set on the issuer side. (`tecPATH_DRY`)
    4. The issuer has `lsfRequireAuth` set, and the trust line of the sender or the destination does not exist or is not authorized. (`tecNO_AUTH`)
12. The transactor does no conversion or pathing. The sender must already have the balances and tokens to send. The sender does not have enough of an issued currency to pay the amount plus the transfer fee. (`tecUNFUNDED_PAYMENT`)
13. The sender does not have enough XRP to pay the XRP amount plus the reserves of the objects that the transaction creates for the destination. (`tecUNFUNDED_PAYMENT`)
14. After the transfer, the sender does not meet its own reserve. (`tecINSUFFICIENT_RESERVE`)

#### 2.1.4. State Changes

**On Success (`tesSUCCESS`):**

1. If the destination does not exist, the sender pays to create it.
2. If the destination does not have the required trust-lines, the sender pays to create these.
3. The exact amounts and tokens are always delivered as specified in the transaction, if validated with code tesSUCCESS.
4. The sender pays all transfer fees on currencies, and the fees are not subtracted from the sent amount.
5. Where the sender pays to create objects, this is a separate amount not taken from the amounts specified in the transaction.
6. The transaction is atomic, either all amounts and tokens are delivered in the exact specified amount or none of them are.
7. When no amounts or tokens are specified, the transaction may still succeed. This can be used to create an account or ensure an account already exists.

#### 2.1.5. Example JSON

```
{
      "TransactionType" : "Remit",
      "Account" : "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
      "Destination" : "raod38dcxe6AGWfqxtZjPUfUdyrkWDe7d",
      "Amounts" : [
         {
            "AmountEntry" : {
               "Amount" : "123"
            }
         },
         {
            "AmountEntry" : {
               "Amount" : {
                  "currency" : "USD",
                  "issuer" : "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh",
                  "value" : "10"
               }
            }
         },
         {
            "AmountEntry" : {
               "Amount" : {
                  "currency" : "ABC",
                  "issuer" : "rpfZurEGaJvpioTaxYpjh1EAtMXFN1HdtB",
                  "value" : "12"
               }
            }
         }
      ],
      "URITokenIDs" : [
         "C24DAF43927556F379F7B8616176E57ACEFF1B5D016DC896222603A6DD11CE05",
         "5E69C2D692E12D615B5FAC4A41989DA1EA5FD36E8F869B9ECA1121F561E33D2A"
      ],
      "MintURIToken" : {
         "URI" : "68747470733A2F2F736F6D652E757269"
      }
}
```

### 2.2. Transaction: `AccountSet`

Users who do not want to receive _Remit_ transactions can either set the _asfDisallowIncomingRemit_ on their accounts or install a Hook that will regulate incoming Remits.

#### 2.2.1. Fields

The fields of this transaction do not change.

#### 2.2.2. Flags

| Flag Name                  | Flag Value                                 | Description                                             |
| -------------------------- | ------------------------------------------ | ------------------------------------------------------- |
| `asfDisallowIncomingRemit` | Not assigned on the XRPL. Xahau uses `16`. | Disallows incoming _Remit_ transactions to the account. |

#### 2.2.3. Transaction Fee

The fee for this transaction does not change.

#### 2.2.4. Failure Conditions

The failure conditions of this transaction do not change.

#### 2.2.5. State Changes

1. If `SetFlag` is `asfDisallowIncomingRemit`, the `lsfDisallowIncomingRemit` flag is set on the `AccountRoot`.
2. If `ClearFlag` is `asfDisallowIncomingRemit`, the `lsfDisallowIncomingRemit` flag is cleared on the `AccountRoot`.

#### 2.2.6. Example JSON

The JSON format of this transaction does not change.

## 3. Rationale

_Remit_ is a push payment for retail and Hooks use cases. The destination gets the exact amounts and tokens in the transaction, or the transaction fails and nothing moves. For this reason:

- The sender pays all transfer fees, the reserve of a new destination account, and the reserves of new trust lines and `URIToken` objects. The destination does not need to prepare its account before it receives a _Remit_.
- One transaction can send XRP, many issued currencies, existing `URIToken` objects, and one new `URIToken` (for example, a receipt). This removes the need for many separate payments, which can partly fail.
- The transactor does no conversion or pathing. The sender must already hold what it sends, so the result is simple to predict.
- A _Remit_ with no amounts or tokens is valid. It can create an account, or make sure an account exists.
- `Blob` gives data to a Hook on the destination. `Inform` runs the Hooks of a third party.

## 4. Security Considerations

Users who receive unwanted _Remit_ transactions can simply burn unwanted URITokens or return unwanted Issued Currencies in order to claim the reserve that was paid by the sender.
