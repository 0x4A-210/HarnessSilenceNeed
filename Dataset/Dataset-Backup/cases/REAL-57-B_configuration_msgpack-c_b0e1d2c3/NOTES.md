# REAL-57-B — configuration degradation in msgpack-c

## Overview

This case documents a **configuration** harness degradation for `msgpack-c`.
The change introduces a build-time safety flag that changes runtime behavior.

The degradation is **silent**: the library change silently causes a harness deficiency.
The harness issue is **pre-existing in the harness**.

## Degradation Detail

Harness was built without the new safety flag, missing the new defensive code paths.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: configuration
- **need_visibility**: silent
- **introduced_by_this_change**: False
- **verdict**: degraded
