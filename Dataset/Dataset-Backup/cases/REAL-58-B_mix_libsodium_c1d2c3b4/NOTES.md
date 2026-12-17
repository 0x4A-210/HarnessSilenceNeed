# REAL-58-B — mix degradation in libsodium

## Overview

This case documents a **mix** harness degradation for `libsodium`.
The change combines API signature change with lifecycle and configuration requirements.

The degradation is **explicit**: the library change explicitly signals a harness deficiency.
The harness issue is **introduced by this change**.

## Degradation Detail

Harness misses multiple requirements: wrong api signature, missing init, and wrong build flags.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: mix
- **need_visibility**: explicit
- **introduced_by_this_change**: True
- **verdict**: degraded
