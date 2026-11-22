# 播放核验记录（2026-11-22）

时区：Asia/Shanghai（UTC+8）。对象为终稿演示稿与终稿 60 秒视频，字节未在核验后改写。

## 文件

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `docs/presentation/final/slides.pptx` | 8,059,881 | `f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406` |
| `docs/presentation/final/slides.pdf` | 587,322 | `1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88` |
| `evidence/core-evidence-60s.mp4` | 7,303,452 | `11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6` |
| `docs/presentation/report/report.pdf` | 988,393 | `8b41374fd4965a64b0c50960d6a4fc64e01ebf4c16b09e25b8ae4ab6dd2dbd1c` |

PPTX 内嵌 `ppt/media/media1.mp4` 与旁置 `core-evidence-60s.mp4` 哈希相同。视频 60.000 秒，900 帧，1280×720，15 fps。

## LibreOffice 只读抽查（15:10）

软件：LibreOffice Impress 25.2.3.2。方式：只读打开终稿 PPTX。

- 从第 8 页进入第 9 页后自动播放，无需点击。
- 可见新的 Mistral / Nobel、20 篇文档、约 12 倍速过程，以及结果结尾。
- 约 60 秒处结果帧保持。
- 返回再进入第 9 页会重新开始，播放有推进。
- 抽查的是若干画面，不是连续逐帧播放基准。
- 该次 GUI 未听验声音（截图工具）。

## 成片审片（与 GUI 分开）

对实际 MP4 的配音与字幕核验为同步、可听、清晰。片尾为「预算达标之外，还要检查完整人名的保留。」

## 未测项目

未经 Microsoft PowerPoint / Windows 实测。不能据此声称已解决 Windows 卡死或崩溃，也不能声称已完成连续逐帧基准。
