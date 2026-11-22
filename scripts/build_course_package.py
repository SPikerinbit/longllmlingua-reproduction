#!/usr/bin/env python3
"""Build a local course zip from the working tree.

This is not a GitHub Release step. The official root layout is preserved.
Presentation, evidence, and a copy of results are also placed under code/
so ROOT-relative tests can run without the published-zip path gaps.

Excludes: .git, venvs, caches, secrets, NQ gz, tokenizer.json, midterm PDF,
model weights. Does not mutate slides.pptx bytes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SHANGHAI = timezone(timedelta(hours=8))
DROP_DIR_NAMES = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".scratch",
    ".mypy_cache", ".ruff_cache", "midterm",
}
DROP_FILE_NAMES = {".env", "tokenizer.json"}
DROP_SUFFIXES = {".pyc", ".pyo", ".gz", ".pt", ".bin", ".safetensors"}
SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
    ).strip()


def should_skip(path: Path) -> bool:
    rel_parts = path.parts
    for part in rel_parts:
        if part in DROP_DIR_NAMES:
            return True
    name = path.name
    if name in DROP_FILE_NAMES or name.endswith(tuple(DROP_SUFFIXES)):
        return True
    if name.startswith(".env") and name != ".env.example":
        return True
    return False


def copy_tree(src: Path, dst: Path, *, only_names: set[str] | None = None) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        root_p = Path(root)
        dirs[:] = [d for d in dirs if d not in DROP_DIR_NAMES]
        rel_root = root_p.relative_to(src)
        for name in files:
            if only_names is not None and name not in only_names and str(rel_root / name) not in only_names:
                # only_names matches either basename or relative path
                if name not in only_names and str(rel_root / name).replace("\\", "/") not in only_names:
                    continue
            src_f = root_p / name
            if should_skip(src_f):
                continue
            dest_f = dst / rel_root / name
            dest_f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_f, dest_f)
            dest_f.chmod(dest_f.stat().st_mode | stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    dst.chmod(dst.stat().st_mode | stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)


def write_package_readme(path: Path, head: str, built_at: str) -> None:
    path.write_text(f"""# NLP2026 G14 P15 课程复现提交包（本地 2026-11-22 审计版）

本压缩包按课程要求的根目录放置 `report.pdf`、`slides.pptx`、`slides.pdf`、`README.md`、`code/`、`configs/`、`results/`、`data/README.md`、`contributions.md`，并附带 `manifests/`、`docs/`、`evidence/`、`notes/`。

这是 2026-11-22（Asia/Shanghai）在仓库工作树上打的**本地精简包**，用于正式根目录交付、写入 CPU 离线审计与金答案保留结果，并只保留现行测试需要的演示稿/证据镜像。它**还没有**推送到 GitHub，也**不是**对已发布 Release 的替换。未装入旧版演示稿、页渲染图、旁路离线视频和重复的第三份 pptx。当前 `slides.pptx` / `slides.pdf` 仍是仓库里的 v10 轻量版字节，官方根与 `code/docs/presentation/final/` 应为同一组字节；若随后用用户微编辑的新稿替换，必须同时替换所有镜像，且在父进程给出新哈希前不要改测试钉。

源提交 HEAD：`{head}`，并包含当时尚未提交的审计脚本、测试标记和说明文件。打包时间：{built_at}。

## 运行与测试

`code/` 是可运行根目录（`reproduction/common.py` 的 ROOT）。本包已把 `results/` 复制为 `code/reports/`，并把演示稿、报告与 `evidence/core-evidence-60s.mp4` 放在 `code/` 下对应路径，这样不需要再手动找文件。若你只解压后只保留了官方根目录的 `results/`，请先执行：

```bash
cp -a results code/reports
```

不附带 Natural Questions 的五个 jsonl.gz 和 tokenizer（许可核验见 `data/README.md`）。先跑不依赖这些文件的测试：

```bash
cd code
python -m pip install -r requirements.txt
python scripts/verify_submission.py
# 或：python -m pytest -m "not requires_prepared_data"
```

标记 `requires_prepared_data` 的测试需要先 `python -m reproduction prepare`。断言没有放宽；缺数据时不要把这部分失败说成测试写错。本机构造此包时，仓库工作树（已有数据）记录为：74 passed / 5 deselected（不含数据前置），以及 79 passed（完整套件）。干净解压、无 NQ 的结果以本包 `notes/` 里的核验文件为准。

## 2026-11-22 CPU 离线审计

见 `results/cpu-audit-20261122/`。阶段一 300 条已保存回答的官方重评分与入库分数一致。smoke 上 BM25/原始提示的 token 与入库记录 0 差异。pilot 100 题五位置新跑了 1500 个压缩槽（预算全部满足），**没有新的模型回答，因此没有新的 EM**。本机没有 LLaMA-2-7B 权重和 GPU，不能重跑 LongLLMLingua。完整原始输出仍未找回，见该目录 `UNAVAILABLE-RAW-OUTPUTS.md`。

## 不要把本包说成已发布材料

已发布 Release 仍以 GitHub 上当时上传的哈希为准。本包仅供本组整合演示稿后提交。
""", encoding="utf-8")


def scan_secrets(root: Path) -> list[str]:
    hits = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf", ".pptx", ".mp4", ".docx", ".webp"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f"{path.relative_to(root)} matched {pat.pattern[:20]}...")
                break
        # empty key assignment is fine; a filled DEEPSEEK key is not
        if re.search(r"DEEPSEEK_API_KEY=\s*\S+", text) and ".env.example" not in str(path):
            # ignore comments
            for line in text.splitlines():
                if line.strip().startswith("#"):
                    continue
                if re.match(r"\s*DEEPSEEK_API_KEY=\s*\S+", line) and not line.strip().endswith("="):
                    hits.append(f"{path.relative_to(root)} has non-empty DEEPSEEK_API_KEY assignment")
    return hits


def zip_dir(src: Path, dest_zip: Path) -> None:
    if dest_zip.exists():
        dest_zip.unlink()
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(src.rglob("*")):
            if path.is_file():
                zf.write(path, arcname=str(path.relative_to(src)))


def main() -> int:
    default_staging = Path("/workspace/g14-release-p15/staging-20261122-slim")
    default_zip = Path("/workspace/g14-release-p15/NLP2026_G14_P15-20261122-slim-local.zip")
    staging = Path(sys.argv[1]) if len(sys.argv) > 1 else default_staging
    dest_zip = Path(sys.argv[2]) if len(sys.argv) > 2 else default_zip
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    head = git_head()
    built_at = datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")

    # official root deliverables from current repo (v10 unless later replaced in tree)
    copy_file(REPO / "docs/presentation/final/slides.pptx", staging / "slides.pptx")
    copy_file(REPO / "docs/presentation/final/slides.pdf", staging / "slides.pdf")
    copy_file(REPO / "docs/presentation/report/report.pdf", staging / "report.pdf")
    copy_file(REPO / "contributions.md", staging / "contributions.md")
    copy_file(REPO / "data/README.md", staging / "data/README.md")

    # code runtime root
    code = staging / "code"
    for name in ("reproduction", "scripts", "vendor", "tests"):
        copy_tree(REPO / name, code / name)
    for name in ("requirements.txt", "requirements-lock.txt", "requirements-cloud.txt",
                 "requirements-stage2.txt", "pytest.ini", ".env.example"):
        src = REPO / name
        if src.is_file():
            copy_file(src, code / name)
    copy_tree(REPO / "configs", code / "configs")
    copy_tree(REPO / "manifests", code / "manifests")
    # Slim docs: experiment notes at code/docs, plus only presentation files
    # that current tests resolve under ROOT. Do not ship preview renders,
    # historical v6-v10 decks, paper PDF copies, or a third official pptx.
    for rel in (
        "docs/experiments.md",
        "docs/stage1-implementation.md",
        "docs/stage2-implementation.md",
        "docs/stage2-parameter-map.md",
        "docs/presentation/final/slides.pptx",
        "docs/presentation/final/slides.pdf",
        "docs/presentation/slides/G14-LongLLMLingua-template.pptx",
        "docs/presentation/04-speaker-map.md",
        "docs/presentation/02-score-evidence.md",
        "docs/presentation/report-draft.md",
        "docs/presentation/members/member3/task.md",
        "docs/presentation/report/report.pdf",
        "docs/presentation/report/report.docx",
        "docs/presentation/report/report.md",
        "docs/presentation/report/SOURCES.md",
        "docs/presentation/report/pdfinfo.txt",
    ):
        src = REPO / rel
        if src.is_file():
            copy_file(src, code / rel)
    for rel in (
        "evidence/core-evidence-60s.mp4",
        "evidence/core-evidence-60s.srt",
        "evidence/core-evidence-SHA256SUMS.txt",
        "evidence/core-evidence-verify.json",
        "evidence/README.md",
    ):
        src = REPO / rel
        if src.is_file():
            copy_file(src, code / rel)
    (code / "data").mkdir(parents=True, exist_ok=True)
    copy_file(REPO / "data/README.md", code / "data/README.md")

    # official mirrors at zip root: experiment docs only, current evidence only
    copy_tree(REPO / "configs", staging / "configs")
    copy_tree(REPO / "manifests", staging / "manifests")
    for rel in (
        "docs/experiments.md",
        "docs/stage1-implementation.md",
        "docs/stage2-implementation.md",
        "docs/stage2-parameter-map.md",
    ):
        src = REPO / rel
        if src.is_file():
            copy_file(src, staging / rel)
    for rel in (
        "evidence/core-evidence-60s.mp4",
        "evidence/core-evidence-60s.srt",
        "evidence/core-evidence-SHA256SUMS.txt",
        "evidence/core-evidence-verify.json",
        "evidence/README.md",
    ):
        src = REPO / rel
        if src.is_file():
            copy_file(src, staging / rel)

    # results: reports minus midterm
    copy_tree(REPO / "reports", staging / "results")
    # runnable copy so tests find ROOT/reports
    copy_tree(staging / "results", code / "reports")

    notes = staging / "notes"
    notes.mkdir(parents=True)
    (notes / "SOURCE-COMMIT.txt").write_text(
        f"HEAD={head}\nbuilt_at={built_at}\nkind=local-unpublished-working-tree-package\n"
        "includes_uncommitted_cpu_audit_and_packaging_fixes=true\n"
        "slides=v10-from-repo-docs/presentation/final pending deck-worker consolidation\n",
        encoding="utf-8",
    )
    write_package_readme(staging / "README.md", head, built_at)
    copy_file(staging / "README.md", notes / "README.md")

    hits = scan_secrets(staging)
    if hits:
        (notes / "SECRET-SCAN-HITS.txt").write_text("\n".join(hits) + "\n", encoding="utf-8")
        raise SystemExit("secret scan hits:\n" + "\n".join(hits))
    (notes / "SECRET-SCAN.txt").write_text(
        "No credential-like literals matched the packer's conservative patterns "
        "(sk-, ghp_, github_pat_, AKIA, filled DEEPSEEK_API_KEY). "
        "Tokenizer special-token lines and .env.example empty keys are not treated as secrets.\n",
        encoding="utf-8",
    )

    # CONTENTS-SHA256 last, exclude itself
    lines = []
    for path in sorted(staging.rglob("*")):
        if path.is_file() and path.name != "CONTENTS-SHA256.txt":
            rel = path.relative_to(staging).as_posix()
            lines.append(f"{sha256(path)}  {rel}\n")
    (staging / "CONTENTS-SHA256.txt").write_text("".join(lines), encoding="utf-8")

    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    zip_dir(staging, dest_zip)
    digest = sha256(dest_zip)
    (dest_zip.parent / (dest_zip.name + ".sha256")).write_text(f"{digest}  {dest_zip.name}\n", encoding="utf-8")
    manifest = {
        "kind": "local_unpublished_course_zip",
        "built_at": built_at,
        "head": head,
        "staging": str(staging),
        "zip": str(dest_zip),
        "bytes": dest_zip.stat().st_size,
        "sha256": digest,
        "top_level": sorted(p.name for p in staging.iterdir()),
        "secret_scan_hits": hits,
    }
    (dest_zip.parent / "NLP2026_G14_P15-20261122-local-audit.manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
