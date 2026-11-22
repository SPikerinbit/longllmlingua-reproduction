# LongLLMLingua 复现报告 · G14 / P15

2026-11-22（Asia/Shanghai）。统一完整报告，整合历史CUDA/NPU问答、100题BM25证据诊断与已完成的量化Mistral-7B官方算法运行个案。

## 最终文件
- `report.pdf`：15页；正文第1—6页，参考文献第7页，附录第8—15页。
- `report.md`：完整中文源稿。
- `report.docx`：可编辑文本、表格和图表。
- `build_report.py`：从随附来源生成Markdown与DOCX，未改仓库。
- `figures/compression-evidence.png`：正文图3，两面板明确区分100题BM25区间与1题Mistral token数。
- `pages/page-01.png`—`page-15.png`：最终PDF全部页面渲染。
- `SOURCES.md`、`qa/7b-claim-audit.json`、`qa/cpu-record-verification.json`、`qa/final-audit.json`：主张来源与独立核验。
- `MANIFEST.json`与`SHA256SUMS.txt`：页数、输入、产物、保留检查和文件校验。

## 实验叙事
CUDA主比较与NPU消融/效率不混合硬件批次；100题BM25定位检索预算造成的证据丢失；量化Mistral-7B的真实官方算法执行显示3451 token压至1629/806时，4×虽满足预算却删掉完整姓名中的Wilhelm。同Mistral计数BM25在两档及匹配输出量对照中均保留全名，故不宣称此例Long优于BM25。原CPU后端后续重复探针出现数值差异；记录损失回放仅重建控制流程与输出，不证明模型前向稳定。禁用extra buffers条件仅完成局部探针，完整运行因内存保护终止；协议见附录C。只采用`final-validated`的已完成输出。13条历史真实槽案例（4题）完整保留。

## 重建报告
需要Python3、python-docx、Pillow、Noto CJK/DejaVu字体及LibreOffice。

```bash
python3 build_report.py
libreoffice -env:UserInstallation=file:///tmp/lo-g14-final --headless --convert-to pdf --outdir . report.docx
```

图3生成脚本为`qa/draw_integrated.py`。检查脚本为`qa/verify_cpu.py`、`qa/verify_7b.py`、`qa/final_check.py`。核验只读取保存记录与数值诊断，不重新计算模型NLL或新增LLM推理。量化7B实际执行命令、文件布局、环境版本、内存预留与哈希列于报告附录C；完整运行代码及大资源由课程总材料另行组织，本报告不打包权重。

## 实际仍缺的资料
四名成员姓名/实际分工与成员2—4个人核验确认尚未提供，未代填。历史阶段二/三完整逐条回答、阶段四完整回答及压缩/问答缓存与校验和仍未取得；CUDA型号和阶段四CANN未登记。量化7B目前为1题两档压缩条件，无新增阅读器回答或EM，不外推总体性能。

原始`g14-core-final`和`g14-20261122-cpu-extended`均保留未改。原先已存在的11月21日`g14-final`整目录已保留为`/workspace/reports/g14-final-before-20261122-1123/`，其PDF未改。本次只形成最终报告文件，没有上传、发布、Git、Release或PPT操作。
