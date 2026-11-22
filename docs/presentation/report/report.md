# LongLLMLingua 复现报告

BIT 自然语言处理课程　G14 / P15
2026年11月22日（Asia/Shanghai）

摘要　本文以Natural Questions多文档问答复现LongLLMLingua，并检验压缩、证据保留与运行开销的关系。历史CUDA 100题中，Long 2×的EM为83.2%，原始提示84.6%，配对差95%区间[−6.2,+3.0]pp；NPU消融显示问题感知排序贡献突出，但未获端到端加速。同100题的CPU BM25诊断中，2×/4×答案字符串保留率为75%/55%。本地量化Mistral-7B还完成官方算法的单题20文档执行：3451 token压至1629/806，4×删掉答案姓名的一部分，揭示预算满足与关键信息保留的差别。

## 1　问题与复现范围

LongLLMLingua[1]通过提高与问题相关的信息密度、调整信息位置并恢复输出子序列，缓解长提示的成本与性能问题。本文检验问答准确率、模块贡献与端到端效率，并结合100题BM25诊断和本地量化7B执行，分析压缩预算如何影响证据保留。

范围限定为 Natural Questions 的20文档多文档问答版本[2,3]与固定 pilot 100题、五个gold位置；不覆盖原论文全部基准、训练或GPT-3.5绝对分数。历史问答模型为deepseek-flash，本地执行采用量化Mistral-7B；这是方法级、缩规模及模型迁移复现。500题仅有清单。

## 2　方法与实现差异

![图](figures/paper-figure2.png)

图1　LongLLMLingua原方法框架。来源：Jiang等[1]，arXiv:2310.06839v2，图2（原图截取，非本组实验图）。

粗粒度阶段以文档条件下的问题及restrict后缀的困惑度刻画相关性；细粒度阶段利用问题感知对比困惑度迭代选择token，并按文档排名动态分配预算。压缩后的提示送入黑盒问答模型，恢复模块在问答后对输出作子序列恢复[1,4]。

主比较关闭文档重排序，以保留五位置干预；重排序另列消融。历史固定实现中的k=2映射在当前路径无效，τ_ins=0.85与τ_que=0.9预压缩未实现；动态比率0.3按排名线性分配，不能宣称与论文控制完全等价[5]。


<!-- PAGE BREAK -->

## 3　数据、实现设置与公平性

### 3.1　输入与版本固定

数据总体为2655题。先按稳定ID排序，再用seed=42打乱，按嵌套前缀取得smoke 20题、pilot 100题和main 500题。每题20篇文档，gold置于1、5、10、15、20（从1计数）。一“槽”指题目×位置×方法，不是独立问题。输入仅含问题与文档ID、标题、正文；参考答案、gold标记和位置元数据不进入BM25或问答提示[6]。

| 项目 | 实际设置与来源 |
| --- | --- |
| 压缩器 | LLMLingua与LongLLMLingua共用LLaMA-2-7B-Chat镜像权重；fp16、eager，迭代段长200 |
| 问答API | deepseek-flash，非思考，temperature=0，max_tokens=512；历史真实记录保持不变 |
| 计数与BM25 | DeepSeek固定分词器；BM25 k1=1.5、b=0.75，unicode-word-lower-v1 |
| 代码锁定 | 压缩库、数据模板与指标锁定提交；完整SHA见[9,10]，权重revision见附录A |
| 实际批次 | 阶段三为CUDA（仅cuda:0，型号未登记）；阶段四为Ascend910B4，不能合并硬件记录 |

### 3.2　指标、配对区间与预算边界

主指标沿用首行best_subspan_em：先取模型回答第一行，再按上游规范化规则检查参考答案子串。它不是语义正确性判定，否定句提及答案也可能得1分。统计先在每题内平均五位置，再计算方法与original的题内差值；以题目为单位配对bootstrap 2000次，seed=42，保留同题全部位置，报告95%区间[7]。不能把500槽当作500道独立题。

历史问答批次内各方法共享题单、可见输入、模板、问答设置与计数口径。其硬预算目标为⌊原始完整提示本地token数/目标倍率⌋；压缩器最多3轮收紧预算，保留超标槽而不删失。库内context_budget=“+100”是软余量，不是最终合格标准。恢复只作用于回答，且采用DeepSeek分词器，区别于论文恢复粒度[5]。

本地预算仅计提示文本，不含API聊天封装；阶段一300槽的API输入均比本地多4 token，不能将文本长度直接当账单。压缩率均值是逐槽比值的平均，不等于API输入总量之比。temperature=0和返回fingerprint亦不足以证明不可变模型快照。

### 3.3　分阶段验收与本地执行条件

阶段一smoke为20题×5位置×3方法，保存回答的EM为92.0/87.0/64.0%；11月22日重新评分300槽，与原首行分数不一致0。阶段二20题×5位置×4方法的预算合格396/400；4个异常均属同题Long 4×，不能写成全部满足预算。完整验收与测试记录移至附录A。[6,13]

| 实验 | 模型与计数器 | 用途 |
| --- | --- | --- |
| CUDA/NPU历史问答 | LLaMA-2-7B-Chat压缩；DeepSeek计数 | EM、消融与效率 |
| CPU 100题诊断 | BM25；同上DeepSeek计数 | 证据保留，问题级区间 |
| CPU 1题×2档 | Mistral-7B-v0.1 Q4_K_M；Mistral计数 | 官方算法实际执行与压缩个案 |


<!-- PAGE BREAK -->

## 4　主比较：CUDA pilot 100题

阶段三run e8f151b9c286648caf98共3500/3500槽：100题×5位置×7方法，每方法500槽。表1来自summary.json与stats.json[7]；置信区间直接引用既有按题配对统计，不以汇总均值伪造逐样本区间。下文Long为LongLLMLingua的简称。

表1　CUDA主比较。EM为%；Δ与95% CI为相对original的百分点（pp）；倍率为本地实测均值。

| 方法 | EM | Δ (pp) | 95% CI (pp) | 倍率 | 预算合格 |
| --- | --- | --- | --- | --- | --- |
| Original | 84.6 | — | 基线 | 1.000× | 500/500 |
| BM25 2× | 72.4 | -12.2 | [-19.2, -5.8] | 2.002× | 500/500 |
| BM25 4× | 55.8 | -28.8 | [-37.6, -19.4] | 4.006× | 500/500 |
| LLMLingua 2× | 46.8 | -37.8 | [-46.8, -29.2] | 2.044× | 500/500 |
| LLMLingua 4× | 35.6 | -49.0 | [-57.6, -40.0] | 4.173× | 500/500 |
| Long 2× | 83.2 | -1.4 | [-6.2, +3.0] | 2.080× | 500/500 |
| Long 4× | 79.0 | -5.6 | [-11.6, -0.4] | 4.090× | 482/500 |

同批次中，Long 2×较BM25 2×高10.8pp，Long 4×较BM25 4×高23.2pp；这是点估计差，表1区间的参照始终是original，不能误用作方法间差值的区间。LLMLingua在本设置明显较低，不能据此断言其在所有任务无效。

Long 2×相对original为−1.4pp，95% CI [−6.2, +3.0]跨0：数据未明确区分两者，但未预设等效界值，不能写成“等效”或“无损”。Long 4×差−5.6pp，区间[−11.6, −0.4]，且18/500槽超预算；79.0%的EM是含这些超标槽的整体结果，不是严格4×预算下的无条件性能。

![图](figures/stage3-position.png)

图2　同一CUDA批次的分位置EM，每点100题。依据[7]的groups重绘；坐标从30%起，未绘方法见表1。

图2将平均分拆至五个位置，避免只凭总体EM判断位置鲁棒性。当前原始提示未呈现典型的“中间最差”曲线；本文未另作位置差的显著性检验，不将其包装为复现了论文全部位置偏置现象。Long两档在所测位置均相对稳定，但只有100题与五个离散位置，不能推出一般长上下文鲁棒性。

阶段一original 92.0%对应嵌套smoke 20题，阶段三84.6%对应pilot 100题及独立运行；两者不是同一分母。本文不跨批次拼接最优值，也不将小样本smoke结果作为CUDA主比较的基线。


<!-- PAGE BREAK -->

## 5　独立NPU消融与效率

### 5.1　单因素消融

阶段四run a9d2295195adde90484d基于pilot 100题、五位置，既有推理记录3500槽。参照是同机Long 2×的82.6%，不是CUDA的83.2%。表2中“无恢复”由已有恢复前得分离线派生，不额外计作500次推理[8]。

表2　NPU消融，各行500槽；Δ与按题配对95% CI均相对同批次完整Long 2×。

| 方法/改动 | EM (%) | Δ (pp) | 95% CI (pp) |
| --- | --- | --- | --- |
| Original | 84.6 | +2.0 | [-2.2, +7.0] |
| Long 2×完整 | 82.6 | +0.0 | 参照 |
| 无问题感知粗粒度 | 45.0 | -37.6 | [-47.2, -28.4] |
| 无问题感知细粒度 | 81.2 | -1.4 | [-4.2, +1.2] |
| 无动态预算 | 78.0 | -4.6 | [-8.6, -0.8] |
| 无restrict后缀 | 83.2 | +0.6 | [-2.2, +3.6] |
| 额外开启重排序 | 79.6 | -3.0 | [-7.2, +0.8] |
| 无恢复（离线派生） | 83.2 | +0.6 | [+0.0, +1.6] |

“无粗粒度”具体是将rank_method改为llmlingua，仍保留文档过滤，并非禁用整个筛选过程；其−37.6pp支持问题感知排序在本设置的重要性。去动态预算下降4.6pp。细粒度与restrict的区间跨0，证据不足以稳定排序小幅效果；主比较原本关闭重排序，此处为额外打开而非再次移除。

关闭恢复的点估计反而高0.6pp，区间[0.0, +1.6]包含边界0；已有3条恢复由对变错记录，集中于2题。恢复不是单调有益模块，不能以原论文叙述替代本批次负面证据。

### 5.2　端到端效率而非仅token节约

效率run 2a7f4accf6127178a76b共1200槽（12方法×100共同题目—位置槽）。每方法去同一首槽后99槽，位置19/20/20/20/20，不是99道独立题。完整12行见CSV。

表3　NPU同批次耗时（秒）与峰值分配内存（十进制GB）；p50/p95分别为中位数/95分位。

| 方法 | 压缩p50 | API p50 | 端到端p50 / p95 | 峰值GB |
| --- | --- | --- | --- | --- |
| Original | 0.01 | 1.09 | 1.12 / 1.54 | 未报 |
| BM25 2× | 0.10 | 1.03 | 1.20 / 1.59 | 未报 |
| LLMLingua 2× | 8.26 | 1.30 | 9.63 / 12.45 | 16.25 |
| Long 2× | 5.23 | 1.12 | 6.45 / 7.49 | 16.43 |
| Long 4× | 7.38 | 1.05 | 8.57 / 12.88 | 14.99 |

端到端含压缩、API、恢复与流程开销。Long 2×为6.45秒，original为1.12秒：压缩开销占主导，无端到端加速。组件分位数不可直接相加；效率不等于API账单，CUDA与NPU耗时不拼接。


<!-- PAGE BREAK -->

## 6　压缩预算与关键信息保留

### 6.1　100题BM25诊断：证据在场不等于答对

在固定pilot 100题×五位置上重新执行original/BM25 2×/4×共1500槽；1000个BM25槽预算超标0，倍率2.001659×/4.006015×。筛选仅接收可见题目和文档，压缩后再检查答案别名。字符串保留指规范化后的官方别名仍为提示的连续子串。对100题内五位置先平均，再配对bootstrap 10000次（seed42），结果见图3左。[13,14]

![图](figures/compression-evidence.png)

图3　左：100题BM25字符串保留及问题级95%区间；右：1题Long量化Mistral条件的上下文token数。两面板分母与分词器不同。[14,15]

BM25 2×/4×保留率为75% [66,83]/55% [45,65]；相对原始下降25pp [−34,−17]/45pp [−55,−35]，4×−2×为−20pp [−28,−12]。20题在2×保留、4×丢失，反向0；金文档入选73%/50%，平均排名7.26。例如5c55f7345b73的金文档排名8，2×选10篇而4×选5篇，丢失“enforcing racially separated educational facilities”。五位置结果相同源于BM25入选集合与排列无关，不说明阅读器位置鲁棒性。

24题别名亦见于非金文档，6题含短于4字符的别名；排除两类风险后的75题上为66.7%/48.0%。原始100%只是数据答案在场的上限，不能替代历史回答EM；完整跨度与补充字段检验见附录A。

### 6.2　量化7B执行：预算合格仍可损伤答案

固定NQ首题、完整20文档，在CPU 2线程上执行未改动的官方Long算法，评分后端由GGUF适配器连接Mistral-7B-v0.1 Q4_K_M。上下文3451 Mistral token（含问题3462），不截输入、不事后裁切；两档结果如下，完整协议与回放见附录C。[15]

| 方法/预算档 | 输出token | 实测倍率 | 耗时(s) | 完整姓名在场 |
| --- | --- | --- | --- | --- |
| Long 2× | 1629 | 2.118× | 816.95 | 是 |
| Long 4× | 806 | 4.282× | 354.14 | 否 |
| BM25 2× / 4× | 1725 / 862 | 2.001× / 4.003× | 0.019 / 0.007 | 均是 |

问句为“who got the first nobel prize in physics”。Long 2×保留“Wilhelm Conrad Röntgen”，4×片段变为“The first Nob Prize in Physics was in 1901 Conrad Röntgen”，删除了Wilhelm。以Long实际输出量匹配预算时，BM25输出1629/802 token且均保留完整姓名。此例不支持Long优于BM25；它验证本地执行路径，显示更紧预算可破坏细粒度实体信息。只有1题，未运行阅读器或计算新EM；Mistral计数不与历史DeepSeek倍率混算。


<!-- PAGE BREAK -->

## 7　回答案例与误差边界

附录B保留阶段一S1-01至S1-13的真实首行、参考答案、token和分数，与canonical预测一致。13槽覆盖4题，不是阶段三Long逐样本误差集。

| 真实槽索引 | 观察 | 可支持的解释 |
| --- | --- | --- |
| S1-01—03 | Manipur：original/2×对，4×错；822/822 token | 输出Pakhangpa而非参考Pakhangba/Pamheiba；预算合格不保证答案保留 |
| S1-04—06 | Macbeth：三种方法均写Banquo，均得1 | BM25在部分问题可保留关键实体，不应只挑失败槽 |
| S1-07—11 | Heaven：拒答、否定提及和首行边界 | S1-08/09否定句含Los Lonely Boys仍得1；10/11仅后续行命中 |
| S1-12—13 | Astros：2013变为2017；4×得0 | 压缩后发生年份混淆；仅由输出不能断定内部因果 |

首行子串EM不等于语义正确：S1-08/09否定目标歌名却提及Los Lonely Boys而得1。既有审计共4槽同类现象；另2槽original拼接全文后由0变1。本文保留官方首行指标，不作事后替换。

恢复负例中，Bantu Education Act回答截短后由1变0；Cracker Barrel两个位置输出替换为“645 stores in 44 states”等文本后得0。缺完整缓存与参考上下文，仅支持恢复可能损害既定EM，不声称已定位全部根因[8]。

## 8　讨论、局限与复现证据

问答结论限于单一数据集、100题及五位置，7B仅1题。历史硬预算、恢复分词器与无效k映射偏离论文；API非不可变快照。未预注册等效界值，消融区间未作多重比较校正。

历史original在答案字符串在场时EM仍只有84.6%，证据在场并非答对的充分条件；4×丢失别名也不排除借助其他表述或内部知识答对。100题诊断定位BM25检索瓶颈，7B个案补充实体内部删词证据；NPU排序收益与之相容，但跨条件不能构成中介因果检验。

证据分三层：阶段一有300条保存回答可重评分；阶段三有CUDA汇总、分位置表及既有配对区间；阶段四有4700行轻量分数/预算/耗时指标，可离线重建消融与效率表，但不含完整回答。阶段二仅有验收摘要及少量样例。完整压缩/问答缓存未取得，本文不从聚合量反造原始回答；详细证据入口与版本见附录A。

代码依赖锁定版LLMLingua与Lost in the Middle。AI辅助整理、分析、写作与排版；分数和案例来自保存记录或实际CPU程序。报告编辑未改仓库或原始结果。CPU实际程序输出包含本地7B官方算法压缩；未调用付费API或补造阅读器回答。

## 9　结论

历史方法级比较中LongLLMLingua较传统基线保留更多问答性能，问题感知排序贡献突出；2×未证成等效，4×有18槽超预算，NPU批次无端到端加速。BM25由2×收紧至4×使字符串保留下降20pp；量化7B个案则在满足预算时删掉完整实体的一部分。两类证据分别揭示文档出局与细粒度信息受损，压缩质量、预算和运行效率必须共同衡量。


<!-- PAGE BREAK -->

## 参考文献与公开来源（不计正文）

正文为前6页。以下为参考文献及来源索引；论文正式条目与课程规范于2026年11月22日（Asia/Shanghai）核对。新增实验为随附本地证据，不将未发布目录写作公开网页。

[[1] Jiang, H., Wu, Q., Luo, X., Li, D., Lin, C.-Y., Yang, Y., & Qiu, L. 2024. LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression. ACL 2024 (Long Papers). 本报告对照arXiv:2310.06839v2。](https://aclanthology.org/2024.acl-long.91/)

[[2] Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P. 2024. Lost in the Middle: How Language Models Use Long Contexts. Transactions of the Association for Computational Linguistics, 12:157–173.](https://aclanthology.org/2024.tacl-1.9/)

[[3] Kwiatkowski, T., et al. 2019. Natural Questions: A Benchmark for Question Answering Research. Transactions of the Association for Computational Linguistics, 7:453–466.](https://aclanthology.org/Q19-1026/)

[[4] Jiang, H., Wu, Q., Lin, C.-Y., Yang, Y., & Qiu, L. 2023. LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models. EMNLP 2023.](https://aclanthology.org/2023.emnlp-main.825/)

[[5] G14. 论文参数与固定实现对照（stage2-parameter-map.md）；记录k映射、预压缩、计数和恢复的差异。](https://github.com/SPikerinbit/longllmlingua-reproduction/blob/a64294fe86584395e87a33867261094ff4cbf596/docs/stage2-parameter-map.md)

[[6] G14. 阶段一离线审计、canonical预测与13槽案例；stage1-foundation公开记录。](https://github.com/SPikerinbit/longllmlingua-reproduction/blob/fba1b896f889d30087280cbe57f8e5c0d161ac03/reports/stage1-supplement/cases.md)

[[7] G14. CUDA pilot主比较：run.json、summary.json与stats.json；stage3-main-comparison公开记录。](https://github.com/SPikerinbit/longllmlingua-reproduction/blob/e07ac7726faa364e15b1ff6b2ab0299c0aa84883/reports/stage3-main/stats.json)

[[8] G14. 独立NPU消融、效率与恢复负例；stage4-ablation-efficiency公开记录。](https://github.com/SPikerinbit/longllmlingua-reproduction/tree/f08b229b3b650ab7c82aa366ba83a895d87f5fe9/reports/stage4-ablation-efficiency)

[[9] Microsoft. LLMLingua公开实现，锁定提交5a4c78ae18ab17a98cf997e8259354e546081d64。](https://github.com/microsoft/LLMLingua/tree/5a4c78ae18ab17a98cf997e8259354e546081d64)

[[10] Lost in the Middle. 数据、问答模板及评分代码，锁定提交29b8a6d042ce29abccee3db1a73171a107d7e6af。](https://github.com/nelson-liu/lost-in-the-middle/tree/29b8a6d042ce29abccee3db1a73171a107d7e6af)

[[11] BIT自然语言处理课程. 2026年课程要求，第七节。验收由课程方判定，本文不推定评分。](https://nlp.hltbit.top/2026/materials/w01/classroom/requirements.html)

[[12] G14. 2026-11-21本机离线核验记录：命令、JUnit、资源SHA与四阶段审计随附sources/local-verification/。被测代码为main bdb11d3；链接指向代码提交，不冒充已推送的证据目录。](https://github.com/SPikerinbit/longllmlingua-reproduction/commit/bdb11d3b3e39523594c0ffcd6c058f6fb7bca1b4)

[13] G14. CPU压缩与保存回答重评分，2026-11-22。随附sources/cpu-audit-20261122/；脚本cpu_audit_20261122.py。

[14] G14. Gold answer string retention，2026-11-22。随附sources/cpu-gold-retention-20261122/；脚本cpu_gold_retention_20261122.py。本地代码基线5b19f83c24d4affabb4cbacb0aa707cbf6f75370。

[15] G14. 本地Mistral-7B-v0.1 Q4_K_M官方算法执行、记录损失回放及后续数值诊断，2026-11-22。随附sources/7b-final-validated/及7b-workflow/；仅采用VERIFIED-SUCCESS.json确认的两档结果。

本地随附SOURCES.md给出来源清单、对应批次、锁定分支头与文件SHA-256；sources/保存实际用于报告的轻量表格与案例。原论文PDF位于用户指定本地目录；图1标注原文图号。图2/3均由真实记录绘制；图3区分100题统计与单题执行。


<!-- PAGE BREAK -->

## 附录A　运行来源与证据范围（不计正文）

### A.1　锁定资源与真实运行

压缩权重：NousResearch/Llama-2-7b-chat-hf；revision 351844e75ed0bcbbe3f10671b3c808d2b83894ee。DeepSeek计数分词器：deepseek-ai/DeepSeek-V4.1-Flash；revision 314113f8a7dadb388215396ba5fbee2c610a04d6。问答API模型名并不证明该版本被不可变固定。

阶段四已记录环境：Python 3.12.0，torch 2.7.1，torch-npu 2.7.1.post2，transformers 4.53.1，tokenizers 0.21.4，numpy 1.26.4，accelerate 1.0.1；设备Ascend910B4。CANN版本未登记，不能以npu-smi版本替代。

11月21日离线核验环境为Python 3.13.5、tokenizers 0.22.1，与上述推理环境分开。prepare已配齐公开NQ五gz与上述固定revision的官方tokenizer.json；六文件SHA与清单一致，不载权重、不调用付费API。tokenizer SHA-256：
c90dfa01249db1be4245780a052ede752e1361c612ac6d08e2bdada7d599476b。

| 阶段 / run_id | 证据定位（仓库路径） |
| --- | --- |
| 一 d54b3118c61ea4930624 | reports/stage1-acceptance/predictions.jsonl；reports/stage1-supplement/offline-audit.json |
| 二 a1bd26fe3d82dea3f65d | reports/smoke-stage2-acceptance.json；预算396/400 |
| 三 e8f151b9c286648caf98 | reports/stage3-main/run.json、summary.json、stats.json |
| 四 a9d2295195adde90484d | reports/stage4-ablation-efficiency/ablation.csv与inputs/ablation-run.json |
| 效率 2a7f4accf6127178a76b | 同目录efficiency.csv与inputs/efficiency-run.json |

阶段三pilot快照为reports/stage3-main/run.json；默认configs/stage3.json是main，不能冒充pilot。此次本机四阶段审计的api_calls均为0；阶段四已重建至独立输出目录，未覆盖原结果，JSON一致、CSV仅CRLF/LF差异。证据见随附local-verification/与运行摘要[12]。

阶段一canonical预测SHA-256：
cac37c9e84678f2f591af8c4f6ccdb7a69d010cf71eae5678b85109bcb27bd62。该校验和与原审计、本机新审计一致；13槽首行、分数与token均已核对，主比较与消融分数未改。

### A.2　CPU扩展与指标边界

CPU环境：8逻辑核、MemTotal 16386416 kB（约15.6 GiB）、Python 3.13.5、tokenizers 0.22.1；本次CPU实验不加载LLM。新增两脚本均以固定分词器计数，压缩后才读取参考元数据。全部1500槽与问题级统计、差值区间、样例保存在[13,14]。

跨度诊断：long_answer在原始金文档的逐字覆盖仅23%，故未报告完整长答案跨度保留指标。chunked_long_answer在100题原始金文档中均逐字在场，压缩后的出现率为original 100%、2× 72%、4× 47%，仅作补充字符串诊断。

保存回答重评分仍采用首行best_subspan_em，300槽不一致0。全文匹配仅在同一题的2槽与官方首行分数不同，不能替换官方EM。阶段三既有区间bootstrap 2000次；新增保留实验10000次，两者指标、推理来源和重复次数分别记录。

### A.3　可用证据与实际缺口

阶段一保留300条回答与13个案例；阶段二保留验收及4条accepted-sample；阶段三保留run、summary、stats与verification；阶段四保留4700行轻量metrics，可重建消融/效率表。阶段二/三完整逐条回答、阶段四完整回答及各阶段压缩/问答缓存和校验和未取得。CUDA具体型号、阶段四CANN版本未登记。完整检索记录见sources/cpu-audit-20261122/UNAVAILABLE-RAW-OUTPUTS.md；其中“不能重跑”仅指缺原条件；本报告已另列量化7B的实际执行。

项目编号为G14/P15；四名成员姓名、实际分工及成员2—4个人运行/核验确认未提供，未代填或代勾。本报告保留已有证据和实际运行条件，不代填成员个人确认。


<!-- PAGE BREAK -->

## 附录A续　验收与环境核验（不计正文）

| 批次 | 槽数与结果 | 解释 |
| --- | --- | --- |
| 阶段一 smoke | 20×5×3=300；EM 92.0/87.0/64.0% | 依次为original/BM25 2×/4×；预算300/300 |
| 阶段二 smoke | 20×5×4=400；预算396/400 | canonical run a1bd…；4槽超标，不写成全合格 |
| 历史离线审计 | 阶段一重评分不一致0；API 0 | 原记录耗时2.055秒，不是推理效率 |
| 本机完整pytest | 77/77、退出0；问答API 0 | 2026-11-21 17:46:58–17:47:02（北京时间）[12] |

阶段一已记录五个公开gz校验和一致、20题跨位置文档集合与gold位置检查失败0。阶段二4个异常均为同题Long 4×，目标742，实测749/751/754/753 token；只报告现象，不推断完整缓存中尚未核实的根因。兼容旧分支stage_3的394/400不作为本报告口径。

补充核验不改变模型分数：阶段一300个API输入比本地提示多4 token；完整pytest的77/77来源为11月21日历史本机日志。以上与11月22日新增的CPU实验时间、耗时和指标分开，CPU耗时不与NPU推理耗时拼接。


<!-- PAGE BREAK -->

## 附录B　13条真实槽案例（1/4，不计正文）

统一run：d54b3118c61ea4930624；问答：deepseek-flash。以下为来源首行原文（保留英文以便核验），分数不重写。时间统一转换为Asia/Shanghai。完整64位ID与slot_id随附cases-verified.json，以下使用12位ID前缀定位，前缀在本组13槽中无歧义。

### S1-01　original / 位置1

问题：who was the first coronated king of manipur at kangla
参考：Pakhangba；Pamheiba　｜　ID前缀：ef848352f36b

score=1；原始/压缩/目标=3289/3289/3289 token；2026-11-06 18:10:59（Asia/Shanghai）

Based on the provided search results, the first coronated king of Manipur at Kangla was **Pakhangba**, who ascended the throne in 33 AD according to the royal chronicle "Cheitharol Kummaba" [Document 1]. The search results also mention that "Kanglei which is now called 'Kangla' was the first capital" and that Pakhangpa gave birth to the seven clans of Meitei society [Document 2].

诊断：无诊断标记。

### S1-02　bm25_2x / 位置1

问题：who was the first coronated king of manipur at kangla
参考：Pakhangba；Pamheiba　｜　ID前缀：ef848352f36b

score=1；原始/压缩/目标=3289/1644/1644 token；2026-11-06 18:11:00（Asia/Shanghai）

Based on the provided search results, the first coronated king of Manipur at Kangla was **Pakhangba**. According to Document [1], "'Kangla' was the royal palace since the reign of Pakhangba who ascended the throne in 33 AD, according to 'Cheitharol Kummaba', the royal Chronicle of Manipur." Document [2] also states that "Kanglei which is now called 'Kangla' was the first capital" and references the reign of "Konchin Tukthapa Ipu Athoupa Pakhangpa."

诊断：无诊断标记。

### S1-03　bm25_4x / 位置1

问题：who was the first coronated king of manipur at kangla
参考：Pakhangba；Pamheiba　｜　ID前缀：ef848352f36b

score=0；原始/压缩/目标=3289/822/822 token；2026-11-06 18:11:02（Asia/Shanghai）

Based on the provided search results, the specific name of the first coronated king of Manipur at Kangla is not explicitly stated. However, Document [1] mentions that "Kanglei which is now called 'Kangla' was the first capital" and that mythological origins begin with the reign of "Konchin Tukthapa Ipu Athoupa Pakhangpa," who gave birth to the seven clans of Meitei society.

诊断：无诊断标记。


<!-- PAGE BREAK -->

## 附录B　13条真实槽案例（2/4，不计正文）

### S1-04　original / 位置1

问题：character in macbeth who is murdered and appears as a ghost
参考：Lord Banquo；Banquo　｜　ID前缀：0b6dde118f5c

score=1；原始/压缩/目标=2898/2898/2898 token；2026-11-06 18:11:37（Asia/Shanghai）

The character in Macbeth who is murdered and appears as a ghost is Banquo. According to the search results, Banquo is at first an ally to Macbeth, and the witches prophesy that Banquo will not be king himself but that his descendants will be. Later, Macbeth sees Banquo as a threat and has him murdered by two hired assassins, though Banquo's son Fleance escapes. Banquo's ghost returns in a later scene (the Banquet Scene), causing Macbeth to react with alarm during a public feast.

诊断：无诊断标记。

### S1-05　bm25_2x / 位置1

问题：character in macbeth who is murdered and appears as a ghost
参考：Lord Banquo；Banquo　｜　ID前缀：0b6dde118f5c

score=1；原始/压缩/目标=2898/1449/1449 token；2026-11-06 18:11:39（Asia/Shanghai）

Based on the search results, the character in Macbeth who is murdered and appears as a ghost is **Banquo**. Document [1] states that Macbeth "has him murdered by two hired assassins" and that "Banquo's ghost returns in a later scene [Banquet Scene], causing Macbeth to react with alarm during a public feast." Document [4] also describes the ghost of Banco (Banquo) sitting in Macbeth's place at the table and Macbeth raving at the ghost.

诊断：无诊断标记。

### S1-06　bm25_4x / 位置1

问题：character in macbeth who is murdered and appears as a ghost
参考：Lord Banquo；Banquo　｜　ID前缀：0b6dde118f5c

score=1；原始/压缩/目标=2898/724/724 token；2026-11-06 18:11:40（Asia/Shanghai）

Based on the search results, the character in Macbeth who is murdered and later appears as a ghost is **Banquo**. According to Document [1], Macbeth sees Banquo as a threat and has him murdered by two hired assassins, and "Banquo's ghost returns in a later scene [Banquet Scene], causing Macbeth to react with alarm during a public feast."

诊断：无诊断标记。


<!-- PAGE BREAK -->

## 附录B　13条真实槽案例（3/4，不计正文）

### S1-07　original / 位置10

问题：who sang the song how far is heaven
参考：Los Lonely Boys　｜　ID前缀：64a3debb5e07

score=0；原始/压缩/目标=2928/2928/2928 token；2026-11-06 18:13:56（Asia/Shanghai）

Based on the provided search results, I cannot definitively answer who sang a song titled "How Far Is Heaven." None of the documents mention a song with that exact title.

诊断：无诊断标记。

### S1-08　bm25_2x / 位置10

问题：who sang the song how far is heaven
参考：Los Lonely Boys　｜　ID前缀：64a3debb5e07

score=1；原始/压缩/目标=2928/1463/1464 token；2026-11-06 18:13:58（Asia/Shanghai）

Based on the provided search results, none of the documents contain information about a song titled "How Far Is Heaven." The results discuss songs such as "If Heaven Wasn't So Far Away" (recorded by Rhett Akins and later Justin Moore), "Heaven" (by Los Lonely Boys and by Warrant), "The Nearest Thing to Heaven" (by Bunny Walters), "Far from Heaven" (a film), and "Little Bit of Heaven" (by Lisa Stansfield), but none mention "How Far Is Heaven" or identify who sang it.

诊断：首行有明确否认，但官方分数为 1。

### S1-09　bm25_4x / 位置10

问题：who sang the song how far is heaven
参考：Los Lonely Boys　｜　ID前缀：64a3debb5e07

score=1；原始/压缩/目标=2928/732/732 token；2026-11-06 18:13:59（Asia/Shanghai）

Based on the provided search results, none of the documents contain information about a song titled "How Far Is Heaven." The results mention songs such as "If Heaven Wasn't So Far Away," "Heaven" by Los Lonely Boys, "The Nearest Thing to Heaven," and "Over the Hills and Far Away," but none of these match the song in your question. Therefore, the search results do not provide an answer.

诊断：首行有明确否认，但官方分数为 1。

### S1-10　original / 位置5

问题：who sang the song how far is heaven
参考：Los Lonely Boys　｜　ID前缀：64a3debb5e07

score=0；原始/压缩/目标=2928/2928/2928 token；2026-11-06 18:13:03（Asia/Shanghai）

Based on the provided search results, there is no song titled "How Far Is Heaven." However, the search results do contain information about several songs with "Heaven" in the title, including:

诊断：参考答案不在首行、拼成一行后才会被同一评分函数记为 1。


<!-- PAGE BREAK -->

## 附录B　13条真实槽案例（4/4，不计正文）

### S1-11　original / 位置20

问题：who sang the song how far is heaven
参考：Los Lonely Boys　｜　ID前缀：64a3debb5e07

score=0；原始/压缩/目标=2928/2928/2928 token；2026-11-06 18:15:51（Asia/Shanghai）

Based on the search results, I cannot definitively answer who sang a song titled "How Far Is Heaven." The provided documents discuss several songs with "Heaven" in the title, but none is exactly "How Far Is Heaven."

诊断：参考答案不在首行、拼成一行后才会被同一评分函数记为 1。

### S1-12　original / 位置1

问题：when did the astros change from the national league to the american league
参考：2013；March 31, 2013　｜　ID前缀：eea8ae864c0e

score=1；原始/压缩/目标=2841/2841/2841 token；2026-11-06 18:12:37（Asia/Shanghai）

The Astros moved to the American League West division in 2013, after spending their first 51 seasons in the National League. It was announced that 2012 would be the last season for the Astros in the NL, and the move was a condition for the sale to the new ownership group.

诊断：无诊断标记。

### S1-13　bm25_4x / 位置1

问题：when did the astros change from the national league to the american league
参考：2013；March 31, 2013　｜　ID前缀：eea8ae864c0e

score=0；原始/压缩/目标=2841/708/710 token；2026-11-06 18:12:40（Asia/Shanghai）

The Astros moved to the American League after the 2017 American League Championship Series, where they defeated the Boston Red Sox 3–1 in the ALDS; this was the Astros' fifth appearance in a League Championship Series and their first since transferring from the National League to the American League.

诊断：无诊断标记。

可复查来源：reports/stage1-supplement/cases.md与canonical predictions.jsonl。本报告13条槽不代表13道独立问题，且不能替代尚缺的阶段二/三完整逐条记录。


<!-- PAGE BREAK -->

## 附录C　量化7B方法、运行与核验（不计正文）

### C.1　固定条件与预算口径

样本为已有gold_at_0语料的首条NQ记录，question/index预先固定，输入完整20文档，gold只在输出冻结后评价。该1题独立于100题BM25统计；历史压缩器为LLaMA-2-7B-Chat，本条件为Mistral-7B-v0.1 Q4_K_M（7,241,732,096参数）。官方LongLLMLingua提交5a4c78ae18ab17a98cf997e8259354e546081d64的排序、文档过滤、动态预算、阈值与迭代删词和组装未改，适配器仅替换初始化、tokenizer与因果评分后端。

| 项目 | 固定值 |
| --- | --- |
| 运行环境 | Python3.13.5；torch2.8.0+cpu；llama-cpp-python0.3.16；CPU-only，2线程 |
| 模型与上下文 | Q4_K_M GGUF；n_ctx4096；n_batch128；n_ubatch64；logits_all=True；seed42 |
| 算法 | rate0.5/0.25；iterative_size200；动态比率0.3；condition_compare=True；question after；原文档顺序 |
| 过滤与组装 | context/token过滤开启，sentence过滤关闭；context_budget=+100；concate_question=False |
| 计数和预算 | Mistral计数：上下文3451，含问题3462；标准上下文预算1725/862；上游软目标1721/860 |
| 资源与计时 | 加载3.48s；2×/4×压缩816.95/354.14s；进程峰值RSS9.14GiB；两档无预算超限 |

两档输出1629/806均低于两种预算，不作压缩后强裁。评分调用最大上下文1871/1071，小于4096，未隐藏截输入。模型加载前要求MemAvailable>7.8GiB；单进程锁防并发，默认监测并保留3GiB可用内存，不足即退出75。RSS是进程内存，不等于4,368,438,912字节权重文件。

### C.2　评分适配器、回放范围与稳定性

GGUF词表重建SentencePiece解码，保留问题前缀与文档的token边界。适配器的legacy-cache形状张量仅记录token标记；真正llama.cpp KV只复用未变前缀，其他情况重算。跨窗口裁KV、padding和批输入不支持。保存的68次算法评分调用可用记录的逐token损失重放上游控制流程并重建同一输出；该回放检查输入/缓存/输出契约，不重新计算模型NLL。

数值稳定性限制：原CPU可选repack/extra-buffer路径后续独立重复探针出现NLL最大差0.020716、logits差0.619009；最初局部检查通过不能说明后端可稳定重复。禁用extra buffers并清除KV后，短序列12次、247-token序列与改变续写检查差为0，但完整4×运行因3GiB可用内存保护终止，未得到该条件的完整压缩结果。因此1629/806仅是已完成运行的真实记录个案，不是稳定配对基准。具体内核原因尚未定位；证据见sources/7b-numeric-followup/的诊断、CHECKS-PASSED与SAFETY_STOP。

评分吞吐只在token-loss-check.json的短序列测得约25.91 token/s（1.003s）；算法两档实际评分token总数23368/10462、排序前向129.30/127.24s、细粒度前向683.61/224.69s，具有缓存与上下文依赖，不外推一般吞吐或与CUDA速度比较。


<!-- PAGE BREAK -->

## 附录C续　复现工作流与校验（不计正文）

### C.3　命令与文件工作流

命令以下述固定目录布局为前提：run_pilot_v3.py、gguf_adapter_v3.py、replay_recorded_nll_v3.py、analyze_pilot_v3.py同目录；旁置pinned/、mistral-tokenizer-from-gguf.model及GGUF模型；数据脚本固定读取/workspace/g14-local-main/repo/data/raw/nq-open-20_total_documents_gold_at_0.jsonl.gz。报告随附四脚本为已核对哈希的来源副本，代码/权重资源在完整课程材料中按清单配置。

原运行入口：cd /workspace/g14-local-7b；依次执行 venv/bin/python run_pilot_v3.py → venv/bin/python replay_recorded_nll_v3.py → venv/bin/python analyze_pilot_v3.py。入口无CLI参数，默认输出final-validated/。为保留基线，复跑应先把上述代码与资源布局复制到新的工作目录，使用同一解释器调用新目录的三个脚本，而不在已有final-validated上重复运行。预期输出为两档core-result、compressed文本、评分scoring-trace、记录损失回放与CSV；模型加载约3.48s，两档压缩合计约19.52分钟，非一般机器耗时保证。

### C.4　版本、哈希与结果定位

权重分发：TheBloke/Mistral-7B-v0.1-GGUF；文件mistral-7b-v0.1.Q4_K_M.gguf；revision d4ae605152c8de0d6570cf624c083fa57dd0d551；SHA-256：
ce6253d2e91adea0c35924b38411b0434fa18fcb90c52980ce68187dbcbbe40c。

run_pilot_v3.py SHA-256：
d22d4eebba0ee254e62935ddf29d20d52ae35943b314eea8d83fc8a782e3ba2d
gguf_adapter_v3.py SHA-256：
c37a902922af224b94c1634132fa9380ed6e5af15294b03a9443b9f7bfab9067

官方prompt_compressor.py SHA-256：
814e02e8dfaf33c2cd91d3990c0ecd9c42c1cb11ca57b665730bcf8fb2e4a2a4
GGUF导出SentencePiece文件SHA-256：
0860d72fa3a673cad8405045ae8fe0de2b2f41c23a1cf261152035bdcb7d3f8c

压缩2×文本SHA-256：
2acbd10f5f140e71ff7394967bb5a2bab547c4c91ed046092467863fa89b50ab
压缩4×文本SHA-256：
15a8b6607908885f0f07af572e2316dfa25459ab7146e2865b3027bde786efbd

直接证据位于sources/7b-final-validated/：VERIFIED-SUCCESS.json、RUN-MANIFEST.json、runtime.json、comparison-analysis.json、ppt-results-table.csv、ppt-case-excerpts.json及scoring-trace.jsonl。artifact-sha256.json登记32项文件，报告整合时文件哈希复核一致；这不表示模型前向数值可稳定重复。后续数值探针与保护退出证据另存sources/7b-numeric-followup/，不替代本例压缩数值。剩余脚本与资源哈希见RUN-MANIFEST。
