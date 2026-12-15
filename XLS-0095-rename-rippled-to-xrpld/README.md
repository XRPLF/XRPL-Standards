<pre>
  xls: 95
  title: Rename ripple(d) to xrpl(d)
  description: Renames references of "ripple(d)" to "xrpl(d)" in the documentation and codebase, and other downstream changes.
  implementation: https://github.com/XRPLF/rippled/pull/5821; https://github.com/XRPLF/rippled/pull/5929; https://github.com/XRPLF/rippled/pull/5975; https://github.com/XRPLF/rippled/pull/5982; https://github.com/XRPLF/rippled/pull/5983; https://github.com/XRPLF/rippled/pull/6098; https://github.com/XRPLF/rippled/pull/6322; https://github.com/XRPLF/rippled/pull/6347; https://github.com/XRPLF/rippled/pull/6676; https://github.com/XRPLF/rippled/pull/6639; https://github.com/XRPLF/rippled/pull/8322
  author: Bart Thomee (@bthomee)
  category: System
  status: Final
  proposal-from: https://github.com/XRPLF/XRPL-Standards/discussions/384
  created: 2025-10-22
  updated: 2026-12-07
</pre>

# System XLS: Renaming ripple(d) to xrpl(d)

## 1. Abstract

This document describes a process to rename references of "ripple(d)" to "xrpl(d)" in the documentation and codebase of the XRPL open source project. This includes renaming the GitHub repository, the binary, configuration files, C++ namespaces, include guards, CMake files, code comments, artifacts, copyright notices, and the Ripple epoch.

## 2. Motivation

In the initial phases of development of the XRPL, the open source codebase was called “rippled” and it remains with that name even today. Today, over 1000 nodes run the application, and code contributions have been submitted by developers located around the world. The XRPL community is larger than ever. We at Ripple are proposing a few changes to the project in light of the decentralized and diversified nature of XRPL.

Some of what we describe here was floated [previously](https://github.com/XRPLF/XRPL-Standards/discussions/121) (see items 7 and 8), but ultimately was not followed up on. We are now taking this up again, because we deem it still to be the right thing to do.

## 3. Specification

### 3.1. Overview

We aim to make the following changes.

#### 3.1.1. Repository

We will rename the [rippled](https://github.com/XRPLF/rippled) GitHub repository to [xrpld](https://github.com/XRPLF/xrpld). After renaming, the former URL will forward all requests to the latter URL, so anyone with the old link will still be able to find the codebase.

#### 3.1.2. Binary

We will rename the `rippled` binary to `xrpld`, and add a symlink named `rippled` that points to `xrpld`, so that node operators do not have to change anything on their end initially. The code has no date to remove this symlink. At 3.5.0, the `.deb` and `.rpm` packages still install it.

The build installs only the `xrpld` binary. The `.deb` and `.rpm` packages install the binary as `/usr/bin/xrpld`, and add the symlink `/usr/local/bin/rippled` that points to it.

#### 3.1.3. Config

We will rename the `rippled.cfg` configuration file to `xrpld.cfg`, and to modify the code to accept both files. The code has no date to remove support for `rippled.cfg`. At 3.5.0, the server still accepts it.

If the `--conf` option does not give a configuration file, the server looks in these directories, in this order, and uses the first one that contains `xrpld.cfg` or `rippled.cfg`. In each directory, `xrpld.cfg` has priority over `rippled.cfg`.

| Configuration directory  | Default data directory |
| ------------------------ | ---------------------- |
| The current directory    | `db` in that directory |
| `$XDG_CONFIG_HOME/xrpld` | `$XDG_DATA_HOME/xrpld` |
| `/etc/xrpld`             | `/var/lib/xrpld`       |

If `XDG_CONFIG_HOME` or `XDG_DATA_HOME` is not set, the server uses `$HOME/.config` or `$HOME/.local/share`. If `HOME` is not set, the server does not look in the `$XDG_CONFIG_HOME/xrpld` directory. The server does not look in directories named `ripple`, such as `$HOME/.config/ripple` or `/etc/opt/ripple`. If no directory contains a configuration file, the server reports that it cannot read `/etc/xrpld/rippled.cfg`. If `--conf` gives a file, the server uses only that file, and the default data directory is `db` in the directory of that file. A `[database_path]` section in the configuration file overrides the default data directory. In standalone mode without `[database_path]`, the server has no data directory. The `.deb` and `.rpm` packages install the configuration file as `/etc/xrpld/xrpld.cfg`, and their `xrpld.service` unit starts the server with `--conf /etc/xrpld/xrpld.cfg`. The packaged configuration file uses `/var/lib/xrpld/db` for the databases and `/var/log/xrpld/debug.log` for the log.

#### 3.1.4. Namespace

We will rename the `ripple` C++ namespace to `xrpl`. This will require other projects, such as `clio` to make a one-time update to their codebase as well, which we will help them with.

#### 3.1.5. Include guards

C++ include guards are used to prevent the contents of a header file from being included multiple times in a single compilation unit. These include guards currently start with `RIPPLE_` or `RIPPLED_`. We will rename both prefixes to `XRPL_`.

All other preprocessor definitions that start with `RIPPLE_` or `RIPPLED_` also use the prefix `XRPL_`. The headers in `include/` and `src/` use `#pragma once` instead of include guards.

#### 3.1.6. CMake

We will rename the compiler files from `RippleXXX.cmake` or `RippledXXX.cmake` to `XrplXXX.cmake`, and any references to `ripple` and `rippled` (with or without capital letters) to `xrpl` and `xrpld`, respectively.

#### 3.1.7. Code and comments

We will rename references to `ripple` and `rippled` (with or without capital letters) to `xrpl` and `xrpld`, respectively. We will leave flags such as `tfNoRippleDirect` and `ltRIPPLE_STATE` untouched, as those do not refer to the company but to the concept of [rippling](https://xrpl.org/docs/concepts/tokens/fungible-tokens/rippling).

The system name of the server is `xrpld`. The server puts it in these HTTP headers, where `<version>` is the server version:

| Message                                                               | Header       | Value                            |
| --------------------------------------------------------------------- | ------------ | -------------------------------- |
| Peer handshake request                                                | `User-Agent` | `xrpld-<version>`                |
| Peer handshake response, and other peer port HTTP responses           | `Server`     | `xrpld-<version>`                |
| Status, test page, and WebSocket handshake responses on the RPC ports | `Server`     | `xrpld-<version>`                |
| JSON-RPC response                                                     | `Server`     | `xrpld-json-rpc/xrpld-<version>` |
| JSON-RPC `401` response                                               | `Server`     | `xrpld-json-rpc/v1`              |
| JSON-RPC request from the `xrpld` command-line client                 | `User-Agent` | `xrpld-json-rpc/v1`              |
| Validator list request                                                | `User-Agent` | `xrpld-<version>`                |

A server reads the version of an inbound peer from the `User-Agent` header of its handshake request, and the version of an outbound peer from the `Server` header of its handshake response. Tools that read these headers must accept the `xrpld-` prefix.

#### 3.1.8. Artifacts

The .rpm and .deb packages, and the [Docker image](https://hub.docker.com/r/rippleci/rippled) will be renamed too. The packages are named `xrpld`, and the Docker image is [`xrplf/xrpld`](https://hub.docker.com/r/xrplf/xrpld). As above, we will maintain the current artifacts for a period of six months, after which they will no longer be updated.

#### 3.1.9. Copyright notices

The root of the repository contains a [LICENSE.md](https://github.com/XRPLF/rippled/blob/develop/LICENSE.md) file that lists the original contributors for the year of 2011, and the XRP Ledger developers from 2012 onwards, which is as intended. However, this is sometimes inconsistent with the individual copyright notices scattered throughout the codebase, which refer to XRP Ledger developers in different ways.

Going forward, unless the copyright notices in individual files reference public code used from external projects (e.g. Bitcoin), such notices will be removed and the license file in the root of the repo will consistently apply throughout.

The notices that remain in `include/` and `src/` name code from other projects (Bitcoin, JUCE, clio, and a Base64 implementation by René Nyffenegger), and code that its authors contributed under their own copyright (Dev Null Productions, Nikolaos D. Bougalis, and Tom Ritchford). The `copyright.sh` script ([§3.2.2](#322-script)) removes the other notices. It removes and then adds back the JUCE, Dev Null Productions, Bougalis, and Ritchford notices. It does not change the Bitcoin, clio, and Base64 notices.

#### 3.1.10. Ripple epoch

We will rename the Ripple epoch, which refers to the timestamp of 01/01/2000 at 0:00 UTC, to XRPL epoch.

These changes should also be made in the various xrpl libraries, where functions such as `xrpl.utils.datetime_to_ripple_time` will be maintained for six months. During that time period they will forward calls to the renamed function and will print a warning to the log about the deprecation.

#### 3.1.11. Other

After making the changes described above, there will invariably be a few references that we somehow missed, or newly appeared after an open PR gets merged. We will update these on a case-by-case basis.

#### 3.1.12. Documentation

Once all references have been updated throughout the XRPLF codebases, we will also update the docs, code, samples, and tutorials hosted at [xrpl.org](https://xrpl.org/).

### 3.2. Implementation

To minimize disruption to contributors, operators, and others, we aim to implement the changes as follows.

#### 3.2.1. Execution

We will first make the changes that are purely cosmetic and do not require any action by the community:

- Include guards
- CMake
- Code and comments
- Copyright notices

We will next make the changes that should also be safe but carry some risk of unexpected behavior:

- Config
- Binary

We will finally make the changes that may require action from some community members and that carry more risk:

- Repository
- Namespace
- Ripple epoch
- Artifacts

Each of the changes listed above will be made separately. To avoid contributors having to rebase their PRs many times, we will perform the changes in the first group quickly. As the third group of changes is the most impactful and may need extensive collaboration with the community, we will roll them out slowly.

#### 3.2.2. Script

To assist developers in making the same changes to their forks or open PRs, we will add a script to the repository that will apply all changes to their local branch. This script will be updated each time we make a change.

The scripts are in the `.github/scripts/rename/` directory of the repository. `.github/scripts/rename/README.md` lists seven rename scripts and the order in which to run them: `definitions.sh`, `copyright.sh`, `cmake.sh`, `binary.sh`, `namespace.sh`, `config.sh`, and `docs.sh`. An eighth script, `include.sh`, changes no file. It fails if a header contains an include guard that starts with `XRPL_`.

The `Check rename` CI job runs all eight scripts on pull requests. The job fails if a script fails or changes a file.

#### 3.2.3. Support

Contributors, operators, and others may need to take some actions as part of this proposal. For instance, build failures are expected in PRs after we rename the namespace from `ripple` to `xrpl`. We will work with each of them to ensure the changes occur as smoothly as possible.

## 4. Rationale

Rolling out of the changes in stages as described above minimizes disruption to contributors, operators, and others. Instead of making the changes one by one, we can also combine groups of changes into a chain of PRs, which could reduce effort by contributors at the expense of more complex coordination of these in-flight PRs and a higher burden for reviewers. We opted for the former approach to keep things simple, but may reconsider if needed.

## 5. Security Considerations

The changes primarily involve renaming references in the codebase and documentation, and do not affect the functioning of the application. This notwithstanding, thorough testing will be conducted to verify that all changes are correctly implemented and do not introduce any regressions.

# Appendix

## Appendix A: FAQ

**Q: Why is this change necessary?**
A: The change is intended to better reflect the decentralized and diversified nature of the XRPL community.

**Q: I'm a node operator. What do I need to do?**
A: Initially, nothing, unless you do not use `--conf` and your `rippled.cfg` is in a `ripple` directory. Without `--conf`, the server finds `rippled.cfg` only in the directories that [§3.1.3](#313-config) lists, so you must move a `rippled.cfg` that is in a `ripple` directory, such as `$HOME/.config/ripple` or `/etc/opt/ripple`, to one of those directories. The `rippled` binary symlink is only in the `.deb` and `.rpm` packages. A build from source does not have it, so use the `xrpld` binary there. With a `rippled.cfg` in a listed directory, or with `--conf`, the configuration file works as before. However, the symlink and `rippled.cfg` support have no removal date. You should switch to the `xrpld` binary and the `xrpld.cfg` configuration file. This may involve updating scripts, automation, and/or monitoring that you use to manage your node.

**Q: I'm a developer with an open PR. What do I need to do?**
A: After the changes have been made, you will need to rebase your PR onto the updated `develop` branch. To assist you with this, we will provide a script that applies all changes to your local branch. Please reach out to us if you need help with this.

**Q: I'm a developer with a fork of the codebase. What do I need to do?**
A: Similar to the previous question, you will need to update your fork to reflect the changes made in the `develop` branch.

**Q: I'm a user of the XRPL. What do I need to do?**
A: Nothing will change for you. The changes are internal to the codebase and documentation, and do not affect the user experience.

**Q: Will there be any changes to the functionality of rippled?**
A: Similar to the previous question, no, the changes are purely cosmetic and do not affect the functionality of the application.
