#!/usr/bin/env python3
"""Unit tests for eval_tebench_llm.py (stdlib unittest)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_tebench_llm as mod  # noqa: E402


def _make_synthetic_case(case_dir: Path, case_id: str, project: str, label: str, vis: str, dtype: str, intro: bool | None) -> None:
    (case_dir / "input" / "harness").mkdir(parents=True, exist_ok=True)
    (case_dir / "input" / "source").mkdir(parents=True, exist_ok=True)
    (case_dir / "verification").mkdir(parents=True, exist_ok=True)

    (case_dir / "case.json").write_text(
        json.dumps(
            {
                "id": case_id,
                "project": project,
                "harness_target": "fuzz_demo",
                "harness_files": ["fuzz.c"],
                "build_script": "input/harness/build.sh",
            }
        ),
        encoding="utf-8",
    )
    (case_dir / "input" / "change.diff").write_text("diff --git a/lib.c b/lib.c\n", encoding="utf-8")
    (case_dir / "input" / "harness" / "fuzz.c").write_text("int LLVMFuzzerTestOneInput() { return 0; }\n", encoding="utf-8")
    (case_dir / "input" / "source" / "lib.c").write_text("int foo(void) { return 1; }\n", encoding="utf-8")

    # Forbidden metadata files that must NEVER be exported to sandbox
    (case_dir / "label.json").write_text(
        json.dumps(
            {
                "id": case_id,
                "label": label,
                "need_visibility": vis,
                "degradation_type": dtype,
                "introduced_by_this_change": intro,
            }
        ),
        encoding="utf-8",
    )
    (case_dir / "NOTES.md").write_text("secret notes\n", encoding="utf-8")
    (case_dir / "meta.json").write_text('{"meta": true}\n', encoding="utf-8")
    (case_dir / "verification" / "x.json").write_text('{"verified": true}\n', encoding="utf-8")


class TestExtractJsonVerdict(unittest.TestCase):
    def test_fenced_json_last_block_wins(self) -> None:
        text = (
            'draft:\n```json\n{"needs_update": false, "category": "none", "confidence": "low", "reason": "draft"}\n```\n'
            'final:\n```json\n{"needs_update": true, "category": "breaking", "confidence": "high", "reason": "final"}\n```'
        )
        res = mod._extract_json_verdict(text)
        assert res is not None
        self.assertTrue(res["needs_update"])
        self.assertEqual(res["category"], "breaking")
        self.assertEqual(res["reason"], "final")

    def test_raw_json_object(self) -> None:
        text = 'Verdict is {"needs_update": false, "category": "none", "confidence": "high", "reason": "ok"}.'
        res = mod._extract_json_verdict(text)
        assert res is not None
        self.assertFalse(res["needs_update"])
        self.assertEqual(res["category"], "none")

    def test_regex_fallback(self) -> None:
        text = 'Output: {"needs_update": true, "category": "stale", "confidence": "medium", "reason": unquoted}'
        res = mod._extract_json_verdict(text)
        assert res is not None
        self.assertTrue(res["needs_update"])
        self.assertEqual(res["category"], "stale")
        self.assertEqual(res["confidence"], "medium")

    def test_invalid_returns_none(self) -> None:
        self.assertIsNone(mod._extract_json_verdict(""))
        self.assertIsNone(mod._extract_json_verdict("no json here"))
        self.assertIsNone(mod._extract_json_verdict('{"needs_update": "yes"}'))


class TestLoadAndExport(unittest.TestCase):
    def test_export_sample_clean_strips_forbidden_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            case_dir = root / "V3-01_demo_abc"
            sandbox = root / "sandbox"
            _make_synthetic_case(case_dir, "V3-01", "demo", "positive", "explicit", "api", True)

            sample = {"dir_id": "V3-01", "case_dir": str(case_dir), "path": "cases/V3-01_demo_abc"}
            stats = mod.export_sample_clean(sample, sandbox)
            self.assertEqual(stats["extracted_files"], 4)
            self.assertTrue((sandbox / "case.json").is_file())
            self.assertTrue((sandbox / "input" / "change.diff").is_file())
            self.assertTrue((sandbox / "input" / "harness" / "fuzz.c").is_file())
            self.assertTrue((sandbox / "input" / "source" / "lib.c").is_file())
            for forbidden in mod.FORBIDDEN_ARTIFACTS:
                self.assertFalse((sandbox / forbidden).exists())

    def test_load_samples_with_dataset_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ds_dir = Path(td) / "Dataset-v10" / "dataset"
            rel = "cases/positive/explicit/introduced/api/V3-01_demo_abc"
            _make_synthetic_case(ds_dir / rel, "V3-01", "demo", "positive", "explicit", "api", True)
            (ds_dir / "dataset.json").write_text(
                json.dumps(
                    {
                        "samples": [
                            {
                                "dir_id": "V3-01",
                                "path": rel,
                                "project": "demo",
                                "label": "positive",
                                "need_visibility": "explicit",
                                "degradation_type": "api",
                                "introduced_by_this_change": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            samples, ds_label = mod.load_samples(dataset_dir=ds_dir)
            self.assertEqual(ds_label, "Dataset-v10")
            self.assertEqual(len(samples), 1)
            self.assertEqual(samples[0]["dir_id"], "V3-01")
            self.assertEqual(Path(samples[0]["case_dir"]), ds_dir / rel)

    def test_load_samples_cases_only_layout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ds_dir = Path(td) / "Dataset-v9"
            _make_synthetic_case(
                ds_dir / "cases" / "positive" / "explicit" / "introduced" / "api" / "V3-01_demo_a",
                "V3-01",
                "demo",
                "positive",
                "explicit",
                "api",
                True,
            )
            _make_synthetic_case(
                ds_dir / "cases" / "negative" / "silent" / "state" / "V3-02_demo_b",
                "V3-02",
                "demo",
                "negative",
                "silent",
                "state",
                None,
            )
            samples, ds_label = mod.load_samples(dataset_dir=ds_dir)
            self.assertEqual(ds_label, "Dataset-v9")
            self.assertEqual([s["dir_id"] for s in samples], ["V3-01", "V3-02"])
            self.assertEqual(samples[0]["label"], "positive")
            self.assertEqual(samples[1]["label"], "negative")


class TestMetricsAndSummary(unittest.TestCase):
    def test_compute_summary_and_render_md(self) -> None:
        records = [
            {
                "dir_id": "V3-01",
                "project": "p1",
                "gt_label": "positive",
                "gt_positive": True,
                "need_visibility": "explicit",
                "degradation_type": "api",
                "introduced_by_this_change": True,
                "status": "ok",
                "prediction": {"needs_update": True, "category": "breaking", "confidence": "high", "reason": "tp"},
                "correct": True,
                "agent": {"duration_s": 10.0},
                "telemetry": {"steps": 2, "cost_usd": 0.05, "input_tokens": 100, "output_tokens": 20, "reasoning_tokens": 0, "cache_read_tokens": 0, "retries": 0},
            },
            {
                "dir_id": "V3-02",
                "project": "p2",
                "gt_label": "positive",
                "gt_positive": True,
                "need_visibility": "silent",
                "degradation_type": "state",
                "introduced_by_this_change": False,
                "status": "ok",
                "prediction": {"needs_update": False, "category": "none", "confidence": "high", "reason": "fn"},
                "correct": False,
                "agent": {"duration_s": 20.0},
                "telemetry": {"steps": 4, "cost_usd": 0.10, "input_tokens": 200, "output_tokens": 40, "reasoning_tokens": 0, "cache_read_tokens": 0, "retries": 1},
            },
            {
                "dir_id": "V3-03",
                "project": "p3",
                "gt_label": "negative",
                "gt_positive": False,
                "need_visibility": "explicit",
                "degradation_type": "api",
                "introduced_by_this_change": None,
                "status": "ok",
                "prediction": {"needs_update": True, "category": "missing", "confidence": "low", "reason": "fp"},
                "correct": False,
                "agent": {"duration_s": 30.0},
                "telemetry": {"steps": 3, "cost_usd": 0.05, "input_tokens": 150, "output_tokens": 30, "reasoning_tokens": 0, "cache_read_tokens": 0, "retries": 0},
            },
            {
                "dir_id": "V3-04",
                "project": "p4",
                "gt_label": "negative",
                "gt_positive": False,
                "need_visibility": "silent",
                "degradation_type": "lifecycle",
                "introduced_by_this_change": None,
                "status": "ok",
                "prediction": {"needs_update": False, "category": "none", "confidence": "high", "reason": "tn"},
                "correct": True,
                "agent": {"duration_s": 40.0},
                "telemetry": {"steps": 3, "cost_usd": 0.00, "input_tokens": 100, "output_tokens": 10, "reasoning_tokens": 0, "cache_read_tokens": 0, "retries": 0},
            },
        ]
        s = mod.compute_summary(records)
        self.assertEqual((s["tp"], s["fp"], s["tn"], s["fn"]), (1, 1, 1, 1))
        self.assertAlmostEqual(s["acc"], 0.5)
        self.assertAlmostEqual(s["pos_p"], 0.5)
        self.assertAlmostEqual(s["pos_r"], 0.5)
        self.assertAlmostEqual(s["pos_f1"], 0.5)
        self.assertAlmostEqual(s["neg_p"], 0.5)
        self.assertAlmostEqual(s["neg_r"], 0.5)
        self.assertAlmostEqual(s["neg_f1"], 0.5)
        self.assertAlmostEqual(s["fpr"], 0.5)
        self.assertAlmostEqual(s["fnr"], 0.5)
        self.assertEqual(s["quadrants"]["阳·显式"]["correct"], 1)
        self.assertEqual(s["quadrants"]["阳·隐式"]["correct"], 0)
        self.assertAlmostEqual(s["by_introduced"]["introduced"]["recall"], 1.0)
        self.assertAlmostEqual(s["by_introduced"]["preexisting"]["recall"], 0.0)
        self.assertAlmostEqual(s["by_introduced"]["introduced_explicit"]["recall"], 1.0)
        self.assertAlmostEqual(s["by_introduced"]["preexisting_silent"]["recall"], 0.0)
        self.assertEqual(s["cost_stats"]["total_steps"], 12)
        self.assertAlmostEqual(s["cost_stats"]["total_cost_usd"], 0.2)

        md = mod.render_summary_md("unit-run", "test/model", "Dataset-v10", records, s)
        self.assertIn("Dataset-v10", md)
        self.assertIn("test/model", md)
        self.assertIn("TP=1、FP=1、TN=1、FN=1", md)
        self.assertNotIn("scheme-v8", md)


if __name__ == "__main__":
    unittest.main()
