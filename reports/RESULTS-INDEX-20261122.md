# 结果索引（2026-11-22）

分类只按证据种类，不把压缩-only 写成 LLM 复现，也不把缺失的原始输出写成已找回。

## 新实验（压缩-only）

- `cpu-audit-20261122/`：smoke/pilot 上 BM25 与 original 的预算、实际压缩比、计时；smoke 与阶段一入库 token 0 差异；无新回答、无新 EM。
- `cpu-gold-retention-20261122/`：同一 pilot 上金答案字符串保留、金文档入选与检索名次；问题级自助区间；不是 EM。

## 对已保存回答重算指标

- `cpu-audit-20261122/stage1-official-rescore.json`：阶段一 300 条官方首行分数与入库一致。
- 阶段一验收与 2026-11-21 离线重算见 `stage1-acceptance/`（历史目录，未被覆盖）。

## 历史记录再汇总（不是本机新跑）

- `stage3-main/`：CUDA `cuda:0` 主比较，LongLLMLingua 2x EM 83.2% 对 original 84.6%，配对区间跨 0；4x 有 18/500 硬预算未满足。
- `stage4-ablation-efficiency/`：Ascend 910B4 消融与效率。完整方法 82.6%，no_coarse 45.0%。
- `stage2-smoke/`：NPU smoke 摘要，完整 400 槽原始输出仍不在仓库。
- `cpu-audit-20261122/published-history-aggregates.json` 与 `cpu-audit-20261122/UNAVAILABLE-RAW-OUTPUTS.md`。

## 测试与打包

- `cpu-audit-20261122/verify-submission-repo.json`：本机有数据时 74 passed + 5 deselected，以及 79 passed。
- `cpu-audit-20261122/verify-submission-clean-package.json`：无 NQ 的课程包范围。
- `package-inventory-20261122.md`：71.7 MB 与精简策略。
- `REPORT-DELTA-20261122.md`：给正式报告用的短补记。
