from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()


def write_tsv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        w.writerows(rows)


now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

coloc_rows = [
    {
        "analysis_tier": "Strict pre-specified",
        "candidate": "IL6/TNF inflammation loci -> pain/sleep outcomes",
        "trigger_threshold": "P < 5e-8",
        "candidate_instruments": 0,
        "status": "Not estimable",
        "reason": "No IL6 or TNF instrument passed the pre-specified genome-wide significance threshold; therefore no strict locus was eligible for colocalisation.",
        "required_but_missing": "Eligible locus",
        "PPH0": "NA", "PPH1": "NA", "PPH2": "NA", "PPH3": "NA", "PPH4": "NA",
        "historical_results_used": "No",
    },
    {
        "analysis_tier": "Exploratory relaxed",
        "candidate": "Three IL6 and three TNF lead loci -> pain/sleep outcomes",
        "trigger_threshold": "P < 5e-6 (explicitly exploratory)",
        "candidate_instruments": 6,
        "status": "Not estimable",
        "reason": "The cytokine full-summary files contain rsID, chromosome, position, alleles, beta, SE and P but no allele frequency; the disease HM3 files likewise lack a compatible MAF field. A valid coloc dataset type cannot be declared without MAF or trait variance, and lead-only results are not a dense regional dataset.",
        "required_but_missing": "Compatible MAF (or phenotype variance) and dense regional common-variant summary statistics for both traits",
        "PPH0": "NA", "PPH1": "NA", "PPH2": "NA", "PPH3": "NA", "PPH4": "NA",
        "historical_results_used": "No",
    },
    {
        "analysis_tier": "Drug-target eQTL",
        "candidate": "eQTLGen cis-eQTL target signals -> pain/sleep outcomes",
        "trigger_threshold": "Significant cis-eQTL instrument screen",
        "candidate_instruments": 7,
        "status": "Not estimable",
        "reason": "The available eQTLGen extract is significant-only rather than a dense locus-wide exposure dataset, so the competing causal-variant hypotheses cannot be evaluated.",
        "required_but_missing": "Dense locus-wide eQTL summary statistics and compatible outcome regional MAF",
        "PPH0": "NA", "PPH1": "NA", "PPH2": "NA", "PPH3": "NA", "PPH4": "NA",
        "historical_results_used": "No",
    },
]

coloc_dir = ROOT / "原始数据" / "12_coloc"
write_tsv(coloc_dir / "coloc_estimability_checked.tsv", coloc_rows)
(coloc_dir / "coloc_status_checked.json").write_text(
    json.dumps(
        {
            "generated_at": now,
            "formal_coloc_runs": 0,
            "status": "Not estimable",
            "scientific_boundary": "No PPH0-PPH4 values were fabricated because the minimum locus-wide input conditions were not met.",
            "historical_results_used": False,
        }, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

mrlap_rows = [
    {
        "direction": "MCP_Johnston2019 -> Neale_insomnia_proxy",
        "allowed_by_boundary": "Yes",
        "full_genome_inputs_prepared": "Yes",
        "input_rows_exposure": 1180767,
        "input_rows_outcome": 1129077,
        "status": "Not executed",
        "reason": "MRlap 0.0.3.3 source acquisition repeatedly stalled on GitHub after its direct dependencies (TwoSampleMR, GenomicSEM, ieugwasr) had been installed. The incomplete download was terminated and no MRlap estimate was generated.",
        "source_retrieval_attempts": 3,
        "historical_results_used": "No",
    },
    {
        "direction": "Neale_insomnia_proxy -> MCP_Johnston2019",
        "allowed_by_boundary": "Yes",
        "full_genome_inputs_prepared": "Yes",
        "input_rows_exposure": 1129077,
        "input_rows_outcome": 1180767,
        "status": "Not executed",
        "reason": "MRlap 0.0.3.3 source acquisition repeatedly stalled on GitHub after its direct dependencies (TwoSampleMR, GenomicSEM, ieugwasr) had been installed. The incomplete download was terminated and no MRlap estimate was generated.",
        "source_retrieval_attempts": 3,
        "historical_results_used": "No",
    },
    {
        "direction": "Jansen_insomnia_liability -> MCP_Johnston2019",
        "allowed_by_boundary": "No",
        "full_genome_inputs_prepared": "No",
        "input_rows_exposure": "NA",
        "input_rows_outcome": "NA",
        "status": "Not estimable",
        "reason": "Jansen public/full meta-analysis summary statistics were not available in the local audited inputs; Neale proxy data must not be relabelled as Jansen.",
        "source_retrieval_attempts": 0,
        "historical_results_used": "No",
    },
]

mrlap_dir = ROOT / "原始数据" / "09_mrlap"
write_tsv(mrlap_dir / "mrlap_analysis_status_checked.tsv", mrlap_rows)
(mrlap_dir / "mrlap_attempt_log_checked.json").write_text(
    json.dumps(
        {
            "generated_at": now,
            "package": "MRlap",
            "requested_version": "0.0.3.3 (current official repository DESCRIPTION at audit time)",
            "installed": False,
            "direct_dependencies_installed": {"TwoSampleMR": True, "GenomicSEM": True, "ieugwasr": True},
            "termination_reason": "Repeated repository transfer stalls; no source package was installed.",
            "partial_download_location": "材料方法/tmp/MRlap_download (retained for audit; not used analytically)",
            "analysis_result_created": False,
        }, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("Wrote formal coloc estimability and MRlap attempt-status audits")
