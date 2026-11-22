# 便携包装器与原始脚本的差异

`original-proof/` 中的文件与已核验运行使用的脚本、官方算法、分词器逐字节相同，哈希见该目录 `SHA256SUMS.txt`。本包装器 `portable/run_mistral7b_cpu.py` 是另一份文件，只改路径/环境检查，不修改官方 `get_ppl` 或压缩算法。

相对 `run_pilot_v3.py` 的实质差异：

1. 增加 `argparse`：`--help`、`--dry-run`、`--gguf`、`--artifacts`、`--hash-gguf`；默认即为 dry-run。
2. 不在导入或启动时打开 `model-run.lock`，不导入 `llama_cpp`，不加载 GGUF。
3. GGUF 路径来自 `--gguf` 或环境变量 `MISTRAL7B_GGUF`，而不是写死的同目录文件名。
4. 产物目录来自 `--artifacts` 或仓库内 `reports/7b-final-validated/`，并且只读核验哈希，不写入。
5. NQ gzip 可通过 `MISTRAL7B_NQ_GZ` 覆盖；不存在时说明可改用已提取的 `nq-input.json`，而不是假定 `/workspace/g14-local-main/repo/data/raw/...`。
6. 拒绝 `--run`，以免在校验阶段启动新的模型作业。

没有改 `gguf_adapter_v3.py`、`replay_recorded_nll_v3.py`、`analyze_pilot_v3.py` 或 `pinned/llmlingua/*`。
