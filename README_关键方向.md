# 关键方向共定位：MCP–OSA 与 MCP–失眠

完成日期：2026-11-12。这里的“方向”沿用稿件的 MR 方向；**共定位本身不推断因果方向**。

## 分析范围和输入

| 比较 | 数据集 | 样本量 | 定位 |
|---|---|---:|---|
| MCP–OSA | MCP 全量 GWAS；FinnGen R11 `G6_SLEEPAPNO` | MCP 387,649；OSA 50,200 病例、401,484 对照 | 稿件关键方向 |
| MCP–FinnGen 失眠 | MCP 全量 GWAS；FinnGen R11 `F5_INSOMNIA` | MCP 387,649；失眠 5,763 病例、445,483 对照 | **独立表型验证**，不能代替 Neale field 1200 |
| MCP–Neale field 1200 | 两份 UK Biobank 来源的全量 GWAS | Neale 360,738 | 原稿表型；样本重叠未校正，**不报告正式共定位概率** |

以标准 LD clumping 后的 44 个 MCP lead 变异各取 ±500 kb。44 个 lead 全部成功从 GRCh37 转换到 GRCh38；其中两窗口相互重叠，因此对应 43 个不重叠的基因组区段。区域内使用密集汇总统计，不对区域 SNP 再做 LD clumping 或按 P 值筛选。仅保留双等位单碱基变异、坐标及等位基因匹配、MCP INFO≥0.8 且两研究等位基因频率差≤0.2 的记录，并排除重复映射位点。每窗口纳入 1,459–4,360 个匹配变异。

使用 R `coloc` 5.2.3 的 `coloc.abf` 单因果信号模型。设置 `p1=p2=1×10⁻⁴`，主分析 `p12=1×10⁻⁵`，并以 `1×10⁻⁶`、`1×10⁻⁴` 比较先验敏感性。模型假定每一性状在给定窗口内至多有一个因果变异；未做多信号精细定位。

## 结果

| 比较 | 双性状在同窗口均有 P<5×10⁻⁸ | 主先验下 PP.H4≥0.5 | 主先验下最高 PP.H4 | 严格先验下最高 PP.H4 | 解释 |
|---|---:|---:|---:|---:|---|
| MCP–OSA | 2/44 | 7/44，其中 2 个≥0.8 | 0.890（`rs574599582`） | 0.447 | 提示性信号；没有对先验稳健的阳性窗口 |
| MCP–FinnGen 失眠 | 0/44 | 0/44 | 0.246（`rs6869446`） | 0.032 | 独立表型验证未提供明确共定位支持，统计效能有限 |

OSA 比较中，两种性状均达到全基因组显著的窗口为 `rs2587363` 和 `rs10992729`。其主先验 PP.H4 分别为 0.517、0.473；将 `p12` 收紧至 `1×10⁻⁶` 后分别降至 0.097、0.082。主先验下 PP.H4 最高的 `rs574599582` 窗口，OSA 匹配变异的最小 P=4.44×10⁻⁶，收紧先验后 PP.H4 从 0.890 降至 0.447。**不能把默认先验下较高的 PP.H4 单独写为已证实共定位。**

FinnGen 失眠终点与 Neale 自报失眠问卷不同，且仅有 5,763 例病例；阴性或低 PP.H4 结果不能排除原稿 Neale 表型的局部共享遗传信号。MCP–Neale 的探索性试运行保存在 `../共定位_步骤2_MCP_Neale/探索性_样本重叠未校正/`，不能作为正式共定位证据。FinnGen 两终点虽提供独立数据来源，但与英国样本在表型定义、遗传背景及连锁不平衡结构上可能存在差异。

## 可用于正文的表述

> 为检验关键 MR 方向的局部遗传证据，我们在标准 LD clumping 所得的 44 个 MCP lead 位点周围各取 ±500 kb，分别与 FinnGen R11 的 OSA 和失眠终点开展区域共定位分析。MCP–OSA 比较中，默认先验下有 7 个窗口 PP.H4≥0.5，但将共享因果变异先验从 1×10⁻⁵ 收紧至 1×10⁻⁶ 后，所有窗口的 PP.H4 均低于 0.5。因此，这些结果仅提示可能存在共享信号，尚不足以构成稳健共定位证据。MCP–FinnGen 失眠比较中，没有窗口同时出现两性状全基因组显著信号，最高 PP.H4 为 0.246。FinnGen 失眠终点作为独立表型验证，不能等同于原研究的 Neale 自报失眠问卷；后者与 MCP 样本可能重叠，本研究未报告其未经重叠校正的正式共定位概率。

## 交付文件

- `关键方向_逐区域共定位汇总.csv`：两个 FinnGen 比较共 88 行，含每个窗口的有效 SNP 数、最小 P、PP.H3/PP.H4 和先验敏感性。
- `mcp_to_osa_all44_coloc_abf.csv`、`mcp_to_osa_all44_prior_sensitivity.csv`：OSA 原始区域结果。
- `FinnGen失眠独立验证/mcp_to_finngen_insomnia_all44_coloc_abf.csv`、`...prior_sensitivity.csv`：独立失眠表型原始区域结果。
- 两个 `...snp_posteriors.csv`：区域内每个 SNP 的条件后验概率，供复核。
- `FinnGen失眠独立验证/region_coverage.csv`、`...matched.csv`、`...liftover_audit.csv`：坐标、等位基因与覆盖审计。
- `build_key_direction_summary.py`、两个 `run_*.R` 和失眠匹配脚本：可复现处理流程。OSA 匹配脚本见 `../共定位_步骤3_MCP_FinnGen/lift_and_match.py`。

FinnGen R11 `F5_INSOMNIA` 文件来自官方 manifest 所列地址：<https://storage.googleapis.com/finngen-public-data-r11/summary_stats/finngen_R11_F5_INSOMNIA.gz>。下载文件大小 813,025,928 字节；完整 gzip 读取 21,306,764 条记录；SHA-256：`65E31A00B364737C62CB5688B4FAC9EE84344D0A80F254FB7C696082E12E0C9F`。FinnGen R11 [数据格式说明](https://finngen.gitbook.io/documentation/r11/data-description)确认该汇总统计使用 GRCh38 坐标、`alt` 效应等位基因和 log(OR) β。`coloc` [数据结构说明](https://chr1swallace.github.io/coloc/articles/a02_data.html)要求使用区域密集变异；其[样本重叠说明](https://chr1swallace.github.io/coloc/articles/colocqq-tests.html)解释了原稿 Neale 比较为何不能直接用 `coloc.abf`。
