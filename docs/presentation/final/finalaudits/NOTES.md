# FINISH — current authoritative state

Workflow: edit; last phase: finish. Destination: local PowerPoint. 9 slides.

Native visuals and all source media/relationships/timing remain byte-preserved. Presenter-note mapping P3–7 was corrected to actual slide order; timing P1–7 now 235s, P8 55s, P9 intro10s. Only notesSlide1–7.xml changed. No generic clean/repack or old protection script run, as these conflict with byte preservation.

Current sources and provenance, superseding stale gates/specifications below:
# g1 — FIX文字修订 / pt64u

当前讲述（pt64u修订）：展示本机7B的已完成输出与部分真实过程录屏。P8：同为预算内的压缩，实体信息仍可能损失；本例4×删去Wilhelm，2×保留完整姓名。同Mistral计数预算的BM25两档均保留完整姓名，不据此宣称Long胜过BM25。P9：播放真实压缩过程片段，随后单独呈现已完成输出的“压缩结果对照”，不叙述成同一连续运行的完成。
源数据：/workspace/g14-local-7b/final-validated/PPT-DATA.txt、ppt-results-table.csv、ppt-case-excerpts.json、PROTOCOL-NOTES.md。固定首题、完整20文档，输入3451 Mistral tokens（含问题3462）；Mistral-7B-v0.1 Q4_K_M，CPU2线程、context4096、seed42。2×输出1629（2.1184775936倍），816.948130864秒，标准预算1725；4×输出806（4.2816377171倍），354.14307902秒，标准预算862。上游软目标1721/860；这些是保存下来的历史实际运行输出及计时，未事后裁切，不是后续稳定后端的配对实验。BM25同计数器预算1725/862，输出1725/862，时间0.019264501/0.007222492秒，两档保留完整姓名；匹配输出预算1629/806时，BM25输出1629/802，也保留姓名。
准确范围：仅1题的事后姓名字符串保留案例，未生成reader答案，不是QA EM，不据此推断总体正确率或方法排名。金答案未传入排序或压缩；Mistral计数不与历史DeepSeek CUDA/NPU表混算。
后续稳定性发现（父代理本次修订说明提供）：CPU优化后端存在数值不稳定，稳定后端重跑仅完成部分。已保存的2×/4×输出仍为真实历史产物，但不能称为稳定后端配对实验；记录NLL回放只能复核控制流及保存的输出，不能证实所有forward数值稳定，也不是独立全forward验证。本次不再等待新运行或环境更新。此方法限制保留于notes/source audit，不新增为演示页的纠错说明。
官方算法未修改，固定上游commit 5a4c78ae18ab17a98cf997e8259354e546081d64；adapter v3使用CPU GGUF评分及同源SentencePiece计数，原始20文档未截断。模型来源：https://huggingface.co/TheBloke/Mistral-7B-v0.1-GGUF/resolve/d4ae605152c8de0d6570cf624c083fa57dd0d551/mistral-7b-v0.1.Q4_K_M.gguf 。完整配置、哈希及历史诊断保留于RUN-MANIFEST.json、PROTOCOL-NOTES.md和original-evidence-notes.md；历史CPU100Q统计不纳入当前单题比较。
预算：P1–7 235秒，P8 55秒，P9引入10秒，共300秒；视频60秒，QA90秒，换组30秒，共480秒，仍非真人实测排练。
成片已嵌入：g14-7b-evidence-60s.mp4，60.000秒，900帧，1280×720/15fps，H.264 Constrained Baseline3.1，AAC-LC 44.1kHz立体声。SHA256 11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6；大小7303452字节。前0–36秒来自真实partial过程，12–36秒约12倍速已标注；36–60秒独立“压缩结果对照”来自已保存的final-validated历史输出，并非过程录屏那次运行的完成收尾。结尾：“预算达标之外，还要检查完整人名的保留。” 成片视听审阅PASS由父代理提供；本次独立确认内嵌字节、编码、时长和布局。Windows PowerPoint实播及真人排练未测试。
历史引用保留：original-evidence-notes.md归档原P8/P9全部旧notes及CPU100Q来源；notes/g1-build-archive.txt归档前次BUILD notes，其中过时的视频闸门和验证措辞均已由本次修订替代。

P8新增普通正文结论，表格与两句原样引文不变；P9删除配置表、68次评分回放、IDs验证，改为一条两行配置，标题“7B压缩过程”、视频小标题“过程片段与结果对照”。仅修改P8/P9及其notes，原版式与媒体几何/自动播放保留。

Validation: preview-g1-text.pptx SHA256 616f80b5df9f6b70d793e868793940760a107dad4b0eed9fcfd70d6958810421. Schema OK, overlap none, P8–9 render reviewed. Only four XML parts changed; all others byte-identical to input, P1–7 identical to original start. Raw video picture/timing and all rels/media untouched. Existing theme 等线/等线 Light not on box; no font substitution written. No new runs, installs, media replacements, FINISH, publication or delivery performed.

## MEDIA FIX completed
视频来源：/workspace/g14-final-video-7b/final/SHOT-MAP.md；/workspace/g14-final-video-7b/supplement/FACTUAL-AUDIT.md。过程源7b-compression-stable-v3.mkv SHA256 20fac817a2f3cef2f5bbc79ad142bc2ad9aba7196b6bb9e9dda4eddb5894a32a。使用其20–26秒、43.5–49.5秒原速及72–360秒12倍速区间。后续稳定性情况详见FACTUAL-AUDIT；不将记录NLL回放等同全forward稳定性验证。
P8/P9 native slide XML unchanged. Embedded video/poster replaced in place, retaining all internal rels and canonical p:timing / ppaction://media unchanged. No FINISH or publication in this phase.

Media FIX validation: candidate preview-g1-media.pptx SHA256 a861a1d37533cffac2e7dc5993b1c4544db8ca43ba97e4c7beb4744dfeb694f7. Changed exactly media1.mp4, image3.png and notesSlide8/9.xml. All native slide XML and all rels unchanged. ZIP-extracted MP4 hash matches supplied final asset; decoder and ffprobe/header/keyframe/faststart checks PASS. Schema OK, overlap none, P9 new poster render inspected. Active media gate is now cleared for FINISH; earlier BUILD/text-FIX pending statements are historical. Do not run old protect-g1.py: it would restore old media. FINISH should use preview-g1-media.pptx as byte-preserving source and preserve P1–7/native accepted edits, all rels and P9 timing/hlink.


## Final visual inspection
All nine full-slide renders reviewed. No clipping/collision or new unreadable body/table. Titles >=28, body >=20 and tables >=18; preserved slide identifiers/footer chrome 10–18pt exempt. P1 original paper raster microtext preserved; P9 protected poster contains small supplemental text, with main evidence repeated natively on P8 and in the supplied reviewed video. 等线/等线 Light theme fonts not installed; names retained for Windows intent. Windows PowerPoint playback and human rehearsal not tested.

## Historical planning archive — superseded where inconsistent
# G14 final presentation — internal storyboard only

## Workflow / state
- Workflow: edit. Last phase: storyboard. Destination: PowerPoint. Surface: local PPTX.
- No slide edits, additions, deletions, reordering, media changes, or publication in this phase. `start.pptx` is a byte-identical source copy. `template/` is immutable; `unpacked/` currently identical to it. `preview.pptx` is an internal unchanged-layout repack, not a deliverable.
- Eventual single deliverable: `NLP2026_G14_P15_最终汇报.pptx` (or neutral `slides.pptx`). Never label as 扩展版, CPU扩展版, checkpoint, or a second presentation. Parent sends no intermediate versions and requests no storyboard approval for edit workflow.
- One coherent 9-slide story: problem → method → experiments → conclusions → concrete run evidence. No extension divider or extra page.

## Input integrity / protections
- Start: /workspace/g14-presentation-v11-userstyle-cpu/slides.pptx; SHA256 4066b57e776b912b636c98f56f27c270ee9f4013b4c17254c69f99201eaa5a42 (verified).
- Owner microedited base: /home/box/agent-data/agents/7d5da9fa-b840-41e4-83aa-5e753e0be5fb/attachments/bcac2bd03495c3e8702b948768790a66c30cb6f180914babf81ea0fdca89332c.pptx; SHA256 746a283d6314469df05afc81068d07a50efbecc5bb2b397ff79dfcc4a120d6ce (verified only; not used to reset current slides).
- Preserve P1–7 and all user-removed URLs/disclaimers/citation strips; do not restore them. No opportunistic redesign. Original raster detail on P1 remains.
- Preserve enlarged P9 video box exactly: x6.667in, y1.893in, w6.666in, h3.75in (inventory rounded coordinates; actual existing XML geometry must be retained, not recreated from these rounded numbers). Existing embedded media, poster, timing60000ms, rels and internal embedding untouched until a verified new video is supplied. Old media SHA prefix 3192f… is the brief's protected baseline, not independently re-identified here.
- Source deck notes P8/P9 archived verbatim in `original-evidence-notes.md`, including earlier historical provenance and CPU100Q audit sources. Retain their citations when rewriting current notes; superseded timing/video statements must be explicitly marked historical, not left as current instructions.
- No access to repo or excluded result directories; no source code modifications. Old compliance work folder not modified or read in this phase.

## Layout catalog (source grid examined)
- Paper figure + setup: slide1.xml; original paper schematic with compact local setup.
- Corpus example + baseline table: slide2.xml; code/data block left, comparison right.
- Method diagram + actual code: slide3.xml; coarse/fine mechanism alongside implementation.
- Budget validation + discrepancy table: slide4.xml; authentic run fields and exception evidence.
- Main result table + paired CI plot: slide5.xml; historical CUDA aggregate and interval plot.
- Ablation forest + timing plot: slide6.xml; historical NPU diagnostics in two data panels.
- Result synthesis + real failure excerpt: slide7.xml; historical result/CI above case and contribution.
- Evidence table/plot + case: slide8.xml; refocus existing data-heavy evidence canvas, not a new layout family. Replace former CPU100Q retention chart with native 7B table and actual compression excerpts.
- Configuration + enlarged embedded video: slide9.xml; left configuration/verification, right protected video region.
- Layout diversity kept; no adjacent identical skeletons and no cards wall. All 9 positions retain their original slideN.xml mapping.

## Storyboard / exact minimal change set
|P|Point / title|Layout / file|Action|Spoken budget|
|---|---|---|---|---|
|1|LongLLMLingua 复现 — problem and motivation|paper figure + setup / slide1.xml|KEEP all slide parts|15s|
|2|数据与基线 — dataset and baseline protocol|corpus + table / slide2.xml|KEEP|30s|
|3|压缩方法 — coarse/fine question-conditioned compression|method + code / slide3.xml|KEEP|35s|
|4|预算验收 — counted tokens and real discrepancies|validation + discrepancy / slide4.xml|KEEP|30s|
|5|主要结果 — historical CUDA EM comparison|table + CI / slide5.xml|KEEP; do not pool Mistral counts|50s|
|6|消融与效率 — historical NPU diagnosis|forest + timing / slide6.xml|KEEP|40s|
|7|结果与边界 — historical evidence synthesis and contribution|synthesis + failure case / slide7.xml|KEEP; spoken bridge to actual local compression|35s|
|8|本地压缩实测 — compression/quality tradeoff on the actual 7B run|native table + paired actual excerpts / slide8.xml|EDIT, g1|55s|
|9|7B 运行记录 — concrete run and checks|configuration + enlarged embedded video / slide9.xml|EDIT, g1, media gated on verified final60s|10s intro +60s video|

- Exactly one build group: **g1 = P8–9**. No build work on P1–7. Do not add a third slide just to fill a group.
- Narration including P8 and P9 intro =300s (P1–7 235s + P8 55s + P9 intro10s); video60s; QA90s; changeover30s =480s total. This replaces inherited notes claiming P1–7 alone300s. It is a budget, not a measured rehearsal. P8 is now actively narrated evidence, not an optional appendix.
- P7→P8 spoken bridge: “主实验给出质量与效率的整体变化；下面看同一压缩流程在本机7B上的真实输出。” Do not present the new condition as the historical Llama2 or DeepSeek result.

## P8 exact build specification
- Short title: 本地压缩实测. Keep source chrome, B1 identifier, spacing rhythm, native high-density evidence; no summary banner or citation strip.
- Single inline setup line at20pt: `Mistral7B · 4位量化 · CPU 2线程 · 1题/20文档 · 原文3451 tokens` (shorten naturally if needed without hiding sample/model).
- Upper native table, minimum18pt; six columns: 档位 / 方法 / 输出 / 预算 / 耗时(s) / 完整姓名. Four rows:
  - 2× / Long / 1629 / 1725 / 816.95 / 保留
  - 2× / BM25 / 1725 / 1725 / 0.019 / 保留
  - 4× / Long / 806 / 862 / 354.14 / 丢失
  - 4× / BM25 / 862 / 862 / 0.007 / 保留
- Actual ratios2.118× and4.282× should be clearly displayed with the Long output counts (combine as `1629 (2.118×)` and `806 (4.282×)` if table width permits, otherwise one concise native line under table). Ratios must not be confused with requested2×/4× settings.
- Table's budget is normalized context-only Mistral ruler, not raw upstream accounting. Both Long outputs pass without post-hoc clipping. Source includes question3462; normalized context only3451. Exact upstream soft targets1721/860 belong in notes.
- Lower paired real excerpt area, not cards. Question, if space: `who got the first nobel prize in physics`. 2× excerpt: `The first Nobel Prize in Physics was awarded in 1901 to Wilhelm Conrad Röntgen`. 4× excerpt: `The first Nob Prize in Physics was in 1901 Conrad Röntgen`. Highlight actual missing `Wilhelm` by emphasis on the intact2× name; never fabricate a deleted-word insertion inside4× text. Retain authentic `Nob` in4×.
- Name header `完整姓名` or `姓名字符串` is necessary metric naming, not “accuracy.” BM25 retains full name at both normalized budgets. Do not claim Long beats BM25. Same-output-budget BM25 checks1629/802 tokens (limits1629/806) also retain name; place in notes/report, not a second table.
- Speaker synthesis: more compression reduces processing work here but removes part of the answer name. This is a post-hoc string-retention case, not reader generation/QA EM, not a100-question estimate, not a general statistical result.
- Current CPU100Q BM25 analysis moves to speaker notes/report without loss: original100%, 2×75% [66,83], 4×55% [45,65], question-bootstrap95% CIs; 20/100 questions retained2×/lost4× and0 reverse. Budgets:2.0017× and4.0060×, zero overrun each0/500;1500 compression-only slots total,1000 BM25 slots. Preserve complete original notes/provenance from `original-evidence-notes.md`. Do not merge these statistics into the new1-question table.

## P9 exact build specification / video gate
- Title `7B 运行记录`; right caption `4× 压缩实录`. Retain video box geometry exactly. Do not resize/shrink/rebuild it or publish a placeholder.
- Left side refocus old historical NPU stage-median table into concise current configuration + authentic validation: Mistral-7B-v0.1/Q4_K_M, CPU2 threads, context4096, seed42; original validated run peakRSS9.14GiB, model load3.48s;68/68 actual scoring calls independently replay-match. Use readable native20pt text/table18pt. Full numeric and backend details in notes.
- Replace ambiguous standalone77/77 badge with current scoring-call validation label, explicitly `68次评分回放一致`; do not call this68 questions or independent inference repetitions. Existing77/77pytest and historical NPU timings remain archived/provenanced in notes; P6/P7 already retain historical efficiency context.
- Verification notes: causal-loss cross-entropy max error1.42157e-5, changed-continuation cached/fresh max0; token IDs, causal loss calls, output text and re-tokenized IDs match recorded-NLL replay; no source context truncation, scoringctx<4096. Replay is independent control-flow replay of the recorded run, not a new bitwise inference rerun. Official upstream algorithm unchanged, adapterv3 backend; pinned commit in sources below.
- Final video is currently NOT supplied/ready. Preserve all current video bytes/poster/relationships/timing for now. Build of media replacement may begin only after parent provides final actual recording plus verification. Do not use inherited old BM25/code-only video as evidence of actual7B inference, and do not deliver it as final.
- New video must show genuine4× repeat execution with explicitly labeled accelerated runtime, then actual output/budget/checks; only use metrics measured in that recorded repeat on screen. Do not pass original validated354.14s as repeat timing unless repeat evidence actually gives it. State speed-up on compressed runtime segment, no misleading1× label. Actual60s final should include Chinese narration/subtitles as supplied and verified.
- New media acceptance: duration60000ms/internal embedding/no external links;720p15fps H264 ConstrainedBaseline3.1, CABAC0, Bframes0, refs1, AAC44.1kHz, faststart; validated decoder and audio, distinct new hash, poster from real recording. Preserve PowerPoint timing targets and geometry when replacing only media/poster content. Avoid ambiguous media hyperlinks. Windows PowerPoint playback cannot be claimed tested without actual test.

## Design decisions
-16:9 13.333×7.5in. Preserve current white/green006C39/dark text262626/brownA13F0B visual language and source fonts. Existing visible runs on P7–9 use Noto Sans CJK SC; keep each existing face and inherited font, including owner's Windows theme intention (brief reports 等线). Do not normalize/retheme all slides or download fonts.
- New titles≥28pt (current30); body≥20pt; table≥18pt. Tiny unchanged source footer/raster detail are legacy protected elements, not excuses to add new microtext. Use natural short noun phrases, not repeated claim banners. Real table, real excerpts, real terminal video; no decorative cards, project URLs, disclaimer strips, fabricated code/plots.

## Fact sources / provenance
- Sole new7B results: `/workspace/g14-local-7b/final-validated/`. Read VERIFIED-SUCCESS.json, PPT-DATA.txt, ppt-results-table.csv, ppt-case-excerpts.json, comparison-analysis.json, PROTOCOL-NOTES.md, RUN-MANIFEST.json, artifact-sha256.json. All32 listed artifact hashes independently matched; see source-hash-check.json.
- Tokens, ratios, wall times, budgets, full-name strings, BM25 comparison: ppt-results-table.csv, ppt-case-excerpts.json, PPT-DATA.txt, comparison-analysis.json and VERIFIED-SUCCESS.json.
- CPUthreads/context/load3.481995855s: runtime.json. PeakRSS9.141555786GiB and68 actual calls: VERIFIED-SUCCESS.json (2×38calls,4×30calls). Loss error: token-loss-check.json. Cache and replay conclusions: VERIFIED-SUCCESS.json/PROTOCOL-NOTES.md. No oldfailed or retry-validated results used.
- Upstream pinned official commit:5a4c78ae18ab17a98cf997e8259354e546081d64, GGUF modelSHA256 ce6253d2e91adea0c35924b38411b0434fa18fcb90c52980ce68187dbcbbe40c; full adapter/scripts/source hashes in RUN-MANIFEST.json and artifact-sha256.json. Full manifest/model URL is retained there for notes/report, never a slide strip.
- Model source supplied in manifest: https://huggingface.co/TheBloke/Mistral-7B-v0.1-GGUF/resolve/d4ae605152c8de0d6570cf624c083fa57dd0d551/mistral-7b-v0.1.Q4_K_M.gguf
- Historical CUDA/NPU/DeepSeek and CPU100Q sources remain existing source-deck notes; original P8/P9 notes archived verbatim locally. Do not replace historical model labels or counts with Mistral ones.
- Course URL supplied by brief: https://nlp.hltbit.top/2026/materials/w01/classroom/requirements.html . No web research in storyboard phase; do not claim fresh course-page verification. Apply supplied8-minute budget and formatting requirements.

## Defects / deferred work
- P8 LEFT for g1 build: old CPU100Q visible chart not yet refocused to actual7B; current preview deliberately unchanged.
- P9 LEFT for g1 build: old historical NPU table and77/77 still visible; new genuine7B60s final media pending. Not a publishable final until replaced and verified. Preserve current embedding meanwhile.
- P1 LEFT/accepted: original raster microtext; user-protected, no opportunistic rebuild.
- P9 LEFT: real Windows PowerPoint playback/audio and human rehearsal not verified. Do not claim tested.
- No new visual defects created in storyboard (no slide edits). No fix pass, no finish clean/full pack, no upload/publication.
