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
server will act similarly to being amendment-blocked if it has no active valid
UNL.

## 2. Motivation

Right now, UNLs are very time sensitive. They contain an expiration
date, after which the node will act like it doesn't have any validators configured.
The node will be unable to fully validate any ledger until it gets an updated
VL.

When a new UNL is published, it becomes live immediately. This
introduces the possibility of different nodes using different UNLs until
everybody "catches up". The protocol broadcast functionality helps
mitigate this issue by getting the UNL propagated faster, but it's still
not synchronous, and could still cause problems if the network topology
is "unfriendly". It also requires publishers to time the release of
new UNLs carefully so the old one doesn't expire first.

### 2.1. Current format

The current format of the VL file (e.g. as downloaded from
https://vl.ripple.com/) is

```
{
  "public_key" : string representing the publisher's hex-encoded master
    public key,
  "manifest" : string representing the base64-encoded manifest
    containing the publisher's master and signing public keys,
  "version": unsigned integer representing the VL format version. Currently
    only 1 is valid,
  "signature": string representing the hex-encoded signature of the blob
    using the publisher's signing key,
  "blob": string representing base-64 encoded JSON containing the actual list.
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
defined in a new spec and implemented in `rippled` with a new pull request. Most
of the following content is written from the perspective of `rippled` before
these changes were merged.

## 3. Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119 and RFC 8174.

### 3.1. Overview of changes

1. Add functionality to the UNL to include a future effective date. Change
   the published file format to allow multiple UNLs to be returned.
   All nodes will start using the new UNL at the start of the first consensus
   round whose previous ledger has a close time at or after the effective
   date (falling back to the wall clock if necessary, such as when the node
   is not synced).
2. Add enforcement of the expiration date by changing rippled's behavior
   to something similar to being amendment blocked.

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

The `blob` v2 format adds a single field to the v1 format (see [Current format](#21-current-format)):

```
"effective" : Unsigned integer representing the ripple time point when the
  list will become valid
```

So the full `blob` v2 format will be:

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

Using this `blob` v2 format, the VL v2 file format will remove `blob`
and `signature` and add:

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

So the full VL v2 format will be:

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

If the file version is 1, then rippled will follow
the v1 rules, and if it's 2, rippled will follow the v2 rules.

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

All `blob`s will be validated independently, in the order they appear. Each
`blob` gets one of the [list dispositions](#326-list-dispositions). The checks
for one `blob` are, in order:

1. The manifest for the `blob` is its own `manifest` if present, otherwise
   the top-level `manifest`. If that manifest is longer than 480 base64
   characters or cannot be decoded, the result is `invalid`.
2. If the master public key of that manifest is not the master public key of
   the top-level `manifest`, the result is `invalid`.
3. The server applies the manifest to its publisher manifest cache. If the
   manifest revokes the master key, the server removes the publisher's
   lists, including all future VLs, and the result is `untrusted`. If the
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
top-level `manifest` will be used when checking the signature. This allows
a publisher to keep any old, `blob`s and their `signature`s if they ever need
to update their manifest. Most publishers will only need to use this field
very rarely.

To prevent potential abuse and attacks,
**any VL collection with more than 5 entries will be considered malformed.**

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

When rippled downloads a v2 VL file from a URL (web or file) or receives an
updated network protocol message with more than one VL, it will store all
valid and potentially valid current and future VLs internally. This may
include VLs already in memory in addition to the ones downloaded (this is
particularly relevant if a peer splits a single file into multiple
messages).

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

As with current behavior, after processing new VLs, rippled will broadcast
them to peers. It broadcasts the same set of VLs that it is storing. As now,
rippled will avoid transmitting VLs that it believes the peer already has.
The server broadcasts if the best result is `accepted`, `expired`, `pending`,
`same_sequence`, or `known_sequence`, and the publisher is available or
expired. When an inbound peer connects, the server sends it all of the VLs of
each available publisher.

Before starting a new consensus round, in addition to checking the expiration
date of the current VL, also check the effective date of the next VL, based
on the previous ledger close time if reasonable or the wall clock if not.
Rotate to the next VL if it becomes effective, and broadcast it to peers that
do not have it. If the current VL has expired without a
replacement, rippled will go into a state similar to being amendment blocked.
Unlike being amendment blocked, rippled will be able to resume normal
operations if it downloads or receives a valid active VL.

Any RPC method that reports the amendment blocked state will also report the
expired VL state as appropriate.

The `/vl/` peer endpoint returns a v1 or v2 list, selected by a version number
in the path. Similar to broadcast messages, the server builds the v2 list from
the stored current and future VLs (see
[Expand `/vl/` URL handling](#336-expand-vl-url-handling)).

#### 3.3.1. Current and remaining VLs

For each publisher, the stored VLs are a `current` VL and a list of
`remaining` VLs.

The `current` VL will be defined as the one which

1. Has the largest sequence number that
2. Has ever been effective (the `effective` date is absent or in the past).
   - If this VL has expired, all VLs with previous sequence numbers will
     also be considered expired, and thus there will be no valid VL until
     one with a larger sequence number becomes effective.
   - This maps to the current expiration behavior.

The `remaining` list will hold any relevant VLs which have a larger sequence
number than `current`. By definition they will all have an `effective`
date in the future. Relevancy will be determined by sorting the VLs by
sequence number, then iterating over the list and removing any VLs for
which the following VL (ignoring gaps) has the same or earlier
`effective` date.

If a series of VLs is created such that the `expiration` date of one
is later than the `effective` date of the following VL, then that contiguous
series of VLs won't expire until the `expiration` date of the last
VL of the chain, regardless of any gaps in their sequence numbers.

A "well-behaved" publisher is expected to maintain their VL file to reduce
the need for rippled to drop any VLs. Their VLs will be published such
that VL sequence `n` will be effective before VL sequence `n+1`. If
pending VL sequence `n` needs to be replaced, it may be replaced with
`n+1` with an earlier `effective` date, but sequence `n` should be
removed from the published site.

Publishers should always use a new `sequence` when publishing a new list, even if
it's not yet effective.

#### 3.3.2. Expiration and automatic rotation

Before starting a new consensus round, the VLs are checked against the
`closeTime` of the previous ledger (the parent of the new round).

For all time comparisons, if the wall clock time is more than 30 seconds
ahead of the `closeTime`, it will be used instead.

- While iterating over the publisher lists, if the first entry in `remaining`
  has an `effective` date at or before the `closeTime`, then the last entry in
  `remaining` with an `effective` date at or before the `closeTime` is moved
  to `current`. That entry, and all entries before it, are removed from
  `remaining`. If the new `current` VL is already expired, it has no
  validators.
- Additionally, the `expiration` will be compared to the `closeTime`. If
  the `current` VL has an `expiration` at or before the `closeTime` and no
  replacement has been pulled out of `remaining`, the server removes the
  publisher's validators, marks the publisher as expired, and enters the
  [UNL-blocked state](#333-unl-blocked-state).
- If every publisher is available after this check, the server leaves the
  UNL-blocked state.
- If the server has configured publishers or validators, and the number of
  trusted validators is 0, the server also enters the UNL-blocked state. This
  addresses the scenario where all the publisher manifests are revoked.
- Finally, any updated `current` VLs will be broadcast to peers that do not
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

The `TMValidatorListCollection` will be built from the stored VLs,
creating one `ValidatorBlobInfo` for each `blob`, then populating the
`blobs` array in the `TMValidatorListCollection`. When building the message for the peer,
continue to only send VLs the peer has not seen: only VLs with a sequence
larger than the last sequence sent to or received from that peer.

Before sending, check the message size, splitting it into multiple
messages if necessary. If the size is
larger than the message size limit (64 MB), split the array of
`ValidatorBlobInfo`s in half until it's small enough. A message with a single
`blob` is not split further. If that message is still larger
than the limit, don't send it at all.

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
interface. All of them report times as text in UTC.

- The server information report (`server_info` and `server_state`)
  - Reports only the next expiration time, as described in
    [Expiration and automatic rotation](#332-expiration-and-automatic-rotation),
    and only to an admin request. `server_info` returns `validator_list` with
    `count`, `expiration`, and `status`. `server_state` returns
    `validator_list_expires` in ripple time, or `0` if unknown.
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
  order, but it will simplify maintenance if they are.
- Old `blob`s can be left in the `blobs_v2` array without causing any harm, as
  long as a more recent blob has already been added. In other words, old data
  can be cleaned up when it's convenient.

Cons:

- Each `blob` will need to be signed separately, even if they are all built at
  once.

### 4.2. Roads not taken

#### 4.2.1. Migration options

These options were considered, but rejected because the risk of a v1 node seeing
and processing a v2 node before it's effective was deemed unacceptable.

##### 4.2.1.1. Implement backward compatibility

The UNL file format will be allowed to have multiple versions
simultaneously. The v1 data will be in the top-level `blob` and `signature`
fields. The v2 data will be in a single new top-level `blobs_v2` field,
described below.

The `blob` v2 format will only add fields to the v1 format,
which should be ignored by existing v1 parsers, and thus will be backward
compatible if allowed.

Older rippled nodes should be able to use the new format VL without any
problems until they get upgraded or amendment blocked for another
reason.

If `version` is 1, then `blob` and `signature` MUST be present, and will be
treated as if they are included in the `blobs_v2` array, even if there is no
`blobs_v2` array, or it's empty. This helps avoid data duplication and allows
for backward compatibility.

If `version` is 2, then `blobs_v2` MUST be present, and the file will be
considered malformed if either `blob` or `signature` are present, though
clients MAY ignore them.

Pros:

- With `version` 1, the file is both forward and backward compatible.
  Since older clients will ignore the `effective` date, the VL will be
  valid as long as it's not expired.

Cons:

- To maintain backward compatibility with `version` 1, the "next" `blob`
  (i.e. the first blob listed in `blobs_v2`) will have to be manually moved
  into the top level `blob` and `signature` sometime between the
  new VL's `effective` and the old VL's `expiration`. Until this is done,
  old clients will be using the outdated VL. This could be mitigated if
  newer nodes broadcast the updated VL to older nodes when they switch.
- If an older node ever sees a v2-formatted blob, it will start using it
  immediately, regardless of the `effective` date. Because this
  information can be sent via protocol messages, a buggy or malicious
  peer could cause this to happen prematurely.

Once the network has moved on to the point that older versions of rippled can
not function (e.g. because they are amendment blocked), then publishers
can change their `version` number to 2, and stop populating the top-level
`blob` and `signature` fields.

##### 4.2.1.2. Distinct versioning with optional URL migrations

Instead of handling the migration in the file and rippled code, this
option allows the publisher to _optionally_ publish two UNL files at
separate URLs. For example: https://vl.ripple.com (for v1) and
https://vl.ripple.com/v2 (for v2, obviously).

First, each version will be interpreted strictly - it's either v1 or v2,
though v1 interpreters will ignore the `effective` field in the blob if
it's present.

If the publisher chooses to publish multiple UNLs simultaneously, they
will be responsible for manually moving the current UNL to the v1 file
at the appropriate time.

To assist with migration of nodes, define a hard-coded path, `/v2`, and
for every URL defined in `[validator_list_sites]` that does not contain
that substring, add both the original URL and the URL with the path
appended to the list of UNL download sites. For example, if the config
file contains

```
[validator_list_sites]
https://vl.ripple.com
```

Then rippled will attempt to use both https://vl.ripple.com and
https://vl.ripple.com/v2.

But if the config file contains

```
[validator_list_sites]
https://vl.ripple.com/v2
```

Then only https://vl.ripple.com/v2 will be used.

Add a boolean configuration option to the validators.txt processing
named `[use_validator_site_suffix]` that defaults to true, but can be
overridden by node operators to explicitly disable this behavior.

Pros:

- Simplifies rippled code and file processing because there's no need to
  worry about conditional processing.

Cons:

- If the publisher publishes both v1 and v2 UNLs simultaneously, and
  doesn't use the default suffix, operators using their v2 UNL will have
  to manually change their config file.
- Like with their "backward compatibility" option, to maintain backward
  compatibility with `version` 1, the "next" `blob`
  (i.e. the first blob listed in `blobs_v2`) will have to be manually
  moved into the v1 file sometime between the new VL's `effective` and
  the old VL's `expiration`. Until this is done, old clients will be
  using the outdated VL. This could be mitigated if newer nodes
  broadcast the updated VL to older nodes when they switch.
- By default rippled will make twice as many requests to the publishers'
  websites. This isn't too bad, since requests are only made every
  5 minutes, but this may still be significant enough to mention.
- If an older node ever sees a v2-formatted blob, it will start using it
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

**Don't implement any migration strategy in code**

This is the simplest option. Don't do anything with the files, don't
modify the URLs. Leave the decision of when and how to migrate to
publishers. If they want to publish both versions simultaneously, then
they will need to communicate different URLs to operators. If not, then
they can wait until an appropriate time (e.g. when enough nodes have
upgraded, or if they want to pressure nodes to upgrade), and then make
a single clean switchover from v1 to v2.

Pros:

- Keeps rippled code simple
- If a publisher chooses to publish a v2 UNL file while there are still
  nodes on the network that won't understand it, newer peers will
  [communicate](#334-protocol-changes-for-v2-unl-broadcasts) the "current"
  UNL to older peers, if they're connected sufficiently.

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

As noted above, this has already been implemented in rippled in commit
[4b9d3ca](https://github.com/XRPLF/rippled/commit/4b9d3ca7de7c5758fbd6ae774c74196fa6b4268c),
released in [1.7.0-b10](https://github.com/XRPLF/rippled/pull/3720).
[rippled #7432](https://github.com/XRPLF/rippled/pull/7432) later removed peer
protocol version 2.1 and the `TMValidatorList` message.

[Appendix A](#appendix-a-rippled-implementation-notes) describes the `rippled` changes.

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

If the VL processing sees a `stale` manifest, where
the public key hasn't been completely revoked, it will be used without a
problem: the server checks the signature with the signing key of the newest
manifest it has. I'm not sure this behavior is correct. Consider treating a
`stale` manifest as an `untrusted` list.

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

## Appendix A: rippled implementation notes

These notes record the original implementation plan. Where they differ from
the [Specification](#3-specification), the Specification is correct.

### A.1. Data structures

The `ValidatorList` currently defines a member to hold the published VLs
and look them up by the public key of the publisher:

```C++
// Published lists stored by publisher master public key
hash_map<PublicKey, PublisherList> publisherLists_;
```

First, `PublisherList` will need to be modified to add a
`TimeKeeper::time_point validFrom;` member to store the `effective` date.
This member will not be `optional`.
Instead, if an older VL is encountered which does not contain an `effective`
field, this member will be assigned as if it was `0`. The existing `TimeKeeper::time_point expires` field will be renamed to
`validUntil`.

Then, the `publisherLists_` member will be modified to hold a collection of
`PublisherList` as the value type.

Without going into too much implementation detail, define a new
structure to hold the VLs, and use it for the `publisherLists_`:

```C++
struct PublisherListCollection
{
  PublisherList current;
  std::vector<PublisherList> remaining;
};

// Published lists stored by publisher master public key
hash_map<PublicKey, PublisherListCollection> publisherLists_;
```

### A.2. File processing

File download code will not need any changes.

The `ValidatorSite::parseJsonResponse` function will need to be modified to
deal with the new top level `blobs_v2` field, and pass an array of
`blob/signature/manifest` tuples (where the manifest is only provided if it
overrides) to `ValidatorList::applyListAndBroadcast`. For the remainder
of this document, these tuples will be referred to as `BlobInfo`, though
they may not have that name in the implementation.
The top-level `BlobInfo` can be added to that array.

Additionally, `applyListAndBroadcast` will need to add a `NetworkOPs
const&` parameter so that
[`clearUNLBlocked`](#a6-stopping-and-resuming-operations-on-expiration)
can be called when a new VL is accepted.

`ValidatorList::applyListAndBroadcast` will need to be rewritten to send each
`BlobInfo` individually to `ValidatorList::applyList` and process the
collective results (both in memory and in the file). Both `applyList` and
`verify` in `ValidatorList` will only need to be modified to handle the
`effective` date, and update the new `PublisherListCollection::current`
if appropriate. It may be possible for more than one VL from a list to be
assigned to `current` as the list is processed - that's OK, because any
older versions will be
overwritten. However, the mutex lock will need to be moved up to
`applyListAndBroadcast` (or a new intermediate wrapper function),
`applyList` will need to be made private, and some tests will need to be
updated. Finally, the list will need to be filtered before broadcasting,
to only send those which are worth keeping (it would make the most sense
to build the `PublisherListCollection` first, then build the v2 message
from that), and to send an appropriate message to peers which understand
the older and newer protocols (see [above for protocol
changes](#334-protocol-changes-for-v2-unl-broadcasts)).

As a last step, `applyListAndBroadcast` (or the new intermediate wrapper
function) will iterate over _all_ of the known publishers in
`publisherLists_`. If all of them are valid and up to date, it will call
[`NetworkOPs::clearUNLBlocked`](#a6-stopping-and-resuming-operations-on-expiration).
This is the only mechanism that will allow node to resume normal
operation if a VL expires without a replacement and
`setUNLBlocked` is called.

In `applyList` and `verify`, all `blob`s will be validated independently.
New `ListDisposition` values, `pending` and `known_sequence` will be added
for VLs which have not yet reached their `effective` date. `pending` will
be returned for VLs with future `effective` dates and `sequence` numbers
larger than the max VL `sequence` in `PublisherListCollection`.
`known_sequence` will be returned for VLs with a future `effective` date,
and a `sequence` not greater than the max VL `sequence` in
`PublisherListCollection` - though not necessarily _in_ the
`PublisherListCollection`.

A VL which gets a `pending` result will always be treated as new (because
it is), while a `known_sequence` result will always be treated as if it
is held in the `PublisherListCollection` members, even if it is not. This
is to prevent a publisher from "rewriting the future" by replacing an
already published `sequence` number or trying to fill in a gap.

The intention of `pending` and `known_sequence` are to correspond
to `accepted` and `same_sequence`, respectively, in both the way the
decision is made, and in the way the VL is treated.

`verify` will be modified to reject any `applyManifest` result that
isn't `ManifestDisposition::accepted`. Any VL files that use the
`blobs_v2` object `manifest` entry should be processed before any that
don't, and will be cached in memory until rippled restarts. This will be
important to test. However, it is important to document that best
practice when incrementing the Manifest sequence number is to resign all
valid `blob`s, publish them with their new signatures, and never
populate the `manifest` field in `BlobInfo`. _(Is this worth supporting
right out of the gate? Is the benefit of not needing to resign blobs in
this rare situation worth the extra complexity and data field?)_

### A.3. Reading and writing cache files

Reading cache files (e.g.
`cache.ED2677ABFFD1B33AC6FBC3062B71F1E8397C1505E1C42C64D11AD1B28FF73F4734`
written to the `database_path` directory) will not require any extra
changes, because the same code path is used for processing files as
http(s) URLs.

The only change needed is to write the files out in the v2 format. The
`CacheValidatorFile` function will need to set up the JSON object to
populate `blobs_v2` instead of `blob/signature` from `current` and
`remaining`. Always write the blobs in sequence order. [Also add a field
to write out the publisher's public
key.](https://github.com/ripple/rippled/pull/3488) Change the JSON
construction to use `jss` parameters instead of strings.

Refactor the construction code used to build the JSON in
`CacheValidatorFile` and `getAvailable` to call a common function so we
can avoid inconsistencies.

### A.4. Protocol changes

A new entry will need to be added to `suppportedProtocolList`, incrementing
the current maximum version.

The `TMValidatorListCollection` will be built from the
`PublisherListCollection`, creating one `ValidatorBlobInfo` for each
`BlobInfo`. Currently, the `Peer` object keeps track of
the latest sequence sent to that peer. For optimization, this may
require grouping peers by most recent sequence before building the message(s).

To check the message size, use `Message.getBuffer().size()`.

Processing of the old `TMValidatorList` did not need to change (other than to
update for the changed API). [rippled #7432](https://github.com/XRPLF/rippled/pull/7432)
later removed the `TMValidatorList` message. The new `TMValidatorListCollection` should
be able to build the `BlobInfo` array directly from the `blobs` member
of the message and pass that to the updated
`ValidatorList::applyListAndBroadcast`.

### A.5. Expiration and automatic rotation

There are two functions where the VL `expiration` is currently checked:

- `ValidatorList::expires`
- `ValidatorList::updateTrusted`

#### A.5.1. `ValidatorList::expires`

For now, no changes will be made to `expires` to rotate VLs. It computes the
next expiration time as described in
[Expiration and automatic rotation](#332-expiration-and-automatic-rotation).

#### A.5.2. `ValidatorList::updateTrusted`

`updateTrusted` will be modified to take the `closeTime` of the
validated ledger (this might available in the caller
`NetworkOPsImp::beginConsensus` as `closingInfo.parentCloseTime`, but
check the implementation to confirm, and get the correct value if not)
and a `const&` to the `NetworkOPsImp` calling object.

If the `current` VL has expired and no replacement has been pulled out of
`remaining`, then in addition to calling `removePublisherList`, call
[`NetworkOPs::setUNLBlocked`](#a6-stopping-and-resuming-operations-on-expiration).
(Note that `removePublisherList` is also called from
`ValidatorList::verify`, but that removes the publisher entirely. As
currently implemented, if there is another publisher configured, the
node will not get stuck. Is this behavior correct?)

If at the end of `updateTrusted`, `unlSize` is 0, (or `quorum` is set
to max), also call `NetworkOPs::setUNLBlocked`.

### A.6. Stopping and resuming operations on expiration

Define a new `std::atomic<bool> unlBlocked_{false};` in
`NetworkOPsImp`. The set and clear functions will set and clear the flag
respectively. The set function will also set the operating mode to
`CONNECTED`. Also define an `isUNLBlocked` that returns the
value of the new flag. This parallels the `setAmendmentBlocked`
function except that this flag can be cleared. Reuse the amendment blocked
code as much as possible.

Define a new `bool NetworkOPs::isBlocked()` function that
returns `isAmendmentBlocked() || isUNLBlocked()`. Call this
function in place of `isAmendmentBlocked` at all of the non-reporting
call sites listed [below](#c2-expiration-call-tree-in-current-code) and in
`setMode` where `amendmentBlocked` is checked directly . At the
reporting sites, call `isUNLBlocked` separately, and report
that result.

As [described](#a52-validatorlistupdatetrusted) [above](#a2-file-processing),
`setUNLBlocked` is called when a VL expired.
`clearUNLBlocked` is called whenever a new downloaded VL is
accepted (in `ValidatorList::applyList`).

### A.7. Reporting

There are two functions that return validator information for reporting
purposes via the RPC interface:

- `NetworkOPsImp::getServerInfo` builds the server information report. It
  reports the next expiration time via `expires`.
- `ValidatorList::getJson` builds the validator list report. This function
  loops over all the publishers.

### A.8. `/vl/` URL handling

The `ValidatorList::getAvailable` function will be modified to
take the version number. It returns the `Json` object for the requested
version.

## Appendix B: UNL-tool changes (signer)

### B.1. Need to add handling of `effective` date in UI and resulting `blob`

When signing a UNL, the "unl-tool" prompts for the "sequence number" and
"validity in days". It then adds that "validity" value to the current
date to compute the expiration date, rounding (up or down?) to midnight
UTC. It then builds the `blob` JSON, stringifies it, base 64 encodes it,
and signs it.

To support version 2, the unl-tool will add a prompt for the effective
date, and change the prompt for the expiration date. The workflow will
be something like:

- Prompt "Sequence number:", read the unsigned int value.
- Prompt "Delay until effective in days:", read the unsigned int value.
  - The `effective` time value will be computed from today plus this
    value , and rounded _down_ to midnight UTC, then converted to
    "ripple time".
  - If the value is 0, the `effective` field will not be populated.
- Prompt "Expiration after effective in days:", read the unsigned int value.
  - The `expiration` time value will be computed from the `effective`
    time plus this value. Rounding will not be necessary since the process
    adds whole days, and UTC doesn't have leap years. (_Is this
    correct?_)
  - A value of 0 will be invalid and cause an error or reprompt.
- Once the JSON is built, with or without the `effective` field, the
  signing process can continue unmodified.

## Appendix C: References

### C.1. Issues

- [Allow prepublishing of a UNL with a future activation date](https://github.com/ripple/rippled/issues/3548)
- [Validator List Expiration Improvements](https://github.com/ripple/rippled/issues/3470)

### C.2. Expiration call tree in current code

- `expiration` is checked
  - `ValidatorList::expires` returns the earliest date that any VL expires.
    - `NetworkOPsImp::getServerInfo`
    - `RCLConsensus::Adaptor::preStartRound`
    - `ValidatorList::getJson`
  - `ValidatorList::updateTrusted` - All validators from expired lists are
    removed from the list of master public keys (`keyListings`). Also sets
    `quorum_` to maxint.
    - `NetworkOPsImp::beginConsensus`

- `AmendmentTable::hasUnsupportedEnabled`
  - `LedgerMaster::setValidLedger` calls `NetworkOPs::setAmendmentBlocked`
- `amendmentBlocked_` is checked
  - `NetworkOPsImp::isAmendmentBlocked`
    - `RCLConsensus::Adaptor::preStartRound`
    - `LedgerMaster::setValidLedger`
    - `ApplicationImp::serverOkay`
    - `NetworkOPsImp::getServerInfo`
    - `ripple::RPC::conditionMet<T>`
  - `NetworkOPsImp::setMode`
