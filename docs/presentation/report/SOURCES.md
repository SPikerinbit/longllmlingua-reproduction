# 最终报告来源与主张映射

日期：2026-11-22（Asia/Shanghai）。只读仓库基线：`5b19f83c24d4affabb4cbacb0aa707cbf6f75370`。所有下列相对路径均在本文件夹中。

## 100题BM25及保存回答的机器证据
| 新主张 | 直接来源与验证 |
|---|---|
| 300条保存回答官方首行重评分不一致0；EM .92/.87/.64；全文分歧2槽但仅1题 | `sources/cpu-audit-20261122/stage1-rescore-slots.jsonl`、`stage1-official-rescore.json`；独立逐行核验`qa/final_check.py` |
| 固定100题×5位置×3方法=1500槽；BM25 1000槽超预算0；倍率2.001659249299372/4.0060147319355845 | `sources/cpu-audit-20261122/pilot-bm25-compression.jsonl`及`pilot-bm25-compression-summary.json`；逐行均值与预算检查`qa/verify_cpu.py` |
| 字符串保留1/.75/.55、金文档入选1/.73/.50、平均金文档名次7.26、五位置完全相同 | `sources/cpu-gold-retention-20261122/pilot-gold-retention.jsonl`与`summary.json`；独立重聚合`qa/cpu-record-verification.json` |
| 保留95%区间[1,1]/[.66,.83]/[.45,.65]，配对差−.25/−.45/−.20及其区间，100题10000次seed42 | `sources/cpu-gold-retention-20261122/headline.json`、`summary.json`；统计定义与程序为`sources/cpu_gold_retention_20261122.py`（bootstrap_mean_ci、q_means及paired_differences） |
| 20题2×有而4×无，反向0；14题较干净；排名8、10篇对5篇的案例 | `sources/cpu-gold-retention-20261122/cases-2x-vs-4x.json`、`pilot-gold-retention.jsonl`；注意headline字段n_cases=100计槽，而非100题 |
| 非金文档别名24题、短别名6题；较可靠子集75题，保留.6667/.480 | 同上逐条文件的`any_unrelated_nongold_hit`、`has_short_alias`、`alias_in_full_gold_doc`，经`qa/verify_cpu.py`与`qa/final_check.py`重算 |
| long_answer逐字覆盖仅23%；不宣称完整跨度保留；chunk字段覆盖100%，保留1/.72/.47 | 同上逐条文件`span_field`与`chunked_long_answer_in_compressed_prompt`，另见`question-span-and-bounds.json` |
| 100题BM25环境8逻辑核、约15.6 GiB、Python3.13.5；该实验不含问答/Long推理及付费API调用 | 两个CPU目录的`environment.json`、`RUN.json`，以及随附两实验脚本 |
| 筛选gold-blind，只用可见question/doc id/title/text | `sources/cpu_audit_20261122.py`中compress_split的visible_sample和字段检查；`sources/cpu_gold_retention_20261122.py`中先build_prompt(visible)后evaluate_slot(row,built) |
| 阶段二/三/四可用证据与缺失原始缓存边界 | `sources/cpu-audit-20261122/UNAVAILABLE-RAW-OUTPUTS.md`；不采纳其中“本机不能重跑”作为CPU不能部署7B的泛化结论 |

## 图表
- 正文图3：`figures/compression-evidence.png`，左侧取自retention的`headline.json`，右侧取自7B `comparison-analysis.json`。绘图脚本`qa/draw_integrated.py`。左侧100题问题级区间，右侧1题Mistral计数；均非QA EM。独立大图`figures/cpu-retention-ci.png`保留供整合使用。
- 图2：`figures/stage3-position.png`，历史CUDA `sources/g1/summary.json`的groups，仅重绘真实汇总。
- 图1：`figures/paper-figure2.png`，Jiang等论文图2，原始出处保留图注。
- 历史表1来自`sources/g1/summary.json`与`sources/stage3-stats-remote.json`；表2/3来自`sources/g2/ablation.csv`与`efficiency.csv`。不从汇总生成缺失逐条回答。
- 13案例原文、分数、时间与token来自`sources/cases-verified.json`及`sources/canonical-stage1/`，保留4题13槽的原分母。

## 公开文献与要求（本轮打开核对）
- 论文正式条目与7名作者：https://aclanthology.org/2024.acl-long.91/
- 课程规范：https://nlp.hltbit.top/2026/materials/w01/classroom/requirements.html
- 项目仓库：https://github.com/SPikerinbit/longllmlingua-reproduction （报告文献用途；未将尚未发布CPU目录伪装成公开URL）。
- 旧稿完整来源注册表：`sources/HISTORICAL-SOURCES.md`。其中11月21日的P号未知、资料包状态等为历史状态，不替代本稿当前G14/P15识别。

## 审查与完整性
`qa/final-audit.json`记录15页=6正文+1参考+8附录、原PDF哈希不变、首行复评分与全文诊断不同题数；`qa/report-bbox.html`用于边界检查。全部页面已渲染并视觉审阅，未见裁切；新增第5、15页单页复查。`SHA256SUMS.txt`列新文件夹全部文件校验和。

## 实际量化7B执行：已完成输出与数值限制
所有新7B结果仅来自`sources/7b-final-validated/`，对应原始`/workspace/g14-local-7b/final-validated/`。artifact-sha256文件哈希核对一致，仅说明保存产物完整，不表示模型前向稳定。未混入retry-validated或未完成运行的压缩数值。

| 主张 | 直接证据 |
|---|---|
| 固定首条NQ、完整20文档、1题两档、Mistral-7B-v0.1 Q4_K_M CPU2线程 | `VERIFIED-SUCCESS.json`、`PROTOCOL-NOTES.md`、`nq-input.json`、`visible-input.json` |
| 上下文3451（含问题3462）、输出1629/806、倍率2.1184776/4.2816377、816.9481/354.1431秒 | `comparison-analysis.json`、`core-result-2x.json`/`core-result-4x.json`、`ppt-results-table.csv`；输出IDs长度和文本哈希经`qa/verify_7b.py`独立核对 |
| 两种预算1725/862和1721/860均合格，不事后裁切 | `budget-derivation.json`、两档core-result与`PROTOCOL-NOTES.md` |
| Long2×保留完整姓名、4×删除Wilhelm；真实片段 | `compressed-2x.txt`、`compressed-4x.txt`、`ppt-case-excerpts.json`；完整文本中全名有无经独立字符串检查 |
| 同计数BM25目标输出1725/862，匹配输出量对照1629/802；均保留全名 | `ppt-results-table.csv`、`bm25-mistral-*.json`、`bm25-matched-*.json` |
| 峰值RSS9.14156GiB、加载3.481996秒、Python3.13.5、torch2.8.0+cpu、llama-cpp-python0.3.16 | `VERIFIED-SUCCESS.json`、`runtime.json` |
| 官方算法未改；适配器/脚本/词表/模型revision及SHA | `RUN-MANIFEST.json`；4个`sources/7b-workflow/`脚本与该清单逐项哈希匹配 |
| 内存预留3GiB、加载前7.8GiB、单模型锁、2线程环境变量、确切入口及固定路径 | 已匹配清单SHA的`run_pilot_v3.py`；仅只读核对代码，没有在报告编辑中执行推理 |
| 最初局部NLL/CE与cache/fresh检查，以及前缀契约；不支持全局重复稳定性 | `token-loss-check.json`、`changed-continuation-check.json`、`prefix-semantics-check.json`；后续独立探针已发现原后端数值不稳定，见下表 |
| 记录损失的算法控制流程/输入输出契约回放一致，非独立模型NLL重算；最大上下文低于4096 | `recorded-nll-replay-check.json`、`cache-contract-audit.json`、`scoring-trace.jsonl`；trace共70行，其中前2行preflight，实际算法call3—70共68条，不混为70次算法调用 |
| 仅短序列实测约25.91 token/s，不作通用吞吐/GPU速度比较 | `token-loss-check.json`；实际算法token总数和评分时长见`comparison-analysis.json` |

本轮逐项审计结果：`qa/7b-claim-audit.json`。完整正文仍6页；不存在新QA reader EM或第二次独立推理样本的主张。另行录屏运行不纳入本报告数值。

## 后续数值重复性诊断（2026-11-22，Asia/Shanghai）
统一保存于`sources/7b-numeric-followup/`，不混入已完成单题输出或100题统计：

| 主张 | 源文件与字段 |
|---|---|
| 原native CPU可选repack/extra-buffer路径独立重复探针出现NLL差0.0207163692、logits差0.6190086603 | `CAPTURE-NUMERIC-DIAGNOSIS.json` → diagnosis.baseline_reproduced_probe；具体C++内核/竞争原因未定位 |
| 关闭extra buffers、清除KV后短序列12次、247-token序列、改变续写的局部探针差为0 | `CHECKS-PASSED.json`；仅局部探针，不能当作完整4×复跑通过 |
| 该完整4×尝试内存保护退出，无稳定后端完整输出 | `SAFETY_STOP.json` → event=SAFETY_STOP、exit_code=75、available_at_stop_bytes=2929139712 < reserve_bytes=3221225472；不采用文件中wall_seconds作为运行耗时 |

因此保留3451→1629/806、816.95/354.14秒作为**实际完成运行个案**，不声称稳定新前向、配对性能基准、reader EM或一般Long优于BM25。记录NLL回放可以复现该记录的控制决策和文本，不能代替模型NLL重算。正文数据与13案例保持不变，必要限制集中于附录C.2。
