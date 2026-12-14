<pre>
  xls: 45
  title: Prepublish Validator Lists
  description: Future activation date and improved expiration handling of UNLs
  implementation: https://github.com/XRPLF/rippled/pull/3720
  author: Ed Hennis <ed@ripple.com>
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/pull/124
  created: 2020-06-17
  updated: 2026-12-07
</pre>

# Prepublish Validator Lists

## 1. Abstract

Each XRPL server (node) must be configured with a UNL (Unique Node List), which
lists the validating nodes that the server considers trusted. A validator list
includes the public key of the list publisher, a manifest, a signature, a
version, and a base64-encoded blob that contains a UNL.

This document defines version 2 of the VL (Validator List) spec. Compared to
version 1, it adds a future effective date so that nodes in the peer-to-peer
network can switch to a new UNL simultaneously. It also supports publishing
multiple UNLs in one file, allowing future UNLs to be included alongside a
current UNL.

This spec also defines the enforcement of the UNL expiration date so that a
server acts similarly to being amendment-blocked if it has no active valid
UNL.

## 2. Motivation

A UNL has an expiration date. After that date, a server acts as if it has no
validators configured. It cannot fully validate any ledger until it gets an
updated VL.

A v1 UNL is live as soon as a server receives it. Different servers can use
different UNLs until all of them have received the new one. The protocol
broadcast spreads the UNL faster, but it is not synchronous, and it can cause
problems if the network topology is unfavorable. A publisher must also time the
release of a new UNL so that the old one does not expire first.

### 2.1. Version 1 format

The v1 format of the VL file (for example, as downloaded from
https://vl.ripple.com/) is

```
{
  "public_key" : string representing the publisher's hex-encoded master
    public key,
  "manifest" : string representing the base64-encoded manifest
    containing the publisher's master and signing public keys,
  "version": unsigned integer representing the VL format version. In a v1
    file, it is 1,
  "signature": string representing the hex-encoded signature of the blob
    using the publisher's signing key,
  "blob": string representing base64-encoded JSON containing the actual list.
    See below
}
```

The `blob` format is

```
{
  "sequence" : Unsigned integer sequence of this VL. The sequence number
    must increase monotonically. More specifically, validator lists with
    sequences less than the current are ignored,
  "expiration" : Unsigned integer representing the ripple time point when
    this list will no longer be valid,
  "validators" : [
    {
      "validation_public_key" : hex-encoded master public key,
      "manifest" : (optional) base64-encoded validator manifest
    },
    ...Optionally repeats...
  ]
}
```

### 2.2. History

This spec was finalized and implemented in `rippled` version
[1.7.0-b10](https://github.com/XRPLF/rippled/pull/3720) on January 11, 2021. The
original pull request was titled ["Support UNLs with future effective dates:
(UNL v2)"](https://github.com/XRPLF/rippled/pull/3619). The purpose of this XLS
is to make the specification of these changes widely accessible so that related
tooling can be updated. Any further improvements to the VL format should be
defined in a new spec and implemented in `rippled` with a new pull request.

## 3. Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119 and RFC 8174.

### 3.1. Overview of changes

1. A UNL has a future effective date, and a published file can hold multiple
   UNLs. All nodes start using a new UNL at the start of the first consensus
   round whose previous ledger has a close time at or after the effective
   date (the server falls back to the wall clock if necessary, such as when
   the node is not synced).
2. The server enforces the expiration date. A server that has no valid UNL
   enters a state that is similar to being amendment blocked.

### 3.2. Data format

#### 3.2.1. Glossary

| Term or acronym       | Definition                                                                                                                |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| VL                    | **V**alidator **L**ist. Also known as the "UNL", this is the list of validators that a server trusts not to collude.      |
| UNL                   | **U**nique **N**ode **L**ist. Also known as the "VL", this is the list of validators that a server trusts not to collude. |
| UNL file (or VL file) | A file containing a publisher's manifest, public key, etc., and one or more UNLs.                                         |

"[ripple time](https://xrpl.org/docs/references/protocol/data-types/basic-data-types/#specifying-time)"
is the number of seconds since the "Ripple Epoch" of January 1, 2000 (00:00
UTC). This is similar to how the [Unix epoch](https://en.wikipedia.org/wiki/Unix_time)
works, except the Ripple Epoch is 946,684,800 seconds after the Unix Epoch. Do
not convert Ripple Epoch times to Unix Epoch times in 32-bit variables, as this
could lead to integer overflows.

#### 3.2.2. `blob` v2 format

The `blob` v2 format adds a single field to the v1 format (see [Version 1 format](#21-version-1-format)):

```
"effective" : Unsigned integer representing the ripple time point when the
  list will become valid
```

The full `blob` v2 format is:

```
{
  "sequence" : Unsigned integer sequence of this VL. The sequence number
    must increase monotonically. More specifically, validator lists with
    sequences less than the current are ignored,
  "effective" : Unsigned integer representing the ripple
    time point when the list will become valid,
  "expiration" : Unsigned integer representing the ripple time point when
    this list will no longer be valid,
  "validators" : [
    {
      "validation_public_key" : hex-encoded master public key,
      "manifest" : (optional) base64-encoded validator manifest
    },
    ...Optionally repeats...
  ]
}
```

A VL which does not contain an `effective` field is treated as if `effective`
were `0`, i.e. the start of the ripple epoch.

#### 3.2.3. VL v2 file format

Using this `blob` v2 format, the VL v2 file format removes `blob`
and `signature` and adds:

```
"blobs_v2" : [
  {
    "manifest" : OPTIONAL string representing the base64-encoded
      manifest containing the publisher's master and signing public keys,
    "signature": string representing the hex-encoded signature of the blob
      using the publisher's signing key,
    "blob" : string representing the base64-encoded json representation of
      the blob
  },
  ...Optionally repeats...
]
```

The full VL v2 format is:

```
{
  "public_key" : string representing the publisher's hex-encoded master
    public key,
  "manifest" : string representing the base64-encoded manifest
    containing the publisher's master and signing public keys,
  "version": unsigned integer representing the VL format version. Both
    1 and 2 are valid, with 1 signifying the old format, and
    2 signifying the new.
  "blobs_v2" : [
    {
      "manifest" : OPTIONAL string representing the base64-encoded
        manifest containing the publisher's master and signing public keys,
      "signature": string representing the hex-encoded signature of the blob
        using the publisher's signing key,
      "blob" : string representing the base64-encoded json representation of
        the blob
    },
    ...Optionally repeats...
  ]
}
```

A VL file (v1 or v2) MAY also contain a top-level `refresh_interval` field:
an unsigned integer number of minutes until the server fetches the site again.
The server clamps the value to the range 1 minute to 24 hours. If the field is
absent, the server keeps the interval it used before for that site. The
initial interval is 5 minutes. The server reads this field only from a file
that is not malformed.

#### 3.2.4. Validation rules

If the file version is 1, rippled follows
the v1 rules, and if it is 2, rippled follows the v2 rules.

The file is malformed, and the server ignores the whole file, if any of these
is true:

1. The file is not valid JSON or is not an object, the top-level `manifest`
   is missing or is not a string, or `version` is missing or is not an
   integer.
2. `version` is 1, and `blob` or `signature` is missing or is not a string, or
   `blobs_v2` is present.
3. `version` is not 1, and `blobs_v2` is missing, is not an array, is empty,
   or has more than 5 entries, or `blob` or `signature` is present at the top
   level.
4. An entry in `blobs_v2` is not an object, its `blob` or `signature` is
   missing or is not a string, or its `manifest` is present and is not a
   string.

The server then checks the collection as a whole. All `blob`s get the same
result, and none of them is applied, if any of these is true:

1. `version` is not 1 or 2 (`unsupported_version`).
2. The top-level `manifest` is longer than the base64 encoding of 358 bytes
   (480 characters), cannot be decoded, or has an invalid signature
   (`invalid`).
3. The master public key of the top-level `manifest` is not in
   `[validator_list_keys]` (`untrusted`).

The server validates all `blob`s independently, in the order they appear. Each
`blob` gets one of the [list dispositions](#326-list-dispositions). The checks
for one `blob` are, in order:

1. The manifest for the `blob` is its own `manifest` if present, otherwise
   the top-level `manifest`. If that manifest is longer than 480 base64
   characters or cannot be decoded, the result is `invalid`.
2. If the master public key of that manifest is not the master public key of
   the top-level `manifest`, the result is `invalid`.
3. The server applies the manifest to its publisher manifest cache. If the
   cache accepts the manifest and it revokes the master key, the server
   removes the publisher's lists, including all future VLs, and the result is
   `untrusted`. A revocation manifest that the cache does not accept also
   gives `untrusted`, but the server does not remove the lists. If the
   publisher key is revoked, the server has no signing key for it, or the
   cache rejects the manifest as invalid (bad signature, or no signing key),
   the result is `untrusted`. The server saves a newly accepted revocation
   manifest in its wallet database. Other manifest results do not cause a
   failure.
   For example, with a stale manifest (a sequence not greater than the
   manifest the server already has), the server checks the `blob` with the
   signing key of the manifest it already has.
4. If `signature` is not valid hex, or is not a valid signature of the decoded
   `blob` by the publisher's signing key, the result is `invalid`.
5. If the decoded `blob` is not valid JSON, or `sequence`, `expiration`, or
   `validators` is missing, or `effective` is present and is not an integer,
   or `validators` is not an array, the result is `invalid`. `sequence`,
   `effective`, and `expiration` MUST be integers from 0 to 2^31 - 1. A larger
   value makes the result `invalid`. A negative value makes the server stop
   processing the file or message at that `blob`: the site status is
   `invalid`, and a peer that sent it is charged.
6. If `expiration` is not greater than `effective`, the result is `invalid`.
   Clients MAY process the other `blob`s in the file as if the blob with that
   sequence were not present.
7. If `sequence` is less than the sequence of the `current` VL, the result is
   `stale`. Before the server has a `current` VL from a publisher, the
   sequence of `current` is 0, so a VL with sequence 0 is `same_sequence`.
8. If `sequence` is equal to the sequence of the `current` VL, the result is
   `same_sequence`.
9. If `expiration` is not later than the server's clock, the result is
   `expired`. The server still stores this VL as `current`, and marks the
   publisher as expired, not available. The validators of this VL are listed,
   and count toward `[validator_list_threshold]`. This result does not put the
   server in the [UNL-blocked state](#333-unl-blocked-state), but the server
   cannot leave that state while the publisher is not available.
10. If `effective` is later than the server's clock, the result is `pending`
    or `known_sequence` (see [List dispositions](#326-list-dispositions)).
11. Otherwise the result is `accepted`.

In `validators`, the server skips an entry that is not an object or whose
`validation_public_key` is not a string. It logs and skips a
`validation_public_key` that is not a valid hex public key. A validator
`manifest` that is not a string is ignored. When a VL becomes `current`, the
server applies each validator `manifest` in it to its validator manifest cache
if the master key of that manifest is listed. It ignores the other validator
manifests.

If the `manifest` is not present in a `blobs_v2` array entry, then the
top-level `manifest` is used when checking the signature. This allows
a publisher to keep any old, `blob`s and their `signature`s if they ever need
to update their manifest. Most publishers will only need to use this field
very rarely.

To prevent potential abuse and attacks,
**any VL collection with more than 5 entries is malformed.**

The processor can safely ignore any older VLs, including any that are
expired, or which have a lower sequence number than the `current`.

#### 3.2.5. Configuration

The server reads these sections from the config file, or from the file that
`[validators_file]` names (default `validators.txt` in the directory of the
config file). If that file exists, it MUST contain `[validators]`,
`[validator_keys]`, or `[validator_list_keys]`. In standalone mode, the server
does not read these sections.

| Section                      | Content                                                                                                                                                                                                                                                                                                                                                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[validator_list_sites]`     | URIs from which the server downloads VL files. The schemes are `http`, `https`, and `file`. If this section has entries, `[validator_list_keys]` MUST also have entries.                                                                                                                                                                                    |
| `[validator_list_keys]`      | Hex-encoded master public keys of the trusted VL publishers. The server rejects an invalid key at startup, and ignores a duplicate key.                                                                                                                                                                                                                     |
| `[validator_list_threshold]` | The number of publisher lists that must contain a validator before the server trusts it. The server does not trust a validator whose manifest is revoked. It MUST NOT exceed the number of `[validator_list_keys]`. If it is absent or `0`, the value is 1 with fewer than 3 publishers, and otherwise half the number of publishers (rounded down) plus 1. |
| `[validators]`               | Base58 node public keys of validators that the server trusts without a publisher. Each key MAY have a comment after it. These keys never expire. `[validator_keys]` entries are added to this section. The server also trusts the master key of its own validator key.                                                                                      |

The server follows at most 3 HTTP redirects (status 301, 302, 307, or 308) for
one site, and a redirect MUST use `http` or `https`. After a permanent redirect
(301 or 308), the server fetches the new location from then on. A request that
does not complete in 20 seconds is canceled. Section `[vl]` with `enabled = false` turns off the
[`/vl/` endpoint](#336-expand-vl-url-handling). The default is `true`.

#### 3.2.6. List dispositions

The server reports the result of processing each VL as one of these values,
for example in the `last_refresh_status` field of the
[`validator_list_sites`](#335-reporting) RPC. They are in order from the best
result to the worst. When a file or message has more than one `blob`, the
server uses the best result for the site status.

| Value                 | Meaning                                                                                                                    |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `accepted`            | The VL is valid and effective. It is now `current`.                                                                        |
| `expired`             | The VL is expired, but has the largest non-pending sequence seen. It is now `current`, and the publisher is not available. |
| `pending`             | The VL becomes effective in the future, and is new. It is stored in `remaining`.                                           |
| `same_sequence`       | The VL has the same sequence as `current`. It is ignored.                                                                  |
| `known_sequence`      | The VL becomes effective in the future, and its sequence was already seen. It is ignored.                                  |
| `stale`               | The publisher is trusted, but the sequence is less than the sequence of `current`. It is ignored.                          |
| `untrusted`           | The publisher key is not trusted, or is revoked. It is ignored.                                                            |
| `unsupported_version` | The file or message version is not supported. It is ignored.                                                               |
| `invalid`             | The format, manifest, or signature is not valid. It is ignored.                                                            |

A future VL is `pending`, not `known_sequence`, if one of these is true:

- The server has no VL from this publisher yet.
- Its `sequence` is larger than the largest sequence seen from this publisher.
- It is not already in `remaining`, and its `effective` is earlier than the
  `effective` of the VL with the largest sequence seen.

### 3.3. Server behavior

When the server downloads a v2 VL file from a URL (web or file) or receives a
protocol message with more than one VL, it stores all valid and potentially
valid current and future VLs. This can include VLs already in memory in
addition to the ones downloaded (this is relevant when a peer splits a single
file into multiple messages).

After each publisher's VLs are processed, the server writes them to a cache
file named `cache.<hex publisher key>` in the `database_path` directory. The
file uses the highest `version` received from that publisher, and version 2
if any future VL is stored. The file also has `public_key` and a
`refresh_interval` of 1440 minutes (24 hours). If `[validator_list_sites]` is
empty, or the fetch of an `http` or `https` site fails or returns a file that
is malformed, the server adds the cache file of each publisher that has no
available VL as a `file://` site. If the fetch fails with a network error or
with an HTTP status other than 200 or a redirect, the server fetches the site
again after 30 seconds.

After the server processes new VLs, it broadcasts them to peers. It broadcasts
the same set of VLs that it stores, and it does not send VLs that it believes
the peer already has. The server broadcasts if the best result is `accepted`,
`expired`, `pending`, `same_sequence`, or `known_sequence`, and the publisher
is available or expired. When an inbound peer connects, the server sends it all
of the VLs of each available publisher.

Before each consensus round, the server checks the effective date of the next
VL and the expiration date of the current VL, based on the previous ledger
close time if reasonable or the wall clock if not (see
[Expiration and automatic rotation](#332-expiration-and-automatic-rotation)).
It rotates to the next VL if it is effective, and broadcasts it to peers that
do not have it. If the `current` VL of an available publisher has expired, including a VL that
was just moved from `remaining` and is already expired, the
server enters the [UNL-blocked state](#333-unl-blocked-state), which is similar
to being amendment blocked. Unlike the amendment blocked state, the
UNL-blocked state ends if the server downloads or receives a valid active VL.

RPC methods that report the amendment blocked state also report the
UNL-blocked state.

The `/vl/` peer endpoint returns a v1 or v2 list, selected by a version number
in the path. Similar to broadcast messages, the server builds the v2 list from
the stored current and future VLs (see
[Expand `/vl/` URL handling](#336-expand-vl-url-handling)).

#### 3.3.1. Current and remaining VLs

For each publisher, the stored VLs are a `current` VL and a list of
`remaining` VLs.

The `current` VL is the one which

1. Has the largest sequence number that
2. Has ever been effective (the `effective` date is absent or in the past).
   - If this VL has expired, all VLs with previous sequence numbers will
     also be considered expired, and thus there is no valid VL until
     one with a larger sequence number becomes effective.

The `remaining` list holds any relevant VLs which have a larger sequence
number than `current`. By definition they all have an `effective`
date in the future. The server finds the relevant VLs by sorting them by
sequence number, then iterating over the list and removing any VLs for
which the following VL (ignoring gaps) has the same or earlier
`effective` date.

If a series of VLs is created such that the `expiration` date of one
is later than the `effective` date of the following VL, then that contiguous
series of VLs won't expire until the `expiration` date of the last
VL of the chain, regardless of any gaps in their sequence numbers.

A "well-behaved" publisher is expected to maintain their VL file to reduce
the need for rippled to drop any VLs. Their VLs are published such
that VL sequence `n` is effective before VL sequence `n+1`. If
pending VL sequence `n` needs to be replaced, it may be replaced with
`n+1` with an earlier `effective` date, but sequence `n` should be
removed from the published site.

Publishers should always use a new `sequence` when publishing a new list, even if
it's not yet effective.

#### 3.3.2. Expiration and automatic rotation

Before starting a new consensus round, the VLs are checked against the
`closeTime` of the previous ledger (the parent of the new round).

For all time comparisons, if the wall clock time is more than 30 seconds
ahead of the `closeTime`, the server uses it instead.

- While iterating over the publisher lists, if the first entry in `remaining`
  has an `effective` date at or before the `closeTime`, then the last entry in
  `remaining` with an `effective` date at or before the `closeTime` is moved
  to `current`, and the publisher is marked as available. That entry, and all
  entries before it, are removed from `remaining`. If the new `current` VL is
  already expired, it has no validators. The expiration check in the next item
  applies to it.
- Additionally, the server compares the `expiration` to the `closeTime`. If
  the publisher is available and the `current` VL's `expiration` is at or
  before the `closeTime`, the server removes the
  publisher's validators, marks the publisher as expired, and enters the
  [UNL-blocked state](#333-unl-blocked-state).
- If every publisher is available after this check, the server leaves the
  UNL-blocked state.
- If the server has configured publishers or validators, and the number of
  trusted validators is 0, the server also enters the UNL-blocked state. This
  addresses the scenario where all the publisher manifests are revoked.
- Finally, the server broadcasts any updated `current` VLs to peers that do not
  have them, so that they can get on the new VL as soon as possible.

The quorum is the number of trusted validations that a ledger needs before
the server treats it as validated. If the `--quorum` command-line option is
set, the server uses that value. Otherwise, if publishers are configured and
the number of publishers that are not available is at least the smaller of
`[validator_list_threshold]` and (the number of publishers minus
`[validator_list_threshold]` plus 1), the quorum is the largest possible
value, so that no ledger can reach it. Otherwise the quorum is the larger of
80% of the trusted validators that are not on the negative UNL and 60% of all
trusted validators, each rounded up.

When computing the next expiration time, starting with `current` and continuing into
`remaining`, find the last VL where the `effective` date overlaps with
the `expiration` date of the previous. Use that VL's `expiration` date
in the return value calculation. The server's expiration time is the earliest
of these values over all publishers. If any configured publisher has no VL,
the expiration time is unknown. Validators in `[validators]` never expire.

#### 3.3.3. UNL-blocked state

Entering the UNL-blocked state also sets the operating mode to
`CONNECTED`. While the server is blocked, its operating mode cannot go above
`CONNECTED`. This parallels the amendment blocked state except that the
UNL-blocked state can be cleared.

Wherever the server checks the amendment blocked state, except where it
reports that state, it treats the server as blocked if it is amendment
blocked or UNL-blocked. A blocked server does not validate, and does not set
the amendment blocked state. At the reporting sites, the UNL-blocked state is
reported separately:

- Each RPC method that requires a synced server fails with the error
  `unlBlocked` (code 80, message "Validator list expired.", HTTP status 503).
  If the server is also amendment blocked, the error is `amendmentBlocked`.
- `server_info` and `server_state` include a warning with `id` 1003 in the
  `warnings` array.
- The HTTP status page for load balancers returns HTTP status 500 with the
  reason "No valid validator list available".

Separately, a validator stops validating if its configured VLs have an
unknown or past expiration time, unless it runs in standalone mode.

The server enters the UNL-blocked state when a VL expired, as
[described above](#332-expiration-and-automatic-rotation). A VL that is
already expired when the server receives it does not put the server in this
state. When a new VL is
accepted, the server iterates over _all_ of the known publishers. If all of
them are available, it clears the UNL-blocked state. The server also clears
the state at the start of a consensus round if all publishers are available,
for example after a future VL becomes `current`. These are the only
mechanisms that allow a node to resume normal operation if a VL expires
without a replacement.

#### 3.3.4. Protocol changes for V2 UNL broadcasts

Peers send VLs in the `TMValidatorListCollection` message (message type
`mtVALIDATOR_LIST_COLLECTION`, value 56). It mimics the v2 file format, so that
the `manifest` is sent only once:

```
message ValidatorBlobInfo
{
  optional bytes manifest = 1;
  required bytes blob = 2;
  required bytes signature = 3;
}
message TMValidatorListCollection
{
  required uint32 version = 1;
  required bytes manifest = 2;
  repeated ValidatorBlobInfo blobs = 3;
}
```

Every supported peer protocol version (2.2 and 2.3) supports this message. The
server sends `version` 2 if the stored version is lower than 2. The older
`TMValidatorList` message, which held one VL, is no longer part of the
protocol: message type 54 is reserved and is not reused.

The server builds the `TMValidatorListCollection` from the stored VLs. It
creates one `ValidatorBlobInfo` for each `blob`, and fills the `blobs` array in
the `TMValidatorListCollection`. For each peer, it sends only the VLs the peer
has not seen: the VLs with a sequence larger than the last sequence sent to or
received from that peer.

Before sending, the server checks the message size. If the size is larger than
the message size limit (64 MB), the server splits the array of
`ValidatorBlobInfo`s in half until each part is small enough. A message with a
single `blob` is not split further. If that message is still larger than the
limit, the server does not send it.

When the server receives a `TMValidatorListCollection`, it checks it as
follows, and charges the peer for bad data:

1. Before it parses the message, the server drops a message whose `blobs` has
   more than 5 entries.
2. If `version` is less than 2, the server ignores the message.
3. If `blobs` is empty, the server ignores the message.
4. If the top-level `manifest` or any `blob` `manifest` is longer than 480
   characters, the server ignores the message.
5. If the server already received the same message, it ignores it.
6. Otherwise, the server processes the message as it processes a VL file, and
   [broadcasts](#33-server-behavior) the result. It records the largest
   sequence from that publisher for the peer, if the best result is
   `accepted`, `expired`, or `pending`.

#### 3.3.5. Reporting

There are three reports that return validator information through the RPC
interface. All of them report times as text in UTC, except
`validator_list_expires` in `server_state`, which is in ripple time.

- The server information report (`server_info` and `server_state`)
  - Reports only the next expiration time, as described in
    [Expiration and automatic rotation](#332-expiration-and-automatic-rotation),
    and only to an admin request. A public request gets none of these fields.
    The RPC method selects the format, not a request parameter. `server_info`
    returns `validator_list` with `count`, `expiration`, and `status`.
    `server_state` returns `validator_list_expires` in ripple time, or `0` if
    unknown.
- The validator list report (the admin `validators` method)
  - `validator_list` has `count` (the number of publishers, plus 1 if
    `[validators]` has keys), `expiration` (the next expiration time, `never`,
    or `unknown`), `status` (`active`, `expired`, or `unknown`), and
    `validator_list_threshold`.
  - This report includes information about all of the VLs of each
    publisher in the JSON `publisher_lists` array of objects. Each object has
    `pubkey_publisher` and `available`.
  - Each object has the fields of the `current` VL: `uri`, `seq`,
    `expiration`, `effective` (if the VL has an `effective` date), and `list`.
    It also has `version`, the highest VL format version received from that
    publisher. If the server has no VL from the publisher, the object has only
    `pubkey_publisher`, `available`, `uri`, and an empty `list`.
  - If the publisher has future VLs, the object has a `remaining` array. Each
    entry has the same fields as `current`, with `effective`, and without
    `version`.
  - The report also has `validation_quorum`, `local_static_keys`,
    `trusted_validator_keys`, `signing_keys`, and `NegativeUNL` (if it is not
    empty).
- The site report (the admin `validator_list_sites` method)
  - `validator_sites` is an array with one object for each site in
    `[validator_list_sites]`: `uri` (followed by `(redirects to <URI>)` after a
    permanent redirect), `next_refresh_time`, `refresh_interval_min`,
    and, after the first fetch, `last_refresh_time` and `last_refresh_status`.
    `last_refresh_status` is one of the
    [list dispositions](#326-list-dispositions). It is the best result of the
    `blob`s in the file, or `invalid` if the fetch failed.
    `last_refresh_message` holds the error text if the fetch failed.

#### 3.3.6. Expand `/vl/` URL handling

A request sent on the peer port to `/vl/{public key}` returns the current VL
for the publisher with that public key. This behavior is backward compatible.

The URL format is `/vl[/{version}]/{public_key}`, where `version` is optional
and defaults to 1. `public_key` is the hex-encoded master public key of the
publisher.

If version is 1, the endpoint returns a version 1 JSON object, using the
values from `current`. If the `current` VL has its own `manifest`, that
manifest is the top-level `manifest`.

If version is 2, the endpoint returns a version 2 JSON object as
described [above](#323-vl-v2-file-format), building the `blobs_v2` array from `current`
and `remaining`. Both versions include `public_key`.

The endpoint returns these HTTP status codes:

| Status | Condition                                                                                                                                                |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 200    | The publisher is available. The body is the VL file.                                                                                                     |
| 400    | `version` is not a number, `public_key` is empty, or `version` is not 1 or 2.                                                                            |
| 404    | `public_key` is not a valid public key, is not in `[validator_list_keys]`, or the publisher has no available VL (for example, it is expired or revoked). |

## 4. Rationale

### 4.1. Pros and cons of the v2 format

Pros of the new format:

- By signing each `blob` separately, the VL file can be modified to
  move the `blob`s around in the `blobs_v2` array as older `blob`s expire
  and new `blob`s are added without requiring any extra signing.
- The objects in the `blobs_v2` array don't necessarily need to be in
  order, but it simplifies maintenance if they are.
- Old `blob`s can be left in the `blobs_v2` array without causing any harm, as
  long as a more recent blob has already been added. In other words, old data
  can be cleaned up when it's convenient.

Cons:

- Each `blob` needs to be signed separately, even if they are all built at
  once.

### 4.2. Roads not taken

#### 4.2.1. Migration options

The spec did not adopt these options, because the risk of a v1 node seeing
and processing a v2 node before it is effective was deemed unacceptable.

##### 4.2.1.1. Implement backward compatibility

The UNL file format would allow multiple versions simultaneously. The v1 data
would be in the top-level `blob` and `signature` fields. The v2 data would be
in a single new top-level `blobs_v2` field, described above.

The `blob` v2 format only adds fields to the v1 format, which existing v1
parsers ignore, so the file would be backward compatible.

Older rippled nodes could use the new format VL without any problems until
they get upgraded or are amendment blocked for another reason.

If `version` is 1, then `blob` and `signature` MUST be present, and are
treated as if they are included in the `blobs_v2` array, even if there is no
`blobs_v2` array, or it is empty. This avoids data duplication and allows
for backward compatibility.

If `version` is 2, then `blobs_v2` MUST be present, and the file is
malformed if either `blob` or `signature` is present, though clients MAY
ignore them.

Pros:

- With `version` 1, the file is both forward and backward compatible.
  Since older clients ignore the `effective` date, the VL is valid as long as
  it is not expired.

Cons:

- To maintain backward compatibility with `version` 1, the "next" `blob`
  (i.e. the first blob listed in `blobs_v2`) has to be manually moved
  into the top level `blob` and `signature` sometime between the
  new VL's `effective` and the old VL's `expiration`. Until this is done,
  old clients use the outdated VL. Newer nodes could mitigate this if they
  broadcast the updated VL to older nodes when they switch.
- If an older node ever sees a v2-formatted blob, it starts using it
  immediately, regardless of the `effective` date. Because this
  information can be sent via protocol messages, a buggy or malicious
  peer could cause this to happen prematurely.

Once the network has moved on to the point that older versions of rippled can
not function (e.g. because they are amendment blocked), publishers
can change their `version` number to 2, and stop populating the top-level
`blob` and `signature` fields.

##### 4.2.1.2. Distinct versioning with optional URL migrations

Instead of handling the migration in the file and rippled code, this
option would allow the publisher to _optionally_ publish two UNL files at
separate URLs. For example: https://vl.ripple.com (for v1) and
https://vl.ripple.com/v2 (for v2, obviously).

Each version would be interpreted strictly - it is either v1 or v2,
though v1 interpreters would ignore the `effective` field in the blob if
it is present.

If the publisher chooses to publish multiple UNLs simultaneously, they
are responsible for manually moving the current UNL to the v1 file
at the appropriate time.

To assist with migration of nodes, the option would define a hard-coded path,
`/v2`. For every URL in `[validator_list_sites]` that does not contain that
substring, rippled would add both the original URL and the URL with the path
appended to the list of UNL download sites. For example, if the config
file contains

```
[validator_list_sites]
https://vl.ripple.com
```

Then rippled would attempt to use both https://vl.ripple.com and
https://vl.ripple.com/v2.

But if the config file contains

```
[validator_list_sites]
https://vl.ripple.com/v2
```

Then rippled would use only https://vl.ripple.com/v2.

The option would add a boolean configuration option to the validators.txt
processing named `[use_validator_site_suffix]` that defaults to true, but
that node operators can override to explicitly disable this behavior.

Pros:

- Simplifies rippled code and file processing because there is no need to
  worry about conditional processing.

Cons:

- If the publisher publishes both v1 and v2 UNLs simultaneously, and
  does not use the default suffix, operators using their v2 UNL have
  to manually change their config file.
- Like with the "backward compatibility" option, to maintain backward
  compatibility with `version` 1, the "next" `blob`
  (i.e. the first blob listed in `blobs_v2`) has to be manually
  moved into the v1 file sometime between the new VL's `effective` and
  the old VL's `expiration`. Until this is done, old clients use the
  outdated VL. Newer nodes could mitigate this if they broadcast the
  updated VL to older nodes when they switch.
- By default rippled would make twice as many requests to the publishers'
  websites. This is not much, since requests are only made every
  5 minutes, but it may still be significant enough to mention.
- If an older node ever sees a v2-formatted blob, it starts using it
  immediately, regardless of the `effective` date. Because this
  information can be sent via protocol messages, a buggy or malicious
  peer could cause this to happen prematurely.

## 5. Backwards Compatibility

This spec was carefully designed and implemented to ensure that there are no backward compatibility issues.

:bangbang: Support for XLS-45 has been fully deployed across all XRPL Mainnet
nodes.

This is because, after the "UNLv2" implementation was included in a release,
amendments from that release (or later) have been enabled. For details, see
[Amendment Blocked Servers](https://xrpl.org/docs/concepts/networks-and-servers/amendments/#amendment-blocked-servers).

### 5.1. Migration strategy

**The server does not implement a migration strategy in code.**

This is the simplest option. The server does not change the files or modify
the URLs. It leaves the decision of when and how to migrate to publishers. If a
publisher wants to publish both versions simultaneously, the publisher needs
to communicate different URLs to operators. If not, the publisher can wait
until an appropriate time (e.g. when enough nodes have upgraded, or to
pressure nodes to upgrade), and then make a single clean switchover from v1 to
v2.

Pros:

- Keeps rippled code simple

Cons:

- Adoption will probably be delayed until some other "limiting event" or
  synchronization point happens which forces all nodes to upgrade. This
  will most likely be when an amendment is enabled that no v1-only nodes
  support.

Peer protocol version 2.1, which sent only the `current` VL in a
`TMValidatorList` message, is no longer supported. All connected peers receive
`TMValidatorListCollection` messages.

See [Roads not taken](#42-roads-not-taken) for descriptions of some other migration
strategies that were considered and rejected.

## 6. Reference Implementation

This spec is implemented in rippled in commit
[4b9d3ca](https://github.com/XRPLF/rippled/commit/4b9d3ca7de7c5758fbd6ae774c74196fa6b4268c),
released in [1.7.0-b10](https://github.com/XRPLF/rippled/pull/3720).
[rippled #7432](https://github.com/XRPLF/rippled/pull/7432) later removed peer
protocol version 2.1 and the `TMValidatorList` message.

[Appendix B](#appendix-b-rippled-implementation-notes) describes the `rippled` changes.

## 7. Security Considerations

### 7.1. Limit on future UNLs

The number of future UNLs is limited to mitigate some potential attacks: any VL
collection with more than 5 entries is considered malformed (see
[Validation rules](#324-validation-rules)).

### 7.2. Reactivation of old VLs

If the `current` VL has expired, all VLs with previous sequence numbers are
also considered expired (see [Current and remaining VLs](#331-current-and-remaining-vls)).
This is to prevent erroneous or intentional "funny business" allowing old VLs
to reactivate.

### 7.3. Stale manifests

If the VL processing sees a `stale` manifest, where the public key has not
been completely revoked, the server uses it without a problem: it checks the
signature with the signing key of the newest manifest it has. The server does
not treat a list with a `stale` manifest as `untrusted` (see
[A.1](#a1-can-a-stale-manifest-make-a-vl-untrusted)).

### 7.4. Peer messages

A peer can send VLs at any time. The server limits the cost of each message:
it rejects a message with more than 5 `blob`s or an oversized manifest before
it checks any signature, and it ignores a message it has already received. It
charges the peer for a message that fails one of the receive checks in
[Protocol changes](#334-protocol-changes-for-v2-unl-broadcasts). For a message
that it processes, it charges the peer once, by the worst result of its
`blob`s: `same_sequence`, `known_sequence`, `stale`, `untrusted`,
`unsupported_version`, or `invalid`. The server relays only VLs that pass the checks in
[Validation rules](#324-validation-rules).

# Appendix

## Appendix A: FAQ

### A.1. Can a stale manifest make a VL untrusted?

No. A server accepts a VL whose manifest is `stale`, meaning the manifest has a
sequence that is not greater than the newest manifest the server has for that
publisher. It checks the `blob` signature with the signing key of the newest
manifest. Treating a list with a `stale` manifest as `untrusted` is a possible
future extension. It needs a change in rippled, and a new spec or an update to
this spec.

## Appendix B: rippled implementation notes

These notes describe how `rippled` 3.5.0 implements the
[Specification](#3-specification). Where they differ from the Specification, the
Specification is correct.

### B.1. Data structures

`ValidatorList` stores the published VLs by the master public key of the
publisher:

```C++
// Published lists stored by publisher master public key
HashMap<PublicKey, PublisherListCollection> publisherLists_;
```

A `PublisherList` is one VL. Its `validFrom` member holds the `effective` date
(`0` if the VL has no `effective` field) and its `validUntil` member holds the
`expiration` date. A `PublisherListCollection` holds the VLs of one publisher:

```C++
struct PublisherListCollection
{
  PublisherStatus status;
  PublisherList current;
  // Keyed by sequence
  std::map<std::size_t, PublisherList> remaining;
  // The largest sequence seen
  std::optional<std::size_t> maxSequence;
  // ...
};
```

### B.2. File processing

`ValidatorSite::parseJsonResponse` reads the top-level fields of the file and
calls `ValidatorList::parseBlobs`. It returns a vector of `ValidatorBlobInfo`
(`blob`, `signature`, and an optional `manifest`): one entry for the top-level
`blob` and `signature` of a v1 file, or one entry for each element of
`blobs_v2` in a v2 file. `parseJsonResponse` passes the vector, the top-level
`manifest`, the `version`, the site URI, and a hash of the data to
`ValidatorList::applyListsAndBroadcast`, together with the overlay, the hash
router, and `NetworkOPs`.

`applyListsAndBroadcast` calls `applyLists`, which takes the mutex, checks the
top-level manifest, and passes each `ValidatorBlobInfo` to `applyList`. `applyList`
checks the manifest of the `blob`, calls `verify` to check the manifest
disposition and the signature, and updates the `PublisherListCollection`. The
checks and the resulting dispositions are in
[Validation rules](#324-validation-rules) and
[List dispositions](#326-list-dispositions). An `accepted` or `expired` VL
replaces `current`. A `pending` VL is stored in `remaining`. More than one VL
of a file can become `current` as the file is processed, because each later VL
overwrites the earlier one.

After all `blob`s are processed, `applyLists` removes the entries of
`remaining` that are not relevant (see
[Current and remaining VLs](#331-current-and-remaining-vls)), writes the cache
file, and computes the hash of the collection. It returns the best disposition
of the `blob`s, with the publisher information.

`applyListsAndBroadcast` then calls
[`NetworkOPs::clearUNLBlocked`](#b6-stopping-and-resuming-operations-on-expiration)
if the best disposition is `accepted` and every known publisher is available.
Finally, it broadcasts the VLs of the publisher if the conditions in
[Server behavior](#33-server-behavior) hold.

The `pending` and `known_sequence` dispositions correspond to `accepted` and
`same_sequence` in the way the decision is made and in the way the VL is
treated. A `pending` VL is treated as new. A `known_sequence` VL is treated as
if it is held in the `PublisherListCollection`, even if it is not. This
prevents a publisher from "rewriting the future" by replacing an already
published `sequence` number or by filling in a gap.

`verify` applies the manifest to the publisher manifest cache. A revoked
publisher key, a missing signing key, or an invalid manifest makes the VL
`untrusted`. A manifest that is not accepted for another reason, such as a
`stale` manifest, does not make the VL fail. A publisher that increments its
manifest sequence number should re-sign all valid `blob`s, publish them with
their new signatures, and not populate the `manifest` field of the entries in
`blobs_v2`.

### B.3. Reading and writing cache files

`ValidatorList::cacheValidatorFile` writes the cache file (for example
`cache.ED2677ABFFD1B33AC6FBC3062B71F1E8397C1505E1C42C64D11AD1B28FF73F4734`) to
the `database_path` directory. It calls `buildFileData`, which builds the JSON
object with `manifest`, `version`, and `public_key`. For version 2, `blobs_v2`
holds `current` and then `remaining` in sequence order. `cacheValidatorFile`
adds `refresh_interval`. `getAvailable` also calls `buildFileData`, so the
cache file and the `/vl/` response have the same format, except for
`refresh_interval`.

Reading a cache file does not need extra code, because the same code path
processes files and http(s) URLs.

### B.4. Protocol changes

The supported peer protocol versions (2.2 and 2.3) support the
`TMValidatorListCollection` message (see
[Protocol changes](#334-protocol-changes-for-v2-unl-broadcasts)).
`ValidatorList::buildBlobInfos` builds a map from sequence to
`ValidatorBlobInfo` from the `PublisherListCollection`. The `Peer` object
keeps the latest sequence sent to that peer. To avoid building the same
message more than once, `broadcastBlobs` groups peers by their latest
sequence. The size check uses `Message::totalSize`.

When the server receives a `TMValidatorListCollection`, `ValidatorList::parseBlobs`
builds the `ValidatorBlobInfo` vector from the `blobs` member of the message,
and the server passes it to `ValidatorList::applyListsAndBroadcast`.
[rippled #7432](https://github.com/XRPLF/rippled/pull/7432) removed the
`TMValidatorList` message.

### B.5. Expiration and automatic rotation

There are two functions that check the VL `expiration`:

- `ValidatorList::expires`
- `ValidatorList::updateTrusted`

#### B.5.1. `ValidatorList::expires`

`expires` does not rotate VLs. It computes the next expiration time as
described in
[Expiration and automatic rotation](#332-expiration-and-automatic-rotation).

#### B.5.2. `ValidatorList::updateTrusted`

`updateTrusted` takes the `closeTime` of the previous ledger and a reference to
`NetworkOPs`. `NetworkOPsImp::beginConsensus` passes
`closingInfo.parentCloseTime`.

If the `current` VL of an available publisher has expired, `updateTrusted`
calls `removePublisherList` with the
reason `Expired` and then
[`NetworkOPs::setUNLBlocked`](#b6-stopping-and-resuming-operations-on-expiration).
This happens even if another publisher is configured and available. The server
leaves the UNL-blocked state only when every publisher is available, so the
expiry of one publisher keeps the server blocked until that publisher has a
valid VL again. (`ValidatorList::verify` also calls `removePublisherList`,
with the reason `Revoked`. That does not set the UNL-blocked state by itself.)

If at the end of `updateTrusted` the number of trusted validators is 0 and
publishers or validators are configured, `updateTrusted` also calls
`NetworkOPs::setUNLBlocked`.

### B.6. Stopping and resuming operations on expiration

`NetworkOPsImp` has a `std::atomic<bool> unlBlocked_{false};` member.
`setUNLBlocked` sets the flag and sets the operating mode to `CONNECTED`.
`clearUNLBlocked` clears it. `isUNLBlocked` returns the value of the flag. This
parallels `setAmendmentBlocked` except that the flag can be cleared.

`NetworkOPs::isBlocked()` returns `isAmendmentBlocked() || isUNLBlocked()`. The
non-reporting call sites listed in
[Expiration call tree](#d2-expiration-call-tree) call `isBlocked()`, and `setMode`
uses it to cap the operating mode. The reporting sites call `isUNLBlocked`
separately and report that result.

`setUNLBlocked` is called when a VL has expired, as
[described above](#b52-validatorlistupdatetrusted). `clearUNLBlocked` is called
when a downloaded VL is accepted and all publishers are available (in
`ValidatorList::applyListsAndBroadcast`, see
[File processing](#b2-file-processing)), and at the start of a consensus round
when all publishers are available (in `ValidatorList::updateTrusted`).

### B.7. Reporting

Two functions return validator information for reporting through the RPC
interface:

- `NetworkOPsImp::getServerInfo` builds the server information report. It
  reports the next expiration time as `expiration` (`validator_list_expires`
  in `server_state`).
- `ValidatorList::getJson` builds the validator list report. It loops over all
  the publishers.

### B.8. `/vl/` URL handling

`ValidatorList::getAvailable` takes the version number. It returns the JSON
object for the requested version, or no value if the publisher key is not valid,
not known, or not available.

## Appendix C: UNL-tool changes (signer)

### C.1. Handling of the `effective` date in the UI and the resulting `blob`

When a publisher signs a UNL, the "unl-tool" prompts for the "sequence number"
and "validity in days". It adds the "validity" value to the current date to
compute the expiration date, rounded to midnight UTC. It then builds the `blob`
JSON, stringifies it, base64 encodes it, and signs it.

To support version 2, the unl-tool needs a prompt for the effective date and a
changed prompt for the expiration date. The workflow is:

- Prompt "Sequence number:", read the unsigned int value.
- Prompt "Delay until effective in days:", read the unsigned int value.
  - The `effective` time value is computed from today plus this
    value, rounded _down_ to midnight UTC, then converted to
    "ripple time".
  - If the value is 0, the `effective` field is not populated.
- Prompt "Expiration after effective in days:", read the unsigned int value.
  - The `expiration` time value is computed from the `effective`
    time plus this value. Rounding is not necessary since the process
    adds whole days to a time that is already at midnight UTC.
  - A value of 0 is invalid and causes an error or reprompt.
- Once the JSON is built, with or without the `effective` field, the
  signing process continues unmodified.

The unl-tool is a separate tool. It is not part of rippled.

## Appendix D: References

### D.1. Issues

- [Allow prepublishing of a UNL with a future activation date](https://github.com/ripple/rippled/issues/3548)
- [Validator List Expiration Improvements](https://github.com/ripple/rippled/issues/3470)

### D.2. Expiration call tree

- `expiration` is checked
  - `ValidatorList::expires` returns the earliest date that any VL expires.
    - `NetworkOPsImp::getServerInfo`
    - `RCLConsensus::Adaptor::preStartRound`
    - `ValidatorList::getJson`
  - `ValidatorList::updateTrusted` - All validators from expired lists are
    removed from the list of master public keys (`keyListings`). It also sets
    the quorum to the maximum value if too many publishers are unavailable.
    - `NetworkOPsImp::beginConsensus`

- `AmendmentTable::hasUnsupportedEnabled`
  - `LedgerMaster::setValidLedger` calls `NetworkOPs::setAmendmentBlocked`
- `isBlocked()` (amendment blocked or UNL-blocked) is checked
  - `RCLConsensus::Adaptor::preStartRound`
  - `LedgerMaster::setValidLedger`
  - `NetworkOPsImp::setMode`
- `isAmendmentBlocked()` and `isUNLBlocked()` are checked separately
  - `ApplicationImp::serverOkay`
  - `NetworkOPsImp::getServerInfo`
  - `ripple::RPC::conditionMet<T>`
