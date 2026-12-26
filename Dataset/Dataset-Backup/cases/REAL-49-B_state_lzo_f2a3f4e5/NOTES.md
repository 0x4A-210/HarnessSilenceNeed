# REAL-49-B — state degradation in lzo

## Overview

This case documents a **state** harness degradation for `lzo`.
The change requires explicit state initialization before calling processing functions.

The degradation is **silent**: the library change silently causes a harness deficiency.
The harness issue is **pre-existing in the harness**.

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
- **need_visibility**: silent
- **introduced_by_this_change**: False
- **verdict**: degraded
