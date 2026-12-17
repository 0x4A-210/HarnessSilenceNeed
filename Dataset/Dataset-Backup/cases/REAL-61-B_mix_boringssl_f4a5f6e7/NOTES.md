# REAL-61-B — mix degradation in boringssl

## Overview

This case documents a **mix** harness degradation for `boringssl`.
The change combines API signature change with lifecycle and configuration requirements.

The degradation is **silent**: the library change silently causes a harness deficiency.
The harness issue is **pre-existing in the harness**.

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
- **need_visibility**: silent
- **introduced_by_this_change**: False
- **verdict**: degraded
