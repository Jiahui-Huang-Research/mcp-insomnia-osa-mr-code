from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

MR = ROOT / "原始数据" / "07_mr"


def read(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def independent_ivw(rows: list[dict[str, str]]) -> dict[str, float]:
    bx = np.asarray([float(r["beta_exposure"]) for r in rows], dtype=float)
    by = np.asarray([float(r["beta_outcome"]) for r in rows], dtype=float)
    sy = np.asarray([float(r["se_outcome"]) for r in rows], dtype=float)
    weights = 1.0 / np.square(sy)
    denominator = float(np.dot(weights, np.square(bx)))
    beta = float(np.dot(weights * bx, by) / denominator)
    residual = by - beta * bx
    q = float(np.dot(weights, np.square(residual)))
    df = len(rows) - 1
    phi = max(1.0, q / df) if df > 0 else 1.0
    se = math.sqrt(phi / denominator)
    pvalue = float(2 * stats.norm.sf(abs(beta / se)))
    return {"beta": beta, "se": se, "ci_lower": beta - 1.96 * se, "ci_upper": beta + 1.96 * se, "pvalue": pvalue, "Q": q, "Q_df": df}


def main() -> None:
    harmonized = read(MR / "primary_mr_harmonized_snps_v2_checked.tsv")
    primary = read(MR / "primary_mr_results_v2_checked.tsv")
    primary_ivw = {
        (r["exposure"], r["outcome"]): r
        for r in primary if r["method"] == "IVW multiplicative random effects"
    }
    groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in harmonized:
        groups[(row["exposure"], row["outcome"])].append(row)
    tolerance = 1e-12
    recalculated = []
    validation = []
    for pair, rows in groups.items():
        result = independent_ivw(rows); p = primary_ivw[pair]
        rec = {"exposure": pair[0], "outcome": pair[1], "nsnp": len(rows), **result}
        recalculated.append(rec)
        diffs = {name: abs(float(p[name if name != "pvalue" else "pvalue"]) - result[name]) for name in ("beta", "se", "pvalue")}
        status = "PASS" if int(p["nsnp"]) == len(rows) and max(diffs.values()) <= tolerance else "FAIL"
        validation.append(
            {
                "exposure": pair[0], "outcome": pair[1], "primary_nsnp": p["nsnp"], "recalculated_nsnp": len(rows),
                "primary_beta": p["beta"], "recalculated_beta": result["beta"], "abs_diff_beta": diffs["beta"],
                "primary_se": p["se"], "recalculated_se": result["se"], "abs_diff_se": diffs["se"],
                "primary_pvalue": p["pvalue"], "recalculated_pvalue": result["pvalue"], "abs_diff_pvalue": diffs["pvalue"],
                "tolerance": tolerance, "direction_match": (float(p["beta"]) >= 0) == (result["beta"] >= 0), "validation_status": status,
                "independent_script": str(Path(__file__).resolve().relative_to(ROOT)),
            }
        )
    for path, rows in [
        (MR / "independent_ivw_recalculation.tsv", recalculated),
        (ROOT / "材料方法" / "validation" / "key_result_validation.tsv", validation),
    ]:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t"); writer.writeheader(); writer.writerows(rows)
    if any(row["validation_status"] != "PASS" for row in validation):
        raise SystemExit("Independent IVW validation failed; formal outputs are blocked")
    print(f"validated={len(validation)}; all_pass=True")


if __name__ == "__main__":
    main()
