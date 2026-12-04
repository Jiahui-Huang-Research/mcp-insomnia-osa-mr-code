from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path.cwd()
METHODS = ROOT / "材料方法"
RAW = ROOT / "原始数据"
MAIN = ROOT / "正文图表"
REQ = METHODS / "required_deliverables"
FINAL_REPORT = METHODS / "材料收集报告.docx"
DECISION_DOC = REQ / "analysis_decision_log.docx"
PHENO_DOC = REQ / "phenotype_definition_notes.docx"

TEAL = "2D5B78"
TEAL_LIGHT = "DDECEF"
NAVY = "15262F"
SLATE = "526169"
AMBER = "F4E4BA"
GRAY = "E9ECEE"
RED = "A33C3C"


def read_table(path: Path, delimiter="\t"):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fnum(value, digits=3, scientific_cut=1e-3):
    if value in (None, "", "NA"):
        return "NA"
    try:
        x = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(x):
        return "NA"
    if x != 0 and abs(x) < scientific_cut:
        return f"{x:.2e}"
    return f"{x:.{digits}f}"


def set_east_asia_font(text_object, font_name="微软雅黑"):
    r_pr = text_object._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), font_name)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_text(cell, text, bold=False, color=NAVY, size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = "Arial"
    set_east_asia_font(r)
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_row_cant_split(row):
    """Keep each logical table row on one page in Word/LibreOffice."""
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def add_table(doc, headers, rows, widths=None, font_size=8.2):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    set_row_cant_split(hdr)
    for idx, header in enumerate(headers):
        set_cell_text(hdr.cells[idx], header, bold=True, color="FFFFFF", size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(hdr.cells[idx], TEAL)
        set_cell_margins(hdr.cells[idx])
        if widths:
            hdr.cells[idx].width = widths[idx]
    for ridx, values in enumerate(rows):
        row = table.add_row()
        set_row_cant_split(row)
        for idx, value in enumerate(values):
            set_cell_text(row.cells[idx], value, size=font_size)
            if ridx % 2 == 1:
                set_cell_shading(row.cells[idx], "F4F7F8")
            set_cell_margins(row.cells[idx])
            if widths:
                row.cells[idx].width = widths[idx]
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def set_default_font(style, western="Arial", east_asia="微软雅黑", size=10.5, color=NAVY):
    style.font.name = western
    set_east_asia_font(style, east_asia)
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(color)


def configure_document(doc: Document, title: str):
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.9)
    sec.bottom_margin = Cm(1.8)
    sec.left_margin = Cm(2.1)
    sec.right_margin = Cm(2.1)
    sec.header_distance = Cm(0.8)
    sec.footer_distance = Cm(0.8)

    styles = doc.styles
    set_default_font(styles["Normal"], size=10.5)
    styles["Normal"].paragraph_format.line_spacing = 1.25
    styles["Normal"].paragraph_format.space_after = Pt(5)

    for name, size, color in (("Title", 27, NAVY), ("Heading 1", 19, TEAL), ("Heading 2", 14, NAVY), ("Heading 3", 11.5, TEAL)):
        style = styles[name]
        set_default_font(style, size=size, color=color)
        style.font.bold = True
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(6)

    if "Caption CN" not in styles:
        cap = styles.add_style("Caption CN", WD_STYLE_TYPE.PARAGRAPH)
        set_default_font(cap, size=9, color=SLATE)
        cap.font.italic = False
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(9)

    header = sec.header.paragraphs[0]
    header.text = title
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        run.font.name = "Arial"
        set_east_asia_font(run)
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor.from_string(SLATE)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("第 ")
    run.font.size = Pt(8.5)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)
    footer.add_run(" 页")

    doc.core_properties.title = title
    doc.core_properties.subject = "慢性疼痛与失眠/睡眠障碍共病研究的生物信息学、统计遗传学和数据审计报告"
    doc.core_properties.author = "方案二项目组（fresh rerun, 2026-08-23）"
    doc.core_properties.keywords = "MCP; insomnia; sleep apnoea; LDSC; Mendelian randomization; MRlap"

    settings = doc.settings.element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def add_toc(doc):
    doc.add_paragraph("静态章节目录（不依赖 Word 字段更新）")
    entries = [
        ["—", "执行摘要"],
        ["1", "研究问题、定位与治理边界"],
        ["2", "数据来源、完整性与表型定义"],
        ["3", "汇总统计 QC 与工具变量选择"],
        ["4", "全基因组遗传相关（LDSC）"],
        ["5", "四个固定方向的核心 MR"],
        ["6", "稳健性、异质性与异常值"],
        ["7", "MRlap 样本重叠/弱工具/winner's curse 校正"],
        ["8", "多效性、BMI 敏感性与 MVMR 可估计性"],
        ["9", "菌群—炎症—免疫机制证据"],
        ["10", "共定位：可估计性优先于数值输出"],
        ["11", "药物与昼夜节律靶点 eQTL MR"],
        ["12", "多组学、单细胞与文献审计"],
        ["13", "Fresh rerun 与历史报告比较"],
        ["14", "综合证据分级"],
        ["15", "局限性与后续优先级"],
        ["16", "Methods、软件与可复现交付"],
    ]
    add_table(doc, ["章节", "内容"], entries, widths=[Cm(2.0), Cm(14.1)], font_size=8.6)


def add_callout(doc, title, text, fill=TEAL_LIGHT, border=TEAL):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_row_cant_split(table.rows[0])
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, top=120, start=150, bottom=120, end=150)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(title)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(border)
    r.font.size = Pt(11)
    set_east_asia_font(r)
    p2 = cell.add_paragraph(text)
    p2.paragraph_format.space_after = Pt(0)
    for run in p2.runs:
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor.from_string(NAVY)
        set_east_asia_font(run)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.25)
        p.add_run(item)


def add_figure(doc, figure_dir: str, label: str, title: str):
    path = MAIN / figure_dir / f"{figure_dir}.png"
    if not path.exists():
        raise FileNotFoundError(path)
    doc.add_picture(str(path), width=Cm(16.6))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    cap = doc.add_paragraph(style="Caption CN")
    cap.paragraph_format.keep_together = True
    cap.add_run(f"{label}　{title}")


def add_page_break(doc):
    doc.add_page_break()


def build_final_report():
    ldsc = read_table(RAW / "06_ldsc" / "ldsc_global_results_checked.tsv")
    core = [r for r in read_table(RAW / "07_mr" / "primary_mr_results_v2_checked.tsv") if r["method"].startswith("IVW")]
    all_core = read_table(RAW / "07_mr" / "primary_mr_results_v2_checked.tsv")
    sensitivity = read_table(RAW / "08_sensitivity" / "mr_full_sensitivity_checked.tsv")
    presso = read_table(RAW / "08_sensitivity" / "mr_presso_global_checked.tsv")
    radial = read_table(RAW / "08_sensitivity" / "radial_mr_results_checked.tsv")
    hetero = read_table(RAW / "07_mr" / "primary_mr_heterogeneity_v2_checked.tsv")
    egger = read_table(RAW / "07_mr" / "primary_mr_egger_intercept_v2_checked.tsv")
    bmi = read_table(RAW / "10_pleiotropy_bmi" / "bmi_adiposity_exclusion_sensitivity.tsv")
    mrlap = read_table(RAW / "09_mrlap" / "mrlap_results_checked.tsv")
    strict = read_json(RAW / "11_mechanisms" / "mediation_mr_qc_checked.json")
    relaxed = read_json(RAW / "11_mechanisms" / "mediation_mr_qc_relaxed_checked.json")
    fdr_mech = read_table(RAW / "11_mechanisms" / "mediation_fdr_significant_checked.tsv")
    coloc = read_table(RAW / "12_coloc" / "coloc_estimability_checked.tsv")
    target_qc = read_json(RAW / "13_drug_targets" / "drug_target_mr_qc_checked.json")
    target_results = read_table(RAW / "13_drug_targets" / "drug_target_mr_results_checked.tsv")
    target_sig = [r for r in target_results if float(r["fdr_bh"]) < 0.05]
    target_avail = read_table(RAW / "13_drug_targets" / "target_and_circadian_availability.tsv")
    omics = read_table(RAW / "14_multiomics" / "multiomics_resource_audit.tsv")
    lit = read_table(METHODS / "literature_audit" / "literature_innovation_audit.tsv")
    status = read_table(METHODS / "analysis_status_matrix.tsv")
    hist = read_table(METHODS / "historical_comparison.tsv")
    source_table = read_table(MAIN / "Table1_data_sources" / "Table1_data_sources.csv", delimiter=",")
    integrity = read_json(RAW / "02_qc" / "file_integrity_qc_summary.json")
    validation = read_table(METHODS / "validation" / "key_result_validation.tsv")

    labels = {
        ("MCP_Johnston2019", "Neale_insomnia_proxy"): "MCP→Neale失眠代理",
        ("Jansen_insomnia_liability", "MCP_Johnston2019"): "Jansen失眠liability→MCP",
        ("MCP_Johnston2019", "FinnGen_R11_OSA"): "MCP→FinnGen R11 OSA",
        ("FinnGen_R11_OSA", "MCP_Johnston2019"): "FinnGen R11 OSA→MCP",
    }

    doc = Document()
    configure_document(doc, "方案二｜材料收集与分析复核报告")

    # Cover
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(78)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("方案二")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = RGBColor.from_string(TEAL)
    set_east_asia_font(r)
    title = doc.add_paragraph(style="Title")
    title.add_run("慢性疼痛与失眠/睡眠障碍共病研究\n材料收集与分析复核报告")
    sub = doc.add_paragraph()
    sub.paragraph_format.space_before = Pt(8)
    sub.add_run("生物信息学分析 · 统计遗传学复核 · 数据审计 · R语言科研可视化 · Methods与可复现性").font.size = Pt(12)
    doc.add_paragraph("Fresh rerun｜2026-08-23｜Asia/Shanghai")
    doc.add_paragraph().paragraph_format.space_after = Pt(30)
    add_callout(
        doc,
        "报告定位",
        "所有分析从底层公开数据和经核验的本地来源重新计算。历史 DOCX 数字仅用于事后比较，不作为输入或目标。Jansen 2019 失眠 liability 与 Neale UKB field 1200 代理在全流程中严格分离。",
    )
    doc.add_paragraph().paragraph_format.space_after = Pt(80)
    p = doc.add_paragraph("交付根目录：正文图表｜补充材料图表｜材料方法｜原始数据")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.runs[0].font.color.rgb = RGBColor.from_string(SLATE)
    add_page_break(doc)

    doc.add_heading("目录", level=1)
    add_toc(doc)
    add_page_break(doc)

    # Executive summary
    doc.add_heading("执行摘要", level=1)
    doc.add_paragraph(
        "本轮工作完成了从来源核验、汇总统计QC、全局LDSC、四方向双样本MR、多方法敏感性、MRlap、BMI/多效性、机制筛查、靶点MR、多组学状态审计到论文级图表的全链条复核。"
    )
    add_callout(
        doc,
        "最重要结论",
        "优先支持 Jansen 失眠遗传易感性增加 MCP，以及 MCP 增加 FinnGen R11 OSA 风险；OSA→MCP 为较弱、异质性和 BMI 敏感的次级信号；MCP→Neale 失眠代理未获支持。没有形成经多重校正和有效共定位共同支持的菌群—炎症—疾病完整链。",
        fill=AMBER,
        border="8A6419",
    )
    add_bullets(doc, [
        f"数据完整性：审计 {integrity['audited_files']} 个文件、{integrity['total_observed_bytes']:,} bytes，失败 {integrity['failed_files']}。",
        "全局遗传相关：MCP—Neale代理 rg=0.0586；MCP—OSA rg=0.3824；Neale代理—OSA rg=0.0646，均为正向且达到统计学显著。",
        "四方向IVW由独立脚本从SNP级协调数据复算，4/4在1×10⁻¹²容差内通过。",
        "MRlap仅针对MCP—Neale代理：校正未造成方向翻转，两个方向的观测—校正差异检验均不显著。",
        f"严格机制层：{strict['primary_estimates']}项主要估计、{strict['fdr_significant_primary_estimates']}项FDR候选、完整链0；宽松细胞因子层有{relaxed['candidate_chains']}条可组合链，但名义/FDR方向一致完整链仍为0。",
        f"靶点/昼夜节律层：{target_qc['estimated_target_outcome_pairs']}项single-lead whole-blood eQTL估计、{target_qc['fdr_significant_pairs']}项FDR信号；缺pQTL和有效区域coloc，不能转译为药物疗效证据。",
        "创新性边界：MCP→OSA已有2025年直接MR；当前贡献是FinnGen R11更新、表型边界、敏感性复核、阴性证据和可复现审计整合。",
    ])
    add_figure(doc, "Figure1_study_overview", "图1", "审计式遗传证据流程：确认性主分析优先，探索性转化在验证之后")
    add_page_break(doc)

    # Background and governance
    doc.add_heading("1 研究问题、定位与治理边界", level=1)
    doc.add_heading("1.1 核心研究问题", level=2)
    add_bullets(doc, [
        "MCP与失眠/OSA是否具有可量化的全基因组共享遗传基础？",
        "四个预先固定方向的因果效应在多种MR方法、异常值处理和BMI注释后是否保留？",
        "菌群、炎症因子和免疫表型能否形成方向一致、经FDR支持的完整机制链？",
        "炎症/昼夜节律基因的whole-blood cis-eQTL能否提供可复核的靶点优先级，同时保留pQTL/coloc缺口？",
    ])
    doc.add_heading("1.2 三条硬边界", level=2)
    add_table(doc, ["边界", "执行规则", "对结论的影响"], [
        ["Jansen vs Neale", "Jansen仅作失眠暴露工具；Neale仅作代理结局/LDSC/MRlap", "禁止把Neale结果外推为Jansen全量结局"],
        ["历史结果", "仅事后比较；不导入分析、不设为目标", "差异时以fresh rerun和SNP级验证为准"],
        ["可估计性", "缺必需字段/参考资源时标记Not estimable/Not executed", "保留NA和影响说明，不生成替代性伪结果"],
    ], widths=[Cm(3.1), Cm(7.0), Cm(6.0)])
    doc.add_heading("1.3 研究创新边界", level=2)
    doc.add_paragraph(
        "文献审计显示，疼痛—失眠、MCP—OSA、MiBioGen—失眠和菌群—免疫—失眠等方向已有发表研究。本项目不使用“首次发现”措辞；增量价值在于严格表型分层、FinnGen R11更新、MRlap与完整敏感性复核、阴性/不可估计结果保留，以及一对一图—数据—代码追溯。"
    )

    # Data
    doc.add_heading("2 数据来源、完整性与表型定义", level=1)
    doc.add_paragraph(
        "所有来源均记录下载URL/发布日期/访问时间/本地SHA-256或完整流检查状态。压缩包执行CRC或全流解压测试；GWAS Catalog使用2026-08-03批量发布和本地官方API缓存进行一致性核验。"
    )
    source_headers = list(source_table[0].keys()) if source_table else []
    keep = source_headers[:6]
    if keep:
        rows = [[r.get(k, "") for k in keep] for r in source_table]
        add_table(doc, keep, rows, font_size=7.2)
    doc.add_heading("2.1 关键表型", level=2)
    add_table(doc, ["数据", "本轮角色", "关键限制"], [
        ["Johnston 2019 MCP / GCST008512", "核心暴露与结局；N=387,649", "连续性状效应尺度"],
        ["Jansen 2019 insomnia / GCST007988", "公开显著关联构建liability暴露", "含23andMe受控数据；无公开全量结局/LDSC/MRlap"],
        ["Neale UKB field 1200", "代理结局、LDSC、MRlap；N=360,738", "代理表型，不能称Jansen"],
        ["FinnGen R11 G6_SLEEPAPNO", "OSA暴露与结局；50,200 cases/401,484 controls", "芬兰祖源；SAIGE log-odds尺度"],
        ["MiBioGen all-hits", "taxon工具级探索", "不是每个taxon全基因组summary"],
        ["eQTLGen significant cis-eQTL", "whole-blood表达代理", "显著行产品，不支持密集区域coloc"],
    ], widths=[Cm(4.2), Cm(6.1), Cm(5.8)])

    # QC
    doc.add_heading("3 汇总统计QC与工具变量选择", level=1)
    doc.add_paragraph(
        "MCP、Neale代理与OSA从全量汇总统计读取，经字段规范化、rsID/染色体/位置核验、HapMap3对齐、无效/重复/非双等位行处理后，分别写出1,193,087、1,129,077和1,199,709行分析输入。"
    )
    add_callout(
        doc,
        "LD独立性说明",
        "确认性工具采用P<5×10⁻⁸、F>10、HapMap3和预设10 Mb物理距离剪枝。因项目内没有可合法、可追溯的基因型LD参考用于PLINK clumping，本步骤明确不称r²<0.001 clumping。",
        fill=GRAY,
    )
    iv_counts = Counter((r["exposure"], r["selection_stage"]) for r in read_table(RAW / "03_instruments" / "core_instrument_selection_funnel.tsv"))
    retained = Counter()
    for (exp, stage), count in iv_counts.items():
        if stage.startswith("retained"):
            retained[exp] += count
    add_table(doc, ["暴露", "暴露侧预筛SNP", "确认性/探索性", "独立性方法"], [
        [exp, count, "确认性", "10 Mb物理剪枝；非r² clumping"] for exp, count in retained.items()
    ])

    # LDSC
    add_page_break(doc)
    doc.add_heading("4 全基因组遗传相关（LDSC）", level=1)
    doc.add_paragraph(
        "三对预先指定性状使用EUR LD score参考进行双性状LDSC。MCP—OSA的共享遗传成分明显高于另两对；交叉性状截距用于识别重叠/相关误差，但不单独解释为因果。"
    )
    ldsc_rows = []
    for r in ldsc:
        ldsc_rows.append([
            f"{r['trait1']} — {r['trait2']}", fnum(r["rg"], 4), fnum(r["rg_se"], 4), fnum(r["pvalue"]),
            f"{fnum(r['cross_trait_intercept'],4)} ({fnum(r['cross_trait_intercept_se'],4)})",
            f"{r['summary_snps_trait1']}/{r['summary_snps_trait2']}",
        ])
    add_table(doc, ["性状对", "rg", "SE", "P", "交叉截距（SE）", "SNP数"], ldsc_rows, font_size=7.8)
    add_figure(doc, "Figure2_global_ldsc", "图2", "三对预先指定性状的全局遗传相关及95%置信区间")
    doc.add_paragraph(
        "区域/分层/S-LDSC未执行：缺少与祖源、版本和功能注释匹配的annotation LD scores/baseline模型，且Jansen无公开全量统计。全局rg不能被解释为炎症或神经通路驱动。"
    )

    # Core MR
    add_page_break(doc)
    doc.add_heading("5 四个固定方向的核心MR", level=1)
    core_rows = []
    for r in core:
        label = labels[(r["exposure"], r["outcome"])]
        core_rows.append([label, r["nsnp"], fnum(r["beta"], 4), fnum(r["se"], 4), fnum(r["pvalue"]), "IVW-MRE"])
    add_table(doc, ["方向", "SNP", "β", "SE", "P", "方法"], core_rows)
    add_figure(doc, "Figure3_core_bidirectional_MR", "图3", "四个核心方向的IVW效应（保留原表型尺度）")
    add_bullets(doc, [
        "MCP→Neale代理：β=-0.0243，P=0.799，未获支持；只适用于field 1200代理。",
        "Jansen liability→MCP：β=0.1102，P=9.20×10⁻¹²，多方法方向一致，列为优先支持；Jansen是公开显著暴露工具。",
        "MCP→FinnGen R11 OSA：β=1.0137，P=1.13×10⁻¹⁰，多方法一致，列为优先支持；属于更新/复核而非首次发现。",
        "OSA→MCP：β=0.0567，P=0.0154；异质性、weighted mode和BMI剔除均提示不稳健，列为次级。",
    ])
    doc.add_heading("5.1 独立IVW验证", level=2)
    add_table(doc, ["方向", "报告β", "独立β", "绝对差", "结果"], [
        [labels[(r["exposure"], r["outcome"])], fnum(r.get("primary_beta"), 12), fnum(r.get("recalculated_beta"), 12), fnum(r.get("abs_diff_beta"), 3), r.get("validation_status", "")]
        for r in validation
    ], font_size=7.4)

    # Sensitivity
    doc.add_heading("6 稳健性、异质性与异常值", level=1)
    sens_methods = {"MR-RAPS", "Contamination mixture"}
    sens_rows = []
    for r in sensitivity:
        if r["method"] in sens_methods:
            sens_rows.append([r["pair"], r["method"], r["nsnp"], fnum(r["beta"], 4), fnum(r["se"], 4), fnum(r["pvalue"])])
    add_table(doc, ["方向", "方法", "SNP", "β", "SE", "P"], sens_rows, font_size=7.5)
    add_figure(doc, "Figure4_multimethod_MR", "图4", "IVW、稳健估计与校正方法的方向一致性")
    doc.add_heading("6.1 MR-PRESSO与radial MR", level=2)
    presso_map = {(r["exposure"], r["outcome"]): r for r in presso}
    radial_map = {(r["exposure"], r["outcome"]): r for r in radial}
    diag_rows = []
    for key, label in labels.items():
        pr = presso_map[key]
        rr = radial_map[key]
        diag_rows.append([label, pr["outlier_count"], fnum(pr["global_pvalue"]), rr.get("outlier_count", rr.get("radial_outlier_count", "")), rr.get("status", "Complete")])
    add_table(doc, ["方向", "PRESSO异常值", "Global P", "Radial异常值", "状态"], diag_rows)
    doc.add_paragraph(
        "本轮MR-PRESSO异常值数为MCP→Neale 5、Jansen→MCP 2、MCP→OSA 0、OSA→MCP 4；radial MR分别为5、8、1、6。不同异常值方法识别集合不完全一致，因此原始、单方法和联合剔除结果全部保留。"
    )

    # MRlap
    doc.add_heading("7 MRlap样本重叠/弱工具/winner's curse校正", level=1)
    doc.add_paragraph(
        "MRlap 0.0.3.3仅使用MCP与Neale代理的全量HM3汇总统计，参数为P<5×10⁻⁸、10,000 kb物理剪枝、MR_reverse=10⁻³。样本重叠比例不手工输入，而由交叉性状LDSC截距估计。结果为标准化尺度，不能与主MR的原始效应尺度直接等量比较。"
    )
    add_table(doc, ["方向", "IV", "观测β（SE）", "观测P", "校正β（SE）", "校正P", "差异P"], [
        [r["direction_id"], r["m_IVs"], f"{fnum(r['observed_effect'],4)} ({fnum(r['observed_effect_se'],4)})", fnum(r["observed_effect_p"]), f"{fnum(r['corrected_effect'],4)} ({fnum(r['corrected_effect_se'],4)})", fnum(r["corrected_effect_p"]), fnum(r["p_difference"])]
        for r in mrlap
    ], font_size=7.4)
    add_callout(doc, "MRlap解释", "两个方向的观测—校正差异检验均不显著。MCP→Neale校正后仍不显著；Neale代理→MCP校正后为正向，但这不是Jansen 1.331M全量GWAS结果。")

    # Pleiotropy/BMI
    doc.add_heading("8 多效性、BMI敏感性与MVMR可估计性", level=1)
    add_table(doc, ["方向", "原SNP", "剔除", "保留", "剔除后β", "SE", "P/95%CI"], [
        [labels[(r["exposure"], r["outcome"])], r["original_nsnp"], r["removed_nsnp"], r["retained_nsnp"], fnum(r["beta"],4), fnum(r["se"],4), f"{fnum(r.get('pvalue',''))}; [{fnum(r['ci_lower'],3)}, {fnum(r['ci_upper'],3)}]"]
        for r in bmi
    ], font_size=7.3)
    doc.add_paragraph(
        "剔除6个BMI/脂肪相关OSA工具后，OSA→MCP的95%CI跨0（对应P约0.054），进一步支持其“次级、非稳健”分级。Jansen→MCP剔除2个BMI/肥胖相关工具后仍稳健。正式MVMR因缺共同SNP的协变量beta/SE/等位基因矩阵、LD和条件强度而不可估计；目录标签不被转换为MVMR输入。"
    )

    # Mechanism
    doc.add_heading("9 菌群—炎症—免疫机制证据", level=1)
    add_table(doc, ["分析层", "主要估计", "名义P<0.05", "FDR<0.05", "候选链", "完整名义/FDR链"], [
        ["严格：细胞因子P<5×10⁻⁸", strict["primary_estimates"], strict["nominal_primary_estimates"], strict["fdr_significant_primary_estimates"], strict["candidate_chains"], "0 / 0"],
        ["探索：IL6/TNF P<5×10⁻⁶", relaxed["primary_estimates"], relaxed["nominal_primary_estimates"], relaxed["fdr_significant_primary_estimates"], relaxed["candidate_chains"], "0 / 0"],
    ])
    add_figure(doc, "Figure5_mechanism_evidence_journey", "图5", "机制证据从大规模筛查收敛到0条完整验证链")
    single_snp_fdr = sum(float(r.get("nsnp", 0) or 0) == 1 for r in fdr_mech)
    doc.add_paragraph(
        f"严格层的{strict['fdr_significant_primary_estimates']}项FDR结果来自免疫表型候选，其中{single_snp_fdr}项为单SNP估计；多条表型共享先导位点。它们是后续全summary、独立队列和区域共定位的候选清单，不构成{strict['fdr_significant_primary_estimates']}个独立机制。"
    )

    # Coloc
    add_page_break(doc)
    doc.add_heading("10 共定位：可估计性优先于数值输出", level=1)
    add_table(doc, ["层级", "候选", "状态", "缺失输入", "PPH4"], [
        [r["analysis_tier"], r["candidate"], r["status"], r["required_but_missing"], r["PPH4"]]
        for r in coloc
    ], font_size=7.2)
    add_callout(
        doc,
        "为何不报告历史PPH4=0.0338",
        "当前合法输入无法满足严格coloc对合格位点、兼容MAF/性状方差和密集区域统计的要求。历史数字未被导入；本轮formal coloc结论是Not estimable，而不是“阴性PPH4”。",
        fill=GRAY,
    )

    # Targets
    add_page_break(doc)
    doc.add_heading("11 药物与昼夜节律靶点eQTL MR", level=1)
    doc.add_paragraph(
        f"10个请求基因中，7个具有合格全基因组显著HM3 cis-eQTL；共得到{target_qc['estimated_target_outcome_pairs']}项single-lead Wald ratio，{target_qc['fdr_significant_pairs']}项通过BH FDR。PER1、PER2、TNF不可估计；PER3→Neale代理因结局位点缺失未估计。"
    )
    add_figure(doc, "Figure6_drug_target_eQTL_MR", "图6", "whole-blood cis-eQTL靶点估计与不可估计状态")
    add_table(doc, ["基因", "结局", "β", "SE", "P", "FDR", "证据边界"], [
        [r["target_gene"], r["outcome"], fnum(r["beta"],4), fnum(r["se"],4), fnum(r["pvalue"]), fnum(r["fdr_bh"]), "single-lead whole-blood eQTL"]
        for r in target_sig
    ], font_size=7.6)
    add_callout(
        doc,
        "靶点转化边界",
        "ARNTL→Neale代理、ARNTL→OSA和CLOCK→MCP的FDR信号仅代表whole-blood表达代理的探索性关联；没有pQTL、密集区域eQTL coloc或药理学方向验证，不能据此提出临床药物重定位结论。",
        fill=AMBER,
        border="8A6419",
    )

    # Omics and literature
    doc.add_heading("12 多组学、单细胞与文献审计", level=1)
    add_table(doc, ["资源", "状态", "输入", "成功", "失败/说明"], [
        [r["resource"], r["status"], r["input_count"], r["success_count"], r["notes"]]
        for r in omics
    ], font_size=7.0)
    doc.add_paragraph(
        "eQTLGen本地映射完成。VEP、Open Targets和Enrichr的网络/API失败如实保留为Partial；GTEx、Azimuth和FUMA/MAGMA未执行。任何历史多组学注释均未被移植为本轮结果。"
    )
    doc.add_heading("12.1 与既有研究的关系", level=2)
    lit_rows = [[r["topic"], r["year"], r["pmid"], r["title"], r["novelty_impact"]] for r in lit]
    add_table(doc, ["主题", "年", "PMID", "论文", "创新影响"], lit_rows, font_size=6.8)

    # Historical comparison
    doc.add_heading("13 Fresh rerun与历史报告比较", level=1)
    doc.add_paragraph(
        "以下比较仅在全部新分析完成后进行。差异不会被“修正”为历史值；fresh结果、当前软件日志和SNP级独立验证优先。"
    )
    add_table(doc, ["模块", "指标", "历史值", "fresh值", "处理"], [
        [r["module"], r["metric"], r["historical_value"], r["fresh_value"], r["fresh_result_precedence"]]
        for r in hist
    ], font_size=6.7)
    add_bullets(doc, [
        "主IVW效应与历史报告接近，但权威依据是fresh harmonized SNP级复算。",
        "MR-PRESSO的Jansen→MCP和OSA→MCP异常值数与历史报告不同；采用本轮2和4个。",
        "MRlap在官方软件重跑后接近历史数字，但采用本轮SE、P和差异检验。",
        "历史coloc PPH4不具备当前有效输入支持，故不作为fresh结果。",
        "靶点模块由历史12项/0个FDR扩展为本轮20项/3个FDR；必须同时增加eQTL-only、single-lead、无pQTL/coloc限制。",
    ])

    # Evidence grading and limitations
    doc.add_heading("14 综合证据分级", level=1)
    add_table(doc, ["结论", "分级", "依据", "边界"], [
        ["Jansen失眠liability→MCP", "优先支持", "IVW、median、mode、MR-RAPS、conmix方向一致", "公开显著暴露工具；异质性；无全量Jansen结局"],
        ["MCP→FinnGen R11 OSA", "优先支持", "IVW、Egger、median、MR-RAPS、conmix一致", "FinnGen R11更新；非首次；无独立OSA复现/MVMR"],
        ["OSA→MCP", "次级/非稳健", "原始IVW名义显著", "异质性、mode、异常值和BMI剔除敏感"],
        ["MCP→Neale代理", "未获支持", "主MR与MRlap校正均不显著", "不能外推为MCP→Jansen"],
        ["菌群—炎症完整链", "未获支持", "严格/探索层完整链均0", "输入层级和弱细胞因子工具限制"],
        ["formal coloc", "不可估计", "缺合格严格位点/兼容密集区域输入", "不报告历史PPH4"],
        ["eQTL靶点信号", "探索性", "20项中3项FDR", "single-lead blood eQTL；无pQTL/coloc"],
    ], font_size=7.0)
    doc.add_heading("15 局限性与后续优先级", level=1)
    add_bullets(doc, [
        "申请Jansen 2019/23andMe授权全量summary，以同一失眠表型重跑结局MR、LDSC和MRlap。",
        "补充合法的1000G EUR或等效PLINK参考，以r²<0.001、10 Mb重新clump四个主方向。",
        "获取独立且字段完整的OSA GWAS，预先规定复制判据。",
        "为MVMR准备共同SNP的BMI/情绪/吸烟/活动beta、SE、等位基因和匹配LD矩阵。",
        "获取每个MiBioGen taxon全基因组summary、较大炎症GWAS和731免疫表型完整区域统计。",
        "获取版本化GTEx/单细胞参考、MAGMA执行程序/注释/LD与大规模pQTL，分别完成组织/细胞富集、基因分析和蛋白层验证。",
    ])

    # Reproducibility
    doc.add_heading("16 Methods、软件与可复现交付", level=1)
    doc.add_paragraph(
        "完整Methods见“材料方法/Methods_可复现分析方法.md”。R 4.4.1；关键包版本包括MRPRESSO 1.0、RadialMR 1.2.4、mr.raps 0.4.3、TwoSampleMR 0.7.9、GenomicSEM 0.0.5、MRlap 0.0.3.3。Python与LDSC环境、命令日志、sessionInfo和软件版本表均随包提供。"
    )
    add_table(doc, ["交付层", "数量/状态", "追溯入口"], [
        ["正文图", "6张；每张PDF/SVG/600dpi TIFF/300dpi PNG+数据+caption+contract+R", "正文图表；figure_traceability_table.tsv"],
        ["补充图", "9张；同上", "补充材料图表；visual_qa_checklist.tsv"],
        ["正文/补充表", "4/15；CSV+XLSX", "正文图表；补充材料图表"],
        ["固定文件名", "134项要求；最终审计", "required_filename_audit.tsv"],
        ["核心数值验证", "四方向4/4 PASS", "validation/key_result_validation.tsv"],
        ["分析状态", "Complete/Partial/Not estimable/Not executed", "analysis_status_matrix.tsv"],
    ])
    doc.add_heading("16.1 建议复现顺序", level=2)
    doc.add_paragraph(
        "00–07来源/QC → 08–10核心MR/独立验证/LDSC → 11–13免疫/机制/靶点 → 14、18敏感性 → 15、24 MRlap → 16–17多效性与多组学 → 19 coloc状态 → 20–23图表、验证和版本。固定文件名R入口位于“材料方法/R_scripts_required”。"
    )
    doc.add_heading("16.2 最终结语", level=2)
    add_callout(
        doc,
        "可发表叙事建议",
        "将论文主线定位为：失眠遗传易感性→MCP与MCP→OSA的优先支持，OSA→MCP的谨慎次级信号，以及机制/coloc/靶点证据在严格门槛下的系统收敛。强调审计、更新复核和阴性证据整合，而不是机制首次发现。",
    )

    doc.save(FINAL_REPORT)
    return FINAL_REPORT


def build_decision_doc():
    decisions = read_table(METHODS / "preflight" / "analysis_decision_log.tsv")
    doc = Document()
    configure_document(doc, "方案二｜分析决策日志")
    doc.add_heading("分析决策日志", level=0)
    doc.add_paragraph("本文件记录来源材料与用户请求之间的冲突、采用规则及科学影响。用户请求优先；历史文件只作为审计来源。")
    headers = ["conflict_id", "topic", "source_a", "source_b", "adopted_rule", "impact"]
    rows = [[r.get(h, "") for h in headers] for r in decisions]
    add_table(doc, ["ID", "主题", "来源A", "来源B", "采用规则", "影响"], rows, font_size=6.8)
    doc.add_heading("当前关键决策", level=1)
    add_bullets(doc, [
        "Jansen 2019仅作为公开显著暴露工具；Neale field 1200仅作代理结局/LDSC/MRlap。",
        "历史数字不进入fresh分析；差异以当前结果和SNP级验证为准。",
        "10 Mb步骤称物理剪枝，不称r² clumping。",
        "缺必需输入的分析标记Not estimable/Not executed并说明影响。",
    ])
    doc.save(DECISION_DOC)


def build_phenotype_doc():
    audit = read_table(RAW / "01_source_metadata" / "data_source_audit_checked.tsv")
    doc = Document()
    configure_document(doc, "方案二｜表型定义说明")
    doc.add_heading("表型定义与使用边界", level=0)
    add_callout(doc, "最重要边界", "Jansen 2019 insomnia liability与Neale UKB field 1200 insomnia proxy是不同来源、不同角色的表型；任何Neale结果不得标为Jansen。")
    doc.add_heading("核心表型角色", level=1)
    add_table(doc, ["表型", "研究/端点", "本轮角色", "允许的分析", "禁止表述"], [
        ["MCP", "Johnston 2019 / GCST008512", "核心暴露与结局", "四方向MR、LDSC、MRlap", "不得解释为单一疼痛部位"],
        ["Jansen失眠liability", "Jansen 2019 / GCST007988", "公开显著关联暴露工具", "Jansen→MCP", "不得称已有全量Jansen结局、LDSC或MRlap"],
        ["Neale失眠代理", "UKB field 1200", "代理结局/暴露", "MCP→Neale、全局LDSC、MRlap", "不得与Jansen合并命名"],
        ["OSA", "FinnGen R11 G6_SLEEPAPNO", "核心暴露与结局", "MCP↔OSA、LDSC", "不得称独立外部复制"],
    ], font_size=7.5)
    doc.add_heading("来源审计记录", level=1)
    if audit:
        headers = list(audit[0].keys())
        preferred = [h for h in ("phenotype", "trait", "study", "accession", "sample_size", "role", "status", "limitations") if h in headers]
        if len(preferred) < 3:
            preferred = headers[:7]
        rows = [[r.get(h, "") for h in preferred] for r in audit]
        add_table(doc, preferred, rows, font_size=6.8)
    doc.add_heading("效应尺度", level=1)
    add_bullets(doc, [
        "MCP/Neale为其原GWAS连续/二元建模定义下的beta；Jansen公开工具效应按liability暴露解释。",
        "FinnGen OSA为SAIGE病例—对照log-odds尺度；MR beta不可与连续性状beta直接比较大小。",
        "MRlap输出为标准化尺度（SD outcome per SD exposure），只作敏感性。",
        "eQTL靶点输出为whole-blood表达代理的Wald ratio，不代表蛋白剂量或药物干预。",
    ])
    doc.save(PHENO_DOC)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["report-only", "support-only", "all"], required=True)
    args = parser.parse_args()
    made = []
    if args.mode in {"report-only", "all"}:
        made.append(str(build_final_report()))
    if args.mode in {"support-only", "all"}:
        build_decision_doc()
        build_phenotype_doc()
        made.extend([str(DECISION_DOC), str(PHENO_DOC)])
    print(json.dumps({"created": made}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
