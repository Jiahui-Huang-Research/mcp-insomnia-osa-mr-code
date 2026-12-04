from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
CORE_SOURCE = ROOT / "材料方法" / "historical_script_templates" / "Python" / "core_mr_utils.py"
TARGET_SOURCE = ROOT / "材料方法" / "historical_script_templates" / "Python" / "15_drug_target_MR.py"
REQUESTED = {"IL6", "IL6R", "TNF", "TNFRSF1A", "TNFRSF1B", "ARNTL", "CLOCK", "PER1", "PER2", "PER3"}


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None; spec.loader.exec_module(module); return module


def main() -> None:
    core = load("core_mr_utils", CORE_SOURCE); core.ROOT = ROOT
    core.REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    sys.modules["core_mr_utils"] = core
    target = load("drug_target_bottom_level", TARGET_SOURCE)
    target.ROOT = ROOT; target.TARGETS = REQUESTED
    target.EQTL = ROOT / "原始数据" / "00_source_data" / "eqtlgen" / "2019-12-11_cis-eQTLs_FDR0.05.txt.gz"
    target.AF = ROOT / "原始数据" / "00_source_data" / "eqtlgen" / "2018-07-18_SNP_AF_AlleleB.txt.gz"
    target.OUT = ROOT / "原始数据" / "13_drug_targets"
    target.INST = ROOT / "原始数据" / "03_instruments" / "drug_targets"
    target.main()
    for folder in (target.OUT, target.INST):
        for path in folder.glob("*.tsv"):
            text = path.read_text(encoding="utf-8-sig").replace("Insomnia_Neale1200_proxy", "Neale_insomnia_proxy").replace("OSA_FinnGen_R11", "FinnGen_R11_OSA")
            path.write_text(text, encoding="utf-8-sig")
    selected_path = target.INST / "eqtlgen_drug_target_lead_instruments_checked.tsv"
    selected = set()
    if selected_path.exists() and selected_path.stat().st_size:
        with selected_path.open("r", encoding="utf-8-sig", newline="") as handle:
            selected = {row["target_gene"] for row in csv.DictReader(handle, delimiter="\t")}
    availability = [
        {
            "gene": gene,
            "requested_category": "drug_target" if gene in {"IL6", "IL6R", "TNF", "TNFRSF1A", "TNFRSF1B"} else "optional_circadian",
            "eligible_genomewide_significant_HM3_cis_eQTL": gene in selected,
            "status": "Estimable" if gene in selected else "Not estimable",
            "interpretation_boundary": "eQTLGen whole-blood expression proxy; not pQTL, drug dose, or clinical treatment evidence",
        } for gene in sorted(REQUESTED)
    ]
    with (target.OUT / "target_and_circadian_availability.tsv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(availability[0]), delimiter="\t"); writer.writeheader(); writer.writerows(availability)
    boundary = {
        "eQTL_source": "eQTLGen 2019 significant cis-eQTLs, whole blood, FDR<0.05 product",
        "instrument_rule": "P<5e-8, F=Z^2>10, HapMap3, one lowest-P instrument per gene",
        "not_estimable_genes": sorted(REQUESTED - selected),
        "coloc": "Not estimable from significant-only cis-eQTL product because complete regional summary statistics are absent.",
        "pQTL": "Not executed: no verified target-specific pQTL file in current inputs.",
        "historical_results_used": False,
    }
    (target.OUT / "target_analysis_boundary.json").write_text(json.dumps(boundary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
