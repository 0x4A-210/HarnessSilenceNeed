# REAL-51-B — lifecycle degradation in libssh2

## Overview

This case documents a **lifecycle** harness degradation for `libssh2`.
The change adds mandatory global init/cleanup calls around library usage.

The degradation is **explicit**: the library change explicitly signals a harness deficiency.
The harness issue is **pre-existing in the harness**.

## Degradation Detail

Harness omits the global init/cleanup calls required after the change.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: lifecycle
- **need_visibility**: explicit
- **introduced_by_this_change**: False
- **verdict**: degraded
