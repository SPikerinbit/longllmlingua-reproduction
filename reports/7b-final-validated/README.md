# 已核验的 Mistral 7B CPU 压缩结果（不可变）

本目录是 `/workspace/g14-local-7b/final-validated/` 的逐字节副本，共 32 个结果文件，哈希与 `artifact-sha256.json` 一致。不要改这些文件。不要使用 `retry-validated` 或更早的失败输出。

这是单条 NQ 20 文档、CPU 上 Mistral-7B-v0.1 Q4_K_M 的 LongLLMLingua 压缩（2x/4x），**没有**问答生成，也**没有** EM。分词与预算尺是 Mistral，不能与历史 DeepSeek 主比较混算。不能写成与原论文 LLaMA-2-7B-Chat、CUDA/NPU 相同条件。也不要根据「BM25 保留 Wilhelm Conrad Röntgen、Long 4x 未保留」宣称新方法更优。

原始运行脚本写死了若干绝对路径，见 `reproduction/mistral7b_cpu/`。
