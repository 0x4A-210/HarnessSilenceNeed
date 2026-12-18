# REAL-41-B — input_format degradation in libwebp

## Overview

This case documents a **input_format** harness degradation for `libwebp`.
The change adds strict input validation that rejects previously-accepted malformed inputs.

The degradation is **silent**: the library change silently causes a harness deficiency.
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
- **need_visibility**: silent
- **introduced_by_this_change**: False
- **verdict**: degraded
