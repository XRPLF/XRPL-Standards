<pre>
  xls: 102
  title: WASM VM
  description: WebAssembly VM integration into xrpld
  implementation: https://github.com/XRPLF/xrpld/pull/6329
  author: Mayukha Vadari (@mvadari), Peng Wang (@pwang200), Oleksandr Pidskopnyi (@oleks_rip), David Fuelling (@sappenin)
  category: Amendment
  status: Draft
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/303
  created: 2025-08-08
  updated: 2026-12-15
</pre>

# WASM VM Configuration

## 1. Abstract

This document describes the integration of WebAssembly (WASM) into the XRP Ledger as a secure and deterministic execution environment for smart contract logic. WASM-based execution allows developers to write custom logic in a wide range of languages, compile to a portable binary format, and run within a sandboxed virtual machine governed by the consensus process. The standard outlines the interface, constraints, and security model for deploying, invoking, and validating WASM subroutines on-ledger, while ensuring compatibility with existing ledger primitives and transaction flow.

## 2. Motivation

### 2.1. What is a “Host Function”?

A host function is a function expressed outside WebAssembly but passed to a module as an import. They’re somewhat analogous to precompiles in the EVM world.

In other words, it’s basically an API call that fetches/interacts with data or native compute outside of the WASM VM.

### 2.2. WASM Native Types

There are only 4 native types in the [WASM spec](https://webassembly.github.io/spec/core/syntax/types.html): `i32` (a signed 32-bit integer), `i64` (a signed 64-bit integer), `f32` (a 32-bit floating point number), and `f64` (a 64-bit floating point number). However, the floating point numbers use a different encoding from what `xrpld` uses.

So essentially, we only have `i32` and `i64` in terms of useful types. **Every parameter and return type must be represented as these two types.** This is manifested as [pointers](https://en.wikipedia.org/wiki/Pointer_%28computer_programming%29) and lengths. _Note that any language that has full support for XRPL extensions will have helper functions to abstract away most of the complexity (especially involving pointers and lengths)._

### 2.3. Why the Runtime Must Be Fixed

While WebAssembly has a [core specification](https://webassembly.github.io/spec/), different runtimes have flexibility in how they implement certain features that are not a part of the formal specification. For example, not all WASM runtimes can easily be embedded in a C++ project (such as `xrpld`).

The most relevant part for the purpose of consensus is the gas cost for any operation or function. Different implementations may have different gas costs for executing a given function, due to implementation differences - e.g. some calculate gas costs by inserting additional instructions, while others have a counter in the VM logic. For instance, one basic Smart Escrow function cost 110 gas to run with [WasmEdge](https://wasmedge.org/), while it only cost 5 gas with [Wasmi](https://github.com/wasmi-labs/wasmi). This would cause consensus issues if the computation limit was set at 100, for example - one runtime would succeed, while the other would fail.

There are other metrics that are important as well, such as performance considerations. See [Appendix A](#appendix-a-other-wasm-vms-considered) for the full analysis comparing different runtimes.

### 2.4. Why Execution Must Be Bounded

The XRPL cannot allow unbounded execution, as there is a time limit for ledgers to close in order for consensus to execute in a timely manner.

### 2.5. Memory Management in WebAssembly

WebAssembly 1.0 (which is the WASM profile that the XRPL will support) does not include built-in memory management - there is no garbage collector or automatic heap allocation. Instead, memory is a contiguous linear buffer that can only grow (in fixed 64 KiB pages) and never shrink. That means WASM code must allocate and manage its own memory, typically via a custom allocator or language runtime, and explicitly track when memory is no longer needed. While there is [progress](https://developer.chrome.com/blog/wasmgc) on this front with WasmGC, it does not have full-fledged tooling support yet, and is currently only really useful for browser applications of WASM.

This is a bit of a problem for host functions, since data has to go back and forth between the caller (WASM dev) and the engine (`xrpld`). Some data (e.g. parameters) may be generated on the WASM side, while some data (e.g. the return data) may be generated on the xrpld side.

### 2.6. Why Host Functions

WASM code, whether in an extension or a smart contract, needs access to XRPL ledger data in order to be useful. A host function allows that access, in a secure way. Host functions can also be used to save gas/compute in WASM, as they can perform those same functions in native code instead, which will likely be more performant.

Some examples from [XLS-100 §2.1](../XLS-0100-smart-escrows/README.md#21-example-use-cases):

- A notary escrow extension needs access to the triggering `EscrowFinish` transaction (to know who is sending the transaction).
- An escrow checking for KYC needs access to ledger state, to determine if the destination has a given credential.

### 2.7. XFloat Motivation

WASM code running on the XRPL — whether in a Smart Escrow, a Smart Contract, or any other Smart Feature — needs to perform correct decimal arithmetic. This need arises in many contexts: computing with fungible token amounts (IOUs), implementing lending protocols with interest and collateral ratios, calculating fees, and more.

Implementing xrpld floating-point arithmetic correctly is genuinely hard. Correct rounding, normalization, overflow handling, and edge-case behavior require a carefully engineered implementation. Implementing this correctly in WASM from scratch is not a reasonable expectation for contract developers, and cannot be practically verified or guaranteed. By delegating all arithmetic to xrpld's `Number` class via host functions, contracts get a battle-tested implementation that is known to be correct for XRPL's numeric domain, even across amendment changes.

Note that the XRPL WASM VM does not enable the WASM floating-point instruction set (i.e., `f32`/`f64` ops are unavailable to contracts). This means native IEEE 754 arithmetic is not an option regardless of determinism concerns. Contracts that need fixed-point arithmetic independent of the `XFloat` host functions (for example, to work with integer ratios or basis points) should consider crates like the [`fixed`](https://crates.io/crates/fixed) Rust crate, which performs fixed-point math entirely in integer instructions and is fully compatible with the `no_std`, `wasm32v1-none` build target.

## 3. Specification

### 3.1. Overview

This document addresses several parts of the WASM integration into xrpld:

- The implementation chosen
- The gas model
- The set of host functions
- Security measures

This feature does not (directly) involve any new transactions, ledger objects, or RPCs. It will be gated by the `SmartEscrow` amendment. Any modification to the details in this spec will require an amendment, as it will affect transaction processing (e.g. success/failure of an `EscrowFinish` transaction for a Smart Escrow).

#### 3.1.1. How the WASM Engine Integrates into `xrpld`

<img width="1020" height="495" alt="image" src="https://github.com/user-attachments/assets/8d8e90f4-cda6-4747-9438-e648bc89378b" />

Using [Smart Escrows](../XLS-0100-smart-escrows/README.md#35-transaction-escrowfinish) (the `EscrowFinish` transaction) as an example:

1. Process the transaction until it has done everything it needs to do before processing anything that requires the WASM engine (in this case, running the `Bytecode` to determine if the escrow is finishable).
2. Enter the WASM engine, where the WASM environment is set up to run the code.
3. Run the WASM code, using host functions to fetch on-ledger information.
4. Return the output (whether or not the escrow can be finished) to the transaction processing engine, and continue onwards with the rest of the transaction code.

### 3.2. VM Runtime

All validators MUST run WASM code with the same runtime and configuration: the [Wasmi](https://github.com/wasmi-labs/wasmi) runtime, version 2.0.0, in its interpreted `LazyTranslation` compilation mode, with fuel metering on. A different runtime, version, or compile mode can give different gas costs for the same code (see [Why the Runtime Must Be Fixed](#23-why-the-runtime-must-be-fixed)), so all validators must agree on all three.

The runtime accepts only the WebAssembly 1.0 instruction set, without floating point:

- Floating-point instructions and types (`f32`, `f64`) are disabled.
- These WebAssembly proposals are disabled: import and export of mutable globals, multi-value, sign extension, saturating float-to-int, bulk memory, reference types, tail calls, extended constants, multiple memories, custom page sizes, 64-bit memory, wide arithmetic, and SIMD.
- A module MUST NOT have a start function.
- Custom sections are ignored.

#### 3.2.1. Gas

Gas consumption is determined by the WASM runtime used for execution. Different implementations may use different metering strategies, which yields different gas costs for identical WASM code. [This blog post](https://agryaznov.com/posts/wasm-gas-metering/) discusses several of the different strategies.

Gas will accumulate from:

- Execution of individual WASM instructions
- Memory operations (e.g. `grow_memory`)
- Calling host functions (e.g. accessing ledger data)

Gas is Wasmi fuel. Instructions are charged at Wasmi 2.0.0's default fuel costs, plus these fixed per-byte rates: 1 fuel per 64 bytes copied and 7 fuel per byte translated. The runtime is also configured with 2 fuel per byte validated, but in `LazyTranslation` mode Wasmi validates each function when the module is compiled, before the gas budget is set, so no validation fuel is charged. A host function call is charged the gas cost in its table in [§3.5](#35-extension-host-functions) before the function runs.

Exceeding the provided gas budget triggers immediate execution halting, with a deterministic failure consistent across implementations.

#### 3.2.2. Module Validation

A transaction that carries WASM code is checked before it is applied. The transaction fails with `temINVALID_BYTECODE` if the module:

- Does not compile with the runtime configuration in [§3.2](#32-vm-runtime). This includes Wasmi's strict limits: at most 1000 globals, 10000 functions, 100 tables, 1000 element segments, 1000 data segments, and 1 memory; at most 32 parameters and 32 results per function; and, when the function bodies total 1000 bytes or more, an average body size of at least 40 bytes.
- Has more than 2048 entries in its type section, 256 imports, or 256 exports, or an import module name, import name, or export name longer than 256 bytes.
- Imports anything other than a function from the `host_lib` module that is defined in [§3.5](#35-extension-host-functions), or imports a host function with a signature other than the one defined there.
- Does not export the entry point as a function with no parameters and one `i32` result. The extension defines the name of the entry point.
- Exports a memory or a table with an initial size over the limits in [§3.4.1](#341-memory-limits).

A memory or table that the module does not export is not checked at this step. If it is over the limits, instantiation fails, and the transaction fails with `tecFAILED_PROCESSING`.

If the runtime itself fails while it checks the module, the transaction fails with `telFAILED_PROCESSING`. This is a local result: it says nothing about the module.

#### 3.2.3. Execution Outcome

A run that completes gives the `i32` value that the entry point returns, and the gas that the run used. The extension defines what the value means. A run that does not complete gives one of these results:

| Condition                                                                                                                                                                                                                                                          | Result                 |
| :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------- |
| The gas budget is used up, by WASM instructions or by the gas cost of a host function call.                                                                                                                                                                        | `tecOUT_OF_GAS`        |
| The WASM code traps (for example `unreachable`, division by zero, an out-of-bounds memory access, or a `memory.grow` past the limit in [§3.4.1](#341-memory-limits)).                                                                                              | `tecFAILED_PROCESSING` |
| The WASM code calls a host function that uses WASM memory, and the module does not export a memory (reserved code `NoMemExported`). `tx_arr_len`, `home_le_arr_len`, and `le_arr_len` do not use WASM memory.                                                      | `tecFAILED_PROCESSING` |
| The module does not instantiate (see [§3.2.2](#322-module-validation)), for example because of an import that is not defined.                                                                                                                                      | `tecFAILED_PROCESSING` |
| A host function cannot serve the call (reserved codes `InternalFatal` and `Unimplemented`), the module does not compile, exceeds a count or name limit, or does not export the entry point (all in [§3.2.2](#322-module-validation)), or the runtime itself fails. | `tecINTERNAL`          |

The gas used is recorded for a completed run, for `tecOUT_OF_GAS` (as the full gas budget), and for `tecFAILED_PROCESSING`. It is not recorded for `tecINTERNAL`, because that result is a fault in `xrpld`, not in the WASM code.

### 3.3. Execution Limits

There are three methods of ensuring that the WASM code does not take too many resources. Each is a field of the `FeeSettings` ledger entry defined in [XLS-100 §3.3.2](../XLS-0100-smart-escrows/README.md#332-fields):

- A size limit to the WASM code: `BytecodeSizeLimit`
- A computation limit: `GasLimit`
- A price for each unit of gas: `GasPrice`

All of these parameters are UNL-votable (through fee voting), so that they do not need a separate amendment to be modified. A `BytecodeSizeLimit` of `0` stops new uploads of WASM code, and a `GasLimit` of `0` stops both uploads and execution (see [XLS-100 §3.3.2](../XLS-0100-smart-escrows/README.md#332-fields)).

### 3.4. Memory Management

In this design, the caller is responsible for allocating memory in advance, and must reuse or deallocate memory manually. See [Appendix B](#appendix-b-memory-management-strategies-considered) for alternative designs that were considered and rejected.

#### 3.4.1. Memory Limits

There are:

- 1 MiB limit, per WASM execution, on the total data that host functions write into WASM memory plus the data passed to `set_data`. A host function call that would go over this limit returns `OutOfTransferLimit`.
- 1 KiB limit on any single value that crosses the WASM boundary (between `xrpld` and WASM code), in either direction. A larger value gives `DataFieldTooLarge`.
- 128 pages (8 MiB) limit on linear memory. A `memory.grow` past this limit traps. A module that exports a memory with an initial size over this limit is invalid.
- 1024-element limit on a table. A module that exports a table with an initial size over this limit is invalid.

### 3.5. Extension Host Functions

This section introduces WASM host functions for extensions on the XRP Ledger, enabling WASM bytecode (in an extension or smart contract) to securely interact with ledger data and the ledger’s native features. These functions provide controlled access to ledger state, transaction execution, and XRPL primitives while maintaining efficiency and security.

This spec only covers Smart Escrow host functions at this time.

These host functions will be accessible from extensions and smart contracts.

WASM code imports all host functions from the `host_lib` module.

Note: all these functions return an `i32`, unless otherwise noted (or there is no buffer parameter). If the value is not negative, it's a length. If it's negative, it's an error code:

| Code  | Name                    |
| :---- | :---------------------- |
| `-2`  | `FieldNotFound`         |
| `-3`  | `BufferTooSmall`        |
| `-4`  | `NoArray`               |
| `-5`  | `NotLeafField`          |
| `-6`  | `LocatorMalformed`      |
| `-7`  | `SlotOutRange`          |
| `-8`  | `SlotsFull`             |
| `-9`  | `EmptySlot`             |
| `-10` | `LedgerObjNotFound`     |
| `-11` | `OutOfTransferLimit`    |
| `-12` | `DataFieldTooLarge`     |
| `-13` | `PointerOutOfBounds`    |
| `-15` | `InvalidParams`         |
| `-16` | `InvalidAccount`        |
| `-17` | `InvalidField`          |
| `-18` | `IndexOutOfBounds`      |
| `-19` | `FloatInputMalformed`   |
| `-20` | `FloatComputationError` |

Codes `-1` (`Unimplemented`), `-14` (`NoMemExported`), and `-2147483648` (`InternalFatal`) are reserved. WASM code never receives them: these conditions stop the execution instead (see [§3.2.3](#323-execution-outcome)).

These rules apply to the arguments of all host functions:

- A buffer is a pointer and a length. A negative pointer or length gives `InvalidParams`. A buffer that goes past the end of the WASM memory gives `PointerOutOfBounds`. An input buffer longer than 1024 bytes gives `DataFieldTooLarge`.
- When more than one rule applies, the first of these gives the error:
  1. Each input buffer, in parameter order: a negative pointer or length, then a length over 1024 bytes, then the end of the WASM memory, then, for a sequence number only, the width rule (exactly 4 bytes, else `InvalidParams`).
  2. The checks of the function itself, including the width of an account (20 bytes), a ledger object ID, and an NFT ID (32 bytes each).
  3. The output buffer: a negative pointer or length, then the end of the WASM memory, then `BufferTooSmall`.

  For example, a 2000-byte account gives `DataFieldTooLarge`, not `InvalidParams`. A 2000-byte input with an invalid output pointer also gives `DataFieldTooLarge`. Exception: `ldgr_index`, `parent_ldgr_time`, `parent_ldgr_hash`, `base_fee`, `tx_field`, `home_le_field`, `le_field`, `float_from_int`, and `float_from_mant_exp` check the output buffer (negative pointer or length, then the end of the WASM memory) before the function itself runs.

- If the output buffer is too small for the value, the function returns `BufferTooSmall` and writes nothing.
- An account (for example `account_ptr`, `issuer_ptr`, or `holder_ptr`) MUST be 20 bytes, else `InvalidParams`. An account of all zeros gives `InvalidAccount`.
- A sequence number (`sequence_ptr`, and the `document_id_ptr` of `oracle_id`) is a buffer of exactly 4 bytes that holds a little-endian `u32`, else `InvalidParams`.
- A ledger object ID (`index_ptr`) or NFT ID (`nft_id_ptr`) MUST be 32 bytes, else `InvalidParams`.
- A field code that is not a known field gives `InvalidField`.
- The 32-bit integer outputs of `ldgr_index`, `parent_ldgr_time`, `base_fee`, `nft_taxon`, and `nft_serial` are 4 little-endian bytes. Field getters and float conversions write the widths that their sections document.

#### 3.5.1. General Ledger Data

This section includes ledger header data, amendments, and fees.

| Function Signature                                                                           | Description                                        | Gas Cost |
| :------------------------------------------------------------------------------------------- | :------------------------------------------------- | :------- |
| `ldgr_index(`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`          | Get the sequence number of the ledger being built. | 60       |
| `parent_ldgr_time(`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`    | Get the time (in Ripple Time) of the last ledger.  | 60       |
| `parent_ldgr_hash(`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`    | Get the hash of the last ledger.                   | 60       |
| `amendment_enabled(`<br/>&emsp;`amendment_ptr: i32,`<br/>&emsp;`amendment_len: i32`<br />`)` | Check if a given amendment is enabled.             | 100      |
| `base_fee(`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`            | Get the current transaction base fee.              | 60       |

`parent_ldgr_hash` writes 32 bytes. `base_fee` writes the base fee in drops. If the base fee does not fit in 32 bits, the run stops with `tecINTERNAL`.

`amendment_enabled` returns `1` if the amendment is enabled and `0` if it is not. The input is the 32-byte amendment ID or the amendment name. A 32-byte input that is not the ID of an enabled amendment is also tried as a name. A name longer than 64 bytes gives `DataFieldTooLarge`. A name that is not a known amendment gives `0`.

#### 3.5.2. Current Ledger Object data

The current ledger object is the ledger object that the extension lives on - for Smart Escrows that's an `Escrow` object.

| Function Signature                                                                                                                                 | Description                                                                           | Gas Cost |
| :------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ | :------- |
| `home_le_field(`<br/>&emsp;`field: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                     | Get a top-level field from the ledger object that the extension is on.                | 70       |
| `home_le_inner(`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)` | Get an inner field from the ledger object that the extension is on.                   | 110      |
| `home_le_arr_len(`<br/>&emsp;`field: i32`<br />`)`                                                                                                 | Get the length of an array field on the ledger object that the extension is on.       | 40       |
| `home_le_inner_arr_len(`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32`<br />`)`                                                       | Get the length of an inner array field on the ledger object that the extension is on. | 70       |

##### 3.5.2.1. Locators

A Locator allows a WASM developer to reference any field in any object (even inner fields). It is a list of steps, each a 4-byte little-endian `i32`, so its length MUST be a non-zero multiple of 4 (else `LocatorMalformed`). The first step is the field code of a top-level field (the same value as the `field` parameter of the `*_field` functions). Each later step is a field code if the current field is an object, or a zero-based index if the current field is an array or a `Vector256`. A step after a field that is not an object, array, or `Vector256` gives `LocatorMalformed`. An index into a `Vector256` ends the locator: the value getters return the selected 32-byte value and ignore any steps after it. The `*_inner_arr_len` functions return `NoArray` for that value, because it is not an array. A field code that is not a known field gives `InvalidField`, a field that is not present gives `FieldNotFound`, and an index that is negative or not less than the array length gives `IndexOutOfBounds`.

##### 3.5.2.2. Field Values

The `*_field` and `*_inner` functions write the value of the field in this format:

| Field type                                       | Value written                                            |
| :----------------------------------------------- | :------------------------------------------------------- |
| `AccountID`                                      | The 20-byte account ID, with no length prefix            |
| `Blob` (variable length)                         | The bytes, with no length prefix                         |
| `UInt16`, `UInt32`, `UInt64`, `Int32`, `Int64`   | The integer, little-endian                               |
| `Hash256`                                        | The 32 bytes                                             |
| `Issue` that holds an MPT                        | The 24-byte MPT issuance ID                              |
| All other types (for example `Amount`, `Number`) | The canonical binary serialization, with no field header |

A field that is not present gives `FieldNotFound`. An object, array, or `Vector256` field gives `NotLeafField`. A `Blob` longer than 1024 bytes gives `DataFieldTooLarge`.

The `*_arr_len` and `*_inner_arr_len` functions return the number of elements in an array or `Vector256` field. A field of another type gives `NoArray`, and an array field that is not present gives `FieldNotFound`.

For the functions that read the current ledger object, a current ledger object that does not exist gives `LedgerObjNotFound`.

#### 3.5.3. Current Transaction Data

The current transaction is the `EscrowFinish` that is executing the WASM logic

| Function Signature                                                                                                                            | Description                                                                               | Gas Cost |
| :-------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------- | :------- |
| `tx_field(`<br/>&emsp;`field: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                     | Get a top-level field from the transaction that triggered the extension.                  | 70       |
| `tx_inner(`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)` | Get an inner field from the transaction that triggered the extension.                     | 110      |
| `tx_arr_len(`<br/>&emsp;`field: i32`<br />`)`                                                                                                 | Get the length of an array field from the transaction that triggered the extension.       | 40       |
| `tx_inner_arr_len(`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32`<br />`)`                                                       | Get the length of an inner array field from the transaction that triggered the extension. | 70       |

#### 3.5.4. Any Ledger Object Data

Fetch data from any other ledger object

| Function Signature                                                                                                                                                        | Description                                                                                                                                                       | Gas Cost |
| :------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------- |
| `cache_le(`<br/>&emsp;`index_ptr: i32,`<br/>&emsp;`index_len: i32,`<br/>&emsp;`cache_num: i32`<br />`)`                                                                   | Cache a ledger object so that it can be used later. There are 256 slots, numbered from 1; a `cache_num` of `0` uses the first free slot. Returns the slot number. | 5000     |
| `le_field(`<br/>&emsp;`cache_num: i32,`<br/>&emsp;`field: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                     | Get a top-level field from any ledger object.                                                                                                                     | 70       |
| `le_inner(`<br/>&emsp;`cache_num: i32,`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)` | Get an inner field from any ledger object.                                                                                                                        | 110      |
| `le_arr_len(`<br/>&emsp;`cache_num: i32,`<br/>&emsp;`field: i32`<br />`)`                                                                                                 | Get the length of an array field from any ledger object.                                                                                                          | 40       |
| `le_inner_arr_len(`<br/>&emsp;`cache_num: i32,`<br/>&emsp;`locator_ptr: i32,`<br/>&emsp;`locator_len: i32`<br />`)`                                                       | Get the length of an inner array field from any ledger object.                                                                                                    | 70       |

`cache_le` gives `SlotOutRange` if `cache_num` is less than `0` or more than `256`, `SlotsFull` if `cache_num` is `0` and no slot is free, and `LedgerObjNotFound` if the ledger object does not exist. A non-zero `cache_num` replaces the object in that slot. If the ledger object does not exist, that slot becomes empty. The other functions give `SlotOutRange` if `cache_num` is not from `1` to `256`, and `EmptySlot` if the slot has no object.

#### 3.5.5. Ledger Entry IDs

A ledger entry ID is a unique hash that represents a ledger object on the XRP Ledger. It is a 256-bit hash, constructed from unique identifiers for an object. For example, an `AccountRoot`'s hash is constructed from its `AccountID`, and an `Oracle`'s hash is constructed from its `Owner` and `DocumentID`.

| Function Signature                                                                                                                                                                                                                                                                | Description                                               | Gas Cost |
| :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------- | :------- |
| `accountroot_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                                                                               | Calculate an `AccountRoot`'s index from its pieces.       | 350      |
| `amm_id(`<br/>&emsp;`issue1_ptr: i32,`<br/>&emsp;`issue1_len: i32,`<br/>&emsp;`issue2_ptr: i32,`<br/>&emsp;`issue2_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                               | Calculate an `AMM`’s index from its pieces.               | 450      |
| `check_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                       | Calculate a `Check`'s index from its pieces.              | 350      |
| `credential_id(`<br/>&emsp;`subject_ptr: i32,`<br/>&emsp;`subject_len: i32,`<br/>&emsp;`issuer_ptr: i32,`<br/>&emsp;`issuer_len: i32,`<br/>&emsp;`cred_type_ptr: i32,`<br/>&emsp;`cred_type_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`      | Calculate a `Credential`'s index from its pieces.         | 350      |
| `delegate_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`authorize_ptr: i32,`<br/>&emsp;`authorize_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                  | Calculate a `Delegate`'s index from its pieces.           | 350      |
| `deposit_preauth_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`authorize_ptr: i32,`<br/>&emsp;`authorize_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                           | Calculate a `DepositPreauth`'s index from its pieces.     | 350      |
| `did_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                                                                                       | Calculate a `DID`'s index from its pieces.                | 350      |
| `escrow_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                      | Calculate an `Escrow`'s index from its pieces.            | 350      |
| `loan_broker_id(`<br/>&emsp;`owner_ptr: i32,`<br/>&emsp;`owner_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                     | Calculate a `LoanBroker`'s index from its pieces.         | 350      |
| `loan_id(`<br/>&emsp;`loan_broker_id_ptr: i32,`<br/>&emsp;`loan_broker_id_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                          | Calculate a `Loan`'s index from its pieces.               | 350      |
| `trustline_id(`<br/>&emsp;`account1_ptr: i32,`<br/>&emsp;`account1_len: i32,`<br/>&emsp;`account2_ptr: i32,`<br/>&emsp;`account2_len: i32,`<br/>&emsp;`currency_ptr: i32,`<br/>&emsp;`currency_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`   | Calculate a trustline’s index from its pieces.            | 400      |
| `mpt_issuance_id(`<br/>&emsp;`issuer_ptr: i32,`<br/>&emsp;`issuer_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                  | Calculate an `MPTIssuance`’s index from its pieces.       | 350      |
| `mptoken_id(`<br/>&emsp;`mptid_ptr: i32,`<br/>&emsp;`mptid_len: i32,`<br/>&emsp;`holder_ptr: i32,`<br/>&emsp;`holder_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                             | Calculate an `MPToken`’s index from its pieces.           | 500      |
| `nft_offer_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                   | Calculate an `NFTOffer`'s index from its pieces.          | 350      |
| `offer_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                       | Calculate an `Offer`'s index from its pieces.             | 350      |
| `oracle_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`document_id_ptr: i32,`<br/>&emsp;`document_id_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                | Calculate an `Oracle`'s index from its pieces.            | 350      |
| `paychan_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`destination_ptr: i32,`<br/>&emsp;`destination_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)` | Calculate a `PayChannel`’s index from its pieces.         | 350      |
| `permissioned_domain_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                         | Calculate a `PermissionedDomain`’s index from its pieces. | 350      |
| `signers_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                                                                                   | Calculate a `SignerListSet`'s index from its pieces.      | 350      |
| `sponsorship_id(`<br/>&emsp;`sponsor_ptr: i32,`<br/>&emsp;`sponsor_len: i32,`<br/>&emsp;`sponsee_ptr: i32,`<br/>&emsp;`sponsee_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                   | Calculate a `Sponsorship`'s index from its pieces.        | 350      |
| `ticket_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                      | Calculate a `Ticket`'s index from its pieces.             | 350      |
| `vault_id(`<br/>&emsp;`account_ptr: i32,`<br/>&emsp;`account_len: i32,`<br/>&emsp;`sequence_ptr: i32,`<br/>&emsp;`sequence_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                       | Calculate a `Vault`’s index from its pieces.              | 350      |

Each function writes the 32-byte ledger entry ID. These input rules also apply:

- `amm_id`: each issue is 20 bytes for XRP (a currency of all zeros), 40 bytes for an issued currency (the currency followed by the issuer), or 24 bytes for an MPT issuance ID. Any other length, a 20-byte currency that is not XRP, or a 40-byte issue with the XRP currency gives `InvalidParams`. Two equal issues, or an MPT issue, give `InvalidParams`.
- `credential_id`: a credential type that is empty or longer than 64 bytes gives `InvalidParams`.
- `delegate_id`, `deposit_preauth_id`, `paychan_id`, `sponsorship_id`, and `trustline_id`: two equal accounts give `InvalidParams`.
- `trustline_id`: the currency MUST be 20 bytes and not all zeros, else `InvalidParams`.
- `mptoken_id`: the MPT issuance ID MUST be 24 bytes and not all zeros, else `InvalidParams`.
- `loan_id`: the `LoanBroker` ID MUST be 32 bytes and not all zeros, else `InvalidParams`.

The singleton indexes (e.g. `Amendments`) are a bit unnecessary to include, as a dev can simply copy the index directly instead. They will be included as constants in `xrpl-wasm-stdlib` as well.

The directory indexes and `NFTokenPage` were not included, since they are a bit more complex to parse through and it seemed unnecessary for now. These can always be added in the future.

#### 3.5.6. NFTs

Fetch information about NFTs.

| Function Signature                                                                                                                                                                                 | Description                                   | Gas Cost |
| :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------- | :------- |
| `nft_uri(`<br/>&emsp;`owner_ptr: i32,`<br/>&emsp;`owner_len: i32,`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)` | Get an NFT URI from its owner and ID.         | 5000     |
| `nft_issuer(`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                      | Extract the NFT issuer from the NFT ID.       | 70       |
| `nft_taxon(`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                       | Extract the NFT taxon from the NFT ID.        | 60       |
| `nft_flags(`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32`<br />`)`                                                                                                                     | Extract the NFT flags from the NFT ID.        | 60       |
| `nft_xfer_fee(`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32`<br />`)`                                                                                                                  | Extract the NFT transfer fee from the NFT ID. | 60       |
| `nft_serial(`<br/>&emsp;`nft_id_ptr: i32,`<br/>&emsp;`nft_id_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                      | Extract the NFT serial from the NFT ID.       | 60       |

`nft_uri` gives `InvalidAccount` for an account of all zeros, `InvalidParams` for an NFT ID of all zeros, `LedgerObjNotFound` if the owner does not hold the NFT, and `FieldNotFound` if the NFT has no URI. `nft_issuer` writes the 20-byte issuer, and gives `InvalidParams` if the issuer in the NFT ID is all zeros. `nft_flags` and `nft_xfer_fee` return the value directly.

#### 3.5.7. Utils

Miscellaneous utility functions.

| Function Signature                                                                                                                                                                                         | Description                                                                                                              | Gas Cost |
| :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------- | :------- |
| `check_sig(`<br/>&emsp;`message_ptr: i32,`<br/>&emsp;`message_len: i32,`<br/>&emsp;`signature_ptr: i32,`<br/>&emsp;`signature_len: i32,`<br/>&emsp;`pubkey_ptr: i32,`<br/>&emsp;`pubkey_len: i32`<br />`)` | Check the validity of a signature. Returns a `0` for invalid and `1` for valid. Supports both `ED25519` and `SECP256K1.` | 35000    |
| `sha512_half(`<br/>&emsp;`data_ptr: i32,`<br/>&emsp;`data_len: i32,`<br/>&emsp;`out_buff_ptr: i32,`<br/>&emsp;`out_buff_len: i32`<br />`)`                                                                 | Calculate the `sha512` half hash of provided data.                                                                       | 2000     |

`check_sig` gives `InvalidParams` if the public key is not 33 bytes, or does not start with `0xED` (`ED25519`) or `0x02` or `0x03` (`SECP256K1`). A key with a valid length and prefix that is not a valid curve point gives `0`, as does a malformed signature. For `SECP256K1` the signature is checked against `sha512Half(message)`; for `ED25519` it is checked against the message itself. `sha512_half` writes 32 bytes.

#### 3.5.8. Floats

Helper functions for performing floating point arithmetic via xrpld. These are used for any calculation requiring XRPL's decimal floating point format, including IOU amounts, lending protocol math, fee calculations, or arbitrary numeric operations within a smart contract.

All float input buffers are exactly **12 bytes**, and a float output buffer is at least 12 bytes (a smaller one gives `BufferTooSmall`). Float buffers are opaque to contracts (see [§3.5.8.1](#3581-the-xfloat-type)).

The `rounding_modes` parameter accepts: `0` (round to nearest, ties to even), `1` (toward zero), `2` (downward, floor), `3` (upward, ceiling).

| Function Signature                                                                                                                                                                                                         | Description                                                                                                                                                                                                          | Gas Cost |
| :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------- |
| `float_from_int(`<br/>&emsp;`in_int: i64,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                                                    | Create a float in xrpld format from a 64-bit signed integer.                                                                                                                                                         | 100      |
| `float_from_uint(`<br/>&emsp;`in_uint_ptr: i32,`<br/>&emsp;`in_uint_len: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                | Create a float in xrpld format from a 64-bit unsigned integer with little-endian encoding.                                                                                                                           | 130      |
| `float_from_stamount(`<br/>&emsp;`in_buf: i32,`<br/>&emsp;`in_len: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                      | Create a float in xrpld format from a serialized `STAmount` (XRP, IOU, or MPT). `in_buf` must hold exactly one `STAmount` that is well formed and legal (see below), else the function returns `InvalidParams`.      | 150      |
| `float_from_stnumber(`<br/>&emsp;`in_buf: i32,`<br/>&emsp;`in_len: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                      | Create a float in xrpld format from a serialized `STNumber`. `in_buf` must hold exactly the 12-byte `STNumber` value (8-byte mantissa, 4-byte exponent, no field header), else the function returns `InvalidParams`. | 150      |
| `float_from_mant_exp(`<br/>&emsp;`mantissa: i64,`<br/>&emsp;`exponent: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                  | Create a float in xrpld format from a mantissa and an exponent.                                                                                                                                                      | 100      |
| `float_to_mant_exp(`<br/>&emsp;`in_buf: i32,`<br/>&emsp;`in_len: i32,`<br/>&emsp;`mantissa_out_buf: i32,`<br/>&emsp;`mantissa_out_len: i32,`<br/>&emsp;`exponent_out_buf: i32,`<br/>&emsp;`exponent_out_len: i32`<br />`)` | Extract the mantissa (i64) and exponent (i32) from a float, both little-endian.                                                                                                                                      | 130      |
| `float_to_int(`<br/>&emsp;`in_buf: i32,`<br/>&emsp;`in_len: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                                             | Convert a float in xrpld format to a 64-bit signed integer, rounded with `rounding_modes`, with little-endian encoding.                                                                                              | 130      |
| `float_cmp(`<br/>&emsp;`in_buf1: i32,`<br/>&emsp;`in_len1: i32,`<br/>&emsp;`in_buf2: i32,`<br/>&emsp;`in_len2: i32`<br />`)`                                                                                               | Compare two floats in xrpld format. Returns `0` if the two are equal, `1` if the first is greater than the second, and `2` if the first is less than the second. On error, returns a negative error code.            | 80       |
| `float_add(`<br/>&emsp;`in_buf1: i32,`<br/>&emsp;`in_len1: i32,`<br/>&emsp;`in_buf2: i32,`<br/>&emsp;`in_len2: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`          | Add two floats in xrpld format.                                                                                                                                                                                      | 160      |
| `float_sub(`<br/>&emsp;`in_buf1: i32,`<br/>&emsp;`in_len1: i32,`<br/>&emsp;`in_buf2: i32,`<br/>&emsp;`in_len2: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`          | Subtract two floats in xrpld format.                                                                                                                                                                                 | 160      |
| `float_mult(`<br/>&emsp;`in_buf1: i32,`<br/>&emsp;`in_len1: i32,`<br/>&emsp;`in_buf2: i32,`<br/>&emsp;`in_len2: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`         | Multiply two floats in xrpld format.                                                                                                                                                                                 | 300      |
| `float_div(`<br/>&emsp;`in_buf1: i32,`<br/>&emsp;`in_len1: i32,`<br/>&emsp;`in_buf2: i32,`<br/>&emsp;`in_len2: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`          | Divide two floats in xrpld format.                                                                                                                                                                                   | 300      |
| `float_pow(`<br/>&emsp;`in_buf: i32,`<br/>&emsp;`in_len: i32,`<br/>&emsp;`pow: i32,`<br/>&emsp;`out_buf: i32,`<br/>&emsp;`out_len: i32,`<br/>&emsp;`rounding_modes: i32`<br />`)`                                          | Compute the nth power of a float in xrpld format.                                                                                                                                                                    | 5500     |

The float functions give these errors:

- `FloatInputMalformed`: a `rounding_modes` value that is not `0` to `3`; an `XFloat` input that is not 12 bytes or does not decode; a `float_from_mant_exp` value whose exponent is too large to represent (a value too small to represent becomes zero); or a `float_pow` exponent `pow` that is less than `0` or more than `32768`.
- `InvalidParams`: a `float_from_uint` input that is not 8 bytes; a `float_from_stamount` input that is not exactly one `STAmount` that is well formed and legal (an XRP value of at most 10^17 drops, or an MPT value that is not negative and at most the maximum MPT amount; any well-formed IOU value is legal); a `float_from_stnumber` input that is not exactly the 12-byte `STNumber` value; or `float_pow` of zero to the power `0`.
- `FloatComputationError`: the arithmetic fails, for example on overflow or division by zero.

The little-endian encoding above applies only to the raw-integer buffers of `float_from_uint`, `float_to_int`, and `float_to_mant_exp`. It does not apply to the `XFloat` buffer itself (the `in_buf`/`out_buf` arguments on every other function above), which is always big-endian per [§3.5.8.2](#3582-xfloat-serialization-format), nor to the `in_buf` of `float_from_stamount` and `float_from_stnumber`, which holds the value in its existing ledger serialization format. The `in_int` argument of `float_from_int`, the `mantissa`/`exponent` arguments of `float_from_mant_exp`, and the `pow` argument of `float_pow` are passed directly as WASM `i64`/`i32` values rather than through a memory buffer, so no byte order applies to them.

##### 3.5.8.1. The XFloat Type

Any floating point type in xrpld WASM is an opaque 12-byte (96-bit) buffer referred to in this document and in SDKs as an `XFloat`. XFloat values follow XRPL's decimal floating-point arithmetic, and all operations go through host functions.

Smart contracts SHOULD NOT inspect, decode, or construct XFloat bytes directly. All operations should instead go through the host functions defined in [§3.5.8](#358-floats). Bypassing host functions is gas-inefficient — each host call is priced to amortize the cost of the operation, and hand-rolling arithmetic in WASM bytecode incurs more gas for less precision. A contract that reads or writes the individual bytes of an XFloat buffer is also relying on an implementation detail that may change, and could produce incorrect or undefined behavior if it does. The buffer should be allocated, passed to a host function, and discarded — nothing else.

> [!WARNING]
> Do not persist XFloat bytes. Contracts MUST NOT write XFloat buffers into contract storage (e.g., the `data` field of a smart feature). The 12-byte encoding is an in-memory convention tied to today's float host functions. Per [§3.5.11](#3511-host-function-versioning-rules) rule 3, that encoding can never change for these functions — but a future need for a different layout would ship as a new host function under a new name, and bytes persisted under today's convention would not be readable by it.

If a contract needs to persist an XFloat across invocations, it should store the **mantissa and exponent as separate integers** in a contract-defined format, then reconstruct the XFloat at runtime using `float_from_mant_exp`. For example:

```rust
// Persisting: decompose into primitive integers and write to contract data
let exponent: i32 = /* obtained from contract logic */;
let mantissa: i64 = /* obtained from contract logic */;
// Store exponent (4 bytes) and mantissa (8 bytes) in your own layout

// Restoring: reconstruct from stored integers
let mut f = [0u8; 12]; float_from_mant_exp(mantissa, exponent, f.as_mut_ptr(), 12, 0 /* TO_NEAREST */);
```

This approach uses only stable primitive types (`i32`, `i64`) and is completely independent of any future changes to the XFloat binary layout.

##### 3.5.8.2. XFloat Serialization Format

This section documents the XFloat encoding for **xrpld implementers and tooling authors**.

An XFloat is the value of an `STNumber` serialization, without the field header:

- **Layout:** 12 bytes total — 8-byte big-endian signed mantissa followed by a 4-byte big-endian signed exponent.
- **No type prefix:** The buffer contains only the 12 payload bytes
- **Consensus-compatible:** Produced and consumed exclusively by xrpld's host function implementations

**Serialization Layout (96 bits / 12 bytes):**

```
[Signed Mantissa: 8 bytes (i64, big-endian)][Signed Exponent: 4 bytes (i32, big-endian)]
```

**Field Descriptions:**

- **Mantissa** (bytes 0–7): Signed 64-bit integer (`i64`), big-endian, in the range −(2^63−1) to 2^63−1. Together with the exponent it represents the value `mantissa × 10^exponent`.
  A normalized mantissa has 10^18 ≤ |m| < 10^19 in the default **large-scale** mode (active when the `SingleAssetVault`, `LendingProtocol`, or `MPTokensV2` amendment is enabled), or 10^15 ≤ |m| < 10^16 in the legacy **small-scale** mode. When the normalized mantissa exceeds `i64::MAX` (2^63−1), and only then, it is divided by 10 and the exponent is incremented by 1 before the value is written; the dropped digit is always zero, so the conversion is lossless. As a result, the on-wire magnitude |mantissa| of a normalized non-zero large-scale value satisfies either 10^18 ≤ |mantissa| ≤ 2^63−1 (no digit dropped) or 922,337,203,685,477,581 ≤ |mantissa| < 10^18 (one zero digit dropped). Tooling must not assume a fixed number of significant digits.
- **Exponent** (bytes 8-11): Signed 32-bit integer (`i32`), big-endian. Represents the power of 10 applied to the mantissa.

**Special Values:**

- **Zero:** Mantissa `0` and exponent `-2147483648` (`INT32_MIN`), so the 12 bytes are `00 00 00 00 00 00 00 00 80 00 00 00`. An input of 12 bytes of `0x00` also decodes to zero.

**Relationship to On-Ledger Formats:**

The on-ledger wire format of any floating point numbers is unchanged. However, the byte layout of an `STAmount` is not compatible with an XFloat. For example, a fungible token amount in an `STAmount` field is not an XFloat. In particular:

```
[STAmount amount field: 8 bytes][Currency: 20 bytes][Issuer: 20 bytes] = 48 bytes total
```

The 12-byte XFloat format is strictly an in-memory buffer convention for passing values to and from WASM host functions. Values stored in ledger objects continue to use their existing serialization formats; the host functions `float_from_stamount` and `float_from_stnumber` convert `STAmount` and `STNumber` values to XFloat.

#### 3.5.9. Trace

Output debug info to the `xrpld` debug log (if trace logging is enabled).

`trace` has no return value, so the WASM code is not told of any error. If the message and data together are more than 1024 bytes, nothing is logged. Nothing is logged also if the message is not valid UTF-8, if `data_type` is not in the table below, or if the data does not hold the type that `data_type` names (for example, `data_type` `1` with data that is not 8 bytes). The exception is `data_type` `3`: an `XFloat` that does not decode is logged as `Invalid data:` followed by its bytes in hex. The gas cost is charged in all cases. `data_type` selects how `data` is written to the log:

| `data_type` | Data                                                  |
| :---------- | :---------------------------------------------------- |
| `1`         | 8 little-endian bytes, written as a signed integer    |
| `2`         | 8 little-endian bytes, written as an unsigned integer |
| `3`         | A 12-byte `XFloat`                                    |
| `4`         | A 20-byte account ID, written in base58               |
| `5`         | A serialized `STAmount`                               |
| `6`         | Raw bytes, written in hex                             |
| `7`         | Raw bytes, written as text                            |

| Function Signature                                                                                                                                     | Description                | Gas Cost |
| :----------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------- | :------- |
| `trace(`<br/>&emsp;`msg_ptr: i32,`<br/>&emsp;`msg_len: i32,`<br/>&emsp;`data_type: i32,`<br/>&emsp;`data_ptr: i32,`<br/>&emsp;`data_len: i32`<br />`)` | A logging helper function. | 30       |

#### 3.5.10. Updating Fields

Update on-chain data associated with the WASM code.

This section is the only section of functions that will likely be different for each Smart Feature. Each may have its own way of storing data.

| Function Signature                                                        | Description                                                                                 | Gas Cost |
| :------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------ | :------- |
| `set_data(`<br/>&emsp;`data_ptr: i32,`<br/>&emsp;`data_len: i32`<br />`)` | Update the `Data` field in the ledger object that hosts the WASM code, e.g. a Smart Escrow. | 1000     |

`set_data` returns the number of bytes stored. Each call replaces the data from an earlier call. Data longer than 1024 bytes gives `DataFieldTooLarge`. The data is written to the ledger object only if the run completes (see [§3.2.3](#323-execution-outcome)).

#### 3.5.11. Host Function Versioning Rules

The following rules govern the lifecycle of all host functions in this specification and must be respected by all implementations:

1. **New host functions MAY be added** at any time without breaking existing contracts. Contracts that do not call a new function are unaffected.
2. **Host functions MAY be deprecated** with appropriate notice, but deprecated functions MUST remain callable for backward compatibility. Deployed contracts may rely on any host function that was available at deployment time. Deprecation does not remove or change the function — it signals to new contract authors that a function is discouraged, so documentation and tooling (e.g. `xrpl-wasm-stdlib`) can steer new development away from it even though it remains available for existing contracts.
3. **Host functions MUST be permanently backwards compatible.** Once a host function is deployed, its name, parameter types, parameter order, and observable behavior for all previously valid inputs are permanently fixed. This includes buffer sizes, since contracts hardcode allocation sizes (e.g., 20 bytes for an account ID, 12 bytes for an `XFloat`). If a change cannot be made backwards compatibly — for example, a required buffer size grows — a new host function with a different name MUST be introduced instead. The gas cost is not part of this guarantee (see rule 4).
4. **The gas cost of an existing host function MAY change**, gated by an amendment. An increase MUST be made with great care: a contract that ran within its gas limit can go over it after the increase, and a contract that cannot be changed (for example, the code of an existing escrow) can then never succeed.

These rules ensure that WASM code compiled and deployed today will continue to execute correctly on future versions of the platform.

## 4. Rationale

### 4.1. Interpreted Wasmi Runtime

Different WASM runtimes meter gas differently, so the same code can produce different gas costs across implementations — a consensus hazard. Fixing the runtime (Wasmi), its version, and an interpreted compile mode guarantees identical, deterministic gas costs on every validator. Interpretation also avoids the larger attack surface and platform-dependent behavior of JIT/AOT compilation. See [Appendix A](#appendix-a-other-wasm-vms-considered) for the full comparison of runtimes and compilation modes.

### 4.2. Caller-Allocated Memory

WebAssembly 1.0 has no built-in memory management, and data must cross the boundary between WASM code and `xrpld` in both directions. Making the caller responsible for allocating buffers in advance keeps the host interface simple and avoids the pitfalls of the host-managed and callback-based designs described in [Appendix B](#appendix-b-memory-management-strategies-considered).

### 4.3. Host Functions Rather Than Direct Ledger Access

WASM code can only interact with the ledger through an explicitly defined host function interface. This keeps user code sandboxed, bounds what data is visible, and moves expensive operations into native code where they are cheaper and their gas cost can be priced deterministically.

### 4.4. A Custom Float Type (`XFloat`) Rather Than Native WASM Floating Point

Native floating point is a source of non-determinism across platforms, so it is disallowed; float arithmetic is instead provided by host functions over an opaque buffer type (see [§3.5.8](#358-floats) and [FAQ C.5](#c5-why-not-use-native-wasm-floating-point)).

### 4.5. A Backwards-Compatible Host-Function ABI, With Amendment-Gated Additions

Deployed contract binaries cannot be updated, so a contract compiled today must run correctly on every future version of `xrpld`. Host functions are therefore never changed incompatibly once shipped — new behavior arrives as new functions gated by amendments (see [§3.5.11](#3511-host-function-versioning-rules) and [Backwards Compatibility](#5-backwards-compatibility)).

### 4.6. UNL-Votable Execution Limits

The code size limit, computation limit, and gas price are votable parameters rather than hard-coded constants, so they can be tuned without requiring a new amendment for every adjustment (see [§3.3](#33-execution-limits)).

## 5. Backwards Compatibility

The host functions defined by this spec form a **stable ABI**. Once a host function is shipped under an amendment, its name, semantics, parameter list, and return type _must remain backwards compatible forever_, as there may always be a deployed Smart Escrow (or other extension) that depends on it. The following kinds of changes _are_ permitted, but must be gated by amendments:

- **Adding a new host function.** Existing extensions are unaffected; new extensions opt in by importing the new name only after the amendment is enabled.
- **Adjusting the gas cost of an existing host function.** The function's signature and behavior are unchanged; only the metered cost moves. An increase can make existing contracts go over their gas limit and fail permanently, so it must be made with great care (see [§3.5.11](#3511-host-function-versioning-rules) rule 4).

Backwards-incompatible changes to a host function's observable behavior are not on this list — per [§3.5.11](#3511-host-function-versioning-rules) rule 3, any such change requires introducing a new host function with a new name; the amendment gates adoption of the new function, not a change to the old one.

Updates to the `wasmi` package may also need to be gated by an amendment - every update will need to be tested for the potential of breaking changes.

[Appendix E](#appendix-e-amendment-gating-example) shows an example of how a new host function can be gated by an amendment.

## 6. Security Considerations

### 6.1. Consensus

The WASM VM and spec guarantees that all WASM code will run identically on all machines (though, of course, a lot of testing will be done to ensure that this is the case).

WebAssembly is designed with deterministic execution in mind, and the specification ensures that properly constrained WASM code will produce the same output across all (compliant) runtimes. This XLS relies on those guarantees to ensure that all validators in the XRP Ledger network reach the same result when executing WASM code as part of transaction processing.

To that end:

- The runtime environment is fixed across all validator nodes, with an agreed-upon WebAssembly implementation (Wasmi), the Wasmi version, and a deterministic configuration (interpreted compile mode).
- Non-deterministic WASM features, such as floating point operations, access to time, randomness, or host system I/O, are explicitly disallowed or omitted from the runtime.
- A fixed, deterministic gas cost model is applied to all instructions, with enforced gas limits and metering to ensure bounded execution.

To ensure that all of this is the case, thorough testing across platforms and architectures will be conducted. Any divergence will be considered a critical consensus-breaking bug.

### 6.2. Mitigations for Bugs

If there happens to be a bug in the WASM execution layer, the UNL can shut down all usage of WASM code by setting the computation limit (`GasLimit`) to 0.

### 6.3. Data Security

User-provided WASM code is executed within a strict sandbox. It has no access to system-level resources and can only interact with the XRP Ledger via an explicitly defined host function interface. These host functions enforce strict boundaries on what ledger data is visible and what operations are permitted. For example, there is no way for user-provided WASM code to directly modify a ledger object (to e.g. transfer XRP between accounts without permission).

A new WASM VM instance will be created for each WASM module execution. This ensures that there is no state that can be leaked between different executions, and that memory cannot be corrupted between runs.

WASM code cannot directly traverse arbitrary ledger directories or iterate through global ledger state. All access must be via bounded, predefined inputs (e.g., indexes or account IDs passed into the subroutine). This design ensures that malicious WASM code cannot manipulate or exfiltrate ledger state beyond the narrow scope allowed by the host API.

### 6.4. Resource Limiting

As discussed above, there is a strict gas limit and exceeding it will result in execution being immediately terminated with an exception.

Additionally, memory and stack usage are tightly constrained - the linear memory size is bounded to a fixed number of pages, and stack depth is capped to prevent runaway recursion or stack overflows.

These constraints prevent denial-of-service attacks and ensure that WASM execution remains fast and predictable, without any WASM-related transaction taking more than its share of `xrpld` resources.

# Appendix

## Appendix A: Other WASM VMs Considered

### A.1. The Different WASM Compilation Modes

#### A.1.1. AOT (Ahead of Time)

AOT compiles WASM straight to native machine code ahead of time. If we were to use this compilation mode, users would have to store native machine code on the ledger.

**This isn’t useful for our needs**, as the compiled AOT code will be architecture-specific.

Can we figure out a way to support AOT? Possibly, but likely not without restricting xrpld hardware to certain CPU architectures, and even then likely only one. Alternatively, to support AOT we would need to force WASM developers to supply variants that can run on any native architectures supported by xrpld. Even if we imagine limiting xrpld to 3 architectures, that would mean every smart contract developer would need to supply 3 different versions of their WASM, which would be wasteful from a space perspective. Last but not least, limiting xrpld to 3 architectures seems counterproductive to decentralization.

#### A.1.2. JIT (Just-In-Time)

JIT compiles essentially as the code is run, or just before. This allows for additional caching and optimizations.

However, there are a few issues with JIT. From [this Stellar blog](https://stellar.org/blog/developers/why-doesnt-soroban-use-a-jit), JIT-based VMs are also not as secure and are susceptible to “JIT Bombs.” It has longer start times and greater memory usage. Mac also does not support JIT. The use of JIT may also result in different gas costs on different machines depending on what is in the cache, which would be a consensus-breaking change. Therefore, **JIT cannot be used for our needs**.

#### A.1.3. Interpreted

Interpreted mode just runs the code, like a REPL.

We decided on this mode because, well, the other two don't work for our needs, even though they're often more performant.

### A.2. The Different WASM Implementations

The 5 WASM VM implementations we investigated were:

- [WasmEdge](https://wasmedge.org/) (used by Xahau)
- [WasmTime](https://wasmtime.dev/)
- [Wasmer](https://github.com/wasmerio/wasmer)
- [Wasmi](https://github.com/wasmi-labs/wasmi) (used by Polkadot and Stellar’s Soroban)
- [WAMR](https://github.com/bytecodealliance/wasm-micro-runtime)

#### A.2.1. Initial Investigation

<img width="768" height="381" alt="image" src="https://github.com/user-attachments/assets/c3e4255c-f956-41f2-941f-90b643b3d567" />

Based on these findings, we narrowed down the search to **WasmEdge** and **WAMR**, and we then conducted further performance testing and analysis on those two options.

##### A.2.1.1. Performance Analysis

<img width="400" height="300" alt="image4" src="https://github.com/user-attachments/assets/7b82dfaa-e70a-4829-a987-20e6ae9ebb16" /><img width="400" height="300" alt="image2" src="https://github.com/user-attachments/assets/438255a5-cdae-4731-8f1a-0fe7218cb6ae" /><img width="400" height="300" alt="image1" src="https://github.com/user-attachments/assets/76fac8b0-63f6-43b1-b766-8a67799f5f59" />

These graphs clearly show that WAMR is much more performant.

#### A.2.2. Revisit

Several months later, we revisited the VM runtime decision. We found that Wasmi was a better fit for our needs than WAMR. See [this blog post](https://dev.to/ripplexdev/xrpl-programmability-wasm-runtime-revisit-2ak0) for more details.

## Appendix B: Memory Management Strategies Considered

Options:

1. Caller-Allocated: The contract developer (on the WASM side) allocates fixed size arrays for returning data. The user knows the pointer and the length.
   - This is really easy to implement, but means that the WASM dev needs to do their own memory allocation.
2. Host-Allocated: The host (xrpld) allocates WASM memory in host functions and passes the pointer and the length to the WASM program.
   - This is super easy to use for devs, as they don’t need to worry about allocation. However, more research is needed to determine how possible it is, because currently the only way that we know how to do this involves allocating a new page every time (to ensure the host isn’t overwriting addresses in use).
3. Static Allocation: There is a static 4KB array in wasm that holds all output data. The pointer and length are fixed.
   - Pros
     1. This is pretty simple and clean to use
   - Cons
     1. Require an extra (2nd) copy step if the developer wants to use data from a previous host memory call (which is likely common)
4. The host uses a WASM-side defined allocator function in wasm to allocate, and returns a pointer and length tuple (this is what the devnet currently uses).
   - Pros
     1. This is pretty clean to use
   - Cons
     1. Increases the size of the WASM program because we use Vector allocation. To get around this we would need our own allocator.
     2. Takes more gas/makes the WASM bytecode long.

We decided on **Option 1** for the purpose of simplicity.

## Appendix C: FAQ

### C.1: How does this list of host functions compare to the Xahau Hooks [host functions](https://xrpl-hooks.readme.io/reference/hook-api-conventions)?

The host functions on this list are heavily inspired by the Hooks host functions. Most of the changes are just naming and simplifying the functions, and reworking how they're organized.

### C.2: Can we add a host function for [insert request here]?

Please share any request you have in the comments of this spec.

Some limitations:

- The transaction engine cannot access historical data - only current ledger state (since nodes aren’t required to hold any amount of past data).
- Due to security reasons, we don’t want to give host functions write access to raw ledger data (that would make exploits much easier to implement and it would be much harder for us to protect against them).

### C.3: Will gas fees be refundable if I pay for too much gas, like EVM?

Not at this time. This may be revisited later, and can be added in a future amendment.

Not all smart contract chains support refundable gas - for example, Solana does not.

### C.4: Will transactions that use the WASM VM be testable via `simulate`?

Yes, though that needs to be tested. This should make it easier for users to estimate gas usage.

### C.5: Why not use native WASM floating point?

WebAssembly's native `f32` and `f64` types are IEEE 754 binary floating-point. While they could be used directly for numeric operations in smart contracts, perhaps with NaN canonicalization to address the one known source of non-determinism in the WASM spec (NaN bit-payload variation when inputs are non-canonical), in practice this would be insufficient for two independent reasons:

First, XRPL uses a custom **decimal** (base-10) floating-point format, not IEEE 754 **binary** (base-2). While both formats have a mantissa and exponent, IEEE 754 cannot exactly represent many common decimal values — for example, the decimal value 0.1 becomes a repeating fraction when converted to binary. Any contract that performed decimal arithmetic using native WASM floats could produce results that diverge from xrpld, making those contracts incorrect by construction.

Second, and more fundamentally, XRPL's `Number` arithmetic is itself **complex, carefully specified, and subject to change via ledger amendment.** The xrpld implementation encodes years of decisions about rounding, normalization, overflow handling, and edge cases for decimal calculations. There is no Rust equivalent in this library, and there should not be: porting that logic correctly would be a significant maintenance burden, and any divergence — even a single rounding edge case — would produce a contract that computes results differently from xrpld. Worse, if the `Number` arithmetic is ever changed by a ledger amendment, contracts that embedded their own copy of the logic would silently continue using the old behavior while the rest of the ledger moved to the new one.

The host function design ensures that **all contracts always use exactly the arithmetic xrpld uses at execution time.** No porting, no maintenance, no drift.

### C.6: Why not provide a Rust implementation of Number arithmetic in `xrpl-wasm-stdlib`?

For reasons related to C.5, `xrpl-wasm-stdlib` deliberately does not ship a Rust implementation of `Number` arithmetic. Such an implementation would face the same amendment-drift problem defined in C.5: it would be frozen at the version of the logic that existed when it was written. The correct abstraction boundary is the host function interface — contracts call into xrpld, xrpld's `Number` class does the math, and the contract receives the result as an opaque 12-byte buffer. This keeps the arithmetic logic in exactly one place. It is also cheaper: a single host call executes the operation in native C++ at a fixed gas cost, whereas the same arithmetic implemented in WASM would be interpreted instruction by instruction and metered accordingly, costing far more gas for the same result.

### C.7: Why the 12-byte encoding for XFloat?

Using an unpacked 12-byte layout (8-byte mantissa + 4-byte exponent) rather than existing XRPL serialization formats:

**Compared to `STAmount` (8 bytes):** `XFloat` uses 4 extra bytes, but provides:

1. **Larger mantissa precision:** 64-bit signed mantissa vs. 54-bit mantissa in `STAmount`
2. **Wider exponent range:** 32-bit signed exponent vs. 8-bit exponent in `STAmount`
3. **Simpler layout:** Unpacked integer fields are straightforward to serialize and deserialize

The 4 extra bytes per value are negligible given the `no_std` stack-only model.

**Compared to `STNumber` (14 bytes):** `XFloat` is 2 bytes shorter because it omits the type prefix — the host functions already know they're working with an `XFloat`, so the prefix is unnecessary.

An alternative considered was adopting `STNumber`'s 14-byte layout directly as the `XFloat` format. This was rejected in favor of the unpacked 12-byte layout: the 2 extra bytes from the type prefix are wasted since the host functions already know the type from context. The 12 bytes of an `XFloat` are the `STNumber` value without the type prefix.

### C.8: Why are ledger serialization formats unchanged by XFloat?

The 12-byte `XFloat` format is exclusively a host-function buffer convention. Existing ledger serialization formats — including the 8-byte `IouNumber` encoding in `STAmount` — are unchanged by this specification. `float_from_stamount` and `float_from_stnumber` load values from those on-ledger formats into `XFloat` for in-contract computation, without touching how those values are stored or transmitted on the wire.

### C.9: Why is host function immutability required?

The versioning rules in [§3.5.11](#3511-host-function-versioning-rules) reflect a fundamental constraint of the WASM smart contract platform: deployed contract binaries cannot be updated. A contract compiled against a given set of host function signatures must continue to work correctly on every future version of xrpld. This makes host function immutability a hard requirement, not a preference.

**Alternative considered — let contracts break:** One option is to simply allow host functions to change, and let old contracts stop working. This is simpler for xrpld maintainers (no need to maintain old implementations forever) but risky for a financial network: users deploy contracts expecting them to work, and funds could be locked in contracts that suddenly break. This approach was rejected in favor of maintaining backward compatibility, though it could be reconsidered in the future.

**Tradeoff:** The current design puts the maintenance burden on xrpld (keeping deprecated functions callable forever) rather than on contract authors or users. This is a conservative choice appropriate for financial infrastructure.

### C.10: Can an XFloat be negative?

Yes. Unlike XRP drop amounts, the `XFloat` mantissa is a signed 8-byte (`i64`) integer ([§3.5.8.2](#3582-xfloat-serialization-format)), so an `XFloat` can represent negative values directly — a negative value is encoded with a negative mantissa and the same exponent that would be used for the equivalent positive value.

**Note:** `xrpl-wasm-stdlib` will provide an idiomatic Rust `XFloat` type with normal negative-number semantics (comparisons, sign checks, etc.), so most contract developers won't need to reason about mantissa signs directly.

### C.11: How do I negate an XFloat?

There is no dedicated `float_negate` host function. The simplest approach is to multiply by negative one:

- Allocate a 12-byte output buffer for negative one, and call `float_from_mant_exp` with a mantissa of `-1` and an exponent of `0` to produce an `XFloat` equal to `-1`.
- Allocate a second 12-byte output buffer for the result, and call `float_mult`, passing the `XFloat` you want to negate as the first buffer/length pair and the `-1` `XFloat` from the previous step as the second buffer/length pair.
- The output buffer now holds the negated `XFloat`.

Calling `float_sub` with a zero `XFloat` as the first operand and the value to negate as the second operand works just as well.

**Note:** `xrpl-wasm-stdlib` will provide a helper function (e.g. implementing Rust's `Neg` trait) that performs this multiply-by-negative-one sequence internally, so most contract developers won't need to call `float_from_mant_exp`/`float_mult` directly.

### C.12: How do I check if an XFloat is negative?

Use `float_cmp` against a zero `XFloat`:

- Allocate a 12-byte buffer for zero, and call `float_from_mant_exp` with a mantissa of `0` and an exponent of `0` to produce an `XFloat` equal to `0`.
- Call `float_cmp`, passing the `XFloat` you want to check as the first buffer/length pair and the zero `XFloat` as the second buffer/length pair.
- A return value of `2` (less than) means the `XFloat` is negative; `0` (equal) means it's exactly zero; `1` (greater than) means it's positive. Note that `float_cmp` never signals the sign with a negative return value — as with every other host function, a negative return value is an error code.

**Note:** `xrpl-wasm-stdlib` will provide a helper function (e.g. `is_negative()`) that performs this zero-comparison internally, so most contract developers won't need to construct a zero `XFloat` or call `float_cmp` directly.

### C.13: How do I get an XFloat from an STAmount?

Use `float_from_stamount` (see [§3.5.8](#358-floats)). It takes the whole serialized `STAmount`, for XRP, IOU, and MPT amounts:

- Put the serialized `STAmount` in a buffer. For an IOU amount, this is the 48 bytes of amount, currency, and issuer.
- Allocate a 12-byte output buffer, and call `float_from_stamount`, passing the `STAmount` as the input buffer/length pair, the output buffer/length pair to receive the result, and a rounding mode.
- The output buffer now holds the `XFloat` representation of that amount.

**Note:** `xrpl-wasm-stdlib` will provide a helper function for this conversion, so most contract developers won't need to handle `STAmount` bytes directly.

### C.14: How do I create an STAmount or STNumber from an XFloat?

There is currently no host function to go the other direction for either format — no `float_to_iou_number_amount` and no `float_to_stnumber`. This is a known gap: contracts today don't need to emit transactions or ledger data requiring the raw `STAmount`/`IOUNumber` or `STNumber` byte format, since `XFloat` is only used for in-contract computation ([§3.5.8.1](#3581-the-xfloat-type)). As a result, a value that started as an `STAmount`, was converted to an `XFloat` via `float_from_stamount`, and then had arithmetic applied to it (see [C.15](#c15-how-do-i-add-two-stamounts-together)) has no way to be converted back into the format the ledger expects; the same is true for an `STNumber` converted via `float_from_stnumber` (see [C.16](#c16-how-do-i-get-an-xfloat-from-an-stnumber)).

This gap is expected to be addressed if transaction emissions ever becomes a supported feature in the WASM layer — at which point `float_to_iou_number_amount` and/or `float_to_stnumber` could be added as new host functions.

**Note:** If/when reverse conversion host functions are added, `xrpl-wasm-stdlib` is expected to expose them via idiomatic Rust helpers as well, consistent with the rest of the float API — so contract developers still won't need to construct `STAmount`/`IOUNumber`/`STNumber` bytes by hand.

### C.15: How do I add two STAmounts together?

Convert each `STAmount` to an `XFloat` via `float_from_stamount`, then use `float_add`:

- Allocate a 12-byte output buffer for each, and call `float_from_stamount` once per serialized `STAmount` to produce two `XFloat`s.
- Allocate a third 12-byte output buffer, and call `float_add`, passing the two `XFloat`s as the first and second buffer/length pairs and the third buffer/length pair to receive the sum.
- The output buffer now holds the sum as an `XFloat`.

As noted in [C.14](#c14-how-do-i-create-an-stamount-or-stnumber-from-an-xfloat), the sum exists only as an `XFloat` — there is currently no host function to convert it back into `STAmount`-compatible bytes.

### C.16: How do I get an XFloat from an STNumber?

Use `float_from_stnumber` (see [§3.5.8](#358-floats)):

- Put the serialized `STNumber` in a buffer.
- Allocate a 12-byte output buffer, and call `float_from_stnumber`, passing the `STNumber` as the input buffer/length pair, the output buffer/length pair to receive the result, and a rounding mode.
- The output buffer now holds the `XFloat` representation of that value.

**Note:** `xrpl-wasm-stdlib` will provide helper functions that perform these conversions and the addition internally, so most contract developers will use an idiomatic Rust API (e.g. adding two amount types directly) rather than manipulating buffers and pointers themselves.

## Appendix D: XFloat Examples

### D.1. XFloat Example Usage

This example shows the calls only. It leaves out the `host_lib` import declarations, the `unsafe` blocks around the host calls, and the panic handler that a `no_std` module needs.

```rust
#![no_std]
#![no_main]

#[unsafe(no_mangle)]
pub extern "C" fn escrow_finish() -> i32 {
  // Load an XFloat from a serialized STAmount (IOU: amount, currency, issuer)
  let amount_bytes = [0u8; 48]; // placeholder: in a real contract, a serialized IOU `STAmount` from the transaction or a ledger object
  let mut xfloat_a = [0u8; 12];
  if float_from_stamount(
    amount_bytes.as_ptr(), 48,
    xfloat_a.as_mut_ptr(), 12,
    0, // TO_NEAREST
  ) < 0 {
    return 0; // error
  }

  // Convert an integer to XFloat (exponent 0 → value is exactly the mantissa)
  let mut xfloat_b = [0u8; 12];
  if float_from_mant_exp(100, 0, xfloat_b.as_mut_ptr(), 12, 0) < 0 {
    return 0;
  }

  // Add the two floats
  let mut xfloat_result = [0u8; 12];
  if float_add(
    xfloat_a.as_ptr(), 12,
    xfloat_b.as_ptr(), 12,
    xfloat_result.as_mut_ptr(), 12,
    0, // TO_NEAREST
  ) < 0 {
    return 0;
  }

  // Extract mantissa and exponent; if exponent is 0, mantissa is the integer value
  let mut mantissa_result = [0u8; 8];
  let mut exponent_result = [0u8; 4];
  if float_to_mant_exp(
    xfloat_result.as_ptr(), 12,
    mantissa_result.as_mut_ptr(), 8,
    exponent_result.as_mut_ptr(), 4,
  ) < 0 {
    return 0;
  }

  let mantissa: i64 = i64::from_le_bytes(mantissa_result);
  let exponent: i32 = i32::from_le_bytes(exponent_result);

  1 // Success
}
```

### D.2. XFloat Binary Format Reference

This reference is intended for xrpld implementers and tooling authors (debuggers, explorers, spec verification).

**XFloat layout (12 bytes):**

```
Offset  Size  Type   Description
------  ----  -----  -----------
0       8     i64    Signed mantissa, big-endian
8       4     i32    Signed exponent, big-endian
```

**Zero value (12 bytes):**

```
00 00 00 00 00 00 00 00   <- mantissa: 0
80 00 00 00   <- exponent: -2147483648 (INT32_MIN)
```

**Example: the value `1` in the large mantissa scale (mantissa 10^18, exponent -18):**

```
0D E0 B6 B3 A7 64 00 00   <- mantissa: 1,000,000,000,000,000,000 (10^18)
FF FF FF EE   <- exponent: -18 (i32 big-endian: 0xFFFFFFEE)
```

## Appendix E: Amendment Gating Example

A host function can be available only after an amendment is enabled. For example, `loan_index` can require the `LendingProtocol` amendment. Before the amendment is enabled, a module that imports `loan_index` fails module validation like a module that imports any other function that is not defined ([§3.2.2](#322-module-validation)). The amendment process ensures that all nodes and validators have the code before a contract can use the function.

The current host functions are not gated individually by an amendment.
