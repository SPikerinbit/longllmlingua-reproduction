# 事实说明（补充材料，不出现在成片画面或解说里）

## 成片里用了什么

1. 过程样本：`raw/7b-compression-stable-v3.mkv` 中前段真实启动、加载，以及文档相关性评分阶段的 NLL 前向计算。对应控制台 `/workspace/g14-local-7b/capture-4x-v3/console.log`，墙钟约 12:03:28 起。成片只用到约 12:09:13 之前的活跃评分，未使用 12:19–14:06 的停顿，也未使用 14:06 的资源守卫退出画面。
2. 压缩结果数字与摘录：只来自 `/workspace/g14-local-7b/final-validated/`。
   - 输入：固定首题、20 篇文档、3451 Mistral tokens；问题 who got the first nobel prize in physics。
   - LongLLMLingua 2×：1629 tokens，实际 2.118×，816.95 秒，全名 Wilhelm Conrad Röntgen 保留。
   - LongLLMLingua 4×：806 tokens，实际 4.282×，354.14 秒，关键句中 Wilhelm 被删，残留 Conrad Röntgen（全文中另有 Wilhelm Ostwald，不构成金答案全名保留）。
   - 同预算 BM25 在 2×、4× 两档均保留全名。
3. 成片把「压缩过程」和「压缩结果对照」分开，不把稳定后端的部分录屏接成原始后端那次完整 4× 的收尾。

## 成片没有主张的内容

- 没有把这次稳定后端录屏说成已经跑完 4× 并得到 806 tokens。
- 没有声称稳定后端通过验收、或与原始结果做了独立数值回放对齐。
- 没有读者问答，没有 EM / QA 准确率。
- 没有「Long 优于 BM25」。
- 片中以「单题 20 文档」交代样本范围，结尾改为「预算达标之外，还要检查完整人名的保留。」不把单题结果说成方法比较或总体结论。
- 后续在原始优化 CPU 后端上的扩展稳定性检查未通过；稳定后端的部分运行后来被资源守卫打断。这些事实只写在本说明里。

## 未使用的素材

- `raw/7b-compression-live.mkv`（约 109 秒，启动阶段数值检查失败）。
- `raw/7b-compression-stable-v2.mkv`（前约 180 秒也有真实评分，本片未切）。原始文件均未改写。

## 技术参数抽查

- 成片：`/workspace/g14-final-video-7b/final/g14-7b-evidence-60s.mp4`
- 修订后 SHA-256：`11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6`（7,303,452 字节）。上一版 `cf0bf827…` 仅作内部存档，不作交付。
- 60.000 s，900 帧，1280×720，15 fps，yuv420p
- H.264 Constrained Baseline，level 3.1，cabac=0，bframes=0，refs=1，keyint=30，CRF 20，VBV 2M/4M，faststart（moov 在 mdat 前）
- AAC-LC，44.1 kHz，立体声，流码率约 86 kbps（不超过 128 kbps）
- 字幕 32 px，Noto Sans CJK SC，已烧录；另附 .srt
- 配音：zh-CN-YunyangNeural，语速 +8%，既有 edge-tts 环境
