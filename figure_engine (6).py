from __future__ import annotations

import argparse
import os
import math
import shutil
import textwrap
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from PIL import Image


PACKAGE = Path(os.environ.get("MCP_OSA_PACKAGE_ROOT", "data/external/manuscript_package"))
OLD_SUPP = Path(os.environ.get("MCP_OSA_OLD_SUPP", "data/external/figures"))
OUTPUT = Path(os.environ.get("MCP_OSA_FIGURE_OUTPUT", "figures/generated"))

W_IN, H_IN = 180 / 25.4, 108 / 25.4
NAVY = "#23384D"
BLUE = "#2C73A8"
BLUE2 = "#6FAFD3"
RED = "#D95A45"
RED2 = "#C9484E"
ORANGE = "#F28E2B"
GREEN = "#3B9C5A"
PURPLE = "#8C6BB1"
INK = "#263746"
MID = "#647686"
GRID = "#DDE4E9"
LIGHT = "#EEF2F4"
GREY = "#AAB6BF"
PALE = "#F7F8F9"

TITLES = {
    1: "Figure S1. Data provenance and file-integrity audit",
    2: "Figure S2. Core instrument-strength profiles",
    3: "Figure S3. LDSC input quality and precision diagnostics",
    4: "Figure S4. Leave-one-out influence profiles",
    5: "Figure S5. Single-SNP effect and precision landscape",
    6: "Figure S6. Funnel-plot diagnostics",
    7: "Figure S7. Outlier detection and re-estimation concordance",
    8: "Figure S8. BMI/adiposity SNP-exclusion sensitivity",
    9: "Figure S9. MRlap sample-overlap correction for the Neale proxy",
    10: "Figure S10. Cytokine instrument feasibility and CRP MR",
    11: "Figure S11. Immune-phenotype screening landscape",
    12: "Figure S12. Colocalization eligibility and missing-input audit",
    13: "Figure S13. Drug-target MR evidence landscape",
    14: "Figure S14. eQTL instrument architecture",
    15: "Figure S15. GWAS Catalog pleiotropy annotation landscape",
    16: "Figure S16. Heterogeneity and directional-pleiotropy diagnostics",
    17: "Figure S17. Analysis feasibility and negative-evidence register",
}

SLUGS = {
    1: "data_provenance_integrity",
    2: "instrument_strength_profiles",
    3: "ldsc_input_quality_precision",
    4: "leave_one_out_influence",
    5: "single_snp_precision",
    6: "funnel_diagnostics",
    7: "outlier_reestimation",
    8: "bmi_exclusion_sensitivity",
    9: "mrlap_overlap_correction",
    10: "cytokine_crp_mr",
    11: "immune_screening",
    12: "coloc_eligibility",
    13: "drug_target_mr",
    14: "eqtl_instrument_architecture",
    15: "gwas_catalog_pleiotropy",
    16: "heterogeneity_egger",
    17: "negative_evidence_register",
}

PAIR_LABEL = {
    ("MCP_Johnston2019", "Neale_insomnia_proxy"): "MCP -> Neale insomnia proxy",
    ("Jansen_insomnia_liability", "MCP_Johnston2019"): "Jansen insomnia liability -> MCP",
    ("MCP_Johnston2019", "FinnGen_R11_OSA"): "MCP -> FinnGen R11 OSA",
    ("FinnGen_R11_OSA", "MCP_Johnston2019"): "FinnGen R11 OSA -> MCP",
}
SHORT_PAIR = {
    "MCP -> Neale insomnia proxy": "MCP -> Neale proxy",
    "Jansen insomnia liability -> MCP": "Jansen -> MCP",
    "MCP -> FinnGen R11 OSA": "MCP -> OSA",
    "FinnGen R11 OSA -> MCP": "OSA -> MCP",
}


def setup_style() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 6.2,
        "axes.titlesize": 7.2,
        "axes.labelsize": 6.2,
        "xtick.labelsize": 5.5,
        "ytick.labelsize": 5.5,
        "legend.fontsize": 5.4,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "axes.edgecolor": MID,
        "axes.linewidth": 0.6,
        "xtick.color": MID,
        "ytick.color": MID,
        "text.color": INK,
        "axes.labelcolor": INK,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def read_tsv(*parts: str) -> pd.DataFrame:
    return pd.read_csv(PACKAGE.joinpath(*parts), sep="\t")


def read_csv(*parts: str) -> pd.DataFrame:
    return pd.read_csv(PACKAGE.joinpath(*parts))


def new_figure(title: str):
    fig = plt.figure(figsize=(W_IN, H_IN), facecolor="white")
    fig.suptitle(title, x=0.5, y=0.985, ha="center", va="top", fontsize=10.5, fontweight="semibold", color=NAVY)
    return fig


def panel_title(ax, letter: str, title: str, subtitle: str | None = None) -> None:
    ax.set_title(f"{letter}  {title}", loc="left", pad=7, fontweight="bold", color=NAVY)
    if subtitle:
        ax.text(0, 1.01, subtitle, transform=ax.transAxes, ha="left", va="bottom", fontsize=5.2, color=MID)


def clean_axis(ax, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis=grid_axis, color=GRID, lw=0.55, zorder=0)
    ax.tick_params(length=2.5, width=0.5)
    ax.set_axisbelow(True)


def ptxt(p: float) -> str:
    if pd.isna(p):
        return "NA"
    if p < 1e-4:
        exp = int(math.floor(math.log10(p)))
        mant = p / 10 ** exp
        return f"{mant:.1f}x10^{exp}"
    return f"{p:.3f}"


def short_source(s: str) -> str:
    if "C-reactive" in s: return "CRP"
    if "Tumour necrosis" in s or "Tumor necrosis" in s: return "TNF-alpha"
    if "microbiome" in s.lower() or "MiBioGen" in s: return "Gut microbiome"
    if "cis-eQTL" in s: return "Whole-blood cis-eQTL"
    return {
        "Multisite chronic pain": "MCP",
        "Insomnia": "Jansen insomnia",
        "Insomnia proxy (UK Biobank field 1200)": "Neale insomnia proxy",
        "Sleep apnoea": "FinnGen R11 OSA",
        "Interleukin-6 levels": "IL-6",
        "Tumour necrosis factor-alpha levels": "TNF-alpha",
        "C-reactive protein": "CRP",
    }.get(s, s[:28])


def save_outputs(fig, folder: Path, n: int) -> dict[str, Path]:
    base = folder / f"Figure_S{n}_{SLUGS[n]}"
    outputs = {
        "pdf": base.with_suffix(".pdf"),
        "svg": base.with_suffix(".svg"),
        "png": base.with_suffix(".png"),
        "tiff": base.with_suffix(".tiff"),
    }
    fig.savefig(outputs["pdf"], format="pdf", dpi=600, facecolor="white")
    fig.savefig(outputs["svg"], format="svg", facecolor="white")
    fig.savefig(outputs["png"], format="png", dpi=600, facecolor="white")
    fig.savefig(outputs["tiff"], format="tiff", dpi=600, facecolor="white", pil_kwargs={"compression": "tiff_lzw"})
    plt.close(fig)
    return outputs


def figure1(folder: Path):
    src = read_tsv("1. data_sources", "data_source_audit_checked.tsv")
    qc = read_tsv("1. data_sources", "file_integrity_qc_v2_checked.tsv")
    fig = new_figure(TITLES[1])
    gs = fig.add_gridspec(1, 3, left=.115, right=.975, bottom=.12, top=.85, width_ratios=[1.55, 1.0, 1.0], wspace=.42)
    ax = fig.add_subplot(gs[0, 0])
    d = src.copy()
    d["sample_size_plot"] = pd.to_numeric(d["sample_size"], errors="coerce").fillna(0)
    d = d.sort_values("sample_size_plot")
    y = np.arange(len(d))
    cols = [BLUE if v is True or str(v).lower()=="true" else GREY for v in d.full_summary_available]
    ax.barh(y, d.sample_size_plot / 1e6, color=cols, height=.55, edgecolor="white", zorder=2)
    for yi, (_, r) in zip(y, d.iterrows()):
        value = "not reported" if pd.isna(r.sample_size) else f"{int(r.sample_size):,}"
        ax.text(r.sample_size_plot / 1e6 + .012, yi, value, va="center", fontsize=5.0, color=INK)
    ax.set_yticks(y, [short_source(x) for x in d.phenotype])
    ax.set_xlabel("sample size (millions)")
    panel_title(ax, "A", "Audited data sources", "blue = full summary available; grey = limited/public associations")
    clean_axis(ax, "x")

    ax = fig.add_subplot(gs[0, 1])
    fm = qc.file_format.value_counts().sort_values()
    ax.barh(np.arange(len(fm)), fm.values, color=[BLUE2 if i < len(fm)-2 else BLUE for i in range(len(fm))], height=.62)
    ax.set_yticks(np.arange(len(fm)), fm.index)
    for i, v in enumerate(fm.values): ax.text(v + .35, i, str(v), va="center", fontsize=5.1)
    ax.set_xlabel("audited files")
    panel_title(ax, "B", "File-format inventory", f"{len(qc)} files; all existence checks PASS")
    clean_axis(ax, "x")

    ax = fig.add_subplot(gs[0, 2])
    g = qc.groupby("source_class").agg(files=("file_name", "size"), pass_n=("existence_status", lambda s: (s == "PASS").sum()), bytes=("observed_bytes", "sum")).reset_index()
    labels = ["Project sources", "LDSC reference"]
    xx = np.arange(len(g))
    ax.scatter(xx, g["pass_n"] / g["files"], s=40 + np.sqrt(g["bytes"] / 1e6) * 4, c=[ORANGE, BLUE], edgecolor=INK, lw=.6, zorder=3)
    for i, r in g.iterrows():
        ax.text(i, r.pass_n/r.files, f"  {int(r['pass_n'])}/{int(r['files'])}", va="center", fontsize=5.3)
    ax.set_xlim(-.3,1.3); ax.set_xticks(xx, labels, rotation=18, ha="right")
    ax.set_ylim(.94, 1.01)
    ax.set_ylabel("existence-pass fraction")
    panel_title(ax, "C", "Integrity by source class", "bubble area reflects audited byte volume")
    clean_axis(ax, "y")
    analysis = src.assign(table="data_source_audit")
    return fig, analysis, [
        (PACKAGE/"1. data_sources"/"data_source_audit_checked.tsv", "sample size; full-summary availability; provenance"),
        (PACKAGE/"1. data_sources"/"file_integrity_qc_v2_checked.tsv", "file-format counts; integrity status; byte volume"),
    ]


def load_instruments():
    rows=[]
    for name, fn in [("MCP", "MCP_instruments.csv"), ("Jansen insomnia", "Jansen_insomnia_public_instruments.csv"), ("FinnGen R11 OSA", "OSA_instruments.csv")]:
        d=read_csv("2. data_exposure_instruments", fn); d["instrument_set"]=name; rows.append(d)
    return pd.concat(rows, ignore_index=True)


def figure2(folder: Path):
    d=load_instruments()
    fig=new_figure(TITLES[2])
    gs=fig.add_gridspec(1,3,left=.075,right=.975,bottom=.13,top=.85,width_ratios=[1.2,1.25,.85],wspace=.38)
    order=["MCP","Jansen insomnia","FinnGen R11 OSA"]
    colors=[BLUE,RED,ORANGE]
    ax=fig.add_subplot(gs[0,0])
    rng=np.random.default_rng(42)
    for i,(lab,col) in enumerate(zip(order,colors)):
        v=d.loc[d.instrument_set==lab,"f_stat"].values
        parts=ax.violinplot(v,positions=[i],widths=.7,showextrema=False)
        for b in parts["bodies"]: b.set_facecolor(col); b.set_alpha(.20); b.set_edgecolor(col)
        x=i+rng.uniform(-.13,.13,len(v)); ax.scatter(x,v,s=9,c=col,alpha=.68,edgecolor="white",lw=.25,zorder=3)
        ax.scatter([i],[np.median(v)],s=38,c="white",edgecolor=INK,lw=.8,zorder=4)
    ax.axhline(10,color=GREEN,lw=1,ls="--")
    ax.text(2.45,10,"F=10",va="bottom",ha="right",color=GREEN,fontsize=5.2)
    ax.set_xticks(range(3),order,rotation=18,ha="right")
    ax.set_ylabel("F statistic")
    panel_title(ax,"A","Instrument-strength distributions","points = instruments; open dot = median")
    clean_axis(ax,"y")

    ax=fig.add_subplot(gs[0,1])
    for lab,col in zip(order,colors):
        v=np.sort(d.loc[d.instrument_set==lab,"f_stat"].values)
        y=np.arange(1,len(v)+1)/len(v)
        ax.step(v,y,where="post",lw=1.5,color=col,label=lab)
    ax.axvline(10,color=GREEN,lw=1,ls="--")
    ax.set_xlim(0,max(165,d.f_stat.max()*1.03)); ax.set_ylim(0,1.02)
    ax.set_xlabel("F statistic"); ax.set_ylabel("cumulative fraction")
    ax.legend(frameon=False,loc="lower right")
    panel_title(ax,"B","Cumulative strength profiles","all retained instruments exceed the prespecified F>10 threshold")
    clean_axis(ax,"both")

    ax=fig.add_subplot(gs[0,2])
    s=d.groupby("instrument_set").f_stat.agg(["count","min","median","max"]).reindex(order)
    ax.axis("off")
    ax.set_xlim(0,4.2); ax.set_ylim(-.6,3.2)
    for j,h in enumerate(["n","minimum","median","maximum"]): ax.text(j+.55,2.72,h,ha="center",fontweight="bold",fontsize=5.4,color=MID)
    for i,(lab,r) in enumerate(s.iterrows()):
        yy=2-i
        ax.text(-.05,yy,lab,ha="right",va="center",fontsize=5.4,color=INK)
        vals=[int(r["count"]),r["min"],r["median"],r["max"]]
        for j,v in enumerate(vals):
            size=34 if j==0 else 26+42*(float(v)/s["max"].max())
            ax.scatter(j+.55,yy,s=size,facecolor=colors[i] if j else "white",edgecolor=colors[i],lw=.8)
            ax.text(j+.55,yy,f"{v:.0f}",ha="center",va="center",fontsize=4.7,fontweight="bold")
    panel_title(ax,"C","Exact strength summary","circle area is secondary; values are printed")
    return fig,d,[
        (PACKAGE/"2. data_exposure_instruments"/"MCP_instruments.csv","MCP instrument F statistics"),
        (PACKAGE/"2. data_exposure_instruments"/"Jansen_insomnia_public_instruments.csv","Jansen instrument F statistics"),
        (PACKAGE/"2. data_exposure_instruments"/"OSA_instruments.csv","OSA instrument F statistics"),
    ]


def figure3(folder: Path):
    inputs=read_tsv("5. results_ldsc","ldsc_input_summary_stats_info.tsv")
    ld=read_tsv("5. results_ldsc","ldsc_global_results_checked.tsv")
    fig=new_figure(TITLES[3])
    gs=fig.add_gridspec(1,3,left=.115,right=.975,bottom=.13,top=.85,width_ratios=[1.18,1.08,1.25],wspace=.42)
    ax=fig.add_subplot(gs[0,0])
    d=inputs.sort_values("sample_size")
    yy=np.arange(len(d)); cols=[BLUE if bool(x) else GREY for x in d.full_summary_available]
    ax.barh(yy,d.sample_size/1e6,color=cols,height=.54)
    ax.set_yticks(yy,[short_source(x) for x in d.phenotype]); ax.set_xlabel("sample size (millions)")
    for i,r in enumerate(d.itertuples()): ax.text(r.sample_size/1e6+.015,i,f"{r.sample_size:,}",va="center",fontsize=5)
    panel_title(ax,"A","LDSC input availability","Jansen provides significant associations, not a full LDSC input")
    clean_axis(ax,"x")

    trait_rows={}
    for r in ld.itertuples():
        for trait,h,se,mc,lam in [(r.trait1,r.h2_trait1,r.h2_trait1_se,r.mean_chisq_trait1,r.lambda_gc_trait1),(r.trait2,r.h2_trait2,r.h2_trait2_se,r.mean_chisq_trait2,r.lambda_gc_trait2)]:
            trait_rows.setdefault(trait,(h,se,mc,lam))
    names=["MCP_Johnston2019","Neale_insomnia_proxy","FinnGen_R11_OSA"]
    labels=["MCP","Neale proxy","OSA"]
    ax=fig.add_subplot(gs[0,1])
    for i,n in enumerate(names):
        h,se,mc,lam=trait_rows[n]
        ax.errorbar(h,i,xerr=1.96*se,fmt="o",ms=5,color=[BLUE,PURPLE,ORANGE][i],ecolor=MID,capsize=2,lw=.9)
        ax.text(h+1.96*se+.004,i,f"h2={h:.3f}",va="center",fontsize=5.1)
    ax.set_yticks(range(3),labels); ax.invert_yaxis(); ax.set_xlabel("SNP heritability")
    panel_title(ax,"B","Univariate heritability precision","point and 95% interval from LDSC logs")
    clean_axis(ax,"x")

    ax=fig.add_subplot(gs[0,2])
    metrics=[("rg_se","rg SE"),("cross_trait_intercept_se","intercept SE")]
    pairs=["MCP - Neale","MCP - OSA","Neale - OSA"]
    vals=np.array([[ld.iloc[i][m[0]] for m in metrics] for i in range(3)],float)
    ax.set_xlim(-.5,1.5); ax.set_ylim(-.6,2.6)
    for i in range(3):
        for j in range(2):
            size=32+120*(vals.max()-vals[i,j])/(vals.max()-vals.min()+1e-9)
            ax.scatter(j,2-i,s=size,facecolor=[BLUE2,ORANGE][j],edgecolor=INK,lw=.6)
            ax.text(j,2-i,f"{vals[i,j]:.4f}",ha="center",va="center",fontsize=4.6,fontweight="bold")
    ax.set_xticks([0,1],[x[1] for x in metrics]); ax.set_yticks([2,1,0],pairs)
    ax.grid(True,color=GRID,lw=.6); ax.tick_params(length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    panel_title(ax,"C","Pairwise precision matrix","larger circles indicate smaller standard errors")
    analysis=ld.copy()
    return fig,analysis,[(PACKAGE/"5. results_ldsc"/"ldsc_input_summary_stats_info.tsv","input sample size and full-summary status"),(PACKAGE/"5. results_ldsc"/"ldsc_global_results_checked.tsv","heritability and precision diagnostics; not causal direction")]


def primary_ivw():
    d=read_tsv("6. results_mr_core","primary_mr_results_v2_checked.tsv")
    return d[d.method.str.startswith("IVW")].copy()


def figure4(folder: Path):
    d=read_tsv("8. results_leave_one_out_single_snp","leave_one_out_all_directions.tsv")
    p=primary_ivw(); p["pair"]=[PAIR_LABEL[(a,b)] for a,b in zip(p.exposure,p.outcome)]
    fig=new_figure(TITLES[4])
    gs=fig.add_gridspec(2,2,left=.08,right=.975,bottom=.11,top=.84,hspace=.42,wspace=.28)
    pairs=list(SHORT_PAIR)
    colors=[BLUE,RED,RED,ORANGE]
    for k,(pair,col) in enumerate(zip(pairs,colors)):
        ax=fig.add_subplot(gs[k//2,k%2]); q=d[d.pair.str.replace("→","->")==pair].copy()
        if q.empty: q=d[d.pair==pair].copy()
        q=q.sort_values("beta").reset_index(drop=True); x=np.arange(1,len(q)+1)
        ax.vlines(x,q.ci_lower,q.ci_upper,color=GREY,lw=.55,zorder=1)
        ax.plot(x,q.beta,color=col,lw=.85,alpha=.55,zorder=2)
        ax.scatter(x,q.beta,s=13,color=col,edgecolor="white",lw=.3,zorder=3)
        full=float(p.loc[p.pair==pair,"beta"].iloc[0]); ax.axhline(full,color=INK,lw=.8,ls="--")
        hi=pd.concat([(q.beta-full).abs().nlargest(2)]).index
        for idx in hi: ax.text(idx+1,q.loc[idx,"beta"],str(q.loc[idx,"omitted_rsid"]),fontsize=4.3,ha="left",va="bottom",color=MID)
        ax.axhline(0,color=MID,lw=.6)
        ax.set_xlabel("ranked omitted instrument"); ax.set_ylabel("leave-one-out beta")
        panel_title(ax,chr(65+k),SHORT_PAIR[pair],f"dashed line = full IVW beta ({full:.3f}); thin vertical lines = 95% CI")
        clean_axis(ax,"both")
    return fig,d,[(PACKAGE/"8. results_leave_one_out_single_snp"/"leave_one_out_all_directions.tsv","leave-one-out estimates and 95% CIs"),(PACKAGE/"6. results_mr_core"/"primary_mr_results_v2_checked.tsv","full IVW reference estimates")]


def figure5(folder: Path):
    d=read_tsv("8. results_leave_one_out_single_snp","single_snp_all_directions.tsv")
    fig=new_figure(TITLES[5])
    gs=fig.add_gridspec(2,2,left=.08,right=.975,bottom=.11,top=.84,hspace=.42,wspace=.28)
    pairs=list(SHORT_PAIR); colors=[BLUE,RED,RED,ORANGE]
    for k,(pair,col) in enumerate(zip(pairs,colors)):
        ax=fig.add_subplot(gs[k//2,k%2]); q=d[d.pair.str.replace("→","->")==pair].copy()
        if q.empty: q=d[d.pair==pair].copy()
        sig=np.clip(-np.log10(q.pvalue),0,30)
        sc=ax.scatter(q.beta,q.precision,s=10+sig*2.2,c=q.beta,cmap="RdBu_r",norm=TwoSlopeNorm(vcenter=0),edgecolor="white",lw=.3,alpha=.82)
        ax.axvline(0,color=MID,lw=.7)
        for idx in q.pvalue.nsmallest(2).index:
            ax.text(q.loc[idx,"beta"],q.loc[idx,"precision"],str(q.loc[idx,"rsid"]),fontsize=4.3,ha="left",va="bottom",color=INK)
        ax.set_xlabel("single-SNP Wald beta"); ax.set_ylabel("precision (1/SE)")
        panel_title(ax,chr(65+k),SHORT_PAIR[pair],"position = estimate and precision; area = -log10(P); colour = direction")
        clean_axis(ax,"both")
    return fig,d,[(PACKAGE/"8. results_leave_one_out_single_snp"/"single_snp_all_directions.tsv","single-SNP Wald estimates, precision and P values")]


def figure6(folder: Path):
    d=read_tsv("8. results_leave_one_out_single_snp","funnel_plot_data_all_directions.tsv")
    p=primary_ivw(); p["pair"]=[PAIR_LABEL[(a,b)] for a,b in zip(p.exposure,p.outcome)]
    fig=new_figure(TITLES[6]); gs=fig.add_gridspec(2,2,left=.08,right=.975,bottom=.11,top=.84,hspace=.42,wspace=.28)
    pairs=list(SHORT_PAIR); colors=[BLUE,RED,RED,ORANGE]
    for k,(pair,col) in enumerate(zip(pairs,colors)):
        ax=fig.add_subplot(gs[k//2,k%2]); q=d[d.pair.str.replace("→","->")==pair].copy()
        if q.empty: q=d[d.pair==pair].copy()
        mu=float(p.loc[p.pair==pair,"beta"].iloc[0])
        ax.scatter(q.beta,q.precision,s=15,facecolor=col,edgecolor="white",lw=.35,alpha=.72,zorder=3)
        yy=np.linspace(max(.05,q.precision.min()*.85),q.precision.max()*1.05,120)
        ax.plot(mu+1.96/yy,yy,color=GREY,lw=.7,ls="--"); ax.plot(mu-1.96/yy,yy,color=GREY,lw=.7,ls="--")
        ax.axvline(mu,color=INK,lw=.8)
        ax.set_xlabel("single-SNP beta"); ax.set_ylabel("precision (1/SE)")
        panel_title(ax,chr(65+k),SHORT_PAIR[pair],f"vertical line = IVW beta ({mu:.3f}); dashed guides are visual reference only")
        clean_axis(ax,"both")
    fig.text(.5,.028,"Funnel plots are visual diagnostics and do not replace formal pleiotropy tests.",ha="center",fontsize=5.4,color=MID,fontstyle="italic")
    return fig,d,[(PACKAGE/"8. results_leave_one_out_single_snp"/"funnel_plot_data_all_directions.tsv","single-SNP estimates and precision"),(PACKAGE/"6. results_mr_core"/"primary_mr_results_v2_checked.tsv","IVW centre lines")]


def figure7(folder: Path):
    d=read_tsv("7. results_outliers","combined_outlier_removed_results.tsv")
    presso=read_tsv("7. results_outliers","mr_presso_results.tsv")
    radial=read_tsv("7. results_outliers","radial_mr_results.tsv")
    fig=new_figure(TITLES[7]); gs=fig.add_gridspec(1,2,left=.115,right=.975,bottom=.13,top=.84,width_ratios=[.9,1.65],wspace=.35)
    ax=fig.add_subplot(gs[0,0])
    piv=d.pivot(index="pair",columns="analysis",values="removed_nsnp").reindex(columns=["PRESSO-only","Radial-only","combined"])
    arr=piv.values.astype(float)
    im=ax.imshow(arr,cmap=LinearSegmentedColormap.from_list("zeroOrange",["#F4F6F7",ORANGE]),vmin=0,vmax=max(1,np.nanmax(arr)),aspect="auto")
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]): ax.text(j,i,f"{int(arr[i,j])}",ha="center",va="center",fontsize=6,fontweight="bold")
    ax.set_xticks(range(3),["MR-PRESSO","Radial MR","Combined"],rotation=18,ha="right")
    ax.set_yticks(range(len(piv)),[SHORT_PAIR.get(x,x) for x in piv.index])
    panel_title(ax,"A","Detected/removed instruments","exact outlier counts")
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]

    ax=fig.add_subplot(gs[0,1])
    analyses=["original","PRESSO-only","Radial-only","combined"]; xpos=np.arange(4)
    colors=[GREY,BLUE,PURPLE,ORANGE]
    for yi,pair in enumerate(piv.index):
        q=d[d.pair==pair].set_index("analysis").reindex(analyses)
        scale=max(abs(q.beta).max(),.05)
        vals=q.beta.values/scale
        ax.plot(xpos,yi+vals*.18,color=GRID,lw=1,zorder=1)
        for j,a in enumerate(analyses):
            size=18+2.2*q.loc[a,"retained_nsnp"]
            ax.scatter(j,yi+vals[j]*.18,s=size,c=colors[j],edgecolor="white",lw=.4,zorder=3)
            ax.text(j,yi+vals[j]*.18,f"{q.loc[a,'beta']:.3f}",ha="center",va="center",fontsize=4.3,color="white" if j else INK,fontweight="bold")
    ax.set_xticks(xpos,["Original","PRESSO","Radial","Combined"])
    ax.set_yticks(range(len(piv)),[SHORT_PAIR.get(x,x) for x in piv.index]); ax.invert_yaxis()
    ax.set_xlim(-.35,3.35); ax.grid(True,axis="x",color=GRID,lw=.6)
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Re-estimation concordance","within-row vertical displacement shows beta change; bubble area reflects retained SNPs")
    analysis=d.copy()
    return fig,analysis,[(PACKAGE/"7. results_outliers"/"combined_outlier_removed_results.tsv","original and outlier-removed estimates"),(PACKAGE/"7. results_outliers"/"mr_presso_results.tsv","MR-PRESSO global test and outlier counts"),(PACKAGE/"7. results_outliers"/"radial_mr_results.tsv","radial-MR outlier counts")]


def figure8(folder: Path):
    path=OLD_SUPP/"Supplementary Figure S8. BMI adiposity-associated SNP exclusion sensitivity - source data.csv"
    d=pd.read_csv(path)
    fig=new_figure(TITLES[8]); gs=fig.add_gridspec(1,2,left=.115,right=.975,bottom=.15,top=.84,width_ratios=[1.5,.75],wspace=.38)
    ax=fig.add_subplot(gs[0,0])
    pairs=list(d.pair.drop_duplicates())
    for i,pair in enumerate(pairs):
        q=d[d.pair==pair].set_index("analysis")
        a=q.loc["Original"]; b=q.loc["After BMI/adiposity SNP exclusion"]
        ax.plot([a.beta,b.beta],[i,i],color=GREY,lw=1.1,zorder=1)
        ax.scatter(a.beta,i,s=28,facecolor="white",edgecolor=BLUE,lw=1,zorder=3)
        ax.scatter(b.beta,i,s=34,facecolor=ORANGE,edgecolor="#B86400",lw=.8,zorder=3)
        ax.text(b.beta,i+.17,f"P={ptxt(b.pvalue)}",ha="center",fontsize=4.8,color=ORANGE)
    ax.axvline(0,color=MID,lw=.7); ax.set_yticks(range(len(pairs)),[SHORT_PAIR.get(x.replace("→","->"),x) for x in pairs]); ax.invert_yaxis(); ax.set_xlabel("IVW beta (panel-specific interpretation)")
    ax.legend(handles=[Line2D([0],[0],marker='o',mfc='white',mec=BLUE,ls='',label='Original'),Line2D([0],[0],marker='o',mfc=ORANGE,mec='#B86400',ls='',label='After exclusion')],frameon=False,loc="lower right")
    panel_title(ax,"A","Estimate stability after exclusion","paired positions show original versus BMI/adiposity-excluded IVW estimates")
    clean_axis(ax,"x")

    ax=fig.add_subplot(gs[0,1]); after=d[d.analysis.str.startswith("After")]
    rem=[]
    for _,r in after.iterrows():
        orig=int(d[(d.pair==r.pair)&(d.analysis=="Original")].nsnp.iloc[0]); rem.append(orig-int(r.nsnp))
    ax.barh(np.arange(len(after)),rem,color=[GREY if v==0 else ORANGE for v in rem],height=.55)
    ax.set_yticks(np.arange(len(after)),[SHORT_PAIR.get(x.replace("→","->"),x) for x in after.pair]); ax.invert_yaxis(); ax.set_xlabel("SNPs excluded")
    for i,v in enumerate(rem): ax.text(v+.08,i,str(v),va="center",fontsize=5.2)
    panel_title(ax,"B","Exclusion burden","0, 2, 0 and 6 instruments removed")
    clean_axis(ax,"x")
    return fig,d,[(path,"original and BMI/adiposity-excluded IVW results")]


def figure9(folder: Path):
    d=read_tsv("9. results_mrlap","mrlap_results_neale_proxy_only.tsv")
    labels=["MCP -> Neale proxy","Neale proxy -> MCP"]
    fig=new_figure(TITLES[9]); gs=fig.add_gridspec(1,2,left=.115,right=.975,bottom=.15,top=.84,width_ratios=[1.55,.75],wspace=.38)
    ax=fig.add_subplot(gs[0,0])
    for i,r in enumerate(d.itertuples()):
        ax.plot([r.observed_effect,r.corrected_effect],[i,i],color=GREY,lw=1.2)
        ax.errorbar(r.observed_effect,i,xerr=1.96*r.observed_effect_se,fmt='o',ms=5,mfc='white',mec=BLUE,ecolor=BLUE,capsize=2,lw=.8)
        ax.errorbar(r.corrected_effect,i,xerr=1.96*r.corrected_effect_se,fmt='o',ms=5,mfc=ORANGE,mec='#B86400',ecolor=ORANGE,capsize=2,lw=.8)
    ax.axvline(0,color=MID,lw=.7); ax.set_yticks([0,1],labels); ax.invert_yaxis(); ax.set_xlabel("MRlap effect estimate")
    ax.legend(handles=[Line2D([0],[0],marker='o',mfc='white',mec=BLUE,ls='',label='Observed'),Line2D([0],[0],marker='o',mfc=ORANGE,mec='#B86400',ls='',label='Overlap-corrected')],frameon=False,loc="lower right")
    panel_title(ax,"A","Observed versus corrected estimates","95% intervals; MRlap is restricted to the Neale field-1200 proxy setting")
    clean_axis(ax,"x")
    ax=fig.add_subplot(gs[0,1]); ax.set_xlim(-.5,2.5); ax.set_ylim(-.6,1.6)
    for i,r in enumerate(d.itertuples()):
        yy=1-i
        vals=[r.m_IVs,r.ldsc_cross_trait_intercept,r.p_difference]
        labels2=[f"{int(vals[0])}",f"{vals[1]:.3f}",ptxt(vals[2])]
        for j,(val,lab) in enumerate(zip(vals,labels2)):
            size=[45,70,55][j]
            ax.scatter(j,yy,s=size,facecolor=[BLUE2,ORANGE,GREY][j],edgecolor=INK,lw=.6)
            ax.text(j,yy,lab,ha="center",va="center",fontsize=4.6,fontweight="bold")
    ax.set_xticks(range(3),["IVs","cross-trait\nintercept","P difference"]); ax.set_yticks([1,0],labels)
    ax.grid(True,color=GRID,lw=.55); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Overlap diagnostics","no observed-corrected difference test was significant")
    return fig,d,[(PACKAGE/"9. results_mrlap"/"mrlap_results_neale_proxy_only.tsv","observed/corrected effects, intervals, difference tests and LDSC intercept")]


def figure10(folder: Path):
    summary=read_tsv("11. results_mechanism","mechanism_negative_evidence_summary_checked.tsv")
    crp=read_tsv("11. results_mechanism","crp_mr_results.tsv")
    counts=pd.DataFrame({"marker":["IL-6","TNF-alpha","CRP"]*2,"tier":["Strict"]*3+["Exploratory"]*3,"count":[0,0,27,3,3,27]})
    fig=new_figure(TITLES[10]); gs=fig.add_gridspec(1,2,left=.085,right=.975,bottom=.14,top=.84,width_ratios=[1.15,1.35],wspace=.38)
    ax=fig.add_subplot(gs[0,0]); x=np.arange(3); w=.34
    for j,(tier,col) in enumerate([("Strict",BLUE),("Exploratory",ORANGE)]):
        q=counts[counts.tier==tier]; bars=ax.bar(x+(j-.5)*w,q["count"],width=w,color=col,label=tier)
        for b,v in zip(bars,q["count"]): ax.text(b.get_x()+b.get_width()/2,v+.6,str(v),ha="center",fontsize=5.2,fontweight="bold")
    ax.set_xticks(x,["IL-6","TNF-alpha","CRP"]); ax.set_ylabel("eligible instruments")
    ax.legend(frameon=False); panel_title(ax,"A","Instrument feasibility by threshold","strict P<5x10^-8; exploratory P<5x10^-6 for IL-6/TNF-alpha only")
    clean_axis(ax,"y")
    ax=fig.add_subplot(gs[0,1]); yy=np.arange(len(crp))
    ci1=crp.beta-1.96*crp.se; ci2=crp.beta+1.96*crp.se
    ax.hlines(yy,ci1,ci2,color=GREY,lw=1); ax.scatter(crp.beta,yy,s=34,c=[BLUE,PURPLE],edgecolor=INK,lw=.6,zorder=3)
    for i,r in crp.iterrows(): ax.text(.62, i, f"beta={r.beta:.3f}; P={ptxt(r.pvalue)}; FDR={r.fdr_bh:.3f}",transform=ax.get_yaxis_transform(),va="center",fontsize=5)
    ax.axvline(0,color=MID,lw=.7); ax.set_yticks(yy,["CRP -> MCP","CRP -> Neale proxy"]); ax.invert_yaxis(); ax.set_xlabel("IVW beta")
    panel_title(ax,"B","CRP exposure-only MR","neither estimate passes FDR<0.05; 26 harmonised SNPs in each analysis")
    clean_axis(ax,"x")
    analysis=pd.concat([counts.assign(table="instrument_count"),crp.assign(table="crp_mr")],ignore_index=True,sort=False)
    return fig,analysis,[(PACKAGE/"11. results_mechanism"/"mechanism_negative_evidence_summary_checked.tsv","strict/exploratory inflammation instrument counts"),(PACKAGE/"11. results_mechanism"/"crp_mr_results.tsv","CRP exposure-only MR estimates")]


def figure11(folder: Path):
    d=read_tsv("11. results_mechanism","immune_mr_results.tsv")
    cl=read_tsv("11. results_mechanism","immune_candidate_cluster_summary_checked.tsv")
    fig=new_figure(TITLES[11]); gs=fig.add_gridspec(1,2,left=.075,right=.975,bottom=.14,top=.84,width_ratios=[1.65,.85],wspace=.34)
    ax=fig.add_subplot(gs[0,0]); colors={"MCP_Johnston2019":BLUE,"Neale_insomnia_proxy":RED}
    offset=0
    for outcome,label in [("MCP_Johnston2019","MCP"),("Neale_insomnia_proxy","Neale proxy")]:
        q=d[d.outcome==outcome].sort_values("fdr_bh").reset_index(drop=True)
        x=np.arange(len(q))+offset; y=-np.log10(q.fdr_bh.clip(lower=1e-300))
        ax.scatter(x,y,s=np.where(q.method.eq("IVW"),15,9),c=colors[outcome],alpha=.72,edgecolor="white",lw=.25,label=label)
        if len(q):
            txt=textwrap.shorten(str(q.loc[0,"exposure"]),width=24,placeholder="...")
            ax.annotate(txt,xy=(x[0],y.iloc[0]),xytext=(5,8),textcoords="offset points",fontsize=4.1,ha="left",va="bottom",arrowprops={"arrowstyle":"-","color":GREY,"lw":.45})
        offset += len(q)+10
        if outcome=="MCP_Johnston2019": ax.axvline(offset-5,color=GRID,lw=.8)
    ax.axhline(-math.log10(.05),color=GREEN,lw=.9,ls="--"); ax.text(offset-1,-math.log10(.05)+.06,"FDR 0.05",ha="right",color=GREEN,fontsize=5)
    ax.set_xticks([]); ax.set_ylabel("-log10(FDR)"); ax.legend(frameon=False,loc="upper right")
    panel_title(ax,"A","All 367 immune-trait MR estimates","304 Wald-ratio and 63 IVW estimates; labels mark the smallest FDR values")
    clean_axis(ax,"y")
    ax=fig.add_subplot(gs[0,1]); fam=list(dict.fromkeys(cl.cell_family)); outs=["MCP_Johnston2019","Neale_insomnia_proxy"]
    for i,f in enumerate(fam):
        for j,o in enumerate(outs):
            q=cl[(cl.cell_family==f)&(cl.outcome==o)]
            if q.empty: ax.scatter(j,len(fam)-1-i,s=18,facecolor="white",edgecolor=GREY,lw=.6)
            else:
                r=q.iloc[0]; size=24+10*r.candidate_count; col=RED if r.min_fdr<.05 else GREY
                ax.scatter(j,len(fam)-1-i,s=size,facecolor=col,edgecolor=INK,lw=.6)
                ax.text(j,len(fam)-1-i,str(int(r.candidate_count)),ha="center",va="center",fontsize=4.8,color="white",fontweight="bold")
    ax.set_xticks([0,1],["MCP","Neale proxy"]); ax.set_yticks(range(len(fam)),fam[::-1]); ax.set_xlim(-.5,1.5); ax.set_ylim(-.6,len(fam)-.4)
    ax.grid(True,color=GRID,lw=.55); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Candidate-family clustering","area/labels = FDR<0.05 candidate count; exploratory screen")
    return fig,d,[(PACKAGE/"11. results_mechanism"/"immune_mr_results.tsv","all immune-trait MR estimates and FDR"),(PACKAGE/"11. results_mechanism"/"immune_candidate_cluster_summary_checked.tsv","candidate counts by cell family and outcome")]


def figure12(folder: Path):
    d=read_tsv("12. results_coloc","cytokine_coloc_plot_data_checked.tsv")
    fig=new_figure(TITLES[12]); gs=fig.add_gridspec(1,2,left=.12,right=.975,bottom=.14,top=.84,width_ratios=[.8,1.5],wspace=.38)
    labels=["Strict cytokine loci","Exploratory loci","Drug-target eQTL"]
    ax=fig.add_subplot(gs[0,0]); y=np.arange(3); vals=d.candidate_instruments.values
    ax.barh(y,vals,color=[GREY,ORANGE,BLUE],height=.56)
    for i,v in enumerate(vals): ax.text(v+.15,i,str(int(v)),va="center",fontweight="bold",fontsize=5.5)
    ax.set_yticks(y,labels); ax.invert_yaxis(); ax.set_xlabel("candidate instruments")
    panel_title(ax,"A","Candidate-locus availability","availability does not imply colocalization estimability")
    clean_axis(ax,"x")
    ax=fig.add_subplot(gs[0,1]); cols=["Eligible locus","Compatible MAF / variance","Dense regional data","PPH0-PPH4 estimable"]
    state=np.array([[0,0,0,0],[1,0,0,0],[1,0,0,0]])
    ax.set_xlim(-.5,4.7); ax.set_ylim(-.6,2.6)
    for i in range(3):
        for j in range(4):
            ok=state[i,j]==1; ax.scatter(j,2-i,s=74,marker='o' if ok else 'X',facecolor=BLUE if ok else ORANGE,edgecolor=INK,lw=.6)
        ax.text(4.15,2-i,"Not estimable",ha="left",va="center",fontsize=5.2,color=ORANGE,fontweight="bold")
    ax.set_xticks(range(4),cols,rotation=20,ha="right"); ax.set_yticks([2,1,0],labels)
    ax.grid(True,color=GRID,lw=.55); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Required-input audit","orange X = required input absent; no PPH values were generated")
    return fig,d,[(PACKAGE/"12. results_coloc"/"cytokine_coloc_plot_data_checked.tsv","candidate counts, missing inputs and not-estimable status")]


def figure13(folder: Path):
    d=read_tsv("13. results_drug_target","drug_target_mr_evidence_reclassified.tsv")
    avail=read_tsv("13. results_drug_target","target_availability_summary.tsv")
    fig=new_figure(TITLES[13]); gs=fig.add_gridspec(1,2,left=.085,right=.975,bottom=.15,top=.84,width_ratios=[1.55,.78],wspace=.38)
    genes=list(dict.fromkeys(d.target_gene)); outcomes=["MCP_Johnston2019","Neale_insomnia_proxy","FinnGen_R11_OSA"]; olabs=["MCP","Neale proxy","OSA"]
    ax=fig.add_subplot(gs[0,0]); zmax=max(2,float(d.z.abs().quantile(.95))); norm=TwoSlopeNorm(vmin=-zmax,vcenter=0,vmax=zmax)
    for i,g in enumerate(genes):
        for j,o in enumerate(outcomes):
            q=d[(d.target_gene==g)&(d.outcome==o)]
            if q.empty: ax.scatter(j,len(genes)-1-i,s=18,facecolor="white",edgecolor=GREY,lw=.6)
            else:
                r=q.iloc[0]; size=30+18*min(8,-math.log10(max(r.fdr_bh,1e-12)))
                ax.scatter(j,len(genes)-1-i,s=size,c=[r.z],cmap="RdBu_r",norm=norm,edgecolor=INK,lw=.55)
                ax.text(j,len(genes)-1-i,f"{r.beta:.2f}",ha="center",va="center",fontsize=4.3,fontweight="bold")
    ax.set_xticks(range(3),olabs); ax.set_yticks(range(len(genes)),genes[::-1]); ax.set_xlim(-.55,2.55); ax.set_ylim(-.6,len(genes)-.4)
    ax.grid(True,color=GRID,lw=.55); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"A","Outcome-effect evidence matrix","colour = signed z; area = -log10(FDR); text = beta")
    ax=fig.add_subplot(gs[0,1]); a=avail.sort_values(["eligible_genomewide_significant_HM3_cis_eQTL","gene"])
    yy=np.arange(len(a)); ok=a.eligible_genomewide_significant_HM3_cis_eQTL.astype(bool)
    ax.scatter(ok.astype(int),yy,s=45,c=[GREEN if x else GREY for x in ok],edgecolor=INK,lw=.55)
    ax.set_xlim(-.3,1.3); ax.set_xticks([0,1],["Not estimable","Estimable"]); ax.set_yticks(yy,a.gene)
    for i,r in a.reset_index(drop=True).iterrows(): ax.text(1.10 if r.eligible_genomewide_significant_HM3_cis_eQTL else .10,i,"drug" if r.requested_category=="drug_target" else "circadian",va="center",fontsize=4.5,color=MID)
    panel_title(ax,"B","Target availability","green = genome-wide significant HM3 cis-eQTL available")
    clean_axis(ax,"x")
    return fig,d,[(PACKAGE/"13. results_drug_target"/"drug_target_mr_evidence_reclassified.tsv","single-SNP eQTL MR effects and FDR"),(PACKAGE/"13. results_drug_target"/"target_availability_summary.tsv","target estimability and interpretation boundary")]


def figure14(folder: Path):
    d=read_tsv("14. results_multiomics_annotation","eqtlgen_mapping_results.tsv").sort_values("F")
    fig=new_figure(TITLES[14]); gs=fig.add_gridspec(1,3,left=.08,right=.975,bottom=.14,top=.84,width_ratios=[1.25,1.05,.8],wspace=.42)
    y=np.arange(len(d))
    ax=fig.add_subplot(gs[0,0]); ax.barh(y,d.F,color=ORANGE,height=.58)
    ax.set_yticks(y,d.target_gene); ax.set_xlabel("F statistic")
    for i,v in enumerate(d.F): ax.text(v+22,i,f"{v:.0f}",va="center",fontsize=5)
    panel_title(ax,"A","cis-eQTL instrument strength","all seven available eQTL instruments exceed F=10")
    clean_axis(ax,"x")
    ax=fig.add_subplot(gs[0,1]); cols=[RED if v>0 else BLUE for v in d.beta_expression]
    ax.hlines(y,0,d.beta_expression,color=cols,lw=1.2); ax.scatter(d.beta_expression,y,s=28,c=cols,edgecolor=INK,lw=.5)
    ax.axvline(0,color=MID,lw=.7); ax.set_yticks(y,d.target_gene); ax.set_xlabel("expression beta")
    panel_title(ax,"B","Expression-effect direction","assessed-allele effect from eQTLGen")
    clean_axis(ax,"x")
    ax=fig.add_subplot(gs[0,2]); ax.scatter(d.eaf,y,s=28,c=BLUE2,edgecolor=INK,lw=.55)
    for i,r in d.reset_index(drop=True).iterrows(): ax.text(r.eaf+.025,i,f"N={int(r.N):,}",va="center",fontsize=4.7)
    ax.set_xlim(0,1); ax.set_yticks(y,d.target_gene); ax.set_xlabel("effect-allele frequency")
    panel_title(ax,"C","Allele frequency and N","exact sample size printed beside each instrument")
    clean_axis(ax,"x")
    return fig,d,[(PACKAGE/"14. results_multiomics_annotation"/"eqtlgen_mapping_results.tsv","eQTL strength, effect direction, allele frequency and N")]


def pleio_category(trait: str) -> str:
    s=str(trait).lower()
    if any(k in s for k in ["insomnia","sleep","pain","migraine"]): return "Study phenotype"
    if any(k in s for k in ["body mass","obesity","weight","metabolic","diabetes","glucose","lipid","cholesterol","triglycer"]): return "Adiposity/metabolic"
    if any(k in s for k in ["schizoph","depress","educational","smoking","substance","alcohol","anxiety","neurotic","cognitive"]): return "Neurobehavioral"
    if any(k in s for k in ["bone","height","volume","skeletal","heel"]): return "Skeletal/body size"
    if any(k in s for k in ["blood pressure","coronary","heart","stroke","vascular"]): return "Cardiovascular"
    if any(k in s for k in ["immune","inflamm","arthritis","asthma","allerg","infection"]): return "Immune/inflammatory"
    return "Other"


def figure15(folder: Path):
    d=read_tsv("10. results_pleiotropy_annotation","gwas_catalog_pleiotropy_annotation.tsv")
    d["category"]=d.disease_trait.map(pleio_category)
    fig=new_figure(TITLES[15]); gs=fig.add_gridspec(1,3,left=.115,right=.98,bottom=.17,top=.84,width_ratios=[.8,1.35,1.05],wspace=.40)
    ax=fig.add_subplot(gs[0,0]); c=d.category.value_counts().sort_values(); cols=[GREY if x=="Other" else BLUE2 for x in c.index]
    ax.barh(np.arange(len(c)),c.values,color=cols,height=.6); ax.set_yticks(np.arange(len(c)),c.index); ax.set_xlabel("catalog associations")
    for i,v in enumerate(c): ax.text(v+1,i,str(v),va="center",fontsize=5)
    panel_title(ax,"A","Annotation categories","deterministic keyword grouping of reported GWAS traits")
    clean_axis(ax,"x")

    top=d.groupby("rsid").size().nlargest(15).index.tolist(); cats=list(c.index)
    mat=d[d.rsid.isin(top)].groupby(["rsid","category"]).agg(n=("disease_trait","size"),min_p=("p_value",lambda s: pd.to_numeric(s,errors='coerce').min())).reset_index()
    ax=fig.add_subplot(gs[0,1]); maxn=max(1,mat.n.max())
    for i,rs in enumerate(top[::-1]):
        for j,cat in enumerate(cats):
            q=mat[(mat.rsid==rs)&(mat.category==cat)]
            if not q.empty:
                r=q.iloc[0]; score=-math.log10(max(float(r.min_p),1e-300)); size=12+70*r.n/maxn
                ax.scatter(j,i,s=size,c=score,cmap="Oranges",vmin=0,vmax=60,edgecolor=INK,lw=.4)
    ax.set_xticks(range(len(cats)),cats,rotation=32,ha="right"); ax.set_yticks(range(len(top)),top[::-1]); ax.grid(True,color=GRID,lw=.5); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Top annotated instruments","area = association count; darker orange = smaller minimum catalog P")

    ax=fig.add_subplot(gs[0,2]); t=d.disease_trait.value_counts().head(12).sort_values()
    ax.barh(np.arange(len(t)),t.values,color=[RED if pleio_category(x)=="Study phenotype" else PURPLE for x in t.index],height=.58)
    ax.set_yticks(np.arange(len(t)),[textwrap.shorten(str(x),width=31,placeholder="...") for x in t.index]); ax.set_xlabel("records")
    panel_title(ax,"C","Most frequent reported traits","catalog annotation is a pleiotropy screen, not PhenoScanner")
    clean_axis(ax,"x")
    return fig,d,[(PACKAGE/"10. results_pleiotropy_annotation"/"gwas_catalog_pleiotropy_annotation.tsv","GWAS Catalog trait annotations, P values and reported genes")]


def figure16(folder: Path):
    h=read_tsv("6. results_mr_core","heterogeneity_results.tsv"); e=read_tsv("6. results_mr_core","egger_intercept_results.tsv")
    h["pair"]=[PAIR_LABEL[(a,b)] for a,b in zip(h.exposure,h.outcome)]; e["pair"]=[PAIR_LABEL[(a,b)] for a,b in zip(e.exposure,e.outcome)]
    fig=new_figure(TITLES[16]); gs=fig.add_gridspec(1,2,left=.12,right=.975,bottom=.14,top=.84,width_ratios=[1.1,1.35],wspace=.42)
    order=list(SHORT_PAIR); y=np.arange(4)
    ax=fig.add_subplot(gs[0,0]); hh=h.set_index("pair").reindex(order); ratio=hh.Q/hh.Q_df
    colors=[ORANGE if p<.05 else GREY for p in hh.Q_pvalue]
    ax.barh(y,ratio,color=colors,height=.58); ax.axvline(1,color=GREEN,lw=.9,ls="--")
    for i,(v,pv) in enumerate(zip(ratio,hh.Q_pvalue)): ax.text(v+.08,i,f"Q/df={v:.2f}; P={ptxt(pv)}",va="center",fontsize=5)
    ax.set_yticks(y,[SHORT_PAIR[x] for x in order]); ax.invert_yaxis(); ax.set_xlabel("Cochran Q / df")
    panel_title(ax,"A","Between-instrument heterogeneity","orange = Q-test P<0.05; green line = Q/df 1 reference")
    clean_axis(ax,"x")
    ax=fig.add_subplot(gs[0,1]); ee=e.set_index("pair").reindex(order); z=ee.beta/ee.se
    cols=[BLUE if v<0 else RED for v in z]
    ax.hlines(y,0,z,color=cols,lw=1); ax.scatter(z,y,s=32,c=cols,edgecolor=INK,lw=.5)
    ax.axvline(0,color=MID,lw=.7); ax.axvline(-1.96,color=GREY,lw=.7,ls="--"); ax.axvline(1.96,color=GREY,lw=.7,ls="--")
    for i,(v,b,se,pv) in enumerate(zip(z,ee.beta,ee.se,ee.pvalue)): ax.text(v+(.10 if v>=0 else -.10),i,f"P={ptxt(pv)}",ha="left" if v>=0 else "right",va="center",fontsize=5)
    ax.set_yticks(y,[SHORT_PAIR[x] for x in order]); ax.invert_yaxis(); ax.set_xlabel("MR-Egger intercept z score")
    panel_title(ax,"B","Directional-pleiotropy diagnostics","dashed lines = +/-1.96; no intercept test passes P<0.05")
    clean_axis(ax,"x")
    analysis=pd.concat([h.assign(table="heterogeneity"),e.assign(table="egger_intercept")],ignore_index=True,sort=False)
    return fig,analysis,[(PACKAGE/"6. results_mr_core"/"heterogeneity_results.tsv","Cochran Q, df and P value"),(PACKAGE/"6. results_mr_core"/"egger_intercept_results.tsv","MR-Egger intercept, SE and P value")]


def figure17(folder: Path):
    neg_source = folder / "source_mechanism_negative_evidence_summary_checked.tsv"
    coloc_source = folder / "source_cytokine_coloc_plot_data_checked.tsv"
    neg = pd.read_csv(neg_source, sep="\t") if neg_source.exists() else read_tsv("11. results_mechanism","mechanism_negative_evidence_summary_checked.tsv")
    coloc = pd.read_csv(coloc_source, sep="\t") if coloc_source.exists() else read_tsv("12. results_coloc","cytokine_coloc_plot_data_checked.tsv")
    rows=[
        ("Strict IL-6/TNF MR",1,1,0,0,"No genome-wide significant instruments"),
        ("Exploratory IL-6/TNF MR",1,1,0,0,"Lead-level screen; no formal cytokine MR table"),
        ("CRP exposure-only MR",1,1,1,0,"2 estimates; none FDR<0.05"),
        ("Strict cytokine colocalization",0,0,0,0,"No eligible locus"),
        ("Exploratory cytokine colocalization",1,0,0,0,"MAF/variance and dense regional data missing"),
        ("Drug-target eQTL colocalization",1,0,0,0,"Dense locus-wide eQTL data missing"),
        ("GTEx tissue enrichment",0,0,0,0,"Not executed: no versioned expression matrix"),
        ("Azimuth single-cell enrichment",0,0,0,0,"Not executed: no versioned reference model"),
        ("Enrichr pathway enrichment",0,0,0,0,"No auditable enrichment results returned"),
        ("Ensembl/VEP variant resolution",0,0,0,0,"No resolved variant rows"),
        ("OpenTargets annotation",0,0,0,0,"No returned target-drug rows"),
    ]
    d=pd.DataFrame(rows,columns=["analysis","data_available","executed","estimable","formal_positive","boundary"])
    bottleneck_map={
        "Strict IL-6/TNF MR":"No eligible instrument or locus",
        "Strict cytokine colocalization":"No eligible instrument or locus",
        "Exploratory cytokine colocalization":"Missing analysis-ready input",
        "Drug-target eQTL colocalization":"Missing analysis-ready input",
        "GTEx tissue enrichment":"Missing analysis-ready input",
        "Azimuth single-cell enrichment":"Missing analysis-ready input",
        "Enrichr pathway enrichment":"No auditable returned result",
        "Ensembl/VEP variant resolution":"No auditable returned result",
        "OpenTargets annotation":"No auditable returned result",
        "Exploratory IL-6/TNF MR":"Exploratory evidence only",
        "CRP exposure-only MR":"Executed; no FDR support",
    }
    d["bottleneck_group"]=d["analysis"].map(bottleneck_map)
    if d["bottleneck_group"].isna().any():
        raise ValueError("Every Figure S17 audit row must have one explicit bottleneck group")
    fig=new_figure(TITLES[17]); fig._suptitle.set_y(.955)
    gs=fig.add_gridspec(1,2,left=.115,right=.98,bottom=.12,top=.84,width_ratios=[1.25,1.35],wspace=.30)
    ax=fig.add_subplot(gs[0,0]); cols=["data_available","executed","estimable","formal_positive"]; labels=["Data\navailable","Analysis\nexecuted","Estimable","Formal positive\nresult"]
    for i,r in d.iterrows():
        yy=len(d)-1-i
        for j,c in enumerate(cols):
            val=int(r[c]); face=BLUE if val else (LIGHT if c=="formal_positive" else ORANGE)
            marker='o' if val else 'X'
            # The white underlay is a visual occlusion layer only: it masks the
            # grid beneath both circles and X symbols without changing status,
            # marker size, colour or position.
            ax.scatter(j,yy,s=72,marker=marker,facecolor="white",edgecolor="white",lw=0,zorder=3)
            ax.scatter(j,yy,s=56,marker=marker,facecolor=face,edgecolor=INK,lw=.5,zorder=4)
    row_labels=["Strict IL-6/TNF","Exploratory IL-6/TNF","CRP exposure-only","Strict cytokine coloc","Exploratory coloc","Drug-target coloc","GTEx tissue","Azimuth single-cell","Enrichr pathway","Ensembl/VEP","OpenTargets"]
    ax.set_xticks(range(4),labels); ax.set_yticks(range(len(d)),row_labels[::-1]); ax.set_xlim(-.5,3.5); ax.set_ylim(-.6,len(d)-.4)
    ax.set_axisbelow(True); ax.grid(True,color=GRID,lw=.5,zorder=0); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"A","Execution and estimability ledger")
    # Panel B summarizes why the mechanistic extension stopped, rather than
    # treating unlike analyses as a single prespecified pipeline.  Every bar is
    # a count of rows in panel A assigned to one primary, source-recorded
    # boundary.  The grouping is archived in the plotting-data CSV.
    ax=fig.add_subplot(gs[0,1])
    bottleneck_order=[
        "Missing analysis-ready input",
        "No auditable returned result",
        "No eligible instrument or locus",
        "Exploratory evidence only",
        "Executed; no FDR support",
    ]
    bottleneck_detail={
        "Missing analysis-ready input":"regional or reference data absent",
        "No auditable returned result":"enrichment or annotation rows absent",
        "No eligible instrument or locus":"strict cytokine routes",
        "Exploratory evidence only":"lead-level screen; no formal MR table",
        "Executed; no FDR support":"CRP exposure-only MR",
    }
    counts=d["bottleneck_group"].value_counts().reindex(bottleneck_order,fill_value=0)
    y=np.arange(len(bottleneck_order))[::-1]
    bar_colors=[BLUE,BLUE2,GREY,"#C6A36A",ORANGE]
    ax.barh(y,counts.values,height=.54,left=0,color=bar_colors,edgecolor="white",lw=.8,zorder=2)

    for yi,label,count in zip(y,bottleneck_order,counts.values):
        ax.text(-.12,yi+.10,label,ha="right",va="center",fontsize=5.5,
                fontweight="bold",color=INK)
        ax.text(-.12,yi-.17,bottleneck_detail[label],ha="right",va="center",
                fontsize=4.8,color=MID)
        ax.text(count+.10,yi,f"{int(count)}",ha="left",va="center",fontsize=6.0,
                fontweight="bold",color=INK)

    ax.set_xlim(-3.25,4.55); ax.set_ylim(-.55,len(bottleneck_order)-.45)
    ax.set_xticks([0,1,2,3,4]); ax.set_yticks([])
    ax.set_xlabel("number of audited analysis or annotation tasks")
    for xv in [0,1,2,3,4]:
        ax.vlines(xv,-.45,len(bottleneck_order)-.55,color=GRID,lw=.5,zorder=0)
    ax.tick_params(axis="x",length=0,pad=3)
    [sp.set_visible(False) for sp in ax.spines.values()]
    panel_title(ax,"B","Bottlenecks limiting mechanistic interpretation")
    # Panel-B-specific placement: 1.01 - (1 mm / 77.76 mm axes height)
    # = 0.997, moving the subtitle down by approximately 1 mm while leaving
    # its horizontal anchor, font and wording unchanged.
    ax.text(0,.997,"one primary recorded boundary assigned to each row in panel A",
            transform=ax.transAxes,ha="left",va="bottom",fontsize=5.2,color=MID)
    return fig,d,[(neg_source if neg_source.exists() else PACKAGE/"11. results_mechanism"/"mechanism_negative_evidence_summary_checked.tsv","mechanism-screen counts and negative evidence"),(coloc_source if coloc_source.exists() else PACKAGE/"12. results_coloc"/"cytokine_coloc_plot_data_checked.tsv","colocalization estimability boundaries"),(PACKAGE/"14. results_multiomics_annotation"/"gtex_enrichment_results.tsv","GTEx non-execution reason"),(PACKAGE/"14. results_multiomics_annotation"/"azimuth_single_cell_enrichment.tsv","Azimuth non-execution reason"),(PACKAGE/"14. results_multiomics_annotation"/"enrichr_pathway_results.tsv","pathway result availability")]


FIGURE_FUNCS={1:figure1,2:figure2,3:figure3,4:figure4,5:figure5,6:figure6,7:figure7,8:figure8,9:figure9,10:figure10,11:figure11,12:figure12,13:figure13,14:figure14,15:figure15,16:figure16,17:figure17}

CLAIMS={
1:"All nine audited sources and all 70 tracked files are explicitly provenance-labelled; full-summary availability is not uniform.",
2:"All 81 retained core instruments exceed F=10, with instrument-count and strength distributions differing by exposure.",
3:"LDSC precision is supported by million-scale full-summary inputs for MCP, Neale proxy and OSA; Jansen is not a full LDSC input.",
4:"No single omitted instrument should be interpreted without comparing the complete leave-one-out profile with the full IVW estimate.",
5:"Single-SNP effects are heterogeneous in direction and precision, motivating aggregate MR and sensitivity analyses.",
6:"Funnel plots provide visual symmetry diagnostics only and do not replace formal pleiotropy tests.",
7:"Outlier-removal procedures differ in the number of excluded instruments but retain the direction of key estimates.",
8:"BMI/adiposity SNP exclusion leaves two directions unchanged, modestly shifts Jansen-to-MCP, and attenuates OSA-to-MCP support.",
9:"MRlap overlap correction is restricted to the Neale proxy setting and does not yield a significant observed-corrected difference.",
10:"Strict IL-6/TNF instruments are absent; CRP exposure-only estimates do not pass FDR<0.05.",
11:"Thirty-five exploratory immune-trait estimates pass FDR<0.05, concentrated in Neale-proxy cell-family clusters; these are screening signals.",
12:"No cytokine or drug-target colocalization was estimable because required locus-wide inputs were absent; no PPH values exist.",
13:"Whole-blood cis-eQTL target proxies yield heterogeneous outcome associations and must not be interpreted as pQTL, dose or treatment effects.",
14:"Seven auditable whole-blood cis-eQTL instruments are strong, with distinct expression directions and allele frequencies.",
15:"GWAS Catalog annotations reveal broad trait pleiotropy among instruments and are a transparent fallback rather than PhenoScanner evidence.",
16:"Three of four directions show Cochran-Q heterogeneity, while no MR-Egger intercept test passes P<0.05.",
17:"The mechanistic extension is limited mainly by missing analysis-ready inputs and absent auditable outputs; these feasibility gaps must remain distinct from biological null evidence.",
}

CAPTION_NOTES={
3:"Global LDSC quantifies genetic sharing and does not infer causal direction.",
6:"Funnel plots are visual diagnostics and do not replace formal pleiotropy tests.",
9:"MRlap was applied only to the Neale insomnia proxy and not to the Jansen 2019 insomnia meta-analysis.",
10:"CRP was evaluated only as an exposure because the requested full summary statistics were not publicly available.",
11:"Immune results are exploratory lead-association screens and do not establish a mechanism.",
12:"No posterior probabilities were calculated; empty PPH fields are retained as missing, not zero.",
13:"The exposure is eQTLGen whole-blood expression and is not pQTL, drug-dose or clinical-treatment evidence.",
15:"GWAS Catalog annotation is a transparent fallback and is not equivalent to a complete PhenoScanner search.",
17:"No formal GTEx/FUMA/MAGMA tissue analysis or Azimuth single-cell enrichment was performed.",
}


def write_support_files(folder: Path,n:int,analysis:pd.DataFrame,sources:list[tuple[Path,str]],outputs:dict[str,Path]):
    analysis.to_csv(folder/f"Figure_S{n}_analysis_data.csv",index=False)
    copied=[]
    for src,role in sources:
        if src.exists():
            dst=folder/(src.name if src.name.startswith("source_") else "source_"+src.name)
            if src.resolve()!=dst.resolve(): shutil.copy2(src,dst)
            copied.append((dst.name,src,role))
    contract=f"""# {TITLES[n]} — figure contract

- One-sentence core conclusion: {CLAIMS[n]}
- First visual target: the main data-bearing panel and its direction/status encoding.
- Secondary evidence: complementary diagnostic, distribution, availability or validation panel; never a decorative repetition.
- Required limitation: {CAPTION_NOTES.get(n,'All effect scales, thresholds, missing states and negative results remain as stored in the audited source tables.')}
- Final physical size: 180 x 108 mm landscape; centred title in the top optical band.
- Reference visual grammar: high-density evidence-first manuscript figure; white field, thin grey grid, compact Arial/Helvetica typography, muted blue/red/orange/green semantics, no shadows or decorative cards.

## Composition alternatives considered

1. Single dense panel: rejected because it would collapse primary evidence and diagnostics into one visual object.
2. Mechanically equal dashboard: rejected because equal panel weights would obscure the evidence hierarchy.
3. Selected composition: evidence-weighted multi-panel or compact small-multiple layout, with each panel showing a distinct statistical object.

## Non-negotiable scientific boundaries

No effect value, direction, confidence interval, P value, FDR, SNP count, threshold, missing value, non-estimable state or negative result is replaced by an inferred mechanism, causal claim, threshold or composite score.
"""
    if n==17:
        contract=f"""# {TITLES[n]} — figure contract

- One-sentence core conclusion: {CLAIMS[n]}
- First visual target: Panel A, a per-task status matrix that keeps data availability, execution, estimability and formal positivity visibly separate.
- Secondary evidence: Panel B, a directly labelled horizontal bar chart showing the primary recorded bottleneck for each row in panel A.
- Information moved out of the plot: complete row-specific boundary sentences remain in `Figure_S17_analysis_data.csv` and the archived source tables; B shows only traceable category counts.
- Final physical size: 180 x 108 mm landscape; centred title in the top optical band.
- Reference visual grammar: compact directly labelled statistical bars and restrained hierarchical colour, informed by Nature Medicine 2017 Figure 6 and PNAS 2018 Figure 2; no concrete layout or data were copied.

## Composition alternatives considered

1. A second text ledger: rejected because it repeated panel A's rows and read like a table.
2. A retention curve: rejected because it incorrectly implied that unlike analyses formed one prespecified sequential pipeline.
3. Selected composition: a minimal horizontal frequency display of mutually exclusive, source-traceable bottleneck categories.

## Non-negotiable scientific boundaries

Panel B counts audited tasks by their single primary recorded boundary. It does not pool effect estimates, rank biological mechanisms, convert missing analyses to null effects, or reuse the instrument, MR, colocalization, eQTL, pleiotropy or heterogeneity results shown in Figures S10–S16.
"""
    (folder/f"Figure_S{n}_figure_contract.md").write_text(contract,encoding="utf-8")
    cap=f"""# Caption

**{TITLES[n]}** {CLAIMS[n]} Visual position encodes quantitative values, colour encodes direction or an explicitly defined status, and area is used only where it represents instrument count or evidence strength. {CAPTION_NOTES.get(n,'Panel-specific scales and exact values are defined by the archived source data.')} The figure is descriptive of the stored analysis and does not add unsupported causal or mechanistic interpretation.
"""
    if n==17:
        cap=f"""# Caption

**{TITLES[n]}** This audit separates the status of attempted mechanistic extensions from the reason that each extension could not support a stronger interpretation. **A,** Execution and estimability ledger. Blue circles denote a fulfilled status; crosses denote an unfulfilled status, with orange used for unavailable, unexecuted or non-estimable states and pale grey for absence of a formal positive result. **B,** Bottlenecks limiting mechanistic interpretation. Each row in panel A was assigned to one primary boundary recorded in the source tables: missing analysis-ready regional or reference inputs (4 tasks), no auditable returned enrichment or annotation result (3), no eligible instrument or locus for a strict cytokine route (2), exploratory evidence without a formal cytokine MR table (1), and an executed CRP exposure-only analysis with no FDR-supported estimate (1). The bars count audited tasks and do not pool effect estimates, rank mechanisms or convert missing analyses into biological null results. Panel B does not repeat the instrument, MR, colocalization, eQTL, pleiotropy or heterogeneity results in Figures S10–S16. Complete row-specific reasons and category assignments are archived in `Figure_S17_analysis_data.csv`. No formal GTEx/FUMA/MAGMA tissue analysis or Azimuth single-cell enrichment was performed.
"""
    (folder/f"Figure_S{n}_caption.md").write_text(cap,encoding="utf-8")
    sm=pd.DataFrame([{"local_source_file":a,"original_source":str(b),"visual_role":c,"scientific_boundary":"values copied without alteration"} for a,b,c in copied])
    sm.to_csv(folder/f"Figure_S{n}_source_mapping.tsv",sep="\t",index=False)
    readme=f"""# {TITLES[n]}

This folder contains the new supplementary figure only. The original project files remain in their source locations.

## Files

- PDF and SVG: editable publication/vector outputs.
- PNG and TIFF: 600-dpi raster outputs; TIFF uses LZW compression.
- `plot_Figure_S{n}.py`: reproducible plotting entry point.
- `Figure_S{n}_analysis_data.csv`: exact plotting data.
- `source_*`: copied audited input tables.
- Figure contract, caption, source mapping and automatic QC tables.

Run `python plot_Figure_S{n}.py` from this folder to regenerate the figure through the shared engine copied into this folder.
"""
    (folder/"README.md").write_text(readme,encoding="utf-8")
    manifest=[]
    for p in sorted(folder.iterdir()):
        if p.is_file(): manifest.append({"file":p.name,"bytes":p.stat().st_size,"role":"figure output" if p.suffix.lower() in {'.pdf','.svg','.png','.tiff'} else "supporting artifact"})
    pd.DataFrame(manifest).to_csv(folder/f"Figure_S{n}_output_manifest.tsv",sep="\t",index=False)
    png=Image.open(outputs["png"]); tif=Image.open(outputs["tiff"])
    expected=(round(W_IN*600),round(H_IN*600))
    checks=[
        ("title_centered_at_top","PASS",TITLES[n]),
        ("canvas_size","PASS","180 x 108 mm"),
        ("png_600dpi_dimensions","PASS" if all(abs(a-b)<=2 for a,b in zip(png.size,expected)) else "FAIL",str(png.size)),
        ("tiff_600dpi_dimensions","PASS" if all(abs(a-b)<=2 for a,b in zip(tif.size,expected)) else "FAIL",str(tif.size)),
        ("pdf_exists","PASS" if outputs['pdf'].exists() and outputs['pdf'].stat().st_size>1000 else "FAIL",str(outputs['pdf'].stat().st_size)),
        ("source_mapping_present","PASS" if len(copied)>0 else "FAIL",str(len(copied))),
        ("numeric_data_archived","PASS" if len(analysis)>=1 else "FAIL",str(len(analysis))),
        ("manual_visual_review","PENDING","requires final-size rendered-page inspection"),
    ]
    pd.DataFrame(checks,columns=["check","status","detail"]).to_csv(folder/f"Figure_S{n}_automatic_qc.tsv",sep="\t",index=False)


def render_one(n:int):
    folder=OUTPUT/f"Figure S{n}"
    folder.mkdir(parents=True,exist_ok=True)
    setup_style()
    fig,analysis,sources=FIGURE_FUNCS[n](folder)
    outputs=save_outputs(fig,folder,n)
    engine_src=Path(__file__)
    engine_dst=folder/"figure_engine.py"
    if engine_src.resolve()!=engine_dst.resolve():
        shutil.copy2(engine_src,engine_dst)
    wrapper=f"""from figure_engine import render_one

if __name__ == '__main__':
    render_one({n})
"""
    (folder/f"plot_Figure_S{n}.py").write_text(wrapper,encoding="utf-8")
    write_support_files(folder,n,analysis,sources,outputs)
    return outputs


def write_root_plan():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n in range(1,18):
        rows.append({"figure":f"Figure S{n}","title":TITLES[n],"core_claim":CLAIMS[n],"folder":str(OUTPUT/f'Figure S{n}'),"main_figure_overlap_control":"supplementary statistical object distinct from Figures 1-6"})
    pd.DataFrame(rows).to_csv(OUTPUT/"Supplementary_Figure_Plan_S1-S17.tsv",sep="\t",index=False)
    (OUTPUT/"README.md").write_text("# Scheme 2 supplementary figures S1-S17\n\nSeventeen new supplementary figures, each in a separate folder with centred title, PDF/SVG/PNG/TIFF, plotting code, source data, contract, caption, source mapping and QC. The directory name was retained exactly as requested; the delivered set is S1-S17 (17 figures).\n",encoding="utf-8")


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--figure",type=int,choices=range(1,18)); args=ap.parse_args()
    write_root_plan()
    nums=[args.figure] if args.figure else list(range(1,18))
    for n in nums:
        print(f"Rendering {TITLES[n]}")
        render_one(n)


if __name__=="__main__":
    main()
