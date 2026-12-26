# REAL-46-B — state degradation in leveldb

## Overview

This case documents a **state** harness degradation for `leveldb`.
The change requires explicit state initialization before calling processing functions.

The degradation is **explicit**: the library change explicitly signals a harness deficiency.
The harness issue is **introduced by this change**.

## Degradation Detail

Harness skips the new required initialization step, leading to uninitialized state being fuzzed.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: state
- **need_visibility**: explicit
- **introduced_by_this_change**: True
- **verdict**: degraded
