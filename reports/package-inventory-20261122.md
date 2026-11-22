# 课程包体积对照（2026-11-22，Asia/Shanghai）

比较对象：已发布 zip 约 14,952,723 字节（sha256 `71f978c186d6911a0ddb1d8795134ab26be0a8d86c18dff53e9200c9ac58b9e6`）；本地未发布审计包 `/workspace/g14-release-p15/NLP2026_G14_P15-20261122-local-audit.zip` 71,737,607 字节（sha256 `dc74cda2b972f90e92080291220f40eb12cf127b19003eafbcf756ea9a8b90ad`）。未压缩工作区合计约 91.9 MB。本说明只解释体积，不放宽测试断言。

## 71.7 MB 从哪里来

未压缩树中，≥100 KB 且重复拷贝的文件额外占用约 48.4 MB。最大的重复是：

| 文件 | 单份字节 | 份数 | 路径 |
| --- | ---: | ---: | --- |
| 当前 slides.pptx（v10） | 7,687,902 | 3 | 官方根、`docs/presentation/final/`、`code/docs/presentation/final/` |
| core-evidence-60s.mp4 | 6,954,031 | 2 | `evidence/` 与 `code/evidence/` |
| stage4 metrics.jsonl | 5,612,631 | 2 | `results/` 与 `code/reports/`（测试需要 ROOT/reports） |
| 论文 PDF LongLLMLingua.pdf | 2,530,020 | 2 | 报告 sources，**测试不引用** |
| slides.pdf | 973,217 | 3 | 与 pptx 同样三处 |
| local-offline-evidence.mp4 | 1,915,107 | 2 | 更早的离线演示，**不是当前 60 秒证据，测试不引用** |
| report.pdf | 834,658 | 3 | 官方根与两份 docs 树 |
| 旁白 mp3 / 旧海报 / 页渲染 jpg / 模板预览 / 成员预览 / v10-gui webp | 合计可观 | 各 2 | 工程过程文件，**正式提交与现行测试都不需要整套带走** |

另外还带了模板骨架、报告 docx、历史 SHA/MANIFEST（v6/v7/v10）等。三份 pptx 加两份旧视频再加论文 PDF 和整页渲染，就会从「两份 pptx + 两份当前 mp4 ≈ 29 MB」膨胀到 71 MB 量级。

## 哪些是正式提交或现行测试真正需要的

官方根目录需要各一份：`report.pdf`、`slides.pptx`、`slides.pdf`、`README.md`、`contributions.md`、`data/README.md`、`code/`、`configs/`、`results/`、`manifests/`，并应保留当前证据和实验说明。

`code/` 是运行 ROOT。在**不改测试钉死哈希、不断言放宽**的前提下，下列路径必须能在 `code/` 下找到（这是偏脆的测试路径，但是现有断言，不是可以删掉的「多余文件」）：

- `docs/presentation/final/slides.pptx` 与 `slides.pdf`（与官方根字节相同）
- `docs/presentation/slides/G14-LongLLMLingua-template.pptx`
- `docs/presentation/04-speaker-map.md`、`02-score-evidence.md`、`report-draft.md`、`members/member3/task.md`
- `docs/presentation/report/report.pdf`、`report.docx`、`report.md`、`SOURCES.md`、`pdfinfo.txt`
- `evidence/core-evidence-60s.mp4`
- `reports/` 下阶段一补充、阶段二 verification、阶段三 `run.json`、阶段四 inputs 等（见 tests 引用）

因此：官方根一份 pptx/pdf/mp4，加上 `code/` 下测试需要的镜像，就是「两份 pptx、两份当前 mp4」。`results/` 与 `code/reports/` 再各一份，是为了解压后直接跑测试，不必先手工复制；也可以只在根上放 `results/`，由 `scripts/verify_submission.py` 复制后再测。不要为了缩小而跳过失败或改断言。

## 精简包不再装入的内容

- 第三份（zip 根 `docs/presentation/final/`）演示稿副本
- 旧的 `local-offline-evidence.mp4` 及其海报
- `core-evidence-narration.mp3`（测试不读；旁白已在当前 mp4 音轨里，需要时仍在仓库）
- 幻灯片/报告页渲染 jpg、模板预览、成员预览图、v10-gui 截图
- 报告 sources 里的论文 PDF 与重复的 stage1 predictions 副本（仓库与正式报告仍保留来源说明）
- 历史 v6/v7 演示稿清单与过程审计目录（仓库历史不删，只是不打进课程 zip）

精简后的本地未发布包见 `/workspace/g14-release-p15/NLP2026_G14_P15-20261122-slim-local.zip`。根目录演示稿在父进程提供已完成新稿并给出哈希之前，仍使用仓库里现有 v10 字节作占位；测试钉死哈希未改。用户微编辑的附件 pptx（7,921,528 字节，sha256 `746a283d6314469df05afc81068d07a50efbecc5bb2b397ff79dfcc4a120d6ce`）**不是** v10，也尚未替换正式镜像或测试钉。

## 精简后的本地包（已打好，未发布）

`/workspace/g14-release-p15/NLP2026_G14_P15-20261122-slim-local.zip`：36,302,565 字节，sha256 `439a4acb7f91268582028a412438dd831d824e57838da2e05468f1c1c076785b`，打于 2026-11-22 10:20:33 Asia/Shanghai。工作区 `/workspace/g14-release-p15/staging-20261122-slim`。内含两份当前 `slides.pptx`（官方根与 `code/docs/presentation/final/`）、一份测试所需的模板 pptx（约 134 KB，不是旧版正式稿）、两份当前 60 秒 mp4、两份 `slides.pdf` 与报告 PDF（官方根与测试路径）。无第三份正式稿、无旧离线 mp4、无 NQ。仍大于已发布的 14.9 MB，是因为现行测试需要 `code/` 下的演示稿/证据/报告镜像，且 `results/` 与 `code/reports/` 各有一份；这不是又装回了 v6–v10 工程拷贝。
