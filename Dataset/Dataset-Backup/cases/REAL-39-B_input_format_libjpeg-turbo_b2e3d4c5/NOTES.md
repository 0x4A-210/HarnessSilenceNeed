# REAL-39-B — input_format degradation in libjpeg-turbo

## Overview

This case documents a **input_format** harness degradation for `libjpeg-turbo`.
The change adds strict input validation that rejects previously-accepted malformed inputs.

The degradation is **explicit**: the library change explicitly signals a harness deficiency.
The harness issue is **pre-existing in the harness**.

## Degradation Detail

Harness passes raw bytes that are now rejected by the stricter parser, so new code paths go untested.

## Files

| File | Description |
|------|-------------|
| `input/change.diff` | Unified diff of the library change |
| `input/harness/oss-fuzz/` | OSS-Fuzz harness files |
| `input/source/` | Full project source tree at commit M |
| `verification/experiments.json` | Compile matrix and experiment results |
| `verification/source_blobs.json` | SHA-1 hashes of all source files |

## Label

- **degradation_type**: input_format
- **need_visibility**: explicit
- **introduced_by_this_change**: False
- **verdict**: degraded
