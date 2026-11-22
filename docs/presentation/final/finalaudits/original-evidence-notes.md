## Original P8 speaker notes
本页仅历史CUDA快照；静态证据30秒。视频方案不额外朗读本页，P9统一播放60秒。
v7：P1–P7主讲300秒；证据段仅60秒，不追加引入或收尾。推荐（待成员认可）：两人主讲P1–4约150秒/P5–7约150秒，第三人操作60秒证据，第四人控时/QA协助；教师指定成员先答。四人无需每人讲一页。静态备选P8/P9各30秒；视频版先讲完P1–7，再到P9点击内嵌视频，整段60秒替换静态证据。QA90秒、换组30秒，总8分钟，均为预算未真人计时。
视频含中文合成讲解（非现场真人）和烧录中文字幕；画面已剪辑、1×原速、含短定格；样本独立补拍。CPU BM25结果已跑完，对保存回答现场评分；Long仅代码展示未执行，CUDA/NPU为历史记录，不能称完整实时重跑或新模型推理。77/77仍仅由既有pytest-full.stdout/JUnit证实，不是新视频跑出的成绩。新版视频技术参数与哈希已核实；未听验音频，Windows实际播放尚未测试。
缺口：P编号/四人登记、成员本人贡献与认可、stage2/3/4完整逐条输出及压缩/问答缓存与校验和、CUDA具体型号、阶段4 CANN、受控Cursor结果。PowerPoint桌面播放/Windows投影、真人计时未实测。
来源：core-evidence-60s.mp4、poster.png、core-evidence-60s.srt、NARRATION.md、EDIT-MAP.md（/workspace/g14-core-demo/final）；SHA256 e3be31222267724b62bc9b9d1e0c4c8026902acde62edac488f342a6e7dbee8e。
v7最终执行：主讲A P1–4合计150秒；主讲B P5–7合计150秒。第三人操作证据视频，第四人控时/QA。推荐分工未获成员本人认可。P1–7共300秒；P9内嵌视频60秒替换P8–9静态证据各30秒，不另加引入/收尾。历史GPU/NPU与77/77归因不变。PowerPoint实播、音频听验及真人计时未完成。
G3 legibility edit — former visible evidence, verbatim:
"run_id": "e8f151b9c286648caf98",
"split": "pilot",
"config": {
  "seed": 42,
  "positions": [1, 5, 10, 15, 20],
  "model": "deepseek-flash",
  "temperature": 0,
  "max_tokens": 512
}
{
  "questions": 100,
  "expected_slots": 3500,
  "success": 3500,
  "failed": 0,
  "missing": 0
}
{
  "method": "longllmlingua_2x",
  "success": 500,
  "expected": 500,
  "mean_em": 0.832
}
Full source JSON archived without alteration beside deck: notes/assets/p8-stage3-{run,coverage,summary,stats}.json. Original selected snippets preserved above; existing full source citations remain in earlier notes.
The compact fields are selected records, not a new inference/API run. Coverage3500 slots =100 questions×5positions×7methods. CUDA model was not registered; source availability limitations in existing notes retained.
P8 CURRENT: 压缩预算与答案保留 — new authentic CPU compression-only results. Earlier CUDA configuration on this physical page is archived context only, not the current figure.
Previous P8 visible content retained verbatim:

3
CUDA运行记录

B1


NLP 2026 · G14 · LongLLMLingua 复现
B1
run.json · 真实字段摘录

run: e8f151b9c286648caf98
split: pilot · seed: 42
positions: 1, 5, 10, 15, 20
model: deepseek-flash
temperature: 0 · max_tokens: 512
coverage.json · 完整性原字段

questions: 100
success / expected: 3500 / 3500
failed: 0 · missing: 0
summary.methods · Long2x原字段

success / expected: 500 / 500
mean_em: 0.832
问题级配对，2000次
100题 × 5位置 × 7方法
= 3500槽，非3500题
Source machine headline:
{"n_questions": 100, "n_slots": 1500, "string_retention_question_mean": {"original": {"n": 100, "mean": 1.0, "ci_low": 1.0, "ci_high": 1.0, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "bm25_2x": {"n": 100, "mean": 0.75, "ci_low": 0.66, "ci_high": 0.83, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "bm25_4x": {"n": 100, "mean": 0.55, "ci_low": 0.45, "ci_high": 0.65, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}}, "gold_doc_selected_question_mean": {"original": {"n": 100, "mean": 1.0, "ci_low": 1.0, "ci_high": 1.0, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "bm25_2x": {"n": 100, "mean": 0.73, "ci_low": 0.64, "ci_high": 0.82, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "bm25_4x": {"n": 100, "mean": 0.5, "ci_low": 0.4, "ci_high": 0.6, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}}, "paired_2x_minus_original_string": {"n": 100, "mean": -0.25, "ci_low": -0.34, "ci_high": -0.17, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "paired_4x_minus_original_string": {"n": 100, "mean": -0.45, "ci_low": -0.55, "ci_high": -0.35, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "paired_4x_minus_2x_string": {"n": 100, "mean": -0.2, "ci_low": -0.28, "ci_high": -0.12, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "span_decision": "Do not report a complete long-answer span-retention metric. Verbatim long_answer coverage on this 100-question pilot is 0.230. The provided 20-doc texts are not guaranteed to contain the NQ long-answer string.", "data_ceiling": {"alias_present_in_full_gold_document": {"n": 100, "mean": 1.0, "ci_low": 1.0, "ci_high": 1.0, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "any_alias_already_in_a_nongold_document": {"n": 100, "mean": 0.24, "ci_low": 0.16, "ci_high": 0.33, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "question_has_short_alias_lt_4_norm_chars": {"n": 100, "mean": 0.06, "ci_low": 0.02, "ci_high": 0.11, "bootstrap_samples": 10000, "seed": 42, "unit": "question", "confidence": 0.95}, "n_questions_alias_missing_from_gold_doc": 0, "n_questions_with_unrelated_nongold_hit": 24, "n_questions_with_short_alias": 6}, "n_cases_2x_yes_4x_no": 100}
All exact budget records summary:
{"kind": "new_experiment_compression_only", "split": "pilot", "n_question_positions": 500, "n_slots": 1500, "methods": ["original", "bm25_2x", "bm25_4x"], "positions": [1, 5, 10, 15, 20], "seed_of_split": 42, "bm25": {"k1": 1.5, "b": 0.75, "tokenization": "unicode-word-lower-v1"}, "visible_field_leaks": [], "wall_seconds_one_pass": 57.630566383999394, "smoke_repeat_wall_seconds": [], "summary": [{"method": "original", "n": 500, "mean_actual_ratio": 1.0, "mean_retention": 1.0, "budget_satisfied": 500, "budget_misses": 0, "mean_seconds": 0.006087731741870812, "p50_seconds": 0.006046416499884799, "by_position": {"1": {"n": 100, "mean_actual_ratio": 1.0, "budget_misses": 0}, "5": {"n": 100, "mean_actual_ratio": 1.0, "budget_misses": 0}, "10": {"n": 100, "mean_actual_ratio": 1.0, "budget_misses": 0}, "15": {"n": 100, "mean_actual_ratio": 1.0, "budget_misses": 0}, "20": {"n": 100, "mean_actual_ratio": 1.0, "budget_misses": 0}}}, {"method": "bm25_2x", "n": 500, "mean_actual_ratio": 2.001659249299372, "mean_retention": 0.499586643379801, "budget_satisfied": 500, "budget_misses": 0, "mean_seconds": 0.07396787024008518, "p50_seconds": 0.04876455099838495, "by_position": {"1": {"n": 100, "mean_actual_ratio": 2.001659249299372, "budget_misses": 0}, "5": {"n": 100, "mean_actual_ratio": 2.001659249299372, "budget_misses": 0}, "10": {"n": 100, "mean_actual_ratio": 2.001659249299372, "budget_misses": 0}, "15": {"n": 100, "mean_actual_ratio": 2.001659249299372, "budget_misses": 0}, "20": {"n": 100, "mean_actual_ratio": 2.001659249299372, "budget_misses": 0}}}, {"method": "bm25_4x", "n": 500, "mean_actual_ratio": 4.0060147319355845, "mean_retention": 0.24962571789637605, "budget_satisfied": 500, "budget_misses": 0, "mean_seconds": 0.035188227856087904, "p50_seconds": 0.023653143500268925, "by_position": {"1": {"n": 100, "mean_actual_ratio": 4.0060147319355845, "budget_misses": 0}, "5": {"n": 100, "mean_actual_ratio": 4.0060147319355845, "budget_misses": 0}, "10": {"n": 100, "mean_actual_ratio": 4.0060147319355845, "budget_misses": 0}, "15": {"n": 100, "mean_actual_ratio": 4.0060147319355845, "budget_misses": 0}, "20": {"n": 100, "mean_actual_ratio": 4.0060147319355845, "budget_misses": 0}}}], "records_sha256": "bbfa0b3f25eb5892ae92e2c4a4e2e04e28a05c14d731a2f7654553ecb89775c2"}
Definition: after official Lost-in-the-Middle normalize_answer, any official alias being a contiguous substring in compressed prompt. This is answer-string retention, NOT QA EM. No new QA answers and no7B/LongLLMLingua inference claim. Selection used question/document visible fields; answers evaluated only after compression.
100 fixed NQ pilot questions×5 repeated gold positions, split seed42. Question-level mean over five positions; paired bootstrap10000, seed42,95% intervals. Not500 independent examples. Original100% is the fixed dataset ceiling, not model performance.
Alias caveats:24 questions have alias hits in non-gold documents;6 have shortest normalized alias<4 chars. Reliable subset75 questions excludes these issues:2x66.7%,4x48.0%. Five positions identical because this BM25 selection is order-independent, not proof of reader or LongLLMLingua position robustness.
Raw-record verification:20 distinct questions/100 repeated slots have2x retention but4x loss; no reversed question/slot. headline.json n_cases_2x_yes_4x_no=100 is a slot count; cases JSON correctly distinguishes20 questions.
Budget denominator:1000 compressed slots (500 each BM252x/4x), all meet target; original500 records uncompressed and not counted as budgeted-compressed. Exact mean ratios2.001659249299372 and4.0060147319355845; slide rounded4decimals.
P9 video77/77 refers to original recorded event, not current test-run count. P9 unchanged.
Sources: reports/cpu-gold-retention-20261122/{headline,summary,cases-2x-vs-4x}.json; pilot-gold-retention.jsonl; reports/cpu-audit-20261122/pilot-bm25-compression-summary.json. Full methods/report text read:REPORT-DELTA-20261122.md,RESULTS-INDEX-20261122.md,QA-results-20261122.md.

## Original P9 speaker notes
左NPU原图与77/77归因不变；右上是真正内嵌的60秒视频及真实poster，放映时点击播放，不自动播放。
v7：P1–P7主讲300秒；证据段仅60秒，不追加引入或收尾。推荐（待成员认可）：两人主讲P1–4约150秒/P5–7约150秒，第三人操作60秒证据，第四人控时/QA协助；教师指定成员先答。四人无需每人讲一页。静态备选P8/P9各30秒；视频版先讲完P1–7，再到P9点击内嵌视频，整段60秒替换静态证据。QA90秒、换组30秒，总8分钟，均为预算未真人计时。
视频含中文合成讲解（非现场真人）和烧录中文字幕；画面已剪辑、1×原速、含短定格；样本独立补拍。CPU BM25结果已跑完，对保存回答现场评分；Long仅代码展示未执行，CUDA/NPU为历史记录，不能称完整实时重跑或新模型推理。77/77仍仅由既有pytest-full.stdout/JUnit证实，不是新视频跑出的成绩。新版视频技术参数与哈希已核实；未听验音频，Windows实际播放尚未测试。
缺口：P编号/四人登记、成员本人贡献与认可、stage2/3/4完整逐条输出及压缩/问答缓存与校验和、CUDA具体型号、阶段4 CANN、受控Cursor结果。PowerPoint桌面播放/Windows投影、真人计时未实测。
来源：core-evidence-60s.mp4、poster.png、core-evidence-60s.srt、NARRATION.md、EDIT-MAP.md（/workspace/g14-core-demo/final）；SHA256 e3be31222267724b62bc9b9d1e0c4c8026902acde62edac488f342a6e7dbee8e。
v7最终执行：主讲A P1–4合计150秒；主讲B P5–7合计150秒。第三人操作证据视频，第四人控时/QA。推荐分工未获成员本人认可。P1–7共300秒；P9内嵌视频60秒替换P8–9静态证据各30秒，不另加引入/收尾。历史GPU/NPU与77/77归因不变。PowerPoint实播、音频听验及真人计时未完成。
G3 compact stage-time extract: local read-only reports/stage4-ablation-efficiency/efficiency.csv, compression_seconds_p50 / api_seconds_p50 / recovery_seconds_p50; original and longllmlingua_2x, n=99 each. Visible values rounded to three decimals only. Missing original recovery remains dash, not a fabricated zero.
Full precision source CSV (all12 methods):
method,n,compression_seconds_p50,compression_seconds_p95,api_seconds_p50,api_seconds_p95,recovery_seconds_p50,recovery_seconds_p95,total_pipeline_seconds_p50,total_pipeline_seconds_p95,peak_allocated_GB
original,99,0.013859381899237633,0.016975515894591807,1.0910305499564856,1.5155129943042989,,,1.120468680979684,1.5420867950422685,
bm25_2x,99,0.10448928619734943,0.4351220230106264,1.0270111518912017,1.4259480526903643,,,1.201884328154847,1.5932346181245516,
bm25_4x,99,0.05276215588673949,0.08908925708383172,1.073361744871363,1.6776051561115308,,,1.1443343479186296,1.7322117811068891,
llmlingua_2x,99,8.2553456928581,11.376769299292937,1.2971258519683033,2.0574740234762428,,,9.627181856893003,12.451690971641801,16.246078976
llmlingua_4x,99,7.010472503956407,10.509774072980507,1.3633976310957223,2.090963462204672,,,8.44327709893696,11.797962500550783,14.639832576
longllmlingua_2x,99,5.232885384000838,6.100084499525837,1.1211388630326837,1.5816312248818576,0.023341095075011253,0.02714891154319048,6.449125320883468,7.4866623027483,16.428089344
longllmlingua_4x,99,7.383370249997824,11.943410682468674,1.049867876805365,1.7997712848242369,0.02026733197271824,0.022807950829155745,8.567682732827961,12.884603515570051,14.991865856
longllmlingua_2x_no_coarse,99,5.672149527119473,11.246486914530397,1.2379985831212252,2.0501462172949685,0.023711760994046926,0.027766204206272956,6.991176214069128,12.497405941062606,16.431027712
longllmlingua_2x_no_fine,99,4.2206061370670795,7.634750693384558,1.125133991939947,1.6301159674301744,0.023218538844957948,0.028285640757530924,5.378550958121195,8.98912662374787,16.211161088
longllmlingua_2x_no_dynamic,99,9.142823277972639,11.206794532574714,1.1777481990866363,1.8507079805480315,0.023533886997029185,0.027704312768764793,10.294203936122358,12.558976648119279,16.5668608
longllmlingua_2x_no_restrict,99,5.4414100321009755,6.195313124172388,1.1279771530535072,1.9300461239879945,0.023147608153522015,0.027563184918835755,6.721557507989928,7.699912443151697,16.443585536
longllmlingua_2x_reorder,99,5.337842357810587,10.459577316860667,1.080160974059254,1.6161938979988912,0.023303383961319923,0.028385788644663987,6.530958215938881,11.653200465627014,16.593130496

Original full twelve-method raster preserved byte-for-byte inside ppt/media/image2.png and exported beside deck at notes/assets/p9-full-original-efficiency.png. Full CSV at notes/assets/p9-full-efficiency.csv. No information lost; no extra main slide.
Stage medians cannot be summed to obtain median end-to-end latency. This independent NPU batch is not the CUDA main comparison. No speedup or cross-platform equivalence inferred. CANN version not registered. Enlarged embedded60s video, poster, geometry, timing and relationships unchanged.