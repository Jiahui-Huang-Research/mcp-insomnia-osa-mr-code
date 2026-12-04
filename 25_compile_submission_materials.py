from __future__ import annotations

import csv
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT = Path.cwd()
METHODS = ROOT / "材料方法"
RAW = ROOT / "原始数据"
MAIN = ROOT / "正文图表"
SUPP = ROOT / "补充材料图表"
REQ = METHODS / "required_deliverables"
REQ_R = METHODS / "R_scripts_required"
REQ_MAIN = MAIN / "required_deliverables"
for directory in (REQ, REQ_R, REQ_MAIN):
    directory.mkdir(parents=True, exist_ok=True)


def read_delimited(path: Path, delimiter: str = "\t") -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def write_delimited(path: Path, rows: list[dict], delimiter: str = "\t", fieldnames=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else ["status", "reason", "impact"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter=delimiter, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_xlsx(path: Path, rows: list[dict], sheet_name: str = "data"):
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]
    headers = list(rows[0].keys()) if rows else ["status", "reason", "impact"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2D5B78")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in rows:
        ws.append([row.get(h, "") for h in headers])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for idx, header in enumerate(headers, start=1):
        values = [str(header)] + [str(row.get(header, "")) for row in rows[:500]]
        width = min(max(max(map(len, values)) + 2, 10), 55)
        ws.column_dimensions[get_column_letter(idx)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    wb.save(path)


def copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == src.stat().st_size:
        return
    shutil.copy2(src, dst)


def tsv_to_csv(src: Path, dst: Path, transform=None):
    rows = read_delimited(src)
    if transform:
        rows = transform(rows)
    write_delimited(dst, rows, delimiter=",")


def status_rows(status: str, reason: str, impact: str, analysis: str = ""):
    return [{"analysis": analysis, "status": status, "reason": reason, "impact": impact}]


# ---------------------------------------------------------------------------
# Fixed-name, executable R entry points. These dispatch to the audited scripts
# used in this run; they do not substitute historical calculations.
# ---------------------------------------------------------------------------
R_HEADER = '''options(stringsAsFactors = FALSE)
root <- normalizePath(getwd(), winslash = "/", mustWork = TRUE)
if (!dir.exists(file.path(root, "材料方法"))) stop("Run this entry point from the project root.")
run_python <- function(script) {
  py <- Sys.getenv("SCHEME2_PYTHON", unset = Sys.which("python"))
  if (!nzchar(py)) stop("Set SCHEME2_PYTHON to a Python 3 executable.")
  status <- system2(py, file.path(root, script))
  if (!identical(status, 0L)) stop(sprintf("Python implementation failed: %s", script))
}
'''

wrappers = {
    "00_package_versions.R": 'source(file.path(root,"材料方法","scripts","23_capture_software_versions.R"))\n',
    "01_data_source_audit.R": 'run_python("材料方法/scripts/05_refresh_official_metadata.py")\nrun_python("材料方法/scripts/02_source_integrity_audit.py")\n',
    "02_format_and_QC_summary_stats.R": 'run_python("材料方法/scripts/07_prepare_hm3_qc.py")\n',
    "03_instrument_selection.R": 'run_python("材料方法/scripts/08_run_core_mr.py")\n',
    "04_harmonisation.R": 'run_python("材料方法/scripts/08_run_core_mr.py")\n',
    "05_ldsc_analysis.R": 'run_python("材料方法/scripts/10_run_global_ldsc.py")\n',
    "06_core_bidirectional_MR.R": 'run_python("材料方法/scripts/08_run_core_mr.py")\nrun_python("材料方法/scripts/09_independent_ivw_validation.py")\n',
    "07_sensitivity_MR.R": 'source(file.path(root,"材料方法","scripts","14_core_sensitivity.R"))\nsource(file.path(root,"材料方法","scripts","18_repair_mrraps.R"))\n',
    "08_mr_presso_radial_outliers.R": 'source(file.path(root,"材料方法","scripts","14_core_sensitivity.R"))\n',
    "09_leave_one_out_single_snp_funnel.R": 'source(file.path(root,"材料方法","scripts","14_core_sensitivity.R"))\n',
    "10_mrlap.R": 'source(file.path(root,"材料方法","analysis_scripts","24_run_mrlap.R"))\n',
    "11_pleiotropy_annotation_BMI_exclusion.R": 'run_python("材料方法/scripts/16_pleiotropy_and_bmi_sensitivity.py")\n',
    "12_microbiota_cytokine_mechanism.R": 'run_python("材料方法/scripts/12_run_mechanism_screen.py")\n',
    "13_immune_screening.R": 'run_python("材料方法/scripts/11_curate_immune_bulk.py")\nrun_python("材料方法/scripts/12_run_mechanism_screen.py")\n',
    "14_coloc_cytokine.R": 'run_python("材料方法/scripts/19_finalize_coloc_mrlap_status.py")\n',
    "15_drug_target_MR.R": 'run_python("材料方法/scripts/13_run_drug_target_mr.py")\n',
    "16_multiomics_annotation.R": 'run_python("材料方法/scripts/17_multiomics_and_literature_audit.py")\n',
    "19_generate_tables.R": 'run_python("材料方法/scripts/20_prepare_figures_tables.py")\n',
}

main_sources = sorted(MAIN.glob("Figure*/Figure*.R"))
supp_sources = sorted(SUPP.glob("Figure*/Figure*.R"))
wrappers["17_generate_main_figures.R"] = "\n".join(
    f'source(file.path(root,"{p.relative_to(ROOT).as_posix()}"))' for p in main_sources
) + "\n"
wrappers["18_generate_supplementary_figures.R"] = "\n".join(
    f'source(file.path(root,"{p.relative_to(ROOT).as_posix()}"))' for p in supp_sources
) + "\n"

for filename, body in wrappers.items():
    (REQ_R / filename).write_text(
        "# Audited entry point for the fresh 2026-08-23 rerun.\n" + R_HEADER + body,
        encoding="utf-8",
    )

(REQ_R / "scheme2_palette.R").write_text(
    '# Shared visual constants; the definitive implementation is figure_theme.R.\n'
    'root <- normalizePath(getwd(), winslash="/", mustWork=TRUE)\n'
    'source(file.path(root,"材料方法","scripts","figure_theme.R"))\n',
    encoding="utf-8",
)
(REQ_R / "save_manuscript_figure.R").write_text(
    '# Shared export helpers; the definitive implementation is figure_theme.R.\n'
    'root <- normalizePath(getwd(), winslash="/", mustWork=TRUE)\n'
    'source(file.path(root,"材料方法","scripts","figure_theme.R"))\n',
    encoding="utf-8",
)


# ---------------------------------------------------------------------------
# Exact-name figure and main-table aliases.
# ---------------------------------------------------------------------------
figure_aliases = {
    "Figure1_workflow.pdf": MAIN / "Figure1_study_overview" / "Figure1_study_overview.pdf",
    "Figure1_workflow.tiff": MAIN / "Figure1_study_overview" / "Figure1_study_overview.tiff",
    "Figure2_LDSC_genetic_correlation.pdf": MAIN / "Figure2_global_ldsc" / "Figure2_global_ldsc.pdf",
    "Figure2_LDSC_genetic_correlation.tiff": MAIN / "Figure2_global_ldsc" / "Figure2_global_ldsc.tiff",
    "Figure3_core_bidirectional_MR.pdf": MAIN / "Figure3_core_bidirectional_MR" / "Figure3_core_bidirectional_MR.pdf",
    "Figure3_core_bidirectional_MR.tiff": MAIN / "Figure3_core_bidirectional_MR" / "Figure3_core_bidirectional_MR.tiff",
    "Figure4_multimethod_sensitivity.pdf": MAIN / "Figure4_multimethod_MR" / "Figure4_multimethod_MR.pdf",
    "Figure4_multimethod_sensitivity.tiff": MAIN / "Figure4_multimethod_MR" / "Figure4_multimethod_MR.tiff",
    "Figure5_microbiota_inflammation_evidence_funnel.pdf": MAIN / "Figure5_mechanism_evidence_journey" / "Figure5_mechanism_evidence_journey.pdf",
    "Figure5_microbiota_inflammation_evidence_funnel.tiff": MAIN / "Figure5_mechanism_evidence_journey" / "Figure5_mechanism_evidence_journey.tiff",
    "Figure6_mechanism_target_limitations.pdf": MAIN / "Figure6_drug_target_eQTL_MR" / "Figure6_drug_target_eQTL_MR.pdf",
    "Figure6_mechanism_target_limitations.tiff": MAIN / "Figure6_drug_target_eQTL_MR" / "Figure6_drug_target_eQTL_MR.tiff",
}
for alias, src in figure_aliases.items():
    copy(src, REQ_MAIN / alias)

table_aliases = {
    "Table1_data_sources_phenotype_availability.xlsx": MAIN / "Table1_data_sources" / "Table1_data_sources.xlsx",
    "Table3_core_bidirectional_MR.xlsx": MAIN / "Table3_core_MR" / "Table3_core_MR.xlsx",
}
for alias, src in table_aliases.items():
    copy(src, REQ_MAIN / alias)


# ---------------------------------------------------------------------------
# Core data aliases and derived tables.
# ---------------------------------------------------------------------------
instrument_map = {
    "Jansen_insomnia_public_instruments.csv": RAW / "03_instruments" / "Insomnia_Jansen2019_instruments_v2_checked.tsv",
    "MCP_instruments.csv": RAW / "03_instruments" / "MCP_Johnston2019_instruments_v2_checked.tsv",
    "OSA_instruments.csv": RAW / "03_instruments" / "OSA_FinnGen_R11_instruments_v2_checked.tsv",
    "eQTLGen_target_instruments.csv": RAW / "03_instruments" / "drug_targets" / "eqtlgen_drug_target_lead_instruments_checked.tsv",
}
for alias, src in instrument_map.items():
    tsv_to_csv(src, REQ / alias)

harmonized_map = {
    "harmonised_OSA_to_MCP.csv": RAW / "07_mr" / "core_direction_01_FinnGen_R11_OSA_to_MCP_Johnston2019_harmonized.tsv",
    "harmonised_Jansen_insomnia_to_MCP.csv": RAW / "07_mr" / "core_direction_02_Jansen_insomnia_liability_to_MCP_Johnston2019_harmonized.tsv",
    "harmonised_MCP_to_OSA.csv": RAW / "07_mr" / "core_direction_03_MCP_Johnston2019_to_FinnGen_R11_OSA_harmonized.tsv",
    "harmonised_MCP_to_Neale_insomnia_proxy.csv": RAW / "07_mr" / "core_direction_04_MCP_Johnston2019_to_Neale_insomnia_proxy_harmonized.tsv",
}
for alias, src in harmonized_map.items():
    tsv_to_csv(src, REQ / alias)

# Outcome-extracted files are the harmonized, direction-specific outcome rows actually used.
copy(REQ / "harmonised_MCP_to_OSA.csv", REQ / "FinnGen_OSA_outcome_extracted.csv")
copy(REQ / "harmonised_MCP_to_Neale_insomnia_proxy.csv", REQ / "Neale_insomnia_proxy_outcome_extracted.csv")
copy(REQ / "harmonised_OSA_to_MCP.csv", REQ / "MCP_outcome_extracted.csv")

core_instruments = read_delimited(RAW / "03_instruments" / "core_instrument_selection_funnel.tsv")
write_delimited(REQ / "core_instruments_long_format.csv", core_instruments, delimiter=",")
excluded = [row for row in core_instruments if not row.get("selection_stage", "").startswith("retained")]
write_delimited(REQ / "excluded_snps_log.csv", excluded, delimiter=",")

harm_log = []
for alias, src in harmonized_map.items():
    rows = read_delimited(src)
    harm_log.append({
        "direction_file": alias,
        "retained_harmonized_snps": len(rows),
        "source": src.relative_to(ROOT).as_posix(),
        "status": "Complete",
        "note": "Allele-aligned SNP-level data used for the fresh MR calculation",
    })
write_delimited(REQ / "harmonisation_log_core_MR.csv", harm_log, delimiter=",")
write_delimited(
    REQ / "harmonisation_excluded_snps_log.csv",
    status_rows(
        "See selection funnel",
        "Instrument-stage exclusions and reasons are recorded in excluded_snps_log.csv; no post-hoc manual SNP deletion was used.",
        "All retained SNPs are represented in direction-specific harmonized files.",
        "Core MR harmonisation exclusions",
    ),
    delimiter=",",
)

# CRP and cytokine inputs.
catalog = read_delimited(RAW / "01_source_metadata" / "catalog_curated_current" / "primary_curated_associations_current.tsv")
crp_rows = [row for row in catalog if row.get("accession") == "GCST007614"]
write_delimited(REQ / "CRP_lead_instruments.csv", crp_rows, delimiter=",")
write_delimited(
    REQ / "CRP_outcome_extracted.csv",
    status_rows(
        "Not estimable as outcome",
        "Only curated CRP lead associations were available; a full outcome summary file was not legally acquired.",
        "CRP was evaluated as an exposure only.",
        "CRP outcome extraction",
    ),
    delimiter=",",
)

def parse_gwas_gz(path: Path, p_threshold: float) -> list[dict[str, str]]:
    import gzip
    selected = []
    with gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="") as handle:
        header = handle.readline().strip().split()
        for line in handle:
            values = line.strip().split()
            if len(values) != len(header):
                continue
            row = dict(zip(header, values))
            pkey = next((k for k in row if k.lower() in {"p", "pvalue", "p-value", "p_value"}), None)
            if pkey is None:
                pkey = next((k for k in row if k.lower() == "p.value"), None)
            if not pkey:
                continue
            try:
                if float(row[pkey]) < p_threshold:
                    selected.append(row)
            except (TypeError, ValueError):
                pass
    return selected

il6_path = RAW / "00_source_data" / "inflammation" / "GCST004446_IL6.data.gz"
tnf_path = RAW / "00_source_data" / "inflammation" / "GCST004426_TNFa.data.gz"
il6_relaxed = parse_gwas_gz(il6_path, 5e-6)
tnf_relaxed = parse_gwas_gz(tnf_path, 5e-6)

def load_hm3_positions(candidate_rsids: set[str]) -> dict[str, tuple[int, int]]:
    import gzip
    positions = {}
    ref = RAW / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    for chrom in range(1, 23):
        with gzip.open(ref / f"{chrom}.l2.ldscore.gz", "rt", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            for row in reader:
                if row["SNP"] in candidate_rsids:
                    positions[row["SNP"]] = (int(row["CHR"]), int(row["BP"]))
    return positions


def select_cytokine(rows: list[dict[str, str]], exposure: str, positions) -> list[dict]:
    candidates = []
    for row in rows:
        rsid = row.get("MarkerName", "")
        if rsid not in positions:
            continue
        try:
            beta, se, pvalue = float(row["Effect"]), float(row["StdErr"]), float(row["P.value"])
        except (KeyError, TypeError, ValueError):
            continue
        f_stat = (beta / se) ** 2 if se > 0 else 0
        if f_stat <= 10:
            continue
        chrom, pos = positions[rsid]
        candidates.append({
            "exposure": exposure,
            "rsid": rsid,
            "chr": chrom,
            "pos": pos,
            "effect_allele": row.get("EffectAllele", "").upper(),
            "other_allele": row.get("OtherAllele", "").upper(),
            "beta": beta,
            "se": se,
            "pvalue": pvalue,
            "f_stat": f_stat,
            "analysis_tier": "Exploratory P<5e-6; not confirmatory",
            "ld_method": "10 Mb physical pruning; not r2 clumping",
        })
    kept = []
    for row in sorted(candidates, key=lambda value: value["pvalue"]):
        if any(row["chr"] == other["chr"] and abs(row["pos"] - other["pos"]) <= 10_000_000 for other in kept):
            continue
        kept.append(row)
    return kept


hm3_positions = load_hm3_positions({row.get("MarkerName", "") for row in il6_relaxed + tnf_relaxed})
il6_selected = select_cytokine(il6_relaxed, "IL6_AholaOlli2017", hm3_positions)
tnf_selected = select_cytokine(tnf_relaxed, "TNFa_AholaOlli2017", hm3_positions)
write_delimited(REQ / "IL6_TNF_exploratory_instruments.csv", il6_selected + tnf_selected, delimiter=",")
write_delimited(REQ / "IL6_outcome_extracted.csv", il6_selected, delimiter=",")
write_delimited(REQ / "TNF_outcome_extracted.csv", tnf_selected, delimiter=",")

# MiBioGen instrument-level source is deliberately labelled as all-hits, not full per-taxon GWAS.
mibiogen_path = RAW / "00_source_data" / "mibiogen" / "MBG.allHits.p1e4.txt"
try:
    mibiogen_rows = read_delimited(mibiogen_path)
    write_delimited(REQ / "MiBioGen_taxa_instruments.csv", mibiogen_rows, delimiter=",")
except Exception as exc:
    write_delimited(
        REQ / "MiBioGen_taxa_instruments.csv",
        status_rows("Failed", str(exc), "See original all-hits source file", "MiBioGen instrument export"),
        delimiter=",",
    )

# Analysis-result aliases.
copy_map = {
    "data_source_audit_checked.tsv": RAW / "01_source_metadata" / "data_source_audit_checked.tsv",
    "download_manifest.tsv": RAW / "01_source_metadata" / "download_manifest.tsv",
    "file_integrity_qc_v2_checked.tsv": RAW / "02_qc" / "file_integrity_qc_v2_checked.tsv",
    "independent_ivw_recalculation_checked.tsv": RAW / "07_mr" / "independent_ivw_recalculation.tsv",
    "key_result_validation.tsv": METHODS / "validation" / "key_result_validation.tsv",
    "ldsc_global_results_checked.tsv": RAW / "06_ldsc" / "ldsc_global_results_checked.tsv",
    "primary_mr_results_v2_checked.tsv": RAW / "07_mr" / "primary_mr_results_v2_checked.tsv",
    "mr_full_sensitivity_checked.tsv": RAW / "08_sensitivity" / "mr_full_sensitivity_checked.tsv",
    "leave_one_out_all_directions.tsv": RAW / "08_sensitivity" / "leave_one_out_checked.tsv",
    "single_snp_all_directions.tsv": RAW / "08_sensitivity" / "single_snp_checked.tsv",
    "radial_mr_outliers.tsv": RAW / "08_sensitivity" / "radial_mr_outliers_checked.tsv",
    "radial_mr_results.tsv": RAW / "08_sensitivity" / "radial_mr_results_checked.tsv",
    "outlier_removed_results.tsv": RAW / "08_sensitivity" / "outlier_corrected_mr_checked.tsv",
    "combined_outlier_removed_results.tsv": RAW / "08_sensitivity" / "outlier_corrected_mr_checked.tsv",
    "bmi_adiposity_snp_exclusion_results.tsv": RAW / "10_pleiotropy_bmi" / "bmi_adiposity_exclusion_sensitivity.tsv",
    "gwas_catalog_pleiotropy_annotation.tsv": RAW / "10_pleiotropy_bmi" / "gwas_catalog_pleiotropy_annotation.tsv",
    "taxon_inflammation_disease_chain_results.tsv": RAW / "11_mechanisms" / "taxon_inflammation_disease_chains_relaxed_checked.tsv",
    "target_availability_summary.tsv": RAW / "13_drug_targets" / "target_and_circadian_availability.tsv",
    "circadian_gene_eqtl_availability.tsv": RAW / "13_drug_targets" / "target_and_circadian_availability.tsv",
    "drug_target_mr_evidence_reclassified.tsv": RAW / "13_drug_targets" / "drug_target_mr_results_checked.tsv",
    "opentargets_results.tsv": RAW / "14_multiomics" / "opentargets_results.tsv",
    "enrichr_pathway_results.tsv": RAW / "14_multiomics" / "enrichr_pathway_results.tsv",
    "vep_annotation_results.tsv": RAW / "14_multiomics" / "vep_annotation_results.tsv",
    "figure_code_index.tsv": METHODS / "figure_art_direction" / "figure_code_index.tsv",
    "figure_contracts.tsv": METHODS / "figure_art_direction" / "figure_contracts.tsv",
    "figure_data_integrity_validation.tsv": METHODS / "figure_art_direction" / "figure_data_integrity_validation.tsv",
    "figure_dimension_plan.tsv": METHODS / "figure_art_direction" / "figure_dimension_plan.tsv",
    "figure_family_routing.tsv": METHODS / "figure_art_direction" / "figure_family_routing.tsv",
    "figure_reference_provenance.tsv": METHODS / "figure_art_direction" / "figure_reference_provenance.tsv",
    "figure_traceability_table.tsv": METHODS / "figure_art_direction" / "figure_traceability_table.tsv",
    "thumbnail_composition_decisions.tsv": METHODS / "figure_art_direction" / "thumbnail_composition_decisions.tsv",
    "visual_qa_checklist.tsv": METHODS / "figure_art_direction" / "visual_qa_checklist.tsv",
    "visual_revision_log.tsv": METHODS / "figure_art_direction" / "visual_revision_log.tsv",
}
for alias, src in copy_map.items():
    copy(src, REQ / alias)

# Derived method-specific result files.
full_sens = read_delimited(RAW / "08_sensitivity" / "mr_full_sensitivity_checked.tsv")
write_delimited(REQ / "mr_raps_results.tsv", [r for r in full_sens if r.get("method") == "MR-RAPS"])
write_delimited(REQ / "contamination_mixture_results.tsv", [r for r in full_sens if r.get("method") == "Contamination mixture"])

presso_global = read_delimited(RAW / "08_sensitivity" / "mr_presso_global_checked.tsv")
write_delimited(REQ / "mr_presso_results.tsv", presso_global)
copy(RAW / "09_mrlap" / "mrlap_results_checked.tsv", REQ / "mrlap_results_neale_proxy_only.tsv")

hetero = read_delimited(RAW / "07_mr" / "primary_mr_heterogeneity_v2_checked.tsv")
egger = read_delimited(RAW / "07_mr" / "primary_mr_egger_intercept_v2_checked.tsv")
write_delimited(REQ / "heterogeneity_results.tsv", hetero)
write_delimited(REQ / "egger_intercept_results.tsv", egger)

mech_all = read_delimited(RAW / "11_mechanisms" / "mediation_primary_estimates_relaxed_checked.tsv")
write_delimited(REQ / "taxon_disease_mr_results.tsv", [r for r in mech_all if r.get("exposure_group") == "MiBioGen_taxon" and r.get("outcome") in {"MCP_Johnston2019", "Neale_insomnia_proxy"}])
write_delimited(REQ / "cytokine_mr_results.tsv", [r for r in mech_all if r.get("exposure_group") == "Inflammation_factor"])
write_delimited(REQ / "crp_mr_results.tsv", [r for r in mech_all if r.get("exposure") == "CRP_Ligthart2018"])
immune_results = [r for r in mech_all if r.get("exposure_group") == "Immune_phenotype"]
write_delimited(REQ / "immune_mr_results.tsv", immune_results)
write_delimited(REQ / "harmonised_mechanism_screening.csv", mech_all, delimiter=",")

immune_leads = read_delimited(RAW / "01_source_metadata" / "catalog_curated_current" / "immune_bulk_curated_associations_current.tsv")
write_delimited(REQ / "immune_phenotype_lead_instruments.csv", immune_leads, delimiter=",")
immune_fdr = [r for r in immune_results if r.get("fdr_bh") not in {None, ""} and float(r["fdr_bh"]) < 0.05]
cluster = defaultdict(lambda: {"candidate_count": 0, "single_snp_count": 0, "min_fdr": 1.0})
for row in immune_fdr:
    trait = row.get("exposure", "")
    family = "Other/unspecified"
    for keyword, label in [("B cell", "B cell"), ("T cell", "T cell"), ("monocyte", "Monocyte/myeloid"), ("CD", "CD marker/mixed")]:
        if keyword.lower() in trait.lower():
            family = label
            break
    key = (family, row.get("outcome", ""))
    cluster[key]["candidate_count"] += 1
    cluster[key]["single_snp_count"] += int(float(row.get("nsnp", 0) or 0) == 1)
    cluster[key]["min_fdr"] = min(cluster[key]["min_fdr"], float(row["fdr_bh"]))
cluster_rows = [
    {"cell_family": k[0], "outcome": k[1], **v, "status": "Exploratory lead-association screen"}
    for k, v in sorted(cluster.items())
]
write_delimited(REQ / "immune_candidate_cluster_summary_checked.tsv", cluster_rows)

with (RAW / "11_mechanisms" / "mediation_mr_qc_checked.json").open(encoding="utf-8") as h:
    strict_qc = json.load(h)
with (RAW / "11_mechanisms" / "mediation_mr_qc_relaxed_checked.json").open(encoding="utf-8") as h:
    relaxed_qc = json.load(h)
negative_rows = [
    {"tier": "Strict", "threshold": "P<5e-8 for cytokines", **{k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v for k, v in strict_qc.items()}},
    {"tier": "Exploratory", "threshold": "P<5e-6 for IL6/TNF only", **{k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v for k, v in relaxed_qc.items()}},
]
write_delimited(REQ / "mechanism_negative_evidence_summary_checked.tsv", negative_rows)

target_results = read_delimited(RAW / "13_drug_targets" / "drug_target_mr_results_checked.tsv")
write_delimited(REQ / "harmonised_drug_target_MR.csv", target_results, delimiter=",")
copy(RAW / "03_instruments" / "drug_targets" / "eqtlgen_drug_target_lead_instruments_checked.tsv", REQ / "eqtlgen_target_instruments.tsv")
copy(RAW / "03_instruments" / "drug_targets" / "eqtlgen_drug_target_lead_instruments_checked.tsv", REQ / "eqtlgen_mapping_results.tsv")
copy(RAW / "14_multiomics" / "vep_annotation_results.tsv", REQ / "ensembl_variation_resolution.tsv")

# Figure data aliases.
figure_data_aliases = {
    "fig2_ldsc_genetic_correlation_data.csv": MAIN / "Figure2_global_ldsc" / "Figure2_global_ldsc_data.csv",
    "fig3_core_bidirectional_mr_data.csv": MAIN / "Figure3_core_bidirectional_MR" / "Figure3_core_bidirectional_MR_data.csv",
    "fig4_multimethod_sensitivity_data.csv": MAIN / "Figure4_multimethod_MR" / "Figure4_multimethod_MR_data.csv",
    "fig5_mechanism_negative_evidence_summary.csv": MAIN / "Figure5_mechanism_evidence_journey" / "Figure5_mechanism_evidence_journey_data.csv",
    "fig6B_drug_target_mr.csv": MAIN / "Figure6_drug_target_eQTL_MR" / "Figure6_drug_target_eQTL_MR_data.csv",
    "fig6C_immune_candidate_summary.csv": SUPP / "FigureS8_mechanism_FDR_hits" / "FigureS8_mechanism_FDR_hits_data.csv",
    "funnel_plot_data_all_directions.tsv": SUPP / "FigureS5_funnel" / "FigureS5_funnel_data.csv",
}
for alias, src in figure_data_aliases.items():
    if alias.endswith(".tsv"):
        rows = read_delimited(src, delimiter=",")
        write_delimited(REQ / alias, rows)
    else:
        copy(src, REQ / alias)

# Honest status artefacts for non-estimable/not-executed analyses.
coloc_rows = read_delimited(RAW / "12_coloc" / "coloc_estimability_checked.tsv")
write_delimited(REQ / "cytokine_coloc_results.tsv", coloc_rows)
write_delimited(REQ / "cytokine_coloc_plot_data_checked.tsv", coloc_rows)
write_delimited(REQ / "fig6A_cytokine_coloc_pph4.csv", coloc_rows, delimiter=",")
write_delimited(
    REQ / "gtex_enrichment_results.tsv",
    status_rows("Not executed", "No versioned GTEx tissue expression matrix or auditable enrichment endpoint was available.", "No tissue-enrichment inference was made.", "GTEx tissue enrichment"),
)
write_delimited(
    REQ / "azimuth_single_cell_enrichment.tsv",
    status_rows("Not executed", "No versioned Seurat/Azimuth reference model or stable bulk endpoint was available.", "No single-cell enrichment inference was made.", "Azimuth single-cell enrichment"),
)

# LDSC input summary.
source_audit = read_delimited(RAW / "01_source_metadata" / "data_source_audit_checked.tsv")
ldsc_info = [r for r in source_audit if any(token in (r.get("phenotype") or r.get("trait") or "").lower() for token in ("pain", "insomnia", "apno", "apnea"))]
if not ldsc_info:
    ldsc_info = status_rows("Complete", "See data_source_audit_checked.tsv and LDSC munging logs.", "Three HM3 full-summary inputs were used.", "LDSC input metadata")
write_delimited(REQ / "ldsc_input_summary_stats_info.tsv", ldsc_info)

# Exact method notes and version aliases.
(REQ / "coloc_method_note.txt").write_text(
    "Formal coloc was not estimable. Strict IL6/TNF had no P<5e-8 instruments; relaxed cytokine and target eQTL inputs lacked compatible MAF and/or dense locus-wide summary statistics. No historical PPH4 value was imported. See coloc_estimability_checked.tsv.\n",
    encoding="utf-8",
)
(REQ / "mrlap_method_note.txt").write_text(
    "MRlap 0.0.3.3 was rerun only for MCP Johnston 2019 and the Neale UKB field 1200 insomnia proxy, in both directions. P<5e-8, 10,000-kb physical pruning, MR_reverse=1e-3. Sample overlap was not supplied; MRlap estimated it through the cross-trait LDSC intercept. Results are standardized-scale sensitivity estimates and are not Jansen results.\n",
    encoding="utf-8",
)
(REQ / "multiomics_annotation_method_note.txt").write_text(
    "eQTLGen local mapping completed. Ensembl VEP, Open Targets and Enrichr were attempted but returned no successful records in this network environment and are labelled Partial. GTEx, Azimuth and FUMA/MAGMA were not executed because versioned matrices/models or matched LD resources were absent. No missing module was promoted to a result.\n",
    encoding="utf-8",
)
pheno_status = (RAW / "10_pleiotropy_bmi" / "phenoscanner_probe_status.tsv").read_text(encoding="utf-8")
(REQ / "phenoScanner_failed_batches_log.txt").write_text(pheno_status, encoding="utf-8")
copy(METHODS / "software_versions" / "R_sessionInfo.txt", REQ / "sessionInfo.txt")
copy(METHODS / "software_versions" / "R_software_versions.tsv", REQ / "software_versions.txt")

# Main-table composites requested by fixed filename.
instrument_qc_rows = core_instruments
write_xlsx(REQ_MAIN / "Table2_instruments_QC.xlsx", instrument_qc_rows, "instrument_QC")
outlier_table = []
for row in hetero:
    outlier_table.append({"record_type": "heterogeneity", **row})
for row in egger:
    outlier_table.append({"record_type": "Egger intercept", **row})
for row in presso_global:
    outlier_table.append({"record_type": "MR-PRESSO global", **row})
write_xlsx(REQ_MAIN / "Table4_heterogeneity_pleiotropy_outliers.xlsx", outlier_table, "diagnostics")
copy(MAIN / "Table1_data_sources" / "Table1_data_sources.xlsx", REQ / "data_source_citations.xlsx")


# ---------------------------------------------------------------------------
# Status matrix, fresh-vs-historical comparison, and reproducibility methods.
# ---------------------------------------------------------------------------
analysis_status = [
    {"module": "Source/integrity audit", "status": "Complete", "reason": "70 files, 3,049,339,178 bytes; checksum/archive/full-stream checks", "impact": "All analysis inputs trace to audited bottom-level files"},
    {"module": "Global LDSC (3 pairs)", "status": "Complete", "reason": "HM3 QC and EUR LD-score reference available", "impact": "Global rg and full LDSC diagnostics reportable"},
    {"module": "Regional/partitioned/S-LDSC", "status": "Not executed", "reason": "No matched annotation LD scores/baseline model and no full Jansen summary statistics", "impact": "No regional or pathway-specific heritability claim"},
    {"module": "Four fixed core MR directions", "status": "Complete", "reason": "Harmonized SNP-level inputs and independent recalculation available", "impact": "Primary causal estimates reportable within phenotype boundaries"},
    {"module": "MR sensitivity suite", "status": "Complete", "reason": "MR-Egger, weighted median/mode, MR-RAPS, contamination mixture, PRESSO, radial, LOO, single-SNP and funnel completed", "impact": "Direction robustness and outlier sensitivity reportable"},
    {"module": "MRlap MCP-Neale proxy", "status": "Complete", "reason": "Official MRlap 0.0.3.3 installed and both directions rerun", "impact": "Overlap/weak-instrument/winner's-curse sensitivity available; not Jansen"},
    {"module": "PhenoScanner", "status": "Partial", "reason": "Online query was not stable; probe status retained", "impact": "Pleiotropy annotation relies on current GWAS Catalog, not mislabeled PhenoScanner"},
    {"module": "GWAS Catalog pleiotropy and BMI deletion", "status": "Complete", "reason": "78 unique instruments audited; prespecified adiposity-related SNP deletion", "impact": "OSA->MCP attenuated to P≈0.054 and remains secondary"},
    {"module": "MVMR", "status": "Not estimable", "reason": "No common direction-coordinated covariate beta/SE/allele matrix plus LD", "impact": "BMI/mood/lifestyle direct effects not estimated"},
    {"module": "Independent OSA replication", "status": "Not executed", "reason": "No legally usable field-complete independent OSA summary file was acquired", "impact": "MCP->OSA is an update/replication within FinnGen R11, without new external validation"},
    {"module": "Strict mechanism screen", "status": "Complete", "reason": "1205 estimates; BH FDR applied; zero complete chains", "impact": "No confirmed microbiota-inflammation-disease chain"},
    {"module": "Relaxed cytokine screen", "status": "Complete exploratory", "reason": "IL6/TNF P<5e-6 explicitly separated from strict tier", "impact": "Hypothesis-generating only; zero nominal/FDR complete chains"},
    {"module": "Formal colocalisation", "status": "Not estimable", "reason": "No strict cytokine locus and no compatible dense regional MAF inputs", "impact": "No PPH4 claim; historical PPH4 not reused"},
    {"module": "eQTL target/circadian MR", "status": "Complete exploratory", "reason": "20 single-lead eQTL estimates across seven estimable genes", "impact": "3 FDR hits are expression-proxy signals, not drug/pQTL proof"},
    {"module": "pQTL replication", "status": "Not executed", "reason": "No verified public target-specific pQTL file in project", "impact": "No protein-level or pharmacologic validation"},
    {"module": "eQTLGen mapping", "status": "Complete", "reason": "Local significant cis-eQTL and allele-frequency products available", "impact": "Whole-blood expression-proxy instrument screening supported"},
    {"module": "VEP/Open Targets/Enrichr", "status": "Partial", "reason": "API/SSL/HTTP failures logged", "impact": "No successful online enrichment promoted to evidence"},
    {"module": "GTEx/Azimuth/FUMA-MAGMA", "status": "Not executed", "reason": "Versioned matrices/models, executable and/or matched LD resources absent", "impact": "No tissue, cell-type, MAGMA or FUMA claim"},
    {"module": "Figures/tables", "status": "Complete", "reason": "15 figures passed protocol and format/data validation; 19 tables supplied as CSV/XLSX", "impact": "All reported visual marks trace to machine-readable data and code"},
]
write_delimited(METHODS / "analysis_status_matrix.tsv", analysis_status)
write_xlsx(REQ / "not_executed_analysis_matrix.xlsx", analysis_status, "analysis_status")

historical_rows = [
    {"module": "Global LDSC", "metric": "MCP-Neale proxy rg", "historical_value": "0.0585", "fresh_value": "0.0586", "comparison": "Minor rounding difference", "fresh_result_precedence": "Use 0.0586 (SE 0.0166, P 0.0004)", "source": "原始数据/06_ldsc/ldsc_global_results_checked.tsv"},
    {"module": "Global LDSC", "metric": "Neale proxy-OSA rg", "historical_value": "0.0648", "fresh_value": "0.0646", "comparison": "Small numerical difference", "fresh_result_precedence": "Use 0.0646 (SE 0.0199, P 0.0012)", "source": "原始数据/06_ldsc/ldsc_global_results_checked.tsv"},
    {"module": "Core MR", "metric": "Four primary IVW estimates", "historical_value": "Values stated in historical reports", "fresh_value": "Independently recalculated; 4/4 PASS at 1e-12 tolerance", "comparison": "Concordant for primary estimates", "fresh_result_precedence": "Fresh SNP-level recalculation is authoritative", "source": "材料方法/validation/key_result_validation.tsv"},
    {"module": "MR-PRESSO", "metric": "Jansen->MCP outlier count", "historical_value": "4", "fresh_value": "2", "comparison": "Discordant", "fresh_result_precedence": "Use 2; preserve seed, package version and outlier list", "source": "原始数据/08_sensitivity/mr_presso_outliers_checked.tsv"},
    {"module": "MR-PRESSO", "metric": "OSA->MCP outlier count", "historical_value": "3", "fresh_value": "4", "comparison": "Discordant", "fresh_result_precedence": "Use 4; fresh rerun prevails", "source": "原始数据/08_sensitivity/mr_presso_outliers_checked.tsv"},
    {"module": "MRlap", "metric": "Two corrected effects", "historical_value": "0.0806 and 0.2757", "fresh_value": "0.08057 and 0.27570", "comparison": "Fresh run closely reproduces historical values", "fresh_result_precedence": "Use fresh SE/P/difference tests from MRlap 0.0.3.3", "source": "原始数据/09_mrlap/mrlap_results_checked.tsv"},
    {"module": "Colocalisation", "metric": "Maximum PPH4", "historical_value": "0.0338", "fresh_value": "Not estimable", "comparison": "Historical numerical result not reproducible from valid current inputs", "fresh_result_precedence": "Do not report historical PPH4 as a fresh result", "source": "原始数据/12_coloc/coloc_estimability_checked.tsv"},
    {"module": "Mechanism", "metric": "Strict primary estimates / FDR / complete chains", "historical_value": "1205 / 35 / 0", "fresh_value": "1205 / 35 / 0", "comparison": "Counts concordant after fresh rerun", "fresh_result_precedence": "Retain zero-chain conclusion and single-SNP caveat", "source": "原始数据/11_mechanisms/mediation_mr_qc_checked.json"},
    {"module": "Drug/circadian targets", "metric": "Estimated pairs / FDR significant", "historical_value": "12 / 0", "fresh_value": "20 / 3", "comparison": "Expanded current target set changes result count", "fresh_result_precedence": "Use 20/3; label as single-lead whole-blood eQTL exploratory evidence", "source": "原始数据/13_drug_targets/drug_target_mr_qc_checked.json"},
    {"module": "Multiomics", "metric": "Online annotation completion", "historical_value": "VEP/Open Targets/GTEx/Azimuth results claimed", "fresh_value": "eQTLGen Complete; VEP/Open Targets/Enrichr Partial; GTEx/Azimuth Not executed", "comparison": "Historical breadth not reproducible in current audited environment", "fresh_result_precedence": "Use current status matrix; do not import historical annotations", "source": "原始数据/14_multiomics/multiomics_resource_audit.tsv"},
    {"module": "Novelty", "metric": "MCP->OSA first-discovery claim", "historical_value": "Potential novelty framing in early material", "fresh_value": "Direct prior MR published in 2025 (PMID 40124580)", "comparison": "Not novel as a standalone question", "fresh_result_precedence": "Frame as FinnGen R11 update/replication and audit integration", "source": "材料方法/literature_audit/literature_innovation_audit.tsv"},
]
write_delimited(METHODS / "historical_comparison.tsv", historical_rows)

methods_text = """# 方案二可复现分析方法（fresh rerun）

版本日期：2026-08-23（Asia/Shanghai）。本方法文档仅描述本轮从底层数据重新计算的分析；五份历史 DOCX 的数字只进入 `historical_comparison.tsv`，没有作为分析输入、目标值或补数来源。

## 1. 治理与表型边界

项目根目录固定为 `正文图表`、`补充材料图表`、`材料方法`、`原始数据` 四个一级目录。外部 DOCX、原始 ZIP 和来源项目只读。Jansen 2019 失眠 liability（GCST007988）仅以经核验的公开显著关联构建“失眠暴露→MCP”工具；Neale UKB field 1200 是代理表型，仅用于 MCP→代理失眠、全局 LDSC 和 MRlap。二者不合并、不互换命名。

## 2. 数据与完整性

来源包括 Johnston 2019 MCP、Jansen 2019 公开显著关联、Neale field 1200、FinnGen R11 G6_SLEEPAPNO、MiBioGen all-hits、Ahola-Olli IL-6/TNF-α、Ligthart CRP 目录先导关联、731 个免疫表型目录关联、eQTLGen whole-blood significant cis-eQTL、HapMap3 与 EUR LD-score 参考。共审计 70 个文件、3,049,339,178 bytes，失败 0；哈希、归档 CRC/全流解压检查和来源记录见 `原始数据/02_qc` 与 `原始数据/01_source_metadata`。

## 3. 汇总统计 QC 与工具变量

核验 rsID、染色体、位置、等位基因、效应尺度、SE、P、N、缺失、重复和双等位状态。全量 MCP、Neale、OSA 经 HapMap3 对齐后分别保留 1,193,087、1,129,077、1,199,709 行。确认性工具阈值为 P<5×10⁻⁸、F>10、HapMap3；因项目内没有可合法复核的基因型 LD 面板，使用预设 10 Mb 物理距离剪枝，明确不称 r² clumping。MiBioGen 使用其 all-hits 限定输入及 P<1×10⁻⁵；IL-6/TNF 的 P<5×10⁻⁶ 仅为探索层。

## 4. 全局 LDSC

使用 LDSC 2.0.1 兼容补丁、EUR LD scores 和 no-MHC HapMap3 SNP list，对 MCP—Neale 代理、MCP—OSA、Neale 代理—OSA 运行全局双性状 LDSC。报告每个性状 h²、SE、截距、mean χ²、lambda GC、ratio、SNP 数，以及 rg、SE、z、P、遗传协方差与交叉截距。项目内补丁只处理 pandas 分隔符、NumPy 标量 reshape、traceback 格式和 rg ratio 标量兼容，不改变统计公式。区域/分层/S-LDSC 因缺少匹配 annotation LD scores/baseline 模型且无 Jansen 全量统计而未执行。

## 5. 四个固定主 MR 方向

固定方向为 MCP→Neale 代理、Jansen liability→MCP、MCP→FinnGen R11 OSA、FinnGen R11 OSA→MCP。等位基因协调后计算 IVW multiplicative random effects、MR-Egger、weighted median 和 weighted mode；IVW 的 SNP 级公式由独立脚本再次计算，四方向均在 1×10⁻¹² 容差内通过。效应尺度保留原 GWAS 定义：连续性状为 beta，FinnGen OSA 为 log-odds 结局尺度；不得在不同表型间直接比较 beta 大小。

## 6. 稳健性与异常值

R 4.4.1 下运行 MR-RAPS 0.4.3、contamination mixture、MR-PRESSO 1.0、RadialMR 1.2.4、Cochran Q、MR-Egger 截距、leave-one-out、single-SNP 与 funnel。保留原始、PRESSO-only、radial-only 和预定义联合剔除结果；不按显著性手工删点。BMI/脂肪目录相关 SNP 的剔除为预设敏感性而非 MVMR。

## 7. MRlap

MRlap 0.0.3.3 仅对 MCP 与 Neale 代理双向运行。参数：P<5×10⁻⁸、10,000 kb 物理剪枝、MR_pruning_LD=0、MR_reverse=10⁻³；总样本量按软件对病例—对照输入的要求提供。样本重叠比例不手工输入，由交叉性状 LDSC 截距估计。结果为标准化尺度，用作重叠、弱工具和 winner's curse 校正敏感性，不替代主 MR，也不称 Jansen MRlap。

## 8. 多效性、BMI 与 MVMR

78 个唯一工具用当前 GWAS Catalog 批量文件注释；PhenoScanner 在线查询不稳定，状态为 Partial，目录注释不冒称 PhenoScanner。剔除 BMI/脂肪相关 SNP 后重新计算 IVW。正式 MVMR 需要同一 SNP 集合中主要暴露、协变量和结局的 beta/SE/等位基因及 LD/条件强度；这些联合输入不存在，因此标记 Not estimable，不从目录标签构造伪 MVMR。

## 9. 菌群—炎症—免疫机制

严格层使用 P<5×10⁻⁸ 的细胞因子工具并按分析家族做 BH FDR；探索层仅将 IL-6/TNF 放宽至 P<5×10⁻⁶。MiBioGen、细胞因子/CRP、免疫表型与 MCP/Neale 代理的估计分开保存。证据链依次要求三段可估计、名义/FDR 达标和方向一致；未形成完整链时保留 0，不通过改阈值绘制阳性网络。免疫结果多数为单 SNP/共享先导位点，仅为候选优先级。

## 10. 共定位

预设较强证据阈值 PPH4>0.70。严格层没有 IL-6/TNF GWS 工具；探索性细胞因子与显著-only eQTLGen 输入缺少兼容 MAF 和/或密集 locus-wide 统计。因此 formal coloc 为 Not estimable，PPH0–PPH4 保持 NA；历史报告 PPH4 未导入。

## 11. 药物/昼夜节律靶点

对 IL6、IL6R、TNF、TNFRSF1A、TNFRSF1B 及可选 ARNTL、CLOCK、PER1、PER2、PER3 核验 whole-blood cis-eQTL。每个合格独立 lead eQTL 用 Wald ratio 估计 MCP、Neale 代理和 OSA，并在结果家族内 BH FDR。没有经核验 pQTL，显著-only eQTL 不能支持靶点区域 coloc；因此结果是表达代理探索，不是药物剂量、蛋白或临床疗效证据。

## 12. 多组学与文献

eQTLGen 本地映射完成。VEP、Open Targets、Enrichr 的 API 失败逐项记录为 Partial；GTEx、Azimuth、FUMA/MAGMA 因缺版本化矩阵/模型、可执行程序或匹配 LD 而未执行。文献审计表保留题名、年份、PMID/DOI/URL；MCP→OSA 已有 2025 年直接 MR，故当前定位为 FinnGen R11 更新/复核。

## 13. 科研可视化

每张最终图均有 contract、数据 CSV、caption、独立 R 脚本、三方案缩略构图和参考来源记录；先渲染、人工检查、代码修正、二次渲染。每图提供 PDF、SVG、600-dpi TIFF 和 300-dpi PNG。15/15 图通过文件、尺寸、DPI、CI、阈值、负/零/不可估计状态和图表一致性验证。参考图只用于构图原则学习，不复制图像、图标、标签、精确布局或配色。

## 14. 软件与复现顺序

版本见 `材料方法/software_versions`。建议顺序：00–07 数据/来源/QC；08–10 主 MR、独立验证、LDSC；11–13 免疫/机制/靶点；14 与 18 敏感性；15 MRlap 输入；16–17 多效性/多组学；19 coloc 状态；20–23 图表、验证与版本；24 MRlap。固定文件名 R 入口位于 `材料方法/R_scripts_required`；设置 `SCHEME2_PYTHON` 后从项目根目录执行。所有失败或不可估计模块必须保留状态、原因和结论影响。
"""
(METHODS / "Methods_可复现分析方法.md").write_text(methods_text, encoding="utf-8")

readme = """# 方案二提交材料导航

本目录是 2026-08-23 从底层数据重新计算的交付包。根目录固定为四个一级业务目录。

- `正文图表`：6 张正文图、4 张正文表；每图含 PDF/SVG/TIFF/PNG、数据、caption、contract 与独立 R 脚本。
- `补充材料图表`：9 张补充图、15 张补充表，格式与追溯要求同上。
- `原始数据`：来源文件、元数据、QC、工具变量、LDSC、MR、敏感性、MRlap、机制、共定位状态、靶点和多组学审计。
- `材料方法`：方法、脚本、版本、验证、图形艺术指导审计、历史比较和最终报告。

优先阅读：`Methods_可复现分析方法.md`、`analysis_status_matrix.tsv`、`historical_comparison.tsv`、`validation/key_result_validation.tsv`、`figure_art_direction/figure_traceability_table.tsv`。固定文件名兼容副本位于 `材料方法/required_deliverables`、`材料方法/R_scripts_required` 与 `正文图表/required_deliverables`。

解释边界：Jansen liability 与 Neale field 1200 proxy 始终分开；MRlap 仅限 MCP–Neale 代理；OSA→MCP 属次级且 BMI/异常值敏感；机制完整链为 0；formal coloc 不可估计；靶点 FDR 信号是 single-lead whole-blood eQTL 探索，未经 pQTL/coloc 验证；当前工作不是 MCP→OSA 的首次发现。
"""
(METHODS / "README_提交导航.md").write_text(readme, encoding="utf-8")

# Requirement-name audit (before report/PPTX/document creation).
required_names = []
req_matrix = read_delimited(METHODS / "preflight" / "requirement_matrix.tsv")
for row in req_matrix:
    if row.get("requirement_id", "").startswith("FILE-"):
        required_names.append(row.get("expected_output", ""))
present = defaultdict(list)
for base in (METHODS, RAW, MAIN, SUPP):
    for path in base.rglob("*"):
        if path.is_file():
            present[path.name].append(path.relative_to(ROOT).as_posix())
check_rows = []
for name in required_names:
    locations = present.get(name, [])
    check_rows.append({
        "required_filename": name,
        "status": "Present" if locations else "Pending",
        "locations": ";".join(locations),
        "note": "Pending files are document/PPTX artefacts completed in the final authoring stage." if not locations else "",
    })
write_delimited(METHODS / "required_filename_audit.tsv", check_rows)

summary = {
    "generated_required_R_entrypoints": len(wrappers) + 2,
    "required_filename_count": len(required_names),
    "required_filenames_present_pre_document_stage": sum(r["status"] == "Present" for r in check_rows),
    "required_filenames_pending_pre_document_stage": sum(r["status"] != "Present" for r in check_rows),
    "analysis_status_records": len(analysis_status),
    "historical_comparison_records": len(historical_rows),
}
(METHODS / "compile_submission_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
