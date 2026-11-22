#!/usr/bin/env python3
"""Portable path/config wrapper for the validated Mistral-7B-v0.1 Q4_K_M CPU compression.

This file is NOT a byte-identical copy of run_pilot_v3.py. The originals live in
../original-proof/ and must stay unmodified. They hard-code directory layout
(sibling GGUF, sibling final-validated, absolute NQ gzip, and an immediate
model-run.lock plus model load in run_pilot_v3.py). Running those originals as
the course entrypoint is not portable and can load a model or write into a
results directory.

This wrapper only checks layout, environment, and hashes. --help and --dry-run
never import llama_cpp, never open the original model-run.lock, and never load
a GGUF. Do not pass --run in a session that must not start a new model job.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROOF = ROOT / "original-proof"
REPO = ROOT.parents[1]
DEFAULT_ARTIFACTS = REPO / "reports/7b-final-validated"

WORKFLOW = {
    "run_pilot_v3.py": "d22d4eebba0ee254e62935ddf29d20d52ae35943b314eea8d83fc8a782e3ba2d",
    "gguf_adapter_v3.py": "c37a902922af224b94c1634132fa9380ed6e5af15294b03a9443b9f7bfab9067",
    "replay_recorded_nll_v3.py": "4625c0e95cb5ed264db50bd91dbdbaf442e32302eb44df373f6591b4447a6d3e",
    "analyze_pilot_v3.py": "d0757ef3693cd0d5bb88c1808f65adfab9744542045bf6a09710300d9461ef57",
}
OFFICIAL = {
    "pinned/llmlingua/prompt_compressor.py": "814e02e8dfaf33c2cd91d3990c0ecd9c42c1cb11ca57b665730bcf8fb2e4a2a4",
    "pinned/llmlingua/utils.py": "6f3c1d7bb349413de5d5e8474380df7bd82aa4fd6d50766da9596495ca2d62bc",
}
TOKENIZER = ("mistral-tokenizer-from-gguf.model", "0860d72fa3a673cad8405045ae8fe0de2b2f41c23a1cf261152035bdcb7d3f8c")
GGUF_SHA = "ce6253d2e91adea0c35924b38411b0434fa18fcb90c52980ce68187dbcbbe40c"
GGUF_URL = "https://huggingface.co/TheBloke/Mistral-7B-v0.1-GGUF/resolve/d4ae605152c8de0d6570cf624c083fa57dd0d551/mistral-7b-v0.1.Q4_K_M.gguf"
GGUF_BYTES = 4368438912
PINNED_COMMIT = "5a4c78ae18ab17a98cf997e8259354e546081d64"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_file(path: Path, expected: str | None, errors: list[str], *, label: str) -> None:
    if not path.is_file():
        errors.append(f"missing {label}: {path}")
        return
    if expected:
        got = sha256(path)
        if got != expected:
            errors.append(f"hash mismatch {label}: {path} got {got} expected {expected}")


def gguf_path() -> Path | None:
    raw = os.environ.get("MISTRAL7B_GGUF")
    if raw:
        return Path(raw).expanduser()
    return None


def dry_run(args) -> int:
    errors: list[str] = []
    notes: list[str] = []
    for name, expected in {**WORKFLOW, **OFFICIAL}.items():
        check_file(PROOF / name, expected, errors, label=name)
    check_file(PROOF / TOKENIZER[0], TOKENIZER[1], errors, label="tokenizer")
    artifacts = Path(args.artifacts).resolve() if args.artifacts else DEFAULT_ARTIFACTS
    manifest = artifacts / "artifact-sha256.json"
    if not manifest.is_file():
        errors.append(
            f"missing validated artifacts at {artifacts}. "
            "Expected reports/7b-final-validated/artifact-sha256.json"
        )
    else:
        expected_art = json.loads(manifest.read_text())
        if len(expected_art) != 32:
            errors.append(f"artifact-sha256.json has {len(expected_art)} entries, expected 32")
        for name, expected in expected_art.items():
            check_file(artifacts / name, expected, errors, label=f"artifact {name}")
        notes.append(f"validated artifacts: {artifacts} ({len(expected_art)} files checked)")

    nq_gz = Path(os.environ.get(
        "MISTRAL7B_NQ_GZ",
        str(REPO / "data/raw/nq-open-20_total_documents_gold_at_0.jsonl.gz"),
    ))
    if nq_gz.is_file():
        notes.append(f"NQ gzip present at {nq_gz}")
    else:
        notes.append(
            f"NQ gzip not present at {nq_gz}. A real rerun of the original script needs "
            "`python -m reproduction prepare` or MISTRAL7B_NQ_GZ. The already extracted "
            "first record is in the validated artifacts as nq-input.json."
        )

    model = Path(args.gguf).expanduser() if args.gguf else gguf_path()
    if model is None:
        notes.append(
            "GGUF not provided. Set MISTRAL7B_GGUF or pass --gguf to the public Apache "
            f"Mistral-7B-v0.1 Q4_K_M file ({GGUF_BYTES} bytes, sha256 {GGUF_SHA}, {GGUF_URL}). "
            "The course pack does not include weights. This check did not search for or load a model."
        )
    elif not model.is_file():
        errors.append(
            f"GGUF path not found: {model}. Expected the pinned TheBloke "
            f"mistral-7b-v0.1.Q4_K_M.gguf ({GGUF_BYTES} bytes, sha256 {GGUF_SHA}). "
            "No model was loaded."
        )
    else:
        size = model.stat().st_size
        if size != GGUF_BYTES:
            errors.append(
                f"GGUF size is {size}, expected {GGUF_BYTES} for the pinned revision. "
                "No model was loaded; hash was not computed in dry-run unless --hash-gguf."
            )
        else:
            notes.append(f"GGUF path exists and has the expected size: {model}")
            if args.hash_gguf:
                got = sha256(model)
                if got != GGUF_SHA:
                    errors.append(f"GGUF sha256 {got} != {GGUF_SHA}. No model was loaded.")
                else:
                    notes.append("GGUF sha256 matches the pinned file. Still not loaded.")
            else:
                notes.append("size matches; sha256 not computed (pass --hash-gguf). Still not loaded.")

    print("dry-run: official algorithm commit", PINNED_COMMIT)
    print("dry-run: original scripts remain unmodified under", PROOF)
    print("dry-run: this wrapper does not change get_ppl / official compressor code")
    for line in notes:
        print("note:", line)
    if errors:
        print("dry-run: PATH/HASH ERRORS", len(errors), file=sys.stderr)
        for e in errors:
            print("error:", e, file=sys.stderr)
        return 2
    print("dry-run: layout and hashes OK; no model loaded; no lock acquired")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check or (separately, later) run the portable Mistral 7B CPU compression layout. "
                    "--help and --dry-run never load a model."
    )
    parser.add_argument("--dry-run", action="store_true", help="Verify scripts, artifacts, and optional GGUF path; do not load a model.")
    parser.add_argument("--gguf", type=str, default=None, help="Path to pinned GGUF (or set MISTRAL7B_GGUF). Not loaded in dry-run.")
    parser.add_argument("--artifacts", type=str, default=None, help="Path to the 32-file final-validated copy.")
    parser.add_argument("--hash-gguf", action="store_true", help="Also sha256-hash a provided GGUF in dry-run (still no load).")
    parser.add_argument("--run", action="store_true", help="Refused here: a live model run is not started by this wrapper in the course pack.")
    args = parser.parse_args()
    if args.run:
        print(
            "Refusing --run. The original proof script loads a GGUF immediately and takes a lock. "
            "A new model job is out of scope for this entrypoint. Use --dry-run to check paths. "
            "If you later rerun, keep official algorithm files unmodified, set MISTRAL7B_GGUF, "
            "write outputs to a new dated directory, and never overwrite reports/7b-final-validated/.",
            file=sys.stderr,
        )
        return 3
    # default action is dry-run so an accidental execution does not load a model
    return dry_run(args)


if __name__ == "__main__":
    raise SystemExit(main())
