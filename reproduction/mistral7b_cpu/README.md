# 本机 CPU 上复现已核验的 Mistral 7B 压缩（便携说明）

这是课程包里对 **已完成** 单条 20 文档 NQ 压缩的可复核入口，不是历史 CUDA/NPU 上 LLaMA-2-7B-Chat 的原条件复现，也不是新的问答 EM。

## 已核验结果（不要改）

`reports/7b-final-validated/` 中 32 个文件及其哈希是最终稿所依据的结果。只使用该目录，不要使用 `retry-validated`（旧的 2x 前缀解码错误）或更早失败输出。

固定第一条 NQ、20 篇文档，Mistral-7B-v0.1 Q4_K_M，CPU 2 线程，`n_ctx=4096`：上下文 3451 token（含问题 3462）。2x：输出 1629，实际比 2.118，用时 816.95 秒，预算 1725，软预算 1721，0 次超预算。4x：输出 806，实际比 4.282，用时 354.14 秒，预算 862，软预算 860，0 次超预算。没有读者 EM。同一 Mistral 尺上，BM25 在对应预算下两处都保留完整别名 “Wilhelm Conrad Röntgen”，Long 4x 未保留；这不是方法优越性结论。68 次算法打分在独立 NLL 回放中通过；过程中上下文从未超过 4096。峰值 RSS 约 9.14 GiB，加载约 3.48 秒。第三方 4bit CPU 条件，不得与原 Llama-2 CUDA 混称为同一设置。分词尺也不得与历史 DeepSeek 主比较混用。

## 硬件与权重（包内不含 GGUF）

- 模型：Mistral-7B-v0.1 Q4_K_M，约 7.24B 参数，公开 Apache 2.0。
- 针定文件：`https://huggingface.co/TheBloke/Mistral-7B-v0.1-GGUF/resolve/d4ae605152c8de0d6570cf624c083fa57dd0d551/mistral-7b-v0.1.Q4_K_M.gguf`，4,368,438,912 字节，sha256 `ce6253d2e91adea0c35924b38411b0434fa18fcb90c52980ce68187dbcbbe40c`。
- 实测峰值约 9.14 GiB / 16 GiB 机器；建议至少再留 3 GiB 可用内存。
- 运行库记录：Python 3.13.5，`llama-cpp-python` 0.3.16，torch 2.8.0+cpu，2 线程，ctx 4096，`n_batch=128`，`n_ubatch=64`，`n_gpu_layers=0`。
- 新的压缩不调用付费 API。若要用 DeepSeek 做阅读器，需要自备密钥，本结果没有调用。

## 官方算法与适配器

官方 LLMLingua 提交 `5a4c78ae18ab17a98cf997e8259354e546081d64` 的 `prompt_compressor.py` / `utils.py` 以未修改副本放在 `original-proof/pinned/llmlingua/`。适配器 `gguf_adapter_v3.py` 提供 GGUF 因果损失，以及精确的 SentencePiece 解码前缀（v3，修复 llama.cpp 前导空格，避免吃掉上下文 token）。不要静默改官方算法文件。

## 不要直接跑 original-proof/run_pilot_v3.py

该文件会在启动时立刻抢 `model-run.lock` 并加载同目录 GGUF，NQ 路径写死为 `/workspace/g14-local-main/repo/data/raw/nq-open-20_total_documents_gold_at_0.jsonl.gz`，结果写到同级 `final-validated/`。在别人的机器上这样跑既不便携，也可能覆盖证据或与正在进行的录屏抢锁。四个工作流脚本的逐字节证明只作核验。

分析脚本 `analyze_pilot_v3.py` 若与一个 `final-validated` 目录放在同一层并被执行，会向该目录写入文件。不要把它对着只读证据目录跑。

## 便携检查（不加载模型）

在仓库根（或解压后的 `code/`）执行：

```bash
python reproduction/mistral7b_cpu/portable/run_mistral7b_cpu.py --help
python reproduction/mistral7b_cpu/portable/run_mistral7b_cpu.py --dry-run
# 若已自行下载 GGUF，只检查路径/大小，仍不加载：
python reproduction/mistral7b_cpu/portable/run_mistral7b_cpu.py --dry-run --gguf /path/to/mistral-7b-v0.1.Q4_K_M.gguf
```

缺少模型时应得到明确的路径说明，而不是回溯失败。环境变量：`MISTRAL7B_GGUF`（权重路径），`MISTRAL7B_NQ_GZ`（可选，完整 NQ gzip；否则使用已提取的 `nq-input.json`）。本入口拒绝 `--run`，避免在打包或校验时再开一次推理。

单条输入的 JSON 已在 32 个产物中。五个完整 NQ gzip 默认仍不打进课程包，许可说明见 `data/README.md`。需要完整文件时按 `python -m reproduction prepare` 并用 `manifests/resources.json` 核对。
