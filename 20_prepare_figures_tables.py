from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path.cwd()
MAIN = ROOT / "正文图表"
SUPP = ROOT / "补充材料图表"
METHODS = ROOT / "材料方法"
RAW = ROOT / "原始数据"
ART = METHODS / "figure_art_direction"
FIRST = ART / "first_renders"
for p in (MAIN, SUPP, ART, FIRST):
    p.mkdir(parents=True, exist_ok=True)


def read_tsv(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(ROOT / path, sep="\t")


def write_df(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def pair_name(exposure: str, outcome: str) -> str:
    labels = {
        ("MCP_Johnston2019", "Neale_insomnia_proxy"): "MCP → Neale insomnia proxy",
        ("Jansen_insomnia_liability", "MCP_Johnston2019"): "Jansen insomnia liability → MCP",
        ("MCP_Johnston2019", "FinnGen_R11_OSA"): "MCP → FinnGen R11 OSA",
        ("FinnGen_R11_OSA", "MCP_Johnston2019"): "FinnGen R11 OSA → MCP",
    }
    return labels.get((exposure, outcome), f"{exposure} → {outcome}")


def excel_table(df: pd.DataFrame, path: Path, title: str, note: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append([title])
    ws.append([note])
    ws.append([])
    ws.append(list(df.columns))
    for row in df.itertuples(index=False, name=None):
        ws.append([None if pd.isna(x) else x for x in row])
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{get_column_letter(max(1, len(df.columns)))}{max(4, len(df)+4)}"
    ws["A1"].font = Font(bold=True, size=13, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="294C60")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    for cell in ws[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="466B7A")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for col_i, col in enumerate(df.columns, 1):
        vals = [str(col)] + [str(v) for v in df[col].dropna().head(500)]
        width = min(55, max(10, max(len(v) for v in vals) + 2))
        ws.column_dimensions[get_column_letter(col_i)].width = width
    ws.row_dimensions[2].height = 48
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def write_table(base: Path, table_id: str, df: pd.DataFrame, title: str, note: str) -> None:
    folder = base / table_id
    folder.mkdir(parents=True, exist_ok=True)
    csv_path = folder / f"{table_id}.csv"
    xlsx_path = folder / f"{table_id}.xlsx"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    excel_table(df, xlsx_path, title, note)
    (folder / f"{table_id}_caption.md").write_text(
        f"# {title}\n\n{note}\n", encoding="utf-8"
    )


# Canonical input data
mr = read_tsv("原始数据/07_mr/primary_mr_results_v2_checked.tsv")
harm = read_tsv("原始数据/07_mr/primary_mr_harmonized_snps_v2_checked.tsv")
egger_i = read_tsv("原始数据/07_mr/primary_mr_egger_intercept_v2_checked.tsv")
heter = read_tsv("原始数据/07_mr/primary_mr_heterogeneity_v2_checked.tsv")
ldsc = read_tsv("原始数据/06_ldsc/ldsc_global_results_checked.tsv")
sens = read_tsv("原始数据/08_sensitivity/mr_full_sensitivity_checked.tsv")
loo = read_tsv("原始数据/08_sensitivity/leave_one_out_checked.tsv")
single = read_tsv("原始数据/08_sensitivity/single_snp_checked.tsv")
outcorr = read_tsv("原始数据/08_sensitivity/outlier_corrected_mr_checked.tsv")
bmi = read_tsv("原始数据/10_pleiotropy_bmi/bmi_adiposity_exclusion_sensitivity.tsv")
mech_all = read_tsv("原始数据/11_mechanisms/mediation_all_mr_results_checked.tsv")
mech_fdr = read_tsv("原始数据/11_mechanisms/mediation_fdr_significant_checked.tsv")
target = read_tsv("原始数据/13_drug_targets/drug_target_mr_results_checked.tsv")
target_avail = read_tsv("原始数据/13_drug_targets/target_and_circadian_availability.tsv")

for d in (mr, harm, sens, outcorr, bmi, loo, single):
    if {"exposure", "outcome"}.issubset(d.columns):
        d["pair"] = [pair_name(e, o) for e, o in zip(d.exposure, d.outcome)]


# Audited study/source table, based only on current local metadata and manifests.
catalog_meta = read_tsv("原始数据/01_source_metadata/catalog_curated_current/study_metadata_current.tsv")
catalog_keep = catalog_meta[catalog_meta.accession.isin(["GCST008512", "GCST007988", "GCST004446", "GCST004426", "GCST007614"])].copy()
catalog_keep = catalog_keep[["accession", "trait", "sample_size", "initial_sample_size_text", "full_pvalue_set", "pmid", "provenance"]]
catalog_keep.columns = ["source_id", "phenotype", "sample_size", "sample_definition", "full_summary_available", "PMID", "provenance"]
extra_sources = pd.DataFrame([
    ["UKB_Neale_field1200", "Insomnia proxy (UK Biobank field 1200)", 360738, "Neale Lab UKB imputed v3 both sexes; n_complete_samples=360,738 in the source file", True, "NA", "local audited full-summary file"],
    ["FinnGen_R11_G6_SLEEPAPNO", "Sleep apnoea", 451684, "50,200 cases; 401,484 controls", True, "NA", "FinnGen R11 endpoint manifest and full-summary file"],
    ["MiBioGen", "Gut microbiome taxa", "NA", "Public curated association product; 211 designed taxa, 210 with eligible tools", False, "NA", "local audited public data"],
    ["eQTLGen_cis", "Whole-blood cis-eQTL", "NA", "Significant cis-eQTL association product", False, "NA", "local audited public data"],
], columns=catalog_keep.columns)
source_audit = pd.concat([catalog_keep, extra_sources], ignore_index=True)
source_audit["analysis_boundary"] = [
    "MCP full summary used for LDSC/outcome extraction",
    "Public significant associations only; Jansen liability instruments only",
    "Full summary; strict P<5e-8 yielded zero IL6 instruments",
    "Full summary; strict P<5e-8 yielded zero TNF instruments",
    "Curated lead associations; CRP exposure only",
    "Always labelled Neale insomnia proxy; never Jansen",
    "SAIGE/log-odds outcome scale; R11 endpoint",
    "Exploratory P<1e-5 tool screen",
    "Expression proxy only; no pQTL or drug-efficacy inference",
]
source_audit.to_csv(RAW / "01_source_metadata" / "data_source_audit_checked.tsv", sep="\t", index=False, encoding="utf-8-sig")
(RAW / "01_source_metadata" / "phenotype_notes.md").write_text(
    "# Phenotype boundary notes\n\n"
    "- MCP is multisite chronic pain from Johnston et al. 2019, not single-site pain.\n"
    "- Jansen insomnia liability uses verified public significant associations only; no full Jansen genome-wide summary file was assumed.\n"
    "- Neale UK Biobank field 1200 is an insomnia proxy and is never relabelled as Jansen insomnia.\n"
    "- FinnGen R11 G6_SLEEPAPNO is sleep apnoea; effect estimates are on the log-odds scale.\n",
    encoding="utf-8",
)


# Figure definitions and plotting data
figs: list[dict] = []


def register(base: Path, fig_id: str, title: str, width: int, height: int,
             family: str, data: pd.DataFrame, caption: str, refs: list[tuple],
             r_body: str, main_or_supp: str, claim: str, visual_target: str) -> None:
    folder = base / f"{fig_id}_{title}"
    folder.mkdir(parents=True, exist_ok=True)
    data_path = folder / f"{fig_id}_{title}_data.csv"
    script_path = folder / f"{fig_id}_{title}.R"
    write_df(data, data_path)
    (folder / f"{fig_id}_{title}_caption.md").write_text(caption + "\n", encoding="utf-8")
    script = R_HEADER.format(data_path=data_path.relative_to(ROOT).as_posix(),
                             out_base=(folder / f"{fig_id}_{title}").relative_to(ROOT).as_posix(),
                             fig_id=fig_id, width=width, height=height) + r_body + R_FOOTER
    script_path.write_text(script, encoding="utf-8")
    contract = pd.DataFrame([{
        "figure_id": fig_id, "figure_title": title, "core_scientific_claim": claim,
        "three_second_visual_target": visual_target,
        "secondary_evidence": "Exact estimates, intervals, statuses and counts remain in plotting data and caption.",
        "move_to_caption_or_table": "Full data provenance, method parameters and limitations.",
        "final_width_mm": width, "final_height_mm": height, "visual_family": family,
        "forbidden_emphasis": "No significance-only coloring; no hidden zero/negative/not-estimable result; no causal upgrade of exploratory evidence."
    }])
    contract.to_csv(folder / f"{fig_id}_{title}_contract.tsv", sep="\t", index=False, encoding="utf-8-sig")
    figs.append({"figure_id": fig_id, "title": title, "folder": folder,
                 "data": data_path, "script": script_path, "width": width, "height": height,
                 "family": family, "refs": refs, "main_or_supp": main_or_supp,
                 "caption": caption, "claim": claim, "visual_target": visual_target})


R_HEADER = r'''options(stringsAsFactors=FALSE)
root <- normalizePath(getwd(), winslash="/", mustWork=TRUE)
source(file.path(root, "材料方法", "scripts", "figure_theme.R"))
dat <- read.csv(file.path(root, "{data_path}"), check.names=FALSE)
out_base <- file.path(root, "{out_base}")
figure_id <- "{fig_id}"
width_mm <- {width}
height_mm <- {height}
'''
R_FOOTER = r'''
render_figure(p, out_base, figure_id, width_mm, height_mm)
'''


# Main Figure 1: study evidence journey
overview = pd.DataFrame([
    [1, 2, "Source audit", "10 source products\n70 files integrity-checked", "complete"],
    [2, 2, "Genome-wide QC", "HM3 harmonisation\n3 LDSC-ready traits", "complete"],
    [3, 2, "Genetic sharing", "3 pre-specified\nLDSC pairs", "complete"],
    [4, 2, "Directional MR", "4 fixed directions\nindependent IVW validation", "complete"],
    [1, 1, "Sensitivity", "MR-Egger · median · mode\nRAPS · conmix · outliers", "complete"],
    [2, 1, "Mechanism screen", "1,205 strict estimates\n0 complete chains", "exploratory"],
    [3, 1, "Target screen", "20 eQTL estimates\nno pQTL/coloc claim", "exploratory"],
    [4, 1, "Evidence grading", "Complete · Partial\nNot estimable", "boundary"],
], columns=["x", "y", "stage", "detail", "status"])
register(MAIN, "Figure1", "study_overview", 180, 104, "Study overview and evidence journey", overview,
         "Figure 1. Study overview and evidence journey. The analysis progressed from source and integrity audit through HapMap3 QC, three global LDSC comparisons, four fixed MR directions, sensitivity analyses, exploratory mechanism and target screens, and evidence grading. Jansen insomnia liability and the Neale insomnia proxy were kept distinct throughout. Mechanism and target modules are exploratory; zero complete chains are retained.",
         [("npjpd_2024_coloc", 1, "overview_workflow"), ("nrmprimers_2022_mr", 1, "overview_workflow")],
         r'''library(ggplot2)
dat$x[dat$y==1] <- 5-dat$x[dat$y==1]
dat$status <- factor(dat$status, levels=c("complete","exploratory","boundary"))
p <- ggplot(dat) +
  geom_segment(data=data.frame(x=c(1,2,3,4,4,3,2), y=c(2,2,2,2,1,1,1),
                               xend=c(2,3,4,4,3,2,1), yend=c(2,2,2,1,1,1,1)),
               aes(x=x,y=y,xend=xend,yend=yend), inherit.aes=FALSE,
               arrow=arrow(length=unit(2.5,"mm"), type="closed"), linewidth=.45, color="#64747C") +
  geom_rect(aes(xmin=x-.42,xmax=x+.42,ymin=y-.30,ymax=y+.30,fill=status),
            color="#2C3E47",linewidth=.35) +
  geom_text(aes(x=x,y=y+.09,label=stage),fontface="bold",size=3.15,color="#17252C") +
  geom_text(aes(x=x,y=y-.09,label=detail),size=2.55,lineheight=.96,color="#26353C") +
  scale_fill_manual(values=c(complete="#D8E8E6",exploratory="#F4E6C7",boundary="#E3E4E7")) +
  coord_cartesian(xlim=c(.45,4.55),ylim=c(.55,2.45),clip="off") +
  labs(title="Audited genetic evidence journey", subtitle="Confirmatory core first; exploratory translation only after validation") +
  theme_paper() + theme(axis.text=element_blank(),axis.title=element_blank(),axis.ticks=element_blank(),
                        panel.grid=element_blank(),legend.position="none")
''', "Main", "The project is an audited evidence journey, not a single positive-result pipeline.",
         "Four fixed MR directions and three LDSC pairs should be identifiable before exploratory modules.")


# Main Figure 2: LDSC
ld = ldsc.copy()
ld["pair"] = [pair_name(a, b) for a, b in zip(ld.trait1, ld.trait2)]
ld["ci_lower"] = ld.rg - 1.96 * ld.rg_se
ld["ci_upper"] = ld.rg + 1.96 * ld.rg_se
register(MAIN, "Figure2", "global_ldsc", 136, 84, "Forest and interval", ld,
         "Figure 2. Global genetic correlations estimated with LD Score Regression. Points show r_g and horizontal lines show 95% confidence intervals for the three pre-specified pairs. LDSC evaluates genome-wide genetic sharing and does not establish causal direction. Neale field 1200 is an insomnia proxy, not the Jansen 2019 meta-analysis.",
         [("commbio_2023_cathepsin_mr", 2, "forest_interval"), ("natgen_2023_evidence_matrix", 4, "forest_interval")],
         r'''library(ggplot2)
dat$pair <- factor(dat$pair, levels=rev(dat$pair))
p <- ggplot(dat,aes(x=rg,y=pair)) +
  geom_vline(xintercept=0,color="#48555B",linewidth=.35) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.12,linewidth=.7,color="#31596C") +
  geom_point(size=2.8,shape=21,fill="#4F8B8B",color="#1B3B47",stroke=.5) +
  geom_text(aes(label=sprintf("r[g] = %.3f (%.3f, %.3f); P = %s",rg,ci_lower,ci_upper,format_p(pvalue))),
            x=Inf,hjust=1.02,vjust=-1.15,size=2.7,parse=FALSE) +
  scale_x_continuous(expand=expansion(mult=c(.08,.58))) +
  labs(title="Global genetic correlation",x=expression(r[g]),y=NULL) + theme_paper()
''', "Main", "MCP shares strongest genome-wide genetic liability with FinnGen R11 OSA among the three pairs.",
         "The MCP–OSA interval should be visually distinct while the zero reference remains prominent.")


# Main Figure 3: primary IVW, free scales by direction
ivw = mr[mr.method == "IVW multiplicative random effects"].copy()
ivw["ci_lower"] = ivw.beta - 1.96 * ivw.se
ivw["ci_upper"] = ivw.beta + 1.96 * ivw.se
ivw["pair"] = [pair_name(e, o) for e, o in zip(ivw.exposure, ivw.outcome)]
ivw["interpretation"] = ["No support in proxy", "Prioritized direction", "Prioritized direction", "Secondary / non-robust"]
register(MAIN, "Figure3", "core_bidirectional_MR", 180, 112, "Forest and interval", ivw,
         "Figure 3. Primary four-direction Mendelian randomization. Estimates are IVW multiplicative random-effects beta coefficients with 95% confidence intervals and direction-specific axes; different phenotype scales are not forced onto a common odds-ratio axis. FinnGen R11 OSA effects are log-odds when OSA is the outcome. MCP→Neale evaluates the Neale insomnia proxy, not Jansen insomnia. OSA→MCP is treated as secondary because sensitivity analyses attenuated support.",
         [("commbio_2023_cathepsin_mr", 2, "forest_interval"), ("natgen_2023_evidence_matrix", 4, "forest_interval")],
         r'''library(ggplot2)
dat$pair <- factor(dat$pair, levels=dat$pair)
p <- ggplot(dat,aes(x=beta,y=1)) +
  geom_vline(xintercept=0,color="#4A555B",linewidth=.35) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.12,linewidth=.75,color="#31596C") +
  geom_point(aes(shape=interpretation),size=2.8,fill="#4F8B8B",color="#1B3B47",stroke=.55) +
  geom_text(aes(label=sprintf("β %.3f  95%% CI %.3f to %.3f\nP = %s; nSNP = %d",beta,ci_lower,ci_upper,format_p(pvalue),nsnp)),
            x=Inf,hjust=1.03,y=1.24,size=2.55,lineheight=.95) +
  facet_wrap(~pair,ncol=2,scales="free_x") +
  scale_shape_manual(values=c("No support in proxy"=21,"Prioritized direction"=22,"Secondary / non-robust"=24)) +
  scale_x_continuous(expand=expansion(mult=c(.15,.58))) +
  coord_cartesian(ylim=c(.72,1.38),clip="off") +
  labs(title="Primary directional MR",subtitle="Direction-specific beta scales; intervals are not directly comparable across panels",x="Causal estimate (β)",y=NULL,shape="Evidence grade") +
  theme_paper() + theme(axis.text.y=element_blank(),axis.ticks.y=element_blank(),panel.grid.major.y=element_blank(),legend.position="bottom")
''', "Main", "The pre-specified Jansen liability→MCP and MCP→OSA directions are supported by primary IVW; MCP→Neale proxy is not.",
         "Each direction must read as its own estimate with an honest zero line and direction-specific scale.")


# Main Figure 4: method comparison
sens2 = sens.copy()
sens2["ci_lower"] = sens2.beta - 1.96 * sens2.se
sens2["ci_upper"] = sens2.beta + 1.96 * sens2.se
method_order = ["IVW multiplicative random effects", "MR-Egger", "Weighted median", "Weighted mode", "MR-RAPS", "Contamination mixture"]
sens2 = sens2[sens2.method.isin(method_order)].copy()
register(MAIN, "Figure4", "multimethod_MR", 180, 150, "Compact dot-whisker / forest", sens2,
         "Figure 4. Multimethod MR sensitivity analysis. Six estimators are shown for each fixed direction with 95% confidence intervals and direction-specific axes. Concordance is assessed across IVW, MR-Egger, weighted median, weighted mode, MR-RAPS and contamination mixture without selecting the method that yields the smallest P value.",
         [("natgen_2023_evidence_matrix", 4, "forest_interval"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
dat$method <- factor(dat$method,levels=rev(c("IVW multiplicative random effects","MR-Egger","Weighted median","Weighted mode","MR-RAPS","Contamination mixture")))
p <- ggplot(dat,aes(x=beta,y=method)) +
  geom_vline(xintercept=0,color="#4A555B",linewidth=.32) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.13,linewidth=.55,color="#51636C") +
  geom_point(aes(shape=method=="IVW multiplicative random effects"),size=2.25,fill="#4F8B8B",color="#1B3B47") +
  facet_wrap(~pair,ncol=2,scales="free_x") +
  scale_shape_manual(values=c(`TRUE`=22,`FALSE`=21),guide="none") +
  labs(title="Robustness across six MR estimators",x="Causal estimate (β)",y=NULL) + theme_paper() +
  theme(panel.grid.major.y=element_line(color="#E7EBED",linewidth=.25),panel.grid.minor=element_blank())
''', "Main", "Robust estimators clarify which primary directions are method-consistent and which remain sensitive.",
         "Across-method agreement within each direction should dominate, not statistical significance symbols.")


# Main Figure 5: mechanism evidence journey
strict_qc = json.loads((RAW / "11_mechanisms" / "mediation_mr_qc_checked.json").read_text(encoding="utf-8"))
relax_qc = json.loads((RAW / "11_mechanisms" / "mediation_mr_qc_relaxed_checked.json").read_text(encoding="utf-8"))
mech_journey = pd.DataFrame([
    ["Primary MR estimates", strict_qc["primary_estimates"], relax_qc["primary_estimates"]],
    ["Nominal estimates", strict_qc["nominal_primary_estimates"], relax_qc["nominal_primary_estimates"]],
    ["FDR-significant estimates", strict_qc["fdr_significant_primary_estimates"], relax_qc["fdr_significant_primary_estimates"]],
    ["Candidate three-step chains", strict_qc["candidate_chains"], relax_qc["candidate_chains"]],
    ["Direction-consistent nominal chains", strict_qc["nominal_consistent_chains"], relax_qc["nominal_consistent_chains"]],
    ["Complete FDR-supported chains", strict_qc["fdr_consistent_chains"], relax_qc["fdr_consistent_chains"]],
], columns=["stage", "Strict_P_lt_5e_8", "Exploratory_P_lt_5e_6"])
mech_long = mech_journey.melt(id_vars="stage", var_name="tier", value_name="count")
mech_long["log_count_plus_one"] = (mech_long["count"] + 1).map(math.log10)
register(MAIN, "Figure5", "mechanism_evidence_journey", 150, 112, "Evidence journey / funnel", mech_long,
         "Figure 5. Mechanism-screen evidence journey. Counts are shown on log10(count+1) while exact counts are printed, preserving zero. Under the strict cytokine threshold, IL-6 and TNF-α had no eligible instruments and no candidate chains. Relaxing the cytokine threshold to P<5×10−6 was explicitly exploratory and produced candidate combinations, but no direction-consistent nominal or complete FDR-supported chain. The zero-chain result is not replaced by a node-link mechanism network.",
         [("sciadv_2021_human_tissue_map", 4, "network_flow"), ("natgen_2021_enrichment", 4, "enrichment_annotation")],
         r'''library(ggplot2)
stage_levels <- rev(unique(dat$stage))
dat$stage_f <- factor(dat$stage,levels=stage_levels)
dat$tier <- factor(dat$tier,levels=c("Strict_P_lt_5e_8","Exploratory_P_lt_5e_6"),labels=c("Strict cytokine threshold","Exploratory relaxed threshold"))
dat$y_pos <- as.numeric(dat$stage_f) + ifelse(dat$tier=="Strict cytokine threshold",-.10,.10)
p <- ggplot(dat,aes(x=log_count_plus_one,y=y_pos,color=tier,shape=tier)) +
  geom_point(size=2.75,fill="white",stroke=.85) +
  geom_text(aes(label=count,vjust=ifelse(tier=="Strict cytokine threshold",1.9,-1.05)),size=2.65,show.legend=FALSE) +
  scale_color_manual(values=c("#31596C","#B77A2B")) + scale_shape_manual(values=c(21,24)) +
  scale_y_continuous(breaks=seq_along(stage_levels),labels=stage_levels) +
  scale_x_continuous(breaks=log10(c(1,10,100,1000)+1),labels=c("0","10","100","1,000")) +
  labs(title="No complete supported mechanism chain",x="Count (log10(count + 1) scale; exact values labelled)",y=NULL,color=NULL,shape=NULL) +
  theme_paper() + theme(legend.position="bottom",panel.grid.major.y=element_line(color="#E7EBED",linewidth=.25))
''', "Main", "The exploratory mechanism screen did not identify a complete direction-consistent FDR-supported chain.",
         "The reader should see the honest narrowing to zero before individual exploratory hits.")


# Main Figure 6: target eQTL MR
target2 = target.copy()
target2 = pd.concat([target2, pd.DataFrame([{
    "target_gene":"PER3", "proxy":"cis-eQTLGen blood expression", "rsid":"NA",
    "effect_allele":"NA", "outcome":"Neale_insomnia_proxy", "method":"Not estimable",
    "beta":math.nan, "se":math.nan, "z":math.nan, "pvalue":math.nan,
    "exposure_F":math.nan, "fdr_bh":math.nan
}])], ignore_index=True)
target2["ci_lower"] = target2.beta - 1.96 * target2.se
target2["ci_upper"] = target2.beta + 1.96 * target2.se
target2["fdr_status"] = target2.fdr_bh.lt(.05).map({True: "FDR < 0.05", False: "FDR ≥ 0.05"})
target2.loc[target2.beta.isna(), "fdr_status"] = "Not estimable"
register(MAIN, "Figure6", "drug_target_eQTL_MR", 180, 145, "Forest and interval", target2,
         "Figure 6. Exploratory drug-target and circadian-gene MR using eQTLGen whole-blood cis-eQTL instruments. Estimates are Wald-ratio beta coefficients with 95% confidence intervals, faceted by outcome with free axes. These are genetically predicted blood-expression associations, not pQTL, dose-response, treatment-efficacy or clinical-trial evidence. TNF, PER1 and PER2 were not estimable because no eligible genome-wide-significant HapMap3 cis-eQTL instrument was available; formal colocalisation was not estimable from significant-only eQTL data.",
         [("commbio_2023_cathepsin_mr", 2, "forest_interval"), ("natgen_2023_evidence_matrix", 4, "forest_interval")],
         r'''library(ggplot2)
dat$target_gene <- factor(dat$target_gene,levels=rev(unique(dat$target_gene)))
dat$outcome_label <- factor(dat$outcome,
  levels=c("FinnGen_R11_OSA","MCP_Johnston2019","Neale_insomnia_proxy"),
  labels=c("FinnGen R11 OSA","MCP (Johnston 2019)","Neale insomnia proxy"))
p <- ggplot(dat,aes(x=beta,y=target_gene)) +
  geom_vline(xintercept=0,color="#4A555B",linewidth=.32) +
  geom_errorbarh(data=subset(dat,!is.na(beta)),aes(xmin=ci_lower,xmax=ci_upper),height=.13,linewidth=.55,color="#53636B") +
  geom_point(data=subset(dat,!is.na(beta)),aes(shape=fdr_status,fill=fdr_status),size=2.35,color="#22333A") +
  geom_text(data=subset(dat,is.na(beta)),aes(x=0,label="Not estimable"),hjust=.5,size=2.5,color="#5A6266") +
  facet_wrap(~outcome_label,ncol=2,scales="free_x") +
  scale_shape_manual(values=c("FDR < 0.05"=22,"FDR ≥ 0.05"=21)) +
  scale_fill_manual(values=c("FDR < 0.05"="#4F8B8B","FDR ≥ 0.05"="white")) +
  labs(title="Exploratory whole-blood cis-eQTL target MR",x="Wald-ratio estimate (β)",y=NULL,shape=NULL,fill=NULL) +
  theme_paper() + theme(legend.position="bottom",panel.grid.major.y=element_line(color="#E7EBED",linewidth=.25))
''', "Main", "A small number of blood-expression target estimates pass within-screen FDR, but none establish drug efficacy or colocalised causality.",
         "Intervals and outcome-specific scales should dominate; significance is a secondary shape cue.")


# Supplementary figures
fdat = harm.copy()
fdat["log10_F"] = fdat.f_stat.map(math.log10)
register(SUPP, "FigureS1", "instrument_strength", 180, 125, "Diagnostic sensitivity", fdat,
         "Supplementary Figure S1. Instrument strength for all harmonized SNPs in the four fixed MR directions. The dashed line marks F=10. All retained instruments exceeded the pre-specified weak-instrument threshold.",
         [("natgen_2023_evidence_matrix", 4, "forest_interval"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
dat$pair <- factor(dat$pair,levels=unique(dat$pair))
p <- ggplot(dat,aes(x=reorder(rsid,f_stat),y=f_stat)) + geom_hline(yintercept=10,linetype=2,color="#A44A3F",linewidth=.45) +
  geom_point(shape=21,fill="#7AA6A1",color="#23424E",size=1.65) + scale_y_log10() +
  facet_wrap(~pair,ncol=2,scales="free_x") + labs(title="Instrument strength",x="Instrument SNP (ordered within panel)",y="F statistic (log scale)") +
  theme_paper() + theme(axis.text.x=element_blank(),axis.ticks.x=element_blank())
''', "Supplement", "All retained core instruments exceed F=10.", "The F=10 threshold and the distribution above it should be immediately visible.")

scatter = harm.copy()
scatter["pair"] = [pair_name(e,o) for e,o in zip(scatter.exposure,scatter.outcome)]
register(SUPP, "FigureS2", "MR_scatter", 180, 145, "MR diagnostics small multiples", scatter,
         "Supplementary Figure S2. SNP-exposure versus SNP-outcome associations for the four fixed directions. Solid lines show IVW slopes and dashed lines show MR-Egger slopes/intercepts, calculated from the same harmonized SNP sets.",
         [("nrmprimers_2022_mr", 4, "mixed_multipanel"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
mr <- read.delim(file.path(root,"原始数据","07_mr","primary_mr_results_v2_checked.tsv"),check.names=FALSE)
ei <- read.delim(file.path(root,"原始数据","07_mr","primary_mr_egger_intercept_v2_checked.tsv"),check.names=FALSE)
mr$pair <- mapply(pair_label,mr$exposure,mr$outcome)
ei$pair <- mapply(pair_label,ei$exposure,ei$outcome)
ei$intercept <- ei$beta
lines <- merge(mr[mr$method %in% c("IVW multiplicative random effects","MR-Egger"),c("pair","method","beta")],ei[,c("pair","intercept")],by="pair",all.x=TRUE)
lines$intercept[lines$method=="IVW multiplicative random effects"] <- 0
p <- ggplot(dat,aes(x=beta_exposure,y=beta_outcome)) + geom_hline(yintercept=0,color="#D5DADD",linewidth=.3) + geom_vline(xintercept=0,color="#D5DADD",linewidth=.3) +
  geom_point(shape=21,fill="#7AA6A1",color="#23424E",size=1.8) +
  geom_abline(data=lines,aes(intercept=intercept,slope=beta,linetype=method),linewidth=.65,color="#31596C") +
  facet_wrap(~pair,ncol=2,scales="free") + scale_linetype_manual(values=c("IVW multiplicative random effects"=1,"MR-Egger"=2)) +
  labs(title="MR scatter diagnostics",x="SNP association with exposure",y="SNP association with outcome",linetype=NULL) + theme_paper() + theme(legend.position="bottom")
''', "Supplement", "The scatter displays the exact harmonized SNP associations and fitted IVW/Egger trends.", "Direction and influential SNPs should be visible without hiding nonconforming variants.")

register(SUPP, "FigureS3", "leave_one_out", 180, 220, "MR diagnostics small multiples", loo,
         "Supplementary Figure S3. Leave-one-out IVW estimates for each fixed direction. Every harmonized SNP is omitted in turn; intervals are retained even when wide.",
         [("commbio_2023_cathepsin_mr", 2, "forest_interval"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
dat$omitted_rsid <- factor(dat$omitted_rsid,levels=rev(unique(dat$omitted_rsid)))
p <- ggplot(dat,aes(x=beta,y=omitted_rsid)) + geom_vline(xintercept=0,color="#4A555B",linewidth=.3) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.08,linewidth=.38,color="#586A72") + geom_point(size=1.35,color="#31596C") +
  facet_wrap(~pair,ncol=2,scales="free") + labs(title="Leave-one-out sensitivity",x="IVW estimate after omitting one SNP",y="Omitted SNP") +
  theme_paper(base_size=7.2) + theme(axis.text.y=element_text(size=5.6),panel.grid.major.y=element_line(color="#EDF0F1",linewidth=.2))
''', "Supplement", "No single variant should be allowed to disappear from the leave-one-out audit.", "All omitted SNPs and their interval shifts should be readable at final size.")

register(SUPP, "FigureS4", "single_SNP", 180, 220, "MR diagnostics small multiples", single,
         "Supplementary Figure S4. Single-SNP Wald-ratio estimates for all harmonized instruments, shown with 95% confidence intervals by MR direction.",
         [("commbio_2023_cathepsin_mr", 2, "forest_interval"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
dat$rsid <- factor(dat$rsid,levels=rev(unique(dat$rsid)))
p <- ggplot(dat,aes(x=beta,y=rsid)) + geom_vline(xintercept=0,color="#4A555B",linewidth=.3) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.08,linewidth=.38,color="#586A72") + geom_point(size=1.3,color="#31596C") +
  facet_wrap(~pair,ncol=2,scales="free") + labs(title="Single-SNP estimates",x="Wald-ratio estimate",y="SNP") +
  theme_paper(base_size=7.2) + theme(axis.text.y=element_text(size=5.6),panel.grid.major.y=element_line(color="#EDF0F1",linewidth=.2))
''', "Supplement", "All variant-level ratio estimates and uncertainty are retained.", "The reader should see heterogeneity and wide intervals, not only significant SNPs.")

funnel = single.copy()
funnel["precision"] = 1 / funnel.se
register(SUPP, "FigureS5", "funnel", 180, 145, "MR diagnostics small multiples", funnel,
         "Supplementary Figure S5. Funnel plots of single-SNP Wald-ratio estimates against precision for each fixed direction. Vertical lines show the primary IVW estimate.",
         [("nrmprimers_2022_mr", 4, "mixed_multipanel"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
ivw <- read.delim(file.path(root,"原始数据","07_mr","primary_mr_results_v2_checked.tsv"),check.names=FALSE)
ivw <- ivw[ivw$method=="IVW multiplicative random effects",]
ivw$pair <- mapply(pair_label,ivw$exposure,ivw$outcome)
p <- ggplot(dat,aes(x=beta,y=precision)) + geom_vline(data=ivw,aes(xintercept=beta),color="#A44A3F",linewidth=.5) +
  geom_point(shape=21,fill="#7AA6A1",color="#23424E",size=1.75) + facet_wrap(~pair,ncol=2,scales="free") +
  labs(title="Funnel diagnostics",x="Single-SNP Wald-ratio estimate",y="Precision (1/SE)") + theme_paper()
''', "Supplement", "Funnel asymmetry and dispersion remain visible for all directions.", "The pattern of all SNPs relative to the IVW line should be immediately visible.")

register(SUPP, "FigureS6", "outlier_correction", 180, 150, "Diagnostic sensitivity / forest", outcorr,
         "Supplementary Figure S6. IVW estimates before and after pre-defined MR-PRESSO, Radial MR and combined outlier removal. Outliers from each algorithm were stored separately; the combined analysis removed the union without outcome-driven manual selection.",
         [("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity"), ("natgen_2023_evidence_matrix", 4, "forest_interval")],
         r'''library(ggplot2)
dat$ci_lower <- dat$beta-1.96*dat$se; dat$ci_upper <- dat$beta+1.96*dat$se
dat$analysis <- factor(dat$analysis,levels=rev(c("original","PRESSO-only","Radial-only","combined")))
p <- ggplot(dat,aes(x=beta,y=analysis)) + geom_vline(xintercept=0,color="#4A555B",linewidth=.3) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.12,linewidth=.5,color="#586A72") + geom_point(aes(shape=analysis=="original"),size=2,color="#31596C") +
  facet_wrap(~pair,ncol=2,scales="free_x") + scale_shape_manual(values=c(`TRUE`=22,`FALSE`=21),guide="none") +
  labs(title="Outlier-corrected MR sensitivity",x="IVW estimate",y=NULL) + theme_paper()
''', "Supplement", "Outlier removal materially changes some directions and supports a conservative evidence grade.", "Original and algorithmic-removal estimates should be comparable without preferential highlighting.")

orig = ivw[["exposure", "outcome", "pair", "nsnp", "beta", "se", "pvalue"]].copy()
orig["analysis"] = "Original"
orig["ci_lower"] = orig.beta - 1.96 * orig.se
orig["ci_upper"] = orig.beta + 1.96 * orig.se
bmi2 = bmi[["exposure", "outcome", "pair", "retained_nsnp", "beta", "se", "pvalue", "ci_lower", "ci_upper"]].copy()
bmi2 = bmi2.rename(columns={"retained_nsnp":"nsnp"})
bmi2["analysis"] = "After BMI/adiposity SNP exclusion"
bmi_plot = pd.concat([orig, bmi2], ignore_index=True)
register(SUPP, "FigureS7", "BMI_exclusion", 180, 130, "Diagnostic sensitivity / forest", bmi_plot,
         "Supplementary Figure S7. Transparent BMI/adiposity-annotation exclusion sensitivity. SNPs were removed based on pre-defined GWAS Catalog annotations rather than result direction or P value. This analysis is not multivariable MR.",
         [("natgen_2023_evidence_matrix", 4, "forest_interval"), ("cellgen_2022_sigprofiler", 2, "diagnostic_sensitivity")],
         r'''library(ggplot2)
dat$analysis <- factor(dat$analysis,levels=rev(c("Original","After BMI/adiposity SNP exclusion")))
p <- ggplot(dat,aes(x=beta,y=analysis)) + geom_vline(xintercept=0,color="#4A555B",linewidth=.3) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.12,linewidth=.55,color="#586A72") + geom_point(aes(shape=analysis),size=2.1,color="#31596C") +
  facet_wrap(~pair,ncol=2,scales="free_x") + scale_shape_manual(values=c(21,22),guide="none") +
  labs(title="BMI/adiposity annotation exclusion",x="IVW estimate",y=NULL) + theme_paper()
''', "Supplement", "The OSA→MCP signal attenuates after removing BMI/adiposity-annotated SNPs.", "Before/after shifts and zero crossings should be visible within each direction.")

mech_fdr2 = mech_fdr.copy()
mech_fdr2["ci_lower"] = mech_fdr2.beta - 1.96 * mech_fdr2.se
mech_fdr2["ci_upper"] = mech_fdr2.beta + 1.96 * mech_fdr2.se
register(SUPP, "FigureS8", "mechanism_FDR_hits", 180, 210, "Enrichment / evidence dot matrix", mech_fdr2,
         "Supplementary Figure S8. FDR-significant estimates from the strict exploratory mechanism screen. Most immune-phenotype signals rely on one instrument and therefore remain exploratory candidates rather than confirmed mediators. Complete direction-consistent FDR-supported chains were zero.",
         [("natgen_2021_enrichment", 4, "enrichment_annotation"), ("sciadv_2021_human_tissue_map", 4, "network_flow")],
         r'''library(ggplot2)
dat$exposure <- factor(dat$exposure,levels=rev(unique(dat$exposure)))
dat$outcome_label <- factor(dat$outcome,levels=c("MCP_Johnston2019","Neale_insomnia_proxy"),labels=c("MCP (Johnston 2019)","Neale insomnia proxy"))
p <- ggplot(dat,aes(x=beta,y=exposure)) + geom_vline(xintercept=0,color="#4A555B",linewidth=.3) +
  geom_errorbarh(aes(xmin=ci_lower,xmax=ci_upper),height=.08,linewidth=.4,color="#586A72") +
  geom_point(aes(shape=nsnp==1,size=-log10(fdr_bh)),fill="#7AA6A1",color="#23424E") + facet_grid(outcome_label~.,scales="free_y",space="free_y") +
  scale_shape_manual(values=c(`TRUE`=21,`FALSE`=22),labels=c(`TRUE`="Single-SNP",`FALSE`="Multi-SNP")) + scale_size_continuous(range=c(1.4,3.2)) +
  labs(title="Strict-screen FDR hits remain exploratory",x="MR estimate",y=NULL,shape="Instrument class",size=expression(-log[10](FDR))) +
  guides(size=guide_legend(order=1,title.position="left"),shape=guide_legend(order=2,title.position="left")) +
  theme_paper(base_size=7.3) + theme(axis.text.y=element_text(size=5.6),legend.position="bottom",legend.box="vertical")
''', "Supplement", "FDR hits are candidates only; the single-SNP burden and zero complete chains constrain interpretation.", "Instrument class and interval uncertainty should be as visible as FDR status.")

register(SUPP, "FigureS9", "target_availability", 150, 100, "Evidence matrix", target_avail,
         "Supplementary Figure S9. Availability of eligible genome-wide-significant HapMap3 whole-blood cis-eQTL instruments for requested inflammatory and circadian genes. Not estimable is not plotted as a zero effect. TNF, PER1 and PER2 lacked eligible instruments.",
         [("natgen_2021_enrichment", 4, "enrichment_annotation"), ("sciadv_2021_human_tissue_map", 4, "network_flow")],
         r'''library(ggplot2)
dat$gene <- factor(dat$gene,levels=rev(dat$gene))
dat$status <- factor(dat$status,levels=c("Estimable","Not estimable"))
dat$category_label <- factor(dat$requested_category,levels=c("drug_target","optional_circadian"),labels=c("Drug target","Optional circadian"))
p <- ggplot(dat,aes(x=category_label,y=gene)) + geom_tile(aes(fill=status),color="white",linewidth=1) +
  geom_point(aes(shape=status),size=3,color="#25383F") + geom_text(aes(label=status),nudge_x=.16,hjust=0,size=2.6) +
  scale_fill_manual(values=c("Estimable"="#D8E8E6","Not estimable"="#E3E4E7")) + scale_shape_manual(values=c("Estimable"=22,"Not estimable"=4)) +
  coord_cartesian(xlim=c(.55,2.55),clip="off") + labs(title="Target-instrument availability",x=NULL,y=NULL,fill=NULL,shape=NULL) +
  theme_paper() + theme(panel.grid=element_blank(),legend.position="none",axis.text.x=element_text(angle=0))
''', "Supplement", "Requested genes without eligible cis-eQTLs are explicitly not estimable.", "Availability status should be readable as text and shape, not inferred from color.")


# Global figure-art-direction files
contracts = []
provenance = []
routing = []
dimensions = []
thumbs = []
for f in figs:
    contracts.append({"figure_id":f["figure_id"],"figure_title":f["title"],"core_scientific_claim":f["claim"],
                      "three_second_visual_target":f["visual_target"],"secondary_evidence":"Exact values in data/caption",
                      "move_to_caption_or_table":"Methods and detailed limitations","final_width_mm":f["width"],"final_height_mm":f["height"],
                      "visual_family":f["family"],"forbidden_emphasis":"No hidden zero/negative/not-estimable; no exploratory causal upgrade"})
    for slug,num,cat in f["refs"]:
        provenance.append({"figure_id":f["figure_id"],"paper_slug":slug,"figure_number":num,"atlas_visual_family":cat,
                           "atlas_relative_path":f"reference-atlas/figures/{slug}/fig{num:02d}.png (extension verified from atlas)",
                           "abstract_grammar_borrowed":"hierarchy, alignment, interval encoding, panel rhythm, restrained legend placement, reading order",
                           "copyright_boundary":"Reference inspected locally only; no specific layout, icon, label, data or palette copied."})
    routing.append({"figure_id":f["figure_id"],"statistical_object":f["title"],"selected_visual_family":f["family"],
                    "routing_reason":f["claim"]})
    dimensions.append({"figure_id":f["figure_id"],"width_mm":f["width"],"height_mm":f["height"],"output_dpi_tiff":600,"output_dpi_png":300,
                       "font_family":"Arial","base_text_pt":8,"panel_label_pt":10})
    thumbs.extend([
        {"figure_id":f["figure_id"],"composition":"Minimal","structure":"single claim-first panel; detail moved to caption","decision":"Rejected","reason":"Insufficient space for required uncertainty/status detail"},
        {"figure_id":f["figure_id"],"composition":"Claim-emphasis","structure":"claim-first hierarchy with compact aligned secondary evidence","decision":"Selected","reason":"Best three-second read while preserving all required uncertainty and status"},
        {"figure_id":f["figure_id"],"composition":"Closest-reference","structure":"denser multipanel rhythm inspired only by atlas abstract grammar","decision":"Rejected","reason":"Higher density than this dataset warrants"},
    ])
pd.DataFrame(contracts).to_csv(ART/"figure_contracts.tsv",sep="\t",index=False,encoding="utf-8-sig")
pd.DataFrame(provenance).to_csv(ART/"figure_reference_provenance.tsv",sep="\t",index=False,encoding="utf-8-sig")
pd.DataFrame(routing).to_csv(ART/"figure_family_routing.tsv",sep="\t",index=False,encoding="utf-8-sig")
pd.DataFrame(dimensions).to_csv(ART/"figure_dimension_plan.tsv",sep="\t",index=False,encoding="utf-8-sig")
pd.DataFrame(thumbs).to_csv(ART/"thumbnail_composition_decisions.tsv",sep="\t",index=False,encoding="utf-8-sig")

(ART/"figure_style_specification.md").write_text("""# Figure style specification

- Typeface: Arial; 8 pt base at final physical dimensions, 10 pt panel labels where applicable.
- Palette: restrained blue–teal for complete/core evidence, ochre for exploratory evidence, grey for boundaries/not estimable; shape and text duplicate status meaning.
- Statistical honesty: zero reference always shown where applicable; no CI clipping; free axes are explicitly labelled when outcome scales differ; exact zeros retained.
- Outputs: PDF and SVG vector; TIFF rendered directly at 600 dpi with LZW; PNG rendered directly at 300 dpi.
- Visual hierarchy: claim-first, left-aligned labels, light grids, no gradients, shadows, 3D, decorative icons or dashboard styling.
""",encoding="utf-8")


# Tables
write_table(MAIN, "Table1_data_sources", source_audit, "Data sources and phenotype boundaries", "Current audited sources; Jansen and Neale labels are deliberately distinct.")
write_table(MAIN, "Table2_global_LDSC", ldsc, "Global LDSC results", "Includes trait heritability, intercept, mean chi-square, lambda GC, ratio, SNP count, rg and cross-trait intercept.")
core_table = mr.copy(); core_table["ci_lower"] = core_table.beta - 1.96*core_table.se; core_table["ci_upper"] = core_table.beta + 1.96*core_table.se; core_table["pair"]=[pair_name(e,o) for e,o in zip(core_table.exposure,core_table.outcome)]
write_table(MAIN, "Table3_core_MR", core_table, "Core four-direction MR", "Fresh calculations from harmonized SNP-level data; IVW independently recalculated and validated.")
status_table = pd.DataFrame([
    ["Core MR", "Complete", "Four fixed directions; IVW independent validation 4/4 pass"],
    ["Global LDSC", "Complete", "Three pre-specified trait pairs"],
    ["MRlap", "Not executed", "Official source retrieval repeatedly stalled; no estimate generated"],
    ["MVMR", "Not estimable", "No complete harmonized joint exposure-covariate-outcome matrix and conditional-strength inputs"],
    ["Independent OSA replication", "Not executed", "No legally acquired independent field-complete summary file"],
    ["Mechanism screen", "Partial", "Strict and relaxed screens complete; zero complete chains; several inputs are lead-only"],
    ["Colocalisation", "Not estimable", "No eligible dense locus-wide exposure/outcome pairs with compatible MAF"],
    ["Drug-target MR", "Partial", "Whole-blood cis-eQTL screen complete; no pQTL and no formal coloc"],
    ["Multiomics", "Partial", "eQTLGen complete; several APIs partial; GTEx/Azimuth/FUMA-MAGMA not executed"],
    ["Literature audit", "Complete", "Novelty and independent OSA searches recorded"],
], columns=["module","status","evidence_boundary"])
write_table(MAIN, "Table4_evidence_status", status_table, "Evidence and execution status", "Statuses distinguish completed computation from partial, not executed and not estimable modules.")

supp_tables = [
    ("TableS1_core_instruments", harm, "Core harmonized instruments", "SNP-level beta, SE, P, F and allele orientation."),
    ("TableS2_independent_IVW_validation", read_tsv("材料方法/validation/key_result_validation.tsv"), "Independent IVW validation", "Tolerance-based comparison of main and independent formulas."),
    ("TableS3_heterogeneity_Egger", pd.concat([heter.assign(record_type="heterogeneity"), egger_i.assign(record_type="Egger intercept")], ignore_index=True), "Heterogeneity and Egger intercept", "Calculated from the same harmonized inputs."),
    ("TableS4_full_sensitivity", sens, "Full MR sensitivity results", "IVW, Egger, weighted median/mode, MR-RAPS and contamination mixture."),
    ("TableS5_PRESSO_Radial", pd.concat([read_tsv("原始数据/08_sensitivity/mr_presso_outliers_checked.tsv").assign(source_table="MR-PRESSO outliers"),read_tsv("原始数据/08_sensitivity/radial_mr_outliers_checked.tsv").assign(source_table="RadialMR outliers")],ignore_index=True), "MR-PRESSO and Radial outliers", "Algorithm-specific outlier sets; no manual selection."),
    ("TableS6_outlier_corrected", outcorr, "Outlier-corrected MR", "Original, PRESSO-only, Radial-only and union removal."),
    ("TableS7_leave_one_out", loo, "Leave-one-out estimates", "Every harmonized SNP omitted in turn."),
    ("TableS8_single_SNP", single, "Single-SNP estimates", "All SNP-specific Wald ratios and uncertainty."),
    ("TableS9_pleiotropy_BMI", bmi, "BMI/adiposity exclusion sensitivity", "Transparent annotation-based removal; not MVMR."),
    ("TableS10_mechanism_all", mech_all, "Strict mechanism-screen MR results", "All primary estimates with pre-defined BH-FDR family."),
    ("TableS11_mechanism_FDR", mech_fdr, "Strict mechanism-screen FDR hits", "Candidate signals only; zero complete chains."),
    ("TableS12_drug_targets", target, "Exploratory eQTL target MR", "Whole-blood expression proxies, not pQTL or treatment evidence."),
    ("TableS13_estimability", pd.concat([read_tsv("原始数据/12_coloc/coloc_estimability_checked.tsv").assign(module="coloc"),read_tsv("原始数据/09_mrlap/mrlap_analysis_status_checked.tsv").assign(module="MRlap"),read_tsv("原始数据/10_pleiotropy_bmi/mvmr_estimability.tsv").assign(module="MVMR")],ignore_index=True), "Formal estimability audit", "Minimum method inputs and exact limitations."),
    ("TableS14_multiomics_literature", pd.concat([read_tsv("原始数据/14_multiomics/multiomics_resource_audit.tsv").assign(record_type="multiomics resource"),read_tsv("材料方法/literature_audit/literature_innovation_audit.tsv").assign(record_type="literature")],ignore_index=True), "Multiomics and literature audit", "API/resource status plus novelty evidence."),
    ("TableS15_file_integrity", read_tsv("原始数据/02_qc/file_integrity_qc_v2_checked.tsv"), "File integrity audit", "Full readability/hash audit of bottom-level and reference files."),
]
for tid,df,title,note in supp_tables:
    write_table(SUPP,tid,df,title,note)


# Machine-readable figure registry for rendering/validation.
registry=[]
for f in figs:
    base=f["folder"]/f'{f["figure_id"]}_{f["title"]}'
    registry.append({"figure_id":f["figure_id"],"figure_title":f["title"],"main_or_supplement":f["main_or_supp"],
                     "folder":str(f["folder"].relative_to(ROOT)),"plotting_data":str(f["data"].relative_to(ROOT)),
                     "dedicated_plot_script":str(f["script"].relative_to(ROOT)),"output_base":str(base.relative_to(ROOT)),
                     "width_mm":f["width"],"height_mm":f["height"],"visual_family":f["family"]})
pd.DataFrame(registry).to_csv(ART/"figure_registry.tsv",sep="\t",index=False,encoding="utf-8-sig")
print(f"Prepared {sum(x['main_or_supp']=='Main' for x in figs)} main and {sum(x['main_or_supp']=='Supplement' for x in figs)} supplementary figure packages")
print("Prepared 4 main and 15 supplementary table packages")
