#!/usr/bin/env python3
"""CPU-only audit and expansion on 2026-11-22 (Asia/Shanghai).

This script does not call a paid API, load LLaMA weights, or invent answers.
It distinguishes three kinds of output:
  - retrieved history: already published records reread here
  - recomputed metrics: official scorer or aggregations applied to saved answers/scores
  - new experiment: BM25/original prompt compression on the fixed split (no EM)

Gold labels are used only for official rescoring of already saved model answers.
Compression uses visible_sample fields only (question + document id/title/text).
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reproduction import common, data, evaluation, methods

SHANGHAI = timezone(timedelta(hours=8))
OUT = ROOT / "reports/cpu-audit-20261122"
POSITIONS = (1, 5, 10, 15, 20)
METHODS = ("original", "bm25_2x", "bm25_4x")
RATIO = {"original": 1, "bm25_2x": 2, "bm25_4x": 4}


def now():
    return datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_json(path: Path, value):
    common.atomic_json(path, value)


def dump_env():
    mem = {}
    try:
        txt = Path("/proc/meminfo").read_text()
        for line in txt.splitlines()[:5]:
            k, v = line.split(":")
            mem[k] = v.strip()
    except Exception:
        mem = {"error": "unavailable"}
    return {
        "recorded_at": now(),
        "timezone": "Asia/Shanghai",
        "hostname": platform.node(),
        "python": sys.version,
        "platform": platform.platform(),
        "logical_cpus": os.cpu_count(),
        "meminfo": mem,
        "nvidia_smi": "not found on this machine",
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "llama_weight_paths_checked": {
            "/cache/models/llama-2-7b-chat": Path("/cache/models/llama-2-7b-chat").exists(),
            "/workspace/g14-local-main/cache": Path("/workspace/g14-local-main/cache").exists()
            and any(Path("/workspace/g14-local-main/cache").iterdir()),
        },
        "git_head": (ROOT / ".git/HEAD").read_text().strip() if (ROOT / ".git/HEAD").exists() else None,
    }


def load_gold():
    """Authoritative gold from the pinned NQ-open files; not used for compression."""
    gold = {}
    questions = {}
    for position in POSITIONS:
        path = data.raw_path(position)
        with __import__("gzip").open(path, "rt", encoding="utf-8") as handle:
            for line in handle:
                item = json.loads(line)
                qid = data.question_id(item)
                gold[qid] = list(item["answers"])
                questions[qid] = item["question"]
    return gold, questions


def official_and_boundary_rescore(predictions, gold):
    """Recomputed metrics on saved answers only. Diagnostic variants are not official EM."""
    rows = []
    mismatches = []
    variant_deltas = defaultdict(int)
    for pred in predictions:
        qid = pred["question_id"]
        answers = gold[qid]
        official = evaluation.score(pred["answer"], answers)
        first = pred["answer"].split("\n")[0].strip()
        variants = {
            "official_first_line": official,
            "full_text_as_span": __import__("importlib").util.spec_from_file_location(
                "upstream_nq_metrics", ROOT / "vendor/lost_in_the_middle/metrics.py"
            ),
        }
        # Load scorer once outside would be better; do direct module use:
        rows.append(None)  # placeholder, filled below
        # actually handle in loop body after module load
        _ = variants
        stored = pred["score"]
        if official != stored:
            mismatches.append({"slot_id": pred["slot_id"], "stored": stored, "official": official})
    # redo cleanly
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "upstream_nq_metrics", ROOT / "vendor/lost_in_the_middle/metrics.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def span_em(text, answers):
        return module.best_subspan_em(text, answers)

    rows = []
    mismatches = []
    for pred in predictions:
        answers = gold[pred["question_id"]]
        raw = pred["answer"]
        official = evaluation.score(raw, answers)
        first = raw.split("\n")[0].strip()
        variants = {
            "official_first_line": official,
            "full_text": span_em(raw.strip(), answers),
            "first_two_lines": span_em(" ".join(raw.splitlines()[:2]).strip(), answers),
            "stripped_markdown_first_line": span_em(
                first.replace("**", "").replace("*", "").strip(), answers
            ),
        }
        if official != pred["score"]:
            mismatches.append({"slot_id": pred["slot_id"], "stored": pred["score"], "official": official})
        rec = {
            "slot_id": pred["slot_id"],
            "question_id": pred["question_id"],
            "position": pred["position"],
            "method": pred["method"],
            "stored_score": pred["score"],
            "variants": variants,
        }
        for name, val in variants.items():
            if name != "official_first_line" and val != official:
                variant_deltas[name] += 1
        rows.append(rec)

    # official EM by method (recomputed)
    by = defaultdict(list)
    for pred, rec in zip(predictions, rows):
        by[pred["method"]].append(rec["variants"]["official_first_line"])
    official_em = {m: (sum(v) / len(v) if v else None) for m, v in by.items()}
    stored_em = defaultdict(list)
    for pred in predictions:
        stored_em[pred["method"]].append(pred["score"])
    stored_em = {m: sum(v) / len(v) for m, v in stored_em.items()}
    return {
        "kind": "recomputed_metrics_on_saved_answers",
        "n": len(predictions),
        "official_rescore_mismatches_vs_stored": len(mismatches),
        "mismatches": mismatches,
        "official_em_by_method": official_em,
        "stored_em_by_method": stored_em,
        "variant_disagreements_with_official": dict(variant_deltas),
        "note": (
            "official_first_line is the course metric (first line, best_subspan_em). "
            "Other variants are diagnostic only and do not replace official EM."
        ),
        "slot_rows_sha256": None,
    }, rows


def compress_split(split, config, counter, repeats_smoke=3):
    """New CPU experiment: compression only, no answers, no EM."""
    samples = []
    for qid, position, row in data.iter_samples({**config, "split": split}):
        samples.append((qid, position, data.visible_sample(row)))
    # safety: visible sample must not carry gold
    leaked = []
    for qid, position, sample in samples[:5]:
        blob = json.dumps(sample)
        for bad in ("hasanswer", "isgold", "answers"):
            if bad in sample or bad in blob and '"answers"' in blob:
                if bad in json.dumps(sample):
                    leaked.append(bad)
    # tighter check
    leaked = []
    for qid, position, sample in samples:
        if set(sample) - {"question", "documents"}:
            leaked.append((qid, position, sorted(sample)))
        for doc in sample["documents"]:
            if set(doc) - {"id", "title", "text"}:
                leaked.append((qid, position, "doc", sorted(doc)))
        if leaked:
            break

    records = []
    t0 = time.perf_counter()
    for qid, position, sample in samples:
        for method in METHODS:
            t1 = time.perf_counter()
            built = methods.build_prompt(sample, method, config, counter)
            elapsed = time.perf_counter() - t1
            target_ratio = RATIO[method]
            budget_ok = built["compressed_tokens"] <= built["target_tokens"]
            retention = 1.0 if built["origin_tokens"] == 0 else built["compressed_tokens"] / built["origin_tokens"]
            records.append({
                "slot_id": f"{qid}:{position}:{method}",
                "question_id": qid,
                "position": position,
                "method": method,
                "origin_tokens": built["origin_tokens"],
                "compressed_tokens": built["compressed_tokens"],
                "target_tokens": built["target_tokens"],
                "actual_ratio": built["actual_ratio"],
                "target_ratio": target_ratio,
                "budget_satisfied": budget_ok,
                "retention": retention,
                "n_selected": len(built["selected_doc_ids"]),
                "n_truncated": len(built["truncated_doc_ids"]),
                "seconds": elapsed,
                "kind": "new_experiment_compression_only",
            })
    total = time.perf_counter() - t0

    timings = []
    if split == "smoke" and repeats_smoke > 1:
        for r in range(repeats_smoke):
            t1 = time.perf_counter()
            for qid, position, sample in samples:
                for method in METHODS:
                    methods.build_prompt(sample, method, config, counter)
            timings.append(time.perf_counter() - t1)

    def agg(rows):
        out = []
        grouped = defaultdict(list)
        for row in rows:
            grouped[(row["method"], row["position"])].append(row)
        for method in METHODS:
            allm = [row for row in rows if row["method"] == method]
            out.append({
                "method": method,
                "n": len(allm),
                "mean_actual_ratio": sum(r["actual_ratio"] for r in allm) / len(allm),
                "mean_retention": sum(r["retention"] for r in allm) / len(allm),
                "budget_satisfied": sum(r["budget_satisfied"] for r in allm),
                "budget_misses": sum(not r["budget_satisfied"] for r in allm),
                "mean_seconds": sum(r["seconds"] for r in allm) / len(allm),
                "p50_seconds": statistics.median(r["seconds"] for r in allm),
                "by_position": {
                    str(pos): {
                        "n": len(grouped[(method, pos)]),
                        "mean_actual_ratio": sum(r["actual_ratio"] for r in grouped[(method, pos)]) / len(grouped[(method, pos)]),
                        "budget_misses": sum(not r["budget_satisfied"] for r in grouped[(method, pos)]),
                    }
                    for pos in POSITIONS
                },
            })
        return out

    return {
        "kind": "new_experiment_compression_only",
        "split": split,
        "n_question_positions": len(samples),
        "n_slots": len(records),
        "methods": list(METHODS),
        "positions": list(POSITIONS),
        "seed_of_split": 42,
        "bm25": config["bm25"],
        "visible_field_leaks": leaked,
        "wall_seconds_one_pass": total,
        "smoke_repeat_wall_seconds": timings,
        "summary": agg(records),
        "records": records,
    }


def compare_smoke_to_history(new_records, predictions):
    hist = {p["slot_id"]: p for p in predictions}
    diffs = []
    matched = 0
    missing = 0
    for row in new_records:
        old = hist.get(row["slot_id"])
        if not old:
            missing += 1
            continue
        matched += 1
        if (old["origin_tokens"] != row["origin_tokens"]
                or old["compressed_tokens"] != row["compressed_tokens"]
                or abs(old["actual_ratio"] - row["actual_ratio"]) > 1e-12):
            diffs.append({
                "slot_id": row["slot_id"],
                "historical": {
                    "origin_tokens": old["origin_tokens"],
                    "compressed_tokens": old["compressed_tokens"],
                    "actual_ratio": old["actual_ratio"],
                },
                "recomputed_now": {
                    "origin_tokens": row["origin_tokens"],
                    "compressed_tokens": row["compressed_tokens"],
                    "actual_ratio": row["actual_ratio"],
                },
            })
    return {
        "kind": "recomputed_compression_vs_historical_stage1",
        "matched": matched,
        "missing_in_history": missing,
        "token_or_ratio_diffs": len(diffs),
        "diffs": diffs[:50],
        "note": "Compares CPU rebuild of prompts/token counts to stage-one saved predictions; no new answers.",
    }


def analyze_published_metrics():
    """Retrieved history + aggregates from saved stage-3/4 files. No new EM."""
    stage3_sum = common.read_json(ROOT / "reports/stage3-main/summary.json")
    stage3_stats = common.read_json(ROOT / "reports/stage3-main/stats.json")
    stage4_cov = common.read_json(ROOT / "reports/stage4-ablation-efficiency/coverage.json")
    rows = common.read_jsonl(ROOT / "reports/stage4-ablation-efficiency/inputs/metrics.jsonl")
    recovery = defaultdict(lambda: {"same": 0, "improved": 0, "worsened": 0, "n": 0})
    budget = defaultdict(lambda: {"ok": 0, "miss": 0})
    for row in rows:
        if row.get("source") != "ablation":
            continue
        rec = recovery[row["method"]]
        rec["n"] += 1
        b, a = row.get("score_before_recovery"), row.get("score_after_recovery")
        if b is None or a is None:
            continue
        if a == b:
            rec["same"] += 1
        elif a > b:
            rec["improved"] += 1
        else:
            rec["worsened"] += 1
        if row.get("budget_satisfied"):
            budget[row["method"]]["ok"] += 1
        else:
            budget[row["method"]]["miss"] += 1
    comparisons = []
    for row in stage3_stats["comparisons"]:
        comparisons.append({
            "method": row["method"],
            "baseline": row["baseline"],
            "mean_delta": row["mean"],
            "ci_low": row["ci_low"],
            "ci_high": row["ci_high"],
            "ci_crosses_zero": row["ci_low"] <= 0 <= row["ci_high"],
            "note": "CI crossing zero is not evidence of equivalence.",
        })
    budget3 = []
    for row in stage3_sum["methods"]:
        misses = round((1 - row["budget_satisfied_rate"]) * row["success"])
        budget3.append({
            "method": row["method"],
            "success": row["success"],
            "mean_em_published": row["mean_em"],
            "mean_actual_ratio": row["mean_actual_ratio"],
            "budget_satisfied_rate": row["budget_satisfied_rate"],
            "approx_budget_misses": misses,
        })
    return {
        "kind": "retrieved_history_plus_aggregates",
        "stage3_run_id": common.read_json(ROOT / "reports/stage3-main/run.json")["run_id"],
        "stage3_device_recorded": common.read_json(ROOT / "reports/stage3-main/run.json")["compressor"]["device"],
        "stage3_model_path_recorded": common.read_json(ROOT / "reports/stage3-main/run.json")["compressor"]["model_path"],
        "stage3_budget_and_em": budget3,
        "stage3_paired_ci": comparisons,
        "stage3_longllmlingua_4x_budget_misses_18_of_500": any(
            r["method"] == "longllmlingua_4x" and r["approx_budget_misses"] == 18 for r in budget3
        ),
        "stage4_coverage": stage4_cov,
        "stage4_ablation_recovery_from_saved_scores": recovery,
        "stage4_ablation_budget": budget,
        "hypothesis_reading": {
            "main_comparison_cuda_pilot100": (
                "LongLLMLingua 2x EM 83.2% vs original 84.6%; paired 95% CI for the "
                "difference crosses 0, so this does not establish a significant drop "
                "or statistical equivalence. It is better than same-ratio BM25 and LLMLingua."
            ),
            "longllmlingua_4x_budget": "18/500 slots missed the hard budget; not a strict equal-budget comparison.",
            "ablation_npu": (
                "Removing coarse-grained question awareness drops EM from 82.6% to 45.0% "
                "with CI excluding 0. Several other component CIs cross 0; that is not equivalence."
            ),
            "not_a_full_llm_reproduction_on_this_cpu_host": (
                "This machine has no LLaMA-2-7B weights and no GPU/NPU. "
                "CPU work here cannot newly run LongLLMLingua or LLMLingua compression."
            ),
        },
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    started = now()
    t0 = time.perf_counter()
    env = dump_env()
    write_json(OUT / "environment.json", env)

    predictions = [json.loads(l) for l in
                   (ROOT / "reports/stage1-acceptance/predictions.jsonl").read_text().splitlines() if l.strip()]
    gold, questions = load_gold()
    # only smoke ids appear in stage1 predictions
    needed = {p["question_id"] for p in predictions}
    missing_gold = sorted(needed - set(gold))
    if missing_gold:
        raise SystemExit(f"missing gold for {len(missing_gold)} question ids")

    rescore_summary, rescore_rows = official_and_boundary_rescore(predictions, gold)
    path_rows = OUT / "stage1-rescore-slots.jsonl"
    with path_rows.open("w", encoding="utf-8") as handle:
        for row in rescore_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    rescore_summary["slot_rows_sha256"] = sha256_file(path_rows)
    write_json(OUT / "stage1-official-rescore.json", rescore_summary)

    config = common.load_config(ROOT / "configs/stage1.json")
    counter = methods.TokenCounter()

    smoke = compress_split("smoke", config, counter, repeats_smoke=3)
    smoke_records = smoke.pop("records")
    smoke_path = OUT / "smoke-bm25-compression.jsonl"
    with smoke_path.open("w", encoding="utf-8") as handle:
        for row in smoke_records:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    smoke["records_sha256"] = sha256_file(smoke_path)
    write_json(OUT / "smoke-bm25-compression-summary.json", smoke)
    write_json(OUT / "smoke-vs-stage1-history.json", compare_smoke_to_history(smoke_records, predictions))

    pilot = compress_split("pilot", config, counter, repeats_smoke=0)
    pilot_records = pilot.pop("records")
    pilot_path = OUT / "pilot-bm25-compression.jsonl"
    with pilot_path.open("w", encoding="utf-8") as handle:
        for row in pilot_records:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    pilot["records_sha256"] = sha256_file(pilot_path)
    write_json(OUT / "pilot-bm25-compression-summary.json", pilot)

    published = analyze_published_metrics()
    write_json(OUT / "published-history-aggregates.json", published)

    elapsed = time.perf_counter() - t0
    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
             for p in sorted(OUT.iterdir()) if p.is_file()}
    summary = {
        "kind": "run_manifest",
        "started_at": started,
        "finished_at": now(),
        "wall_seconds": elapsed,
        "repo_script": "scripts/cpu_audit_20261122.py",
        "output_dir": str(OUT.relative_to(ROOT)),
        "did_not": [
            "call DeepSeek or any paid API",
            "load or run LLaMA-2-7B / LongLLMLingua / LLMLingua",
            "compute new EM without saved or newly generated answers",
            "overwrite historical reports/stage*-* files",
        ],
        "outputs": files,
        "headline": {
            "official_rescore_mismatches": rescore_summary["official_rescore_mismatches_vs_stored"],
            "official_em": rescore_summary["official_em_by_method"],
            "smoke_token_diffs_vs_history": None,
            "pilot_slots": pilot["n_slots"],
            "pilot_budget_misses": {r["method"]: r["budget_misses"] for r in pilot["summary"]},
        },
    }
    # fill smoke diffs after file exists
    vs = common.read_json(OUT / "smoke-vs-stage1-history.json")
    summary["headline"]["smoke_token_diffs_vs_history"] = vs["token_or_ratio_diffs"]
    write_json(OUT / "RUN.json", summary)
    # hashes including RUN.json rewritten once
    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
             for p in sorted(OUT.iterdir()) if p.is_file()}
    summary["outputs"] = files
    write_json(OUT / "RUN.json", summary)
    print(json.dumps({
        "finished_at": summary["finished_at"],
        "wall_seconds": summary["wall_seconds"],
        "headline": summary["headline"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    # json import used late
    import json
    main()
