from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
CORE_SOURCE = ROOT / "材料方法" / "historical_script_templates" / "Python" / "core_mr_utils.py"
MECH_SOURCE = ROOT / "材料方法" / "historical_script_templates" / "Python" / "12_microbiota_cytokine_mechanism.py"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None; spec.loader.exec_module(module); return module


def main() -> None:
    core = load("core_mr_utils", CORE_SOURCE)
    core.ROOT = ROOT
    core.REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    sys.modules["core_mr_utils"] = core
    mechanism = load("mechanism_bottom_level", MECH_SOURCE)
    mechanism.ROOT = ROOT
    mechanism.MIBIOGEN = ROOT / "原始数据" / "00_source_data" / "mibiogen" / "MBG.allHits.p1e4.txt"
    mechanism.LDSC_INPUT = ROOT / "原始数据" / "06_ldsc" / "inputs"
    mechanism.CATALOG = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current" / "primary_curated_associations_current.tsv"
    mechanism.IMMUNE = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current" / "immune_bulk_curated_associations_current.tsv"
    mechanism.OUT = ROOT / "原始数据" / "11_mechanisms"
    mechanism.INST = ROOT / "原始数据" / "03_instruments" / "mechanism"
    inflammation = ROOT / "原始数据" / "00_source_data" / "inflammation"
    original_instrument_loader = mechanism.load_cytokine_instruments
    original_outcome_loader = mechanism.load_cytokine_outcome
    mechanism.load_cytokine_instruments = lambda path, *args, **kwargs: original_instrument_loader(inflammation / Path(path).name, *args, **kwargs)
    mechanism.load_cytokine_outcome = lambda path, *args, **kwargs: original_outcome_loader(inflammation / Path(path).name, *args, **kwargs)
    for relaxed in (False, True):
        sys.argv = [str(MECH_SOURCE)] + (["--relaxed-cytokines"] if relaxed else [])
        mechanism.main()
    for path in mechanism.OUT.glob("*.tsv"):
        text = path.read_text(encoding="utf-8-sig").replace("Insomnia_Neale1200_proxy", "Neale_insomnia_proxy")
        path.write_text(text, encoding="utf-8-sig")
    boundary = {
        "confirmatory_cytokine_threshold": "P < 5e-8 and F > 10",
        "exploratory_cytokine_threshold": "P < 5e-6 and F > 10, separately labelled relaxed",
        "MiBioGen_threshold": "P < 1e-5 because supplied product is all-hits P<1e-4; exploratory",
        "immune_design_traits": 731,
        "immune_data_boundary": "Only publication-curated lead associations in official GWAS Catalog v1.0 bulk were available; single-SNP candidates remain exploratory.",
        "fdr_families": "Defined separately by exposure_group and outcome on all primary IVW/Wald estimates.",
        "historical_results_used": False,
        "actual_runner": str(Path(__file__).resolve().relative_to(ROOT)),
    }
    (mechanism.OUT / "mechanism_analysis_boundary.json").write_text(json.dumps(boundary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
