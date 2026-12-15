<pre>
  xls: 22
  title: rippled API Versioning
  description: The API version number allows for evolving the `rippled` API while maintaining backward compatibility
  author: Elliot Lee (@intelliot), Peng Wang (@pwang200)
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/54
  created: 2021-08-11
  updated: 2026-12-07
  implementation: https://github.com/XRPLF/rippled/commit/2aa11fa41d4a7849ae6a5d7a11df6f367191e3ef; https://github.com/XRPLF/rippled/commit/2eb1c6a396440d2f2692166f3d89c6190918b7e9
</pre>

# rippled API Versioning

## 1. Abstract

rippled offers an API (application programming interface) that apps use to integrate with the XRP Ledger. In order to evolve and improve this API over time, while providing consistency and ensuring backward compatibility for clients, the API shall be versioned with an `API version number`.

## 3. Specification

**The API version number shall be a single unsigned integer.**

**The API version number shall be increased if, and only if, we introduce one or more breaking changes to the API.** When the version number is increased, it is increased by one.

**The lowest valid version number shall be 1.** The version number 0 is invalid.

**rippled shall support a range of versions with consecutive version numbers.** The supported range is [1, 2]. API version 1 is the minimum supported version, and API version 2 is the maximum supported version.

**Client requests targeting an API version that is out of the supported version range shall be rejected.** rippled does not lower a version number that is higher than the supported range to the maximum supported version.

**Client targeting APIs with versions 2 and above shall specify the version number in their requests.** The WebSocket and JSON-RPC (HTTP) requests shall include the version number in the request payloads.

**Requests without a version number shall be handled as version 1 requests.** The version if unspecified is fixed at 1. When rippled stops support for API version 1, the minimum supported version becomes higher than 1, and rippled rejects requests without a version number as out of range.

**JSON-RPC responses do not include the API version number.** A WebSocket response includes the `api_version` field of the request, if the request has that field.

**When a client sends multiple requests over a persistent connection (e.g. WebSockets), each request may use a different API version number.** Subscription streams are an exception: a `subscribe` or `path_find` request sets the API version of all stream messages that rippled sends on that connection, and a later `subscribe` or `path_find` request replaces it. A `subscribe` request with `url` sets the API version of the subscription for that URL, not of the connection.

**The rippled command line interface uses a fixed API version, which is API version 1.** The command line version is in the supported range, and it is not always the maximum supported version. The commands in the `[rpc_startup]` configuration section are different: they use the maximum supported version, which is API version 2.

**An API version that is available in a stable release of rippled is considered "ready".**

**rippled can also have one beta API version, which is API version 3.** The beta version contains breaking changes that are not ready for public use. It is disabled by default. When the `[beta_rpc_api]` configuration section is set to `1` (or `true`), the supported range for JSON-RPC and WebSocket requests extends to the beta version, which is [1, 3]. When the section is `0` (or `false`) or absent, a request for the beta version is rejected as out of range. Any other value stops rippled at startup with a configuration error.

For JSON-RPC and WebSocket (the most commonly-used interfaces), the API version number field is called `"api_version"`.

### 3.1. JSON-RPC

```json
{
  "method": "...",
  "params": [
    {
      "api_version": 1,
      "...": "..."
    }
  ]
}
```

Notice that "api_version" is [not a top-level field](https://github.com/ripple/rippled/issues/3065). rippled reads it from the first object in `params`. If `params` has no object at index 0, the request uses API version 1.

In a `batch` request (`"method": "batch"`), each entry of `params` is a separate request. rippled reads `api_version` from the first object in the `params` of the entry. If the result is API version 1 (the object does not have `api_version`, or its `api_version` is `1`), rippled reads `api_version` from the top level of the entry, and that value is used.

### 3.2. WebSocket

```json
{
  "api_version": 1,
  "id": 4,
  "command": "...",
  "...": "..."
}
```

Following the [WebSocket request format](https://xrpl.org/request-formatting.html), it is placed at the top level.

### 3.3. rippled command line

The RPC command and its parameters are parsed first. Then, a JSON-RPC request is created. rippled shall not support multiple versions of the command-parameter parsers, so the JSON-RPC requests will have one API version number. The command line API version (API version 1) is used. Under the hood, rippled inserts the `"api_version"` field into each request object that does not already have an `api_version` field or an `error` field.

### 3.4. gRPC

The version number for gRPC is specified as part of the package name of the gRPC service definition (in .proto files). The .proto files of different versions shall be placed in version-specific folders.

Multiple versions of the API are created by constructing multiple services, located in different namespaces. From gRPC's perspective, they are simply different services. All of the services can be registered to a single gRPC server.

Only the `org.xrpl.rpc.v1` package exists. gRPC requests use API version 1.

### 3.5. Implementation Details

There are four (4) RPC interfaces:

1. JSON-RPC (HTTP)
2. WebSocket
3. rippled command line
4. gRPC

The API version number is a single 32-bit unsigned integer. A range of consecutive API versions are supported by rippled. The lower and upper bounds of the range shall be hardcoded. Different rippled software versions may support different API version ranges.

These values are hardcoded:

| Value                     | API version |
| ------------------------- | ----------- |
| Invalid version           | 0           |
| Minimum supported version | 1           |
| Maximum supported version | 2           |
| Version if unspecified    | 1           |
| Command line version      | 1           |
| Beta version              | 3           |

The `api_version` field must be a JSON integer. A negative integer, a value of any other JSON type, and a value out of the supported range are invalid.

For JSON-RPC and WebSocket, when a client requests an invalid API version, rippled rejects the request with the error `invalid_API_version`. The error does not include the requested version or the bounds of the supported range:

- WebSocket: the response has `"type": "response"`, `"status": "error"`, `"error": "invalid_API_version"`, and the original request in `request`. It also copies the `id`, `jsonrpc`, `ripplerpc`, and `api_version` fields of the request, if the request has them.
- JSON-RPC: rippled returns HTTP status 400 with the body `invalid_API_version`.
- JSON-RPC `batch` entry: the reply for that entry has an `error` field that holds an object. The `error` member of that object has `"code": -32606` and `"message": "invalid_API_version"`. The reply also has the original entry in `request`. The other entries are processed, unless the malformed-request charge puts the client over the drop threshold. In that case, rippled stops at this entry and does not process the entries after it.

A method can be available in only part of the supported range. At rippled 3.5.0, `tx_history` and `ledger_header` are available only in API version 1. All other methods are available in all versions in [1, 3]. A request for a method that is not available in the requested API version fails with `unknownCmd`.

The `version` method returns the supported range in a `version` object:

- For an API version 1 request, the object has `"first": "1.0.0"`, `"good": "1.0.0"`, and `"last": "1.0.0"`.
- For an API version 2 or 3 request, the object has `"first": 1` and `"last"` set to the maximum supported version (2), or to the beta version (3) if `[beta_rpc_api]` is enabled.

### 3.6. What is considered a breaking change?

- Deleting (removing), renaming, changing the type of, or changing the meaning of a field of a request or a response.
- Changing the order of position-based parameters, or inserting a new field in front of existing position-based parameters.
- Deleting or renaming an API method (function).
- Changing the behavior of an API method in a way that is visible to existing clients.
- Changing HTTP status codes[^1].

gRPC only:

- Changing a proto field number.
- Deleting or renaming an enum or enum value.
- Moving fields into or out of a oneof, split, or merge oneof.
- Changing the label of a message field, i.e. optional, repeated, required.
- Changing the stream value of a method request or response.
- Deleting or renaming a package or service.

### 3.7. What is not a breaking change?

- Adding a new field to a request or response message, if it is not a position-based parameter.
- Adding a new API method (function).

## 4. Rationale

**Single integer.** rippled itself uses the major.minor.patch format for its versions. API versions do not need that complexity. A single integer is sufficient, because the version changes only for breaking changes.

**No forward compatibility.** For safety and ease of understanding, rippled does not lower a version number that is higher than the supported range to the maximum supported version. Most clients know in advance which rippled servers they connect to (the XRPL security model requires this). Thus, it is unlikely that a client sends a request to a server that does not support the API version that the client requires. If this occurs, an error is better: the client can then handle the error in a way that is applicable to its use case.

**Version 1 if unspecified.** Requests that were written before API version numbers existed have no `api_version` field. Version 1 for these requests keeps them backward compatible. Because the version if unspecified does not change when version 1 support ends, a client that does not specify a version gets an error, not a silent change to a different version with breaking changes.

**No version in JSON-RPC responses.** This decreases the bandwidth, and it encourages clients to track their requests with the `id` field.

**Version per request.** Clients can update to a new API version one request at a time, without a change to their full integration.

**Fixed command line version.** The command line interface is typically used for development, debugging, and one-off requests. A fixed version keeps one set of command-parameter parsers.

**Beta version disabled by default.** From the perspective of a client, alpha and beta API versions generally should not exist. The beta version lets developers test breaking changes before a stable release makes the version "ready".

## 8. Security Considerations

A request with an invalid API version is charged against the resource balance of the client as a malformed request. When the balance of a client goes over the drop threshold, rippled closes its WebSocket connection, rejects its later JSON-RPC requests that reach the resource-limit check with HTTP status 503, and stops processing a `batch` request at the current entry. This applies to WebSocket requests, JSON-RPC requests, and each entry of a JSON-RPC `batch` request.

The beta API version is disabled by default. Its behavior can change in a later release without a new version number. Operators must not enable `[beta_rpc_api]` on servers that production clients use.

# Appendix

## Appendix A: References

- [Documentation: API Versioning](https://xrpl.org/request-formatting.html#api-versioning)
- [API versioning #3155 (rippled PR)](https://github.com/ripple/rippled/pull/3155): The review PR. It was closed, and the code was merged as commit [2aa11fa](https://github.com/XRPLF/rippled/commit/2aa11fa41d4a7849ae6a5d7a11df6f367191e3ef) through [rippled#3199](https://github.com/XRPLF/rippled/pull/3199), and released in [rippled v1.5.0](https://github.com/ripple/rippled/releases/tag/1.5.0)
- [Beta API version](https://github.com/XRPLF/rippled/commit/2eb1c6a396440d2f2692166f3d89c6190918b7e9): Merged through [rippled#3858](https://github.com/XRPLF/rippled/pull/3858) and released in rippled 1.8.1
- [Original Requirements](https://github.com/pwang200/RippledRPCDesign/blob/API_versioning/requirement/requirements.md)
- [Original Design Document](https://github.com/pwang200/RippledRPCDesign/blob/API_versioning/design/design.md)

[^1]:
    Changes to response status codes. For example, this is a breaking change:
    **Before:** POST /values returns 400 for missing property
    **After:** POST /values returns 409 for missing property
    [Reference](https://community.blackbaud.com/blogs/69/3219)
