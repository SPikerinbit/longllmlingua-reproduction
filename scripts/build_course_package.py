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
DROP_SUFFIXES = {".pyc", ".pyo", ".gz", ".pt", ".bin", ".safetensors", ".gguf", ".ckpt"}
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


DROP_EXACT_NAMES = {
    "HELD-PENDING-FINAL.md",
    "NLP2026_G14_P15.zip",
}

def should_skip(path: Path) -> bool:
    rel_parts = path.parts
    for part in rel_parts:
        if part in DROP_DIR_NAMES:
            return True
    name = path.name
    if name in DROP_FILE_NAMES or name in DROP_EXACT_NAMES:
        return True
    if name.endswith(tuple(DROP_SUFFIXES)):
        return True
    if name.startswith("NLP2026_G14_P15") and name.endswith(".zip"):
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
    path.write_text(f"""# NLP2026 G14 P15 课程复现提交包

本压缩包按课程要求的根目录放置 `report.pdf`、`slides.pptx`、`slides.pdf`、`README.md`、`code/`、`configs/`、`results/`、`data/README.md`、`contributions.md`，并附带 `manifests/`、`docs/`、`evidence/`、`notes/`。

这是 2026-11-22（Asia/Shanghai）的完整课程提交包，不是「CPU 扩展版」。正式报告 15 页（正文 6、参考文献 1、附录 8）。演示稿为 9 页完整终稿。60 秒证据视频使用规范文件名 `evidence/core-evidence-60s.mp4`，字节为当日终稿成片，并已内嵌于 PPTX 第 9 页。

源提交：`{head}`。打包时间：{built_at}。本包由该提交对应的工作树打出，并包含与终稿演示稿、报告和视频一致的镜像。

## 交付文件与校验

- 正式报告 `report.pdf`：15 页，988,393 字节，SHA-256 `8b41374fd4965a64b0c50960d6a4fc64e01ebf4c16b09e25b8ae4ab6dd2dbd1c`。可编辑源在 `code/docs/presentation/report/`。
- 演示稿 `slides.pptx`：9 页 16:9，8,059,881 字节，SHA-256 `f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406`。第 8 页是 Mistral-7B CPU 单题压缩实测，第 9 页内嵌视频。
- 静态讲义 `slides.pdf`：9 页，587,322 字节，SHA-256 `1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88`。不含视频，播放请用 PPTX。
- 证据视频 `evidence/core-evidence-60s.mp4`：7,303,452 字节，SHA-256 `11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6`；60.000 秒，900 帧，1280×720，15 fps，H.264 Constrained Baseline 3.1，AAC-LC 44.1 kHz 立体声。PPTX 内嵌部件为 `ppt/media/media1.mp4`，哈希相同。过程片段与已核验压缩结果分开呈现；片尾为「预算达标之外，还要检查完整人名的保留。」镜头与事实说明见 `evidence/SHOT-MAP.md`、`evidence/FACTUAL-AUDIT.md`。

`code/` 下对演示稿、报告和视频有测试所需的字节一致镜像。不要把生成的 zip 再装进本包。

## 结果范围

- 历史 CUDA / NPU 主比较与消融沿用已保存聚合结果和官方 `best_subspan_em` 协议。阶段二/三/四完整原始缓存仍未找回，见 `results/cpu-audit-20261122/UNAVAILABLE-RAW-OUTPUTS.md`。
- 2026-11-22 CPU 离线：固定 pilot 上 BM25/原始提示的压缩预算、计时，以及选择完成后再测的金答案字符串保留（不是问答 EM）。记录在 `results/cpu-audit-20261122/` 与 `results/cpu-gold-retention-20261122/`。
- Mistral-7B-v0.1 Q4_K_M（TheBloke，CPU 2 线程）在固定首题、20 篇文档上按官方 LongLLMLingua 算法做压缩，并与同预算 BM25 对照。这不是 LLaMA-2-7B-Chat 原条件重跑，也没有读者问答或 EM。已核验产物在 `results/7b-final-validated/`；说明与便携检查入口在 `code/reproduction/mistral7b_cpu/`（`--help` / `--dry-run` 不加载模型）。

登记表上的其余成员姓名与本人确认仍未写入；此处不补写。

## 运行与测试

`code/` 是可运行根目录（`reproduction/common.py` 的 ROOT）。本包已把 `results/` 复制为 `code/reports/`。若解压后只保留了官方根目录的 `results/`，请先执行：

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

标记 `requires_prepared_data` 的测试需要先 `python -m reproduction prepare`。断言没有放宽；缺数据时不要把这部分失败说成测试写错。实际收集数量以 `notes/` 里的核验记录为准。

检查 7B 便携入口（不加载权重）：

```bash
cd code
python reproduction/mistral7b_cpu/portable/run_mistral7b_cpu.py --help
python reproduction/mistral7b_cpu/portable/run_mistral7b_cpu.py --dry-run
```

只重建已保存统计时，可在 `code/` 下运行 `python scripts/analyze_stage4.py`；不要改写科学结果 CSV。

## 播放核验（2026-11-22 15:10，Asia/Shanghai）

LibreOffice Impress 25.2.3.2 只读抽查：终稿 PPTX 哈希仍为 `f2a9bad7…`、8,059,881 字节；从第 8 页进入第 9 页后自动播放，可见 Mistral / Nobel、20 篇文档、约 12 倍速过程与结果结尾，约 60 秒结果帧保持，返回再进入会重新开始。这是抽查画面，不是连续逐帧基准。该次 GUI 未听验声音（截图工具）。成片本身的配音与字幕已在单独审片中核对为同步、可听、清晰。未经 Microsoft PowerPoint / Windows 实测。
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
    dest_resolved = dest_zip.resolve()
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(src.rglob("*")):
            if not path.is_file():
                continue
            if path.resolve() == dest_resolved or path.suffix.lower() == ".zip":
                continue
            zf.write(path, arcname=str(path.relative_to(src)))


def main() -> int:
    default_staging = Path("/workspace/g14-release-p15/staging-20261122-course-final")
    default_zip = Path("/workspace/g14-final-submission/NLP2026_G14_P15.zip")
    staging = Path(sys.argv[1]) if len(sys.argv) > 1 else default_staging
    dest_zip = Path(sys.argv[2]) if len(sys.argv) > 2 else default_zip
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    head = git_head()
    built_at = datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")

    # official root deliverables from current repo (final complete deck)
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
        "evidence/poster.png",
        "evidence/SHOT-MAP.md",
        "evidence/FACTUAL-AUDIT.md",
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
        "evidence/poster.png",
        "evidence/SHOT-MAP.md",
        "evidence/FACTUAL-AUDIT.md",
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
        f"HEAD={head}\nbuilt_at={built_at}\nkind=course-package\n"
        "branch=main\n"
        "slides_pptx_sha256=f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406\n"
        "slides_pdf_sha256=1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88\n"
        "report_pdf_sha256=8b41374fd4965a64b0c50960d6a4fc64e01ebf4c16b09e25b8ae4ab6dd2dbd1c\n"
        "video_sha256=11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6\n",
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
        "kind": "course_package",
        "built_at": built_at,
        "head": head,
        "staging": str(staging),
        "zip": str(dest_zip),
        "bytes": dest_zip.stat().st_size,
        "sha256": digest,
        "top_level": sorted(p.name for p in staging.iterdir()),
        "secret_scan_hits": hits,
    }
    (dest_zip.parent / (dest_zip.stem + ".manifest.json")).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
