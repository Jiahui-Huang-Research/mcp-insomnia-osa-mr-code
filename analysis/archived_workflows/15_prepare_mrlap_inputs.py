from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "材料方法" / "historical_script_templates" / "Python" / "09_prepare_mrlap_inputs.py"


def main() -> None:
    spec = importlib.util.spec_from_file_location("mrlap_input_builder", SOURCE)
    module = importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(module)
    module.ROOT = ROOT
    module.REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    module.SOURCE = ROOT / "原始数据" / "06_ldsc" / "inputs"
    module.OUT = ROOT / "原始数据" / "09_mrlap" / "inputs"
    module.main()
    boundary = {
        "allowed_traits": ["MCP_Johnston2019", "Neale_insomnia_proxy"],
        "forbidden_interpretation": "These inputs are not Jansen 2019 full summary statistics and cannot support Jansen MRlap.",
        "sample_overlap_assumption": "Unknown; MRlap is attempted as a sensitivity analysis and must retain its overlap/model assumptions.",
        "historical_results_used": False,
    }
    (ROOT / "原始数据" / "09_mrlap" / "mrlap_boundary.json").write_text(json.dumps(boundary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
