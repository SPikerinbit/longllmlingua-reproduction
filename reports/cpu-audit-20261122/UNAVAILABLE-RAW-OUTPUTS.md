# 阶段二/三/四完整原始输出与缓存：检索结论

时间：2026-11-22，Asia/Shanghai（UTC+8）。本文件记录在已授权目录中实际查到和未查到的内容，不补写伪造的逐条原始返回。

## 检索范围

- `/workspace/g14-local-main/`（含 `repo/`、`cache/`、`runs/`、`snapshots/`）
- `/workspace/g14/`、`/workspace/g14-local-final-delivery/`、`/workspace/g14-core-demo/`、`/workspace/reports/`
- 未扫描无关的用户私人目录，也未读取或打印凭证。`/workspace/cloud-agent-artifacts` 在本机不存在。

## 已有、可用的轻量记录（历史结果，不是新跑）

| 阶段 | run_id | 设备（记录中的值） | 仓库内入口 | 有什么 | 没有什么 |
| --- | --- | --- | --- | --- | --- |
| 一 | `d54b3118c61ea4930624` | DeepSeek API（无本地 GPU） | `reports/stage1-acceptance/predictions.jsonl`（300 行，含回答与分数） | 逐样本回答、分数、token、调用时间 | 完整提示、`cache/api`、组内目录 `outputs/stage1/d54b3118c61ea4930624` |
| 二 | `a1bd26fe3d82dea3f65d` | `npu:0`，权重路径 `/cache/models/llama-2-7b-chat` | `reports/stage2-smoke/`（摘要、4 条 accepted-sample、casebook） | 摘要级验收 | 400 槽完整逐条输出与压缩/问答缓存及其 sha256 |
| 三 | `e8f151b9c286648caf98` | `cuda:0`（无具体 GPU 型号），同样权重路径 | `reports/stage3-main/summary.json`、`stats.json`、`run.json`、`verification.json` | 汇总、配对区间、预算满足率 | 3500 槽完整逐条输出、回答正文、缓存、哈希 |
| 四消融 | `a9d2295195adde90484d` | `npu:0`，Ascend 910B4；`npu-smi` 版本 25.5.1 | `reports/stage4-ablation-efficiency/inputs/metrics.jsonl`（4700 行轻量指标，含分数与预算，不含回答正文） | 轻量逐槽指标可离线重建表 | 完整提示/回答缓存及其 sha256；CANN 工具包版本仍未在记录中单独给出（不得把阶段二 smoke 的 CANN 8.5.2 或 `npu-smi 25.5.1` 直接写成 CANN 版本） |
| 四效率 | `2a7f4accf6127178a76b` | `npu:0` | 同上 metrics 中 source=efficiency | 同上 | 同上 |

`/workspace/g14-local-main/cache` 目录存在但是空的。`runs/` 里是本机离线核验、pytest 与阶段四表重建，不是云端原始 run。本机不存在 `/cache/models/llama-2-7b-chat`，也没有 NVIDIA GPU。历史 CUDA 主比较的显卡型号在已提交 JSON 中只写到 `cuda:0`。

因此：**不能**用摘要重新生成所谓的原始逐条记录，也**不能**在本机按原协议重跑 LongLLMLingua / LLMLingua。若组内仍保留 `outputs/` 与缓存，需要持有者把目录、版本和 sha256 提供后才能补进提交材料。

公开可获取、且已有校验信息的大文件（数据，不是模型权重）见 `manifests/resources.json` 与 `data/README.md`：五个 NQ-open 20 文档 jsonl.gz 与 DeepSeek tokenizer，通过 `python -m reproduction prepare` 取得。这些文件本包仍默认不打进 zip，原因见数据说明中的许可核验记录。
