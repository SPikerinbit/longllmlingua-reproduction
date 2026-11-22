# 2026-11-22 CPU 离线审计（Asia/Shanghai）

本目录是**新的注明日期的运行**，没有覆盖 `reports/stage1-acceptance/`、`stage2-smoke/`、`stage3-main/`、`stage4-ablation-efficiency/` 或 `local-verification/` 中的历史记录。

机器：8 逻辑 CPU，约 15 GiB 内存，无 `nvidia-smi`，无 `/cache/models/llama-2-7b-chat`。脚本 `scripts/cpu_audit_20261122.py`。开始 10:03:18，结束 10:04:53，墙钟约 95.3 秒。未调用付费 API，未加载 LLaMA / LongLLMLingua。

## 三类结果请分开读

1. **历史记录再汇总**：`published-history-aggregates.json` 重读阶段三/四已发表文件。LongLLMLingua 2x 相对原始提示的配对 95% 区间跨越 0，不能写成显著下降或等价；4x 有 18/500 条未满足硬预算。消融中去掉粗粒度问题感知后 EM 从 82.6% 降到 45.0%，区间不含 0；若干其他组件区间跨越 0。CUDA 主比较与 NPU 消融不能拼成同一硬件上的对照。
2. **对已保存回答重算指标**：`stage1-official-rescore.json`。300 条官方首行 `best_subspan_em` 与入库分数 0 条不一致；方法 EM 仍为 original 0.92、BM25 2x 0.87、BM25 4x 0.64。诊断变体「用全文而不是首行」仅 2 个槽与官方分数不同：同一问题 `64a3debb5e078f5b6b41d180d4beb9288e39cb6ef737a178b56d56d3fbd644c5` 在 gold 位置 5 与 20、方法 original，官方首行记 0、全文记 1。这只说明官方首行规则可能漏掉写在后续行的答案，**不能**替换官方 EM。
3. **新实验（只有压缩，没有新回答，因此没有新 EM）**：在固定划分、seed 42、可见字段（问题与文档 id/title/text，不含 gold 标记）上重建 original / BM25 2x / 4x。
   - smoke 20 题 × 5 位置 × 3 方法 = 300 槽，与阶段一入库 token / 实际压缩比 **0 差异**（`smoke-vs-stage1-history.json`）。单次约 7.8 秒，三次重复约 7.87 / 8.20 / 8.15 秒。预算违规 0。
   - pilot 100 题 × 5 位置 × 3 方法 = 1500 槽，约 57.6 秒。预算违规 0。平均实际压缩比 original 1.0、BM25 2x 2.001659249299372、BM25 4x 4.0060147319355845，与阶段三已发表的 BM25 平均实际压缩比一致（浮点末位差在已发表值范围内）。这支持「主比较里的 BM25 压缩实现与当前代码一致」，**不是** LongLLMLingua 新推理，也不能代替缺失的 3500 槽回答。

可见字段泄漏检查为空。本机不能重跑 LongLLMLingua。完整原始输出检索结论见 `UNAVAILABLE-RAW-OUTPUTS.md`。

若要复现本目录：在已执行 `python -m reproduction prepare` 的仓库根运行 `python scripts/cpu_audit_20261122.py`（需 `requirements.txt` 中的 tokenizers 与 rank-bm25）。请把输出写到新的日期目录，不要覆盖本目录。


本仓库工作树在 2026-11-22 同日用 `python scripts/verify_submission.py` 记录：`pytest -m "not requires_prepared_data"` 为 74 passed、5 deselected，墙钟约 1.0 秒；完整 `pytest`（本机已准备 NQ 与 tokenizer）为 79 passed，墙钟约 3.8 秒。记录在 `verify-submission-repo.json`。课程 zip 的干净解压测试见同日打包记录，不要把本机有数据的结果直接说成「缺数据的 zip 也跑过 79 项」。

课程包干净解压（无 NQ、无 tokenizer）在 2026-11-22 用同一脚本记录：`pytest -m "not requires_prepared_data"` 为 74 passed、5 deselected，约 0.80 秒，完整套件因缺数据而跳过。记录在 `verify-submission-clean-package.json`。该结果才代表便携课程包可跑的范围。
