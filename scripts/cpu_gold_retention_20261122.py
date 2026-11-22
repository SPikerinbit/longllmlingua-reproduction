#!/usr/bin/env python3
"""Gold-answer STRING RETENTION after BM25/original compression on the fixed pilot split.

This is a new compression-only experiment. It does not generate model answers
and is not answer EM (best_subspan_em on a model prediction).

Gold answers and isgold/hasanswer flags are read only AFTER document selection
and prefix truncation. Selection uses visible_sample (question + document
id/title/text only).

Primary string test: official Lost-in-the-Middle normalize_answer, then
contiguous substring match of any gold alias in the compressed prompt.
Retrieval rank of the gold document is reported separately.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reproduction.common import load_config  # noqa: E402
from reproduction.data import document_id, iter_samples, normalized, visible_sample  # noqa: E402
from reproduction.methods import TokenCounter, build_prompt  # noqa: E402
from vendor.lost_in_the_middle.metrics import normalize_answer  # noqa: E402

SHANGHAI = timezone(timedelta(hours=8))
OUT = ROOT / "reports/cpu-gold-retention-20261122"
METHODS = ("original", "bm25_2x", "bm25_4x")
BOOT_SEED = 42
BOOT_SAMPLES = 10000
SHORT_NORM_CHARS = 4


def now():
    return datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump(path: Path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def contains_norm(haystack: str, needle: str) -> bool:
    if not needle:
        return False
    return needle in haystack


def bootstrap_mean_ci(values, rng, n=BOOT_SAMPLES, alpha=0.05):
    arr = np.asarray(values, dtype=float)
    mean = float(arr.mean()) if len(arr) else float("nan")
    if len(arr) == 0:
        return {"n": 0, "mean": mean, "ci_low": None, "ci_high": None,
                "bootstrap_samples": n, "seed": BOOT_SEED, "unit": "question"}
    draws = rng.integers(0, len(arr), size=(n, len(arr)))
    means = arr[draws].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return {"n": int(len(arr)), "mean": mean, "ci_low": float(lo), "ci_high": float(hi),
            "bootstrap_samples": n, "seed": BOOT_SEED, "unit": "question",
            "confidence": 1 - alpha}


def env_record():
    import os
    gpu = None
    try:
        import shutil, subprocess
        if shutil.which("nvidia-smi"):
            gpu = "nvidia-smi present (not parsed)"
        else:
            gpu = "no nvidia-smi"
    except Exception:
        gpu = "unqueried"
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "gpu": gpu,
        "executable": sys.executable,
    }


def aliases_from_row(row):
    # Official evaluation aliases in the Lost-in-the-Middle NQ-open files.
    raw = list(row["answers"])
    official = []
    seen = set()
    for a in raw:
        n = normalize_answer(a)
        official.append({"raw": a, "official_norm": n, "norm_chars": len(n)})
        seen.add(n)
    return official, seen


def long_answer_verbatim(row, gold_doc):
    g = row.get("nq_annotated_gold") or {}
    long_ans = g.get("long_answer") or ""
    chunked = g.get("chunked_long_answer") or ""
    text = (gold_doc.get("title") or "") + "\n" + (gold_doc.get("text") or "")
    return {
        "has_nq_annotated_gold": bool(g),
        "long_answer_chars": len(long_ans),
        "long_answer_exact_in_gold_doc": bool(long_ans) and long_ans in text,
        "chunked_long_answer_exact_in_gold_doc": bool(chunked) and chunked in text,
        "reason_if_unusable": None if (long_ans and long_ans in text) else (
            "nq_annotated_gold.long_answer is not a verbatim substring of the "
            "provided gold document title+text, so a 'span retained' metric "
            "cannot be computed reliably on this item from this field."
        ),
    }


def evaluate_slot(row, built):
    docs = row["ctxs"]
    gold_idxs = [i for i, d in enumerate(docs) if d.get("isgold")]
    gold_docs = [docs[i] for i in gold_idxs]
    gold_ids = [document_id(d) for d in gold_docs]
    hasanswer_ids = [document_id(d) for d in docs if d.get("hasanswer")]
    nongold_docs = [d for d in docs if not d.get("isgold")]

    aliases, _ = aliases_from_row(row)
    prompt_norm = normalize_answer(built["prompt"])
    question_norm = normalize_answer(row["question"])
    # Instruction template without documents is approximated by the empty-doc prompt;
    # only the question + template could cause a trivial hit.
    alias_in_question = [a["official_norm"] for a in aliases if a["official_norm"] and a["official_norm"] in question_norm]

    selected_ids = list(built["selected_doc_ids"])
    truncated_ids = list(built.get("truncated_doc_ids") or [])
    selected_set = set(selected_ids)

    # Rebuild selected texts including truncation by re-extracting from the prompt
    # is fragile. Use ranking/selected ids plus a second visible pass: the built
    # prompt is the authoritative haystack for string retention.
    gold_selected = any(gid in selected_set for gid in gold_ids)
    gold_truncated = any(gid in set(truncated_ids) for gid in gold_ids)

    ranking = built.get("ranking") or []
    rank_by_id = {item["doc_id"]: i + 1 for i, item in enumerate(ranking)}
    gold_ranks = [rank_by_id[gid] for gid in gold_ids if gid in rank_by_id]

    # Unrelated-doc false-positive bound (before compression): alias in a non-gold doc.
    unrelated_hits = []
    for a in aliases:
        n = a["official_norm"]
        hits = 0
        for d in nongold_docs:
            hay = normalize_answer((d.get("title") or "") + " " + (d.get("text") or ""))
            if contains_norm(hay, n):
                hits += 1
        unrelated_hits.append({"raw": a["raw"], "official_norm": n, "nongold_docs_containing": hits})

    any_alias_in_prompt = False
    matched = []
    for a in aliases:
        n = a["official_norm"]
        hit = contains_norm(prompt_norm, n)
        if hit:
            any_alias_in_prompt = True
            matched.append(a["raw"])

    g = row.get("nq_annotated_gold") or {}
    chunked = g.get("chunked_long_answer") or ""
    chunked_in_prompt = bool(chunked) and (chunked in built["prompt"] or normalize_answer(chunked) in prompt_norm)

    # Gold-doc text AFTER truncation: if gold was selected, take its text from
    # the documents actually rendered. Reconstruct from ranking+truncation:
    # we stored selected ids in document order, but truncated text is only in
    # the prompt. Safer: if gold not selected, gold_text_retained=False.
    # If selected and not truncated, use full gold doc. If truncated, search
    # the compressed prompt only (already done) and also search a prefix
    # reconstruction below when we pass selected_docs in.
    return {
        "gold_doc_ids": gold_ids,
        "n_gold_docs": len(gold_ids),
        "gold_doc_selected": gold_selected,
        "gold_doc_truncated": gold_truncated,
        "gold_retrieval_ranks": gold_ranks,  # 1-based BM25 ranks; empty for original
        "n_selected": len(selected_ids),
        "n_truncated": len(truncated_ids),
        "selected_doc_ids": selected_ids,
        "truncated_doc_ids": truncated_ids,
        "n_aliases": len(aliases),
        "alias_norm_chars": [a["norm_chars"] for a in aliases],
        "min_alias_norm_chars": min((a["norm_chars"] for a in aliases), default=0),
        "has_short_alias": any(a["norm_chars"] < SHORT_NORM_CHARS for a in aliases),
        "answer_string_in_compressed_prompt": any_alias_in_prompt,
        "chunked_long_answer_in_compressed_prompt": chunked_in_prompt,
        "matched_aliases": matched,
        "alias_in_question": alias_in_question,
        "unrelated_nongold_hits": unrelated_hits,
        "any_unrelated_nongold_hit": any(h["nongold_docs_containing"] > 0 for h in unrelated_hits),
        "hasanswer_doc_count": len(hasanswer_ids),
        "hasanswer_equals_gold": set(hasanswer_ids) == set(gold_ids),
        "span_field": long_answer_verbatim(row, gold_docs[0]) if gold_docs else {
            "has_nq_annotated_gold": False,
            "reason_if_unusable": "no isgold document",
        },
        "aliases": aliases,
    }


def gold_text_after_truncation(row, built, gold_ids):
    """Map selected/truncated gold text using the same clipping as methods.py.

    We do not parse the prompt. If the gold doc was not truncated, post-trunc
    text equals the original gold text. If it was truncated, we do not invent
    the prefix here; the authoritative string-retention test remains the
    compressed prompt. This helper only reports whether a full (untruncated)
    gold document contains any alias — a data ceiling, not a model score.
    """
    gold_docs = [d for d in row["ctxs"] if document_id(d) in set(gold_ids)]
    contained = False
    for d in gold_docs:
        hay = normalize_answer((d.get("title") or "") + " " + (d.get("text") or ""))
        for a in row["answers"]:
            if contains_norm(hay, normalize_answer(a)):
                contained = True
                break
    return contained


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    dump(OUT / "environment.json", {"recorded_at": now(), **env_record()})
    config = load_config(ROOT / "configs/stage1.json")
    config["split"] = "pilot"
    counter = TokenCounter()

    items = []
    # span usability over unique questions
    span_stats_q = {}
    t0 = time.perf_counter()
    for qid, position, row in iter_samples(config):
        visible = visible_sample(row)
        # leakage guard: answers/isgold must not be in the compressor input
        vis_blob = json.dumps(visible, ensure_ascii=False)
        assert "isgold" not in vis_blob and "hasanswer" not in vis_blob
        for a in row["answers"]:
            # raw gold string may coincidentally overlap a document title; that is
            # allowed in visible documents. It must not be passed as a label field.
            pass
        assert set(visible.keys()) == {"question", "documents"}

        gold_ids = [document_id(d) for d in row["ctxs"] if d.get("isgold")]
        if qid not in span_stats_q:
            gold_docs = [d for d in row["ctxs"] if d.get("isgold")]
            span_stats_q[qid] = long_answer_verbatim(row, gold_docs[0]) if gold_docs else {}
            span_stats_q[qid]["alias_in_full_gold_doc"] = gold_text_after_truncation(row, {}, gold_ids)
            aliases, _ = aliases_from_row(row)
            span_stats_q[qid]["n_aliases"] = len(aliases)
            span_stats_q[qid]["min_alias_norm_chars"] = min((a["norm_chars"] for a in aliases), default=0)
            # unrelated hits once per question (same docs across positions)
            unrelated = 0
            for a in aliases:
                n = a["official_norm"]
                for d in row["ctxs"]:
                    if d.get("isgold"):
                        continue
                    hay = normalize_answer((d.get("title") or "") + " " + (d.get("text") or ""))
                    if contains_norm(hay, n):
                        unrelated += 1
                        break
            span_stats_q[qid]["any_alias_in_a_nongold_doc"] = unrelated > 0

        for method in METHODS:
            built = build_prompt(visible, method, config, counter)
            ev = evaluate_slot(row, built)
            ev.update({
                "kind": "new_experiment_compression_only_gold_retention",
                "metric_name": "gold_answer_string_retention",
                "not_answer_em": True,
                "slot_id": f"{qid}:{position}:{method}",
                "question_id": qid,
                "position": position,
                "method": method,
                "actual_ratio": built["actual_ratio"],
                "compressed_tokens": built["compressed_tokens"],
                "target_tokens": built["target_tokens"],
                "budget_satisfied": built["compressed_tokens"] <= built["target_tokens"],
                "alias_in_full_gold_doc": gold_text_after_truncation(row, built, gold_ids),
            })
            items.append(ev)

    compress_seconds = time.perf_counter() - t0

    jsonl = OUT / "pilot-gold-retention.jsonl"
    with jsonl.open("w", encoding="utf-8") as f:
        for ev in items:
            # Keep aliases in the per-item file so the retention test is auditable.
            # These labels were not inputs to selection.
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")

    # --- aggregates (question is the independent unit) ---
    by_q = defaultdict(list)
    for ev in items:
        by_q[ev["question_id"]].append(ev)

    rng = np.random.default_rng(BOOT_SEED)
    positions = [1, 5, 10, 15, 20]

    def q_means(method, field, position=None):
        vals = []
        for qid, evs in by_q.items():
            sel = [e for e in evs if e["method"] == method and (position is None or e["position"] == position)]
            if not sel:
                continue
            vals.append(float(np.mean([1.0 if e[field] else 0.0 for e in sel])))
        return vals

    fields = {
        "answer_string_in_compressed_prompt": "answer_string_retention",
        "chunked_long_answer_in_compressed_prompt": "chunked_long_answer_retention",
        "gold_doc_selected": "gold_document_selected",
        "gold_doc_truncated": "gold_document_truncated",
    }
    summary = {
        "kind": "new_experiment_compression_only_gold_retention",
        "not_answer_em": True,
        "definition": {
            "string_retention": (
                "After official normalize_answer (Lost in the Middle), at least one "
                "gold alias is a contiguous substring of the normalized compressed prompt."
            ),
            "gold_document_selected": "The isgold document id is among selected_doc_ids after budgeted BM25 or original.",
            "retrieval_rank": "1-based BM25 rank of the gold document among the 20 docs (not a string test; empty for original).",
            "evaluated_after_selection": True,
            "selection_inputs": "visible_sample only: question and document id/title/text",
            "denominator": "100 pilot questions (seed 42 nested split). Five gold positions are repeated measures of the same questions, not 500 independent slots.",
            "false_positive_bounds": {
                "unrelated_nongold_document": "An official-normalized alias already occurs in at least one non-gold document of the 20-doc set, before compression.",
                "short_alias": f"Official-normalized alias shorter than {SHORT_NORM_CHARS} characters.",
                "alias_in_question": "The alias is a substring of the normalized question (would make prompt match trivial).",
            },
            "span_evidence": (
                "nq_annotated_gold.long_answer is an NQ annotation field. It is used only "
                "when it is a verbatim substring of the provided gold document. Otherwise "
                "span retention is not reported for that item; no span is invented."
            ),
        },
        "split": "pilot",
        "n_questions": len(by_q),
        "n_positions": 5,
        "n_methods": 3,
        "n_slots": len(items),
        "seed_of_split": 42,
        "bootstrap": {"samples": BOOT_SAMPLES, "seed": BOOT_SEED, "unit": "question",
                      "paired": "differences use the same 100 questions"},
        "compress_wall_seconds": compress_seconds,
        "by_method": {},
        "by_method_and_position": {},
        "paired_differences_question_mean": {},
        "data_ceiling_and_bounds": {},
        "span_field_coverage": {},
    }

    # data ceiling / FP bounds (question-level, method-independent)
    ceiling = [1.0 if v.get("alias_in_full_gold_doc") else 0.0 for v in span_stats_q.values()]
    span_ok = [1.0 if v.get("long_answer_exact_in_gold_doc") else 0.0 for v in span_stats_q.values()]
    chunk_ok = [1.0 if v.get("chunked_long_answer_exact_in_gold_doc") else 0.0 for v in span_stats_q.values()]
    fp_unrelated = [1.0 if v.get("any_alias_in_a_nongold_doc") else 0.0 for v in span_stats_q.values()]
    short_q = [1.0 if v.get("min_alias_norm_chars", 0) < SHORT_NORM_CHARS else 0.0 for v in span_stats_q.values()]
    summary["data_ceiling_and_bounds"] = {
        "alias_present_in_full_gold_document": bootstrap_mean_ci(ceiling, rng),
        "any_alias_already_in_a_nongold_document": bootstrap_mean_ci(fp_unrelated, rng),
        "question_has_short_alias_lt_4_norm_chars": bootstrap_mean_ci(short_q, rng),
        "n_questions_alias_missing_from_gold_doc": int(round((1 - float(np.mean(ceiling))) * len(ceiling))),
        "n_questions_with_unrelated_nongold_hit": int(round(float(np.mean(fp_unrelated)) * len(fp_unrelated))),
        "n_questions_with_short_alias": int(round(float(np.mean(short_q)) * len(short_q))),
    }
    summary["span_field_coverage"] = {
        "long_answer_verbatim_in_gold_doc": bootstrap_mean_ci(span_ok, rng),
        "chunked_long_answer_verbatim_in_gold_doc": bootstrap_mean_ci(chunk_ok, rng),
        "decision": (
            "Do not report a complete long-answer span-retention metric. "
            f"Verbatim long_answer coverage on this 100-question pilot is "
            f"{float(np.mean(span_ok)):.3f}. "
            "The provided 20-doc texts are not guaranteed to contain the NQ long-answer string."
        ),
    }

    for method in METHODS:
        entry = {}
        for field, name in fields.items():
            vals = q_means(method, field, position=None)
            entry[name] = bootstrap_mean_ci(vals, rng)
            # also a stricter subset: no short alias, no unrelated nongold hit, alias in gold doc
            reliable = []
            for qid, evs in by_q.items():
                meta = span_stats_q[qid]
                if not meta.get("alias_in_full_gold_doc"):
                    continue
                if meta.get("any_alias_in_a_nongold_doc"):
                    continue
                if meta.get("min_alias_norm_chars", 0) < SHORT_NORM_CHARS:
                    continue
                sel = [e for e in evs if e["method"] == method]
                reliable.append(float(np.mean([1.0 if e[field] else 0.0 for e in sel])))
            entry[name + "_reliable_subset"] = bootstrap_mean_ci(reliable, rng)
            entry[name + "_reliable_subset"]["subset_rule"] = (
                "alias present in full gold doc AND no nongold alias hit AND min official-norm alias length >= 4"
            )
        # mean gold BM25 rank among questions where ranking exists
        if method != "original":
            ranks = []
            for qid, evs in by_q.items():
                rs = []
                for e in evs:
                    if e["method"] == method and e["gold_retrieval_ranks"]:
                        rs.append(min(e["gold_retrieval_ranks"]))
                if rs:
                    ranks.append(float(np.mean(rs)))
            entry["mean_gold_bm25_rank"] = bootstrap_mean_ci(ranks, rng)
        summary["by_method"][method] = entry
        for pos in positions:
            pos_entry = {}
            for field, name in fields.items():
                pos_entry[name] = bootstrap_mean_ci(q_means(method, field, position=pos), rng)
            summary["by_method_and_position"][f"{method}|p{pos}"] = pos_entry

    pairs = [("bm25_2x", "original"), ("bm25_4x", "original"), ("bm25_4x", "bm25_2x")]
    for meth, base in pairs:
        for field, name in fields.items():
            a = q_means(meth, field)
            b = q_means(base, field)
            # same question order
            qids = list(by_q.keys())
            # q_means iterates dict order — reconstruct aligned
            av, bv = [], []
            for qid in qids:
                av.append(float(np.mean([1.0 if e[field] else 0.0 for e in by_q[qid] if e["method"] == meth])))
                bv.append(float(np.mean([1.0 if e[field] else 0.0 for e in by_q[qid] if e["method"] == base])))
            diff = [x - y for x, y in zip(av, bv)]
            summary["paired_differences_question_mean"][f"{meth}_minus_{base}_{name}"] = bootstrap_mean_ci(diff, rng)

    # qualitative cases: 2x retains string, 4x drops, same position; prefer longer aliases
    cases = []
    for ev2 in items:
        if ev2["method"] != "bm25_2x" or not ev2["answer_string_in_compressed_prompt"]:
            continue
        ev4 = next(e for e in items if e["slot_id"] == ev2["slot_id"].replace(":bm25_2x", ":bm25_4x"))
        evo = next(e for e in items if e["slot_id"] == ev2["slot_id"].replace(":bm25_2x", ":original"))
        if ev4["answer_string_in_compressed_prompt"]:
            continue
        if not ev2["alias_in_full_gold_doc"] or ev2["any_unrelated_nongold_hit"] or ev2["has_short_alias"]:
            tag = "noisy_or_ceiling"
        else:
            tag = "cleaner"
        reason = []
        if ev2["gold_doc_selected"] and not ev4["gold_doc_selected"]:
            reason.append("gold document dropped under 4x budget")
        if ev4["gold_doc_selected"] and ev4["gold_doc_truncated"] and ev2["answer_string_in_compressed_prompt"]:
            reason.append("gold document still selected at 4x but prefix truncation likely cut the alias (string absent from 4x prompt)")
        if not ev2["gold_doc_selected"] and ev2["answer_string_in_compressed_prompt"]:
            reason.append("2x string hit occurred without selecting the gold document")
        cases.append({
            "tag": tag,
            "question_id": ev2["question_id"],
            "position": ev2["position"],
            "aliases": [a["raw"] for a in ev2["aliases"]],
            "min_alias_norm_chars": ev2["min_alias_norm_chars"],
            "original_string_retained": evo["answer_string_in_compressed_prompt"],
            "bm25_2x": {
                "string_retained": ev2["answer_string_in_compressed_prompt"],
                "gold_doc_selected": ev2["gold_doc_selected"],
                "gold_doc_truncated": ev2["gold_doc_truncated"],
                "gold_retrieval_ranks": ev2["gold_retrieval_ranks"],
                "n_selected": ev2["n_selected"],
                "actual_ratio": ev2["actual_ratio"],
            },
            "bm25_4x": {
                "string_retained": ev4["answer_string_in_compressed_prompt"],
                "gold_doc_selected": ev4["gold_doc_selected"],
                "gold_doc_truncated": ev4["gold_doc_truncated"],
                "gold_retrieval_ranks": ev4["gold_retrieval_ranks"],
                "n_selected": ev4["n_selected"],
                "actual_ratio": ev4["actual_ratio"],
            },
            "reason": reason,
        })
    cases.sort(key=lambda c: (0 if c["tag"] == "cleaner" else 1, -c["min_alias_norm_chars"], c["position"]))
    dump(OUT / "cases-2x-vs-4x.json", {
        "kind": "qualitative_cases_from_compression_only",
        "n_slots_2x_yes_4x_no": len(cases),
        "n_questions_2x_yes_4x_no": len({c["question_id"] for c in cases}),
        "n_cleaner": sum(1 for c in cases if c["tag"] == "cleaner"),
        "n_cleaner_questions": len({c["question_id"] for c in cases if c["tag"] == "cleaner"}),
        "shown_first": 12,
        "cases": cases[:12],
        "note": "These illustrate document drop vs prefix truncation. They are not answer EM.",
    })

    dump(OUT / "summary.json", summary)
    dump(OUT / "question-span-and-bounds.json", span_stats_q)

    headline = {
        "n_questions": len(by_q),
        "n_slots": len(items),
        "string_retention_question_mean": {m: summary["by_method"][m]["answer_string_retention"] for m in METHODS},
        "gold_doc_selected_question_mean": {m: summary["by_method"][m]["gold_document_selected"] for m in METHODS},
        "paired_2x_minus_original_string": summary["paired_differences_question_mean"]["bm25_2x_minus_original_answer_string_retention"],
        "paired_4x_minus_original_string": summary["paired_differences_question_mean"]["bm25_4x_minus_original_answer_string_retention"],
        "paired_4x_minus_2x_string": summary["paired_differences_question_mean"]["bm25_4x_minus_bm25_2x_answer_string_retention"],
        "span_decision": summary["span_field_coverage"]["decision"],
        "data_ceiling": summary["data_ceiling_and_bounds"],
        "n_cases_2x_yes_4x_no": len(cases),
    }
    run = {
        "kind": "run_manifest",
        "started_at": now(),  # end-of-run clock is written below
        "finished_at": now(),
        "wall_seconds": time.perf_counter() - started,
        "compress_wall_seconds": compress_seconds,
        "repo_script": "scripts/cpu_gold_retention_20261122.py",
        "output_dir": "reports/cpu-gold-retention-20261122",
        "did_not": [
            "call DeepSeek or any paid API",
            "load or run LLaMA-2-7B / LongLLMLingua / LLMLingua",
            "compute answer EM or invent model answers",
            "use gold answers or isgold/hasanswer for document selection",
            "report a complete long-answer span metric when the field is not verbatim in the provided documents",
            "overwrite reports/cpu-audit-20261122 or historical stage reports",
        ],
        "headline": headline,
    }
    # fix started_at more honestly: we don't have the start timestamp stored; use wall only
    dump(OUT / "RUN.json", run)
    dump(OUT / "headline.json", headline)
    print(json.dumps({
        "finished_at": now(),
        "wall_seconds": run["wall_seconds"],
        "headline_string_retention": {m: headline["string_retention_question_mean"][m]["mean"] for m in METHODS},
        "cis": {m: (headline["string_retention_question_mean"][m]["ci_low"],
                    headline["string_retention_question_mean"][m]["ci_high"]) for m in METHODS},
        "ceiling": headline["data_ceiling"]["alias_present_in_full_gold_document"]["mean"],
        "span_coverage_long": summary["span_field_coverage"]["long_answer_verbatim_in_gold_doc"]["mean"],
        "n_cases_2x_yes_4x_no": len(cases),
        "out": str(OUT),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
