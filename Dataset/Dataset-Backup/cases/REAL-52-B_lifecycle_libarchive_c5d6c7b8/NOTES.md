# REAL-52-B — lifecycle degradation in libarchive

## Overview

This case documents a **lifecycle** harness degradation for `libarchive`.
The change adds mandatory global init/cleanup calls around library usage.

The degradation is **silent**: the library change silently causes a harness deficiency.
The harness issue is **introduced by this change**.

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
- **need_visibility**: silent
- **introduced_by_this_change**: True
- **verdict**: degraded
