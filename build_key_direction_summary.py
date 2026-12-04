"""Combine the two independent FinnGen colocalisation scans for review."""

import csv
from pathlib import Path


HERE = Path(__file__).resolve().parent


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def add_direction(rows, summary_path, prior_path, label, endpoint, cases, controls):
    summaries = read_csv(summary_path)
    priors = read_csv(prior_path)
    prior_by_key = {(r["lead_id"], float(r["p12"])): r for r in priors}
    assert len(summaries) == 44
    assert len(priors) == 44 * 3
    for r in summaries:
        lead = r["lead_id"]
        rows.append(
            {
                "comparison": label,
                "FinnGen_endpoint": endpoint,
                "FinnGen_cases": cases,
                "FinnGen_controls": controls,
                "MCP_lead_id": lead,
                "GRCh38_chr": r["chr38"],
                "matched_quality_SNPs": r["n_used"],
                "MCP_min_P_in_matched_SNPs": r["mcp_min_p_matched_quality"],
                "FinnGen_min_P_in_matched_SNPs": r["finngen_min_p_matched_quality"],
                "both_P_below_5e8": r["both_traits_p_lt_5e8"],
                "PP_H3_default_p12_1e5": r["PP_H3"],
                "PP_H4_default_p12_1e5": r["PP_H4"],
                "PP_H4_strict_p12_1e6": prior_by_key[(lead, 1e-6)]["PP_H4"],
                "PP_H4_relaxed_p12_1e4": prior_by_key[(lead, 1e-4)]["PP_H4"],
                "single_causal_signal_assumption": "yes",
            }
        )


def main():
    rows = []
    add_direction(
        rows,
        HERE / "mcp_to_osa_all44_coloc_abf.csv",
        HERE / "mcp_to_osa_all44_prior_sensitivity.csv",
        "MCP–OSA",
        "G6_SLEEPAPNO",
        50200,
        401484,
    )
    add_direction(
        rows,
        HERE / "FinnGen失眠独立验证" / "mcp_to_finngen_insomnia_all44_coloc_abf.csv",
        HERE / "FinnGen失眠独立验证" / "mcp_to_finngen_insomnia_all44_prior_sensitivity.csv",
        "MCP–FinnGen insomnia independent phenotype validation",
        "F5_INSOMNIA",
        5763,
        445483,
    )
    destination = HERE / "关键方向_逐区域共定位汇总.csv"
    with destination.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {destination}")


if __name__ == "__main__":
    main()
