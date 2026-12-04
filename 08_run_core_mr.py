from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
SOURCE_SCRIPT = ROOT / "材料方法" / "historical_script_templates" / "Python" / "core_mr_utils.py"
NAME_MAP = {
    "Insomnia_Jansen2019": "Jansen_insomnia_liability",
    "Insomnia_Neale1200_proxy": "Neale_insomnia_proxy",
    "OSA_FinnGen_R11": "FinnGen_R11_OSA",
}


def load_module():
    spec = importlib.util.spec_from_file_location("core_mr_bottom_level", SOURCE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    module.ROOT = ROOT
    module.REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    module.CATALOG = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current" / "primary_curated_associations_current.tsv"
    module.LDSC_INPUT = ROOT / "原始数据" / "06_ldsc" / "inputs"
    module.OUT_DIR = ROOT / "原始数据" / "07_mr"
    module.INST_DIR = ROOT / "原始数据" / "03_instruments"
    return module


def rename_values(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        return
    text = path.read_text(encoding="utf-8-sig")
    for old, new in NAME_MAP.items():
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8-sig")


def instrument_funnel(module) -> None:
    positions = module.load_hm3_positions()
    exposures = {
        "MCP_Johnston2019": module.catalog_instruments(
            "GCST008512", positions, combined_only=False,
            effect_source=module.LDSC_INPUT / "mcp_johnston2019_hm3_checked.tsv",
        ),
        "Jansen_insomnia_liability": module.catalog_instruments("GCST007988", positions, combined_only=True),
        "FinnGen_R11_OSA": module.osa_instruments(positions),
    }
    rows = []
    for exposure, instruments in exposures.items():
        for inst in instruments:
            rows.append(
                {
                    "exposure": exposure,
                    "rsid": inst["rsid"],
                    "chr": inst.get("chr", ""),
                    "position": inst.get("pos", ""),
                    "effect_allele": inst["effect_allele"],
                    "other_allele": inst["other_allele"],
                    "beta": inst["beta"],
                    "se": inst["se"],
                    "pvalue": inst["pvalue"],
                    "f_stat": inst["f_stat"],
                    "selection_stage": "retained_after_GWS_F10_HM3_10Mb_physical_pruning",
                    "confirmatory_or_exploratory": "confirmatory",
                    "ld_method": "10 Mb physical pruning; not r2 clumping",
                    "source": inst["source"],
                }
            )
    out = module.INST_DIR / "core_instrument_selection_funnel.tsv"
    with out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader(); writer.writerows(rows)


def create_direction_files(module) -> None:
    src = module.OUT_DIR / "primary_mr_harmonized_snps_v2_checked.tsv"
    with src.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    by_pair: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        by_pair.setdefault((row["exposure"], row["outcome"]), []).append(row)
    for index, ((exposure, outcome), group) in enumerate(sorted(by_pair.items()), start=1):
        path = module.OUT_DIR / f"core_direction_{index:02d}_{exposure}_to_{outcome}_harmonized.tsv"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(group[0]), delimiter="\t")
            writer.writeheader(); writer.writerows(group)


def main() -> None:
    module = load_module(); module.main()
    for path in module.OUT_DIR.glob("*.tsv"):
        rename_values(path)
    for path in module.INST_DIR.glob("*.tsv"):
        rename_values(path)
    instrument_funnel(module)
    create_direction_files(module)
    boundary = {
        "fixed_directions": [
            "MCP_Johnston2019 -> Neale_insomnia_proxy",
            "Jansen_insomnia_liability -> MCP_Johnston2019",
            "MCP_Johnston2019 -> FinnGen_R11_OSA",
            "FinnGen_R11_OSA -> MCP_Johnston2019",
        ],
        "jansen_boundary": "GCST007988 public reported associations were used only as exposure instruments; no full Jansen summary statistics were assumed.",
        "neale_boundary": "Neale field 1200 is a UKB insomnia proxy and is not Jansen insomnia.",
        "ld_boundary": "Pre-specified 10 Mb physical pruning was used because genotype LD data were unavailable; residual LD may remain.",
        "historical_results_used": False,
        "template_code_origin": str(SOURCE_SCRIPT.relative_to(ROOT)),
        "actual_runner": str(Path(__file__).resolve().relative_to(ROOT)),
    }
    (module.OUT_DIR / "core_mr_analysis_boundary.json").write_text(json.dumps(boundary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
