# REAL-43-B — api degradation in libevent

## Overview

This case documents a **api** harness degradation for `libevent`.
The change changes the function signature to require an additional flags parameter.

The degradation is **explicit**: the library change explicitly signals a harness deficiency.
The harness issue is **pre-existing in the harness**.

## Degradation Detail

Harness calls the old api signature without the new flags parameter, causing compile failure or wrong behavior.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: api
- **need_visibility**: explicit
- **introduced_by_this_change**: False
- **verdict**: degraded
