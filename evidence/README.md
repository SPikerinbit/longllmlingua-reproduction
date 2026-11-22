# 演示与验收媒体

时区：Asia/Shanghai（UTC+8）。

## 当前核心实录（2026-11-22 终稿）

- `core-evidence-60s.mp4`：课程包规范文件名，字节为当日终稿成片（源名 `g14-7b-evidence-60s.mp4`）。1280×720，H.264 Constrained Baseline Level 3.1，yuv420p，15 fps，900 帧，无 B 帧，CABAC 关闭，refs=1，GOP=30；音频为 AAC-LC、44.1 kHz 立体声。时长 60.000 秒。7,303,452 字节，SHA-256 `11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6`。
- 成片把「压缩过程」和「压缩结果对照」分开：过程取自稳定后端录屏的活跃评分片段（约 12 倍速已在画面标明）；结果数字与摘录只来自已核验的 Mistral-7B CPU 单题输出，不是把 806 tokens 假写成这次录屏的终端收尾。片尾为「预算达标之外，还要检查完整人名的保留。」
- 本题为 who got the first nobel prize in physics，20 篇文档，输入 3451 tokens。LongLLMLingua 2× 输出 1629 tokens（2.118×），完整姓名 Wilhelm Conrad Röntgen 保留；4× 输出 806 tokens（4.282×），完整姓名未保留。同预算 BM25 在两档均保留全名。这是单题压缩与字符串保留观察，不是问答 EM，也不是方法总体比较。
- `core-evidence-60s.srt`：与成片同步的中文字幕。
- `poster.png`：第 9 页使用的海报，与 PPTX 内嵌 `ppt/media/image3.png` 同哈希 `e53fe62531ed410a734f79ed2c74eb17547f0ae1a0da5d5b1dfe5fd20b69a525`。
- `SHOT-MAP.md`、`FACTUAL-AUDIT.md`：镜头表与事实说明（不出现在成片画面或解说里）。
- `core-evidence-SHA256SUMS.txt`、`core-evidence-verify.json`：旁置文件校验与时长等探测信息。

当前 `docs/presentation/final/slides.pptx`（8,059,881 字节，SHA-256 `f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406`）内嵌同一 MP4（部件名 `ppt/media/media1.mp4`）。`slides.pdf` 是 9 页静态讲义（SHA-256 `1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88`），不能用来放视频。

## 播放核验（2026-11-22 15:10，Asia/Shanghai）

LibreOffice Impress 25.2.3.2 只读抽查：上述终稿 PPTX 字节与哈希未变；从第 8 页进入第 9 页后自动播放，可见 Mistral / Nobel、20 篇文档、约 12 倍速过程与结果结尾，约 60 秒结果帧保持，返回再进入会重新开始。这是抽查画面，不是连续逐帧基准。该次 GUI 未听验声音（截图工具）。成片本身的配音与字幕已在单独审片中核对为同步、可听、清晰。未经 Microsoft PowerPoint / Windows 实测。

可再次运行的终端演示入口在 `scripts/core-demo/`。

## 同日较早的 50 秒离线测试实录（历史材料）

- `local-offline-evidence.mp4`：50.000 秒，1920×1200，H.264，1,915,107 字节，SHA-256 `663ac1b50c588424dd401698dc046de9813986b39779d7edc662906941648b33`。
- `local-offline-evidence-result.webp`：实录结果截图（与运行目录原件同哈希）。
- `local-offline-evidence-result.png`：同截图的无损转存，不是另一次运行。

这是 2026-11-21 对本已推 `main` `bdb11d3b3e39523594c0ffcd6c058f6fb7bca1b4` 的离线验收演示（约 7 秒脚本 + 屏幕停留，成片 50 秒）。不是重新做模型推理。现已不再作为提交演示视频。
