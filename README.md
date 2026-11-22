# LongLLMLingua 长上下文提示压缩复现

本项目复现论文 [LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression](https://arxiv.org/abs/2310.06839v2) 中的问题感知提示压缩方法，在 NaturalQuestions 20 文档问答上比较回答质量、答案位置敏感性与压缩开销。

四个阶段的数据与基线、压缩适配、主比较、消融与效率实验现已整合为一套工程。**固定 100 题主比较与消融、独立效率矩阵均已完成并通过离线核验；阶段四产物已通过 PR 合并至 main。** 本项目使用 DeepSeek 问答 API 替代论文的历史 GPT 模型，属于方法级复现，不声称复现论文绝对数值。

## 中期报告与阅读指引

**[查看 G14 小组中期报告 PDF](reports/midterm/G14-LongLLMLingua中期报告.pdf)**

报告对应课程“自然语言处理项目实践”，包含论文原理与本组设置差异、四位成员的工作、主比较、消融与效率结果、代表性真实输出及失败案例，以及局限与未来工作。点击上方链接可在 GitHub 预览，也可在文件页面下载 PDF。

- **了解项目整体**：先阅读中期报告，再查看下方的实验设计与结果概览。
- **核对结果与来源**：参阅[实验说明](docs/experiments.md)、[主比较结果](reports/stage3-main/summary.json)、[消融结果](reports/stage4-ablation-efficiency/RESULTS.md)和[效率表](reports/stage4-ablation-efficiency/efficiency.csv)。主比较与消融采用固定 100 题、五位置，CUDA 与 NPU 的来源分别登记。
- **重建统计和图表**：按下方“本地重建结果”执行，无需模型权重或新增 API 调用。

## 实验设计与完成情况

- 数据：每题 20 篇文档，答案文档位于第 1、5、10、15、20 位；五位置按稳定问题 ID 对齐。
- 比较方法：原始提示、BM25、LLMLingua、LongLLMLingua；压缩方法分别采用 2x/4x 完整提示预算，主比较关闭文档重排序。
- 压缩模型：LLaMA-2-7B-Chat；问答配置为 `deepseek-flash`、非思考、temperature=0、最大输出 512 token。
- 指标：固定上游的首行 `best_subspan_em`；实际压缩比为原始完整提示 token 数除以压缩后完整提示 token 数。
- 抽样：seed=42，20/100/500 题清单嵌套且固定。考虑课程预算，主比较与消融采用已经固定的 **pilot 100 题**；保留 `split=pilot` 标签，500 题清单仅用于扩展。

| 阶段 | 负责内容 | 已有证据 | 结果入口 |
| --- | --- | --- | --- |
| 成员一 | 数据、模板、API 缓存、评分、原始提示与 BM25 | smoke 20 题五位置，300/300 槽成功 | [阶段一验收](reports/stage1-acceptance/REPORT.md) |
| 成员二 | LLMLingua/LongLLMLingua 适配、机制开关与恢复 | smoke 20 题五位置，400/400 槽成功，保留 4 条预算超标 | [阶段二验收](reports/stage2-smoke/REPORT.md)、[参数映射](docs/stage2-parameter-map.md) |
| 成员三 | 批量调度、断点续跑、主比较与配对统计 | pilot 100 题五位置七组合，3500/3500 槽成功 | [主比较结果](reports/stage3-main/summary.json)、[覆盖率](reports/stage3-main/coverage.json) |
| 成员四 | 910B 执行、单机制消融、重排序、恢复及效率分析 | 消融 3500/3500、独立效率 1200/1200 槽成功 | [消融结果](reports/stage4-ablation-efficiency/RESULTS.md)、[效率表](reports/stage4-ablation-efficiency/efficiency.csv) |

这里的槽位是“问题 × 位置 × 方法”记录数，不等于独立问题数或新增 API 调用数。恢复消融复用同一原始回答，不重复调用 API。

## 主比较结果

以下是成员三在 CUDA 环境得到的固定 100 题结果，每种组合各 500 个问题位置样本。

| 方法 | 平均 EM（%） | 平均实际压缩比 |
| --- | ---: | ---: |
| 原始提示 | 84.6 | 1.00x |
| BM25 2x | 72.4 | 2.00x |
| BM25 4x | 55.8 | 4.01x |
| LLMLingua 2x | 46.8 | 2.04x |
| LLMLingua 4x | 35.6 | 4.17x |
| LongLLMLingua 2x | 83.2 | 2.08x |
| LongLLMLingua 4x | 79.0 | 4.09x |

LongLLMLingua 在本组设置下优于相同比值的两种压缩基线，准确率仍低于原始提示。2x 相对原始提示的差值为 -1.4 个百分点，问题级配对 bootstrap 95% 区间为 [-6.2, 3.0]。LongLLMLingua 4x 有 18/500 条未达到硬预算，原记录与实际比值均保留，不能将其视为严格等预算比较。完整配对统计见 [stats.json](reports/stage3-main/stats.json)。

![五位置主比较](reports/stage3-main/positions.png)

## 消融与效率

成员四在 Ascend 910B4 上对相同 100 题运行完整 LongLLMLingua 2x 同机参照与五个变体，并离线移除恢复。完整方法 EM 为 **82.6%**；移除粗粒度问题感知后为 **45.0%**，移除动态预算后为 **78.0%**。细粒度、restrict、重排序的差值区间均跨 0；移除恢复为 83.2%，保留恢复产生的负面案例。

![同机消融](reports/stage4-ablation-efficiency/figures/ablation.png)

效率采用同机独立 smoke 20 题五位置、12 组合，1200 条均为成功且未命中本地问答/压缩缓存的测量。模型加载和两次压缩预热在逐槽计时之前；另统一剔除每方法首个样本，最终每方法使用相同的 **99 个问题位置样本**，报告 p50/p95 与峰值 HBM。

完整 LongLLMLingua 2x 的端到端 p50/p95 约为 **6.45/7.49 秒**，原始提示为 **1.12/1.54 秒**，完整方法的 allocated HBM 峰值约为 16.43 GB。压缩减少输入 token，但在本次服务与负载下未带来端到端延迟优势。API 网络与服务端缓存会影响测量，阶段中位数之和也不等于端到端中位数。

![效率阶段耗时](reports/stage4-ablation-efficiency/figures/efficiency.png)

CUDA 主比较与 NPU 消融分开保留来源，不拼接不同硬件的耗时；旧 HTTP 402 中断效率运行未进入最终表。运行来源、环境、验证口径和限制见 [实验说明](docs/experiments.md)。

## 阶段一补充审计与 Cursor 问答关卡

`reports/stage1-supplement/offline-audit.json` 用已提交的 300 条 DeepSeek 预测和校验过的公开 NQ 文件做了离线复核：五位置隔离失败 0，预算违规 0，首行 `best_subspan_em` 重评分不一致 0。官方 EM 仍是 92.0 / 87.0 / 64.0。诊断计数不替换这个指标。

`reports/cursor_dialogue/` 是单独的问答设置。本环境不能提供无工具、无仓库、固定采样的受控会话，所以没有 Cursor 回答，也不能把它和 DeepSeek 的延迟或 EM 放在一起比。压缩模型仍不可用，对话不能代替 LLMLingua。这些补充都是离线核对和材料汇编，没有新的推理或 API 调用。

正式报告是 `docs/presentation/report/report.pdf`（15 页：正文 6、参考文献 1、附录 8；SHA-256 `8b41374fd4965a64b0c50960d6a4fc64e01ebf4c16b09e25b8ae4ab6dd2dbd1c`），可编辑源是同目录的 `report.docx`、`report.md` 和 `SOURCES.md`。当前演示稿是完整 9 页终稿 `docs/presentation/final/slides.pptx` 与同目录 `slides.pdf`（16:9；pptx 8,059,881 字节，SHA-256 `f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406`；pdf 587,322 字节，SHA-256 `1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88`）。第 8 页是 Mistral-7B CPU 单题压缩实测；第 9 页进入后自动播放内嵌视频。PDF 是静态讲义，不含 `file:///workspace` 链接，也无活动视频；播放请用 PPTX。`docs/presentation/slides/G14-LongLLMLingua-template.pptx` 只是更早的骨架。当前演示视频是 `evidence/core-evidence-60s.mp4`（1280×720，H.264 Constrained Baseline Level 3.1 + AAC-LC，60.000 秒，900 帧，7,303,452 字节，SHA-256 `11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6`），已内嵌进 pptx（部件名 `ppt/media/media1.mp4`）；旁置文件只为独立播放。过程片段与已核验压缩结果分开呈现，片尾为「预算达标之外，还要检查完整人名的保留。」镜头与事实说明见 `evidence/SHOT-MAP.md`、`evidence/FACTUAL-AUDIT.md`。2026-11-22 15:10（Asia/Shanghai）在 LibreOffice Impress 25.2.3.2 上对同一终稿 PPTX 做只读抽查：8→9 自动播放，可见 Mistral / Nobel、20 篇文档、约 12 倍速过程与结果结尾，约 60 秒结果帧保持，返回再进入会重新开始。这是抽查画面，不是连续逐帧基准。该次 GUI 未听验声音（截图工具）。成片配音与字幕已在单独审片中核对为同步、可听、清晰。未经 Microsoft PowerPoint / Windows 实测。终端演示入口在 `scripts/core-demo/`。验收矩阵和发言对照是 `docs/presentation/03-acceptance-matrix.md`、`04-speaker-map.md`。较早的 50 秒 pytest 实录仍保留在 `evidence/local-offline-evidence.mp4`，只作历史材料。记录见 [`reports/QA-playback-20261122.md`](reports/QA-playback-20261122.md)。

课程包名按规范为 `NLP2026_G14_P15.zip`。论文号 P15 已确认；登记表上的四人姓名仍未写入仓库。包文件的 sha256 只写在包外的清单里，不写进包内文档，以免自引用矛盾。2026-11-21 更早的 v5 占位包 sha256 `662091f86a0d1a8cc518f8ebedd6308b3db3cb574774bf4bdd63ff5d5788f273` 只是历史记录，不是当前包。查看已保存的 pilot 运行快照用 `python -m json.tool reports/stage3-main/run.json`，这不是现场推理。

## 本地重建结果

只重建已保存的统计和图不需要模型权重、API 密钥或云服务器。阶段四实测与云端记录使用 Python 3.12.0 等环境，见[实验说明](docs/experiments.md)。下面的重建命令仍可在 Python 3.12 下执行。在仓库根目录：

```bash
python -m venv .venv
```

激活环境：Windows PowerShell 使用 `.\.venv\Scripts\Activate.ps1`；Linux 使用 `source .venv/bin/activate`。然后执行：

```bash
python -m pip install -r requirements.txt
python scripts/analyze_stage4.py
python -m pip install matplotlib==3.10.0
python scripts/plot_results.py
python -m pytest tests/test_stage4_results.py tests/test_cloud910b.py tests/test_stage3.py tests/test_stage4_recovery_analysis.py tests/test_final_delivery.py
```

这 31 项检查（上述 5 个文件）覆盖调度、恢复分析、相同负载匹配和最终结果重建，是完整测试集的一个历史子集，不要把它写成当前全套验收口径。

当前验收入口是仓库根目录的完整 `python -m pytest`。2026-11-21 17:46:58–17:47:02（Asia/Shanghai），在已推 `main` 提交 `bdb11d3b3e39523594c0ffcd6c058f6fb7bca1b4` 上，使用 Python 3.13.5 与 `requirements-lock.txt` 中的 `tokenizers==0.22.1`，先执行 `python -m reproduction prepare` 取得公开 NQ 五个 jsonl.gz 以及 `deepseek-ai/DeepSeek-V4.1-Flash` revision `314113f8a7dadb388215396ba5fbee2c610a04d6` 的 `tokenizer.json`（sha256 `c90dfa01249db1be4245780a052ede752e1361c612ac6d08e2bdada7d599476b`）后，收集 77 项、全部通过，退出码 0。同日 17:45:50–17:45:51、尚未放置这些文件时：同样收集 77 项，72 通过、5 失败，退出码 1。那 5 项失败是环境缺口，不是靠改测试通过的。命令、stdout、JUnit 与哈希清单见 [`reports/local-verification/`](reports/local-verification/README.md)。这是离线测试与记录复核，API 调用为 0，不是本机重新做模型推理。`prepare` 不下载大模型、不调用问答 API；不要把 `data/raw/*.jsonl.gz` 或 `data/tokenizer/tokenizer.json` 提交进 git。

注意：`python scripts/plot_results.py` 会写回已发表的 `reports/stage3-main/positions.*` 与 `reports/stage4-ablation-efficiency/figures/`。本机核验图另存在 `reports/local-verification/figures/`，未覆盖已发表文件。可移植复查：`bash reports/local-verification/recheck.sh`。

`reports/stage4-ablation-efficiency/inputs/metrics.jsonl` 是用于重建统计的轻量逐槽指标，不包含完整提示、回答或请求缓存。完整数据、预测和原始返回包留在组内存储；取得原始包后可按 [实验说明](docs/experiments.md) 独立重评分。

## 工程结构与运行入口

```text
reproduction/     数据、基线、压缩适配、API、评分、恢复和批量调度
configs/          各阶段配置与云端实际运行配置
manifests/        固定来源、校验信息及嵌套样本 ID 清单
scripts/          验收、离线核验、云端执行、统计和绘图
tests/            数据隔离、预算、缓存、调度和统计检查
reports/          阶段一至四的轻量结果、图表、环境和核验记录
docs/             实现接口、论文参数映射与实验说明
vendor/           固定上游参考、模板、评分函数和许可证
```

阶段一基线入口为 `python -m reproduction`，压缩验证入口为 `python -m reproduction.stage2`，批量实验入口为 `python -m reproduction.stage3`，910B 包装入口为 `python scripts/cloud910b.py`。接口分别见 [基础实现](docs/stage1-implementation.md)、[压缩实现](docs/stage2-implementation.md) 和 [实验说明](docs/experiments.md)。

云端真实推理须使用已有匹配的 torch/torch_npu 环境，补充依赖采用 `requirements-cloud.txt`，其中 tokenizers=0.21.4 与 transformers=4.53.1 兼容；不要叠加安装基础环境中 tokenizers=0.22.1 的固定版本。配置中的模型路径由实际权重位置确定，密钥通过环境变量或 `.env` 提供，变量名见 `.env.example`。查看和重建现有结果无需重新运行真实实验。

## 来源与复现边界

- 核心压缩算法复用 [微软 LLMLingua](https://github.com/microsoft/LLMLingua) 的固定提交 `5a4c78ae18ab17a98cf997e8259354e546081d64`。本组贡献为工程适配、机制配置、实验执行、评估与分析，不声称原创压缩算法；不混用 LLMLingua、LongLLMLingua 与 LLMLingua-2。
- 数据构造、模板与 `best_subspan_em` 来源于 [Lost in the Middle](https://github.com/nelson-liu/lost-in-the-middle)，固定版本及校验信息见 `manifests/resources.json`。
- 历史 k=2 近似映射在当前 LongLLMLingua 路径中无效；论文的指令/问题预压缩未实现，恢复使用固定 DeepSeek tokenizer。具体差异见参数映射表。
- 模型权重、完整原始/处理数据、完整预测缓存、凭证、虚拟环境及大型日志不提交。上游版权和许可证保留在 `vendor/`。


## 2026-11-22 CPU 离线审计与测试范围

本机（8 逻辑 CPU，无 NVIDIA GPU，无 `/cache/models/llama-2-7b-chat`）在 2026-11-22 做了不调用付费 API、不加载压缩权重的离线工作，输出在 [`reports/cpu-audit-20261122/`](reports/cpu-audit-20261122/)。其中：对阶段一 300 条已保存回答做官方重评分（与入库分数一致）；在固定 smoke 上重建 BM25/原始提示，token 与入库记录 0 差异；在固定 pilot 100 题五位置上新跑 BM25 压缩预算与计时（**没有新的回答，因此没有新的 EM**）。这不能称为 LongLLMLingua 的新推理。阶段二/三/四完整原始输出仍未找回，说明见该目录 `UNAVAILABLE-RAW-OUTPUTS.md`。

测试标记：`requires_prepared_data` 表示需要先执行 `python -m reproduction prepare` 取得 NQ 与 tokenizer。断言没有放宽。课程包在复制 `results`→`reports` 并放入演示稿与证据后，可先跑：

```bash
python scripts/verify_submission.py
# 等价于：pytest -m "not requires_prepared_data"
# 配齐数据后再跑完整 pytest，不要把缺数据时的失败说成测试写错。
```

历史 77 项离线记录仍在 `reports/local-verification/`，未改写。当前仓库完整套件在演示稿/报告/视频哈希与时长钉死后重新收集，以最近一次 `python -m pytest` 的实际收集数为准。


同日稍后的第二项压缩-only 实验见 [`reports/cpu-gold-retention-20261122/`](reports/cpu-gold-retention-20261122/)：在同一固定 pilot 上，于选择完成后再测金答案字符串是否仍在压缩提示中（不是 EM）。问题级均值 original 1.00、BM25 2x 0.75、BM25 4x 0.55，配对自助区间见该目录。分类索引与报告补记见 [`reports/RESULTS-INDEX-20261122.md`](reports/RESULTS-INDEX-20261122.md) 和 [`reports/REPORT-DELTA-20261122.md`](reports/REPORT-DELTA-20261122.md)。课程包体积说明见 [`reports/package-inventory-20261122.md`](reports/package-inventory-20261122.md)。

已核验的 Mistral-7B-v0.1 Q4_K_M CPU 单题压缩（固定首题、20 篇文档，官方算法，同预算 BM25 对照）在 [`reports/7b-final-validated/`](reports/7b-final-validated/)。这不是 LLaMA-2-7B-Chat 原条件重跑，也没有读者问答或 EM。源码证明与便携检查（`--help` / `--dry-run`，不加载模型）在 [`reproduction/mistral7b_cpu/`](reproduction/mistral7b_cpu/)。
