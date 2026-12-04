from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PYTHON = Path(sys.executable)
PYLIB = ROOT / "材料方法" / "environment" / "python_packages"
LDSCLIB = ROOT / "材料方法" / "environment" / "ldsc_packages"
MUNGE_SCRIPT = LDSCLIB / "bin" / "munge_sumstats.py"
LDSC_SCRIPT = LDSCLIB / "bin" / "ldsc.py"
INPUT = ROOT / "原始数据" / "06_ldsc" / "inputs"
MUNGED = ROOT / "原始数据" / "06_ldsc" / "munged"
RESULTS = ROOT / "原始数据" / "06_ldsc" / "results"
LOGS = ROOT / "材料方法" / "logs" / "ldsc"
REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
HM3 = REF / "w_hm3.snplist"


def run(command: list[str], name: str, env: dict[str, str]) -> None:
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    completed = subprocess.run(command, cwd=ROOT, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True)
    (LOGS / f"{name}.stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (LOGS / f"{name}.stderr.txt").write_text(completed.stderr, encoding="utf-8")
    (LOGS / f"{name}.command.json").write_text(
        json.dumps({"command": command, "started_at_utc": started, "returncode": completed.returncode}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if completed.returncode:
        raise RuntimeError(f"{name} failed with exit {completed.returncode}; see {LOGS}")


def number(pattern: str, text: str, index: int = 0) -> str:
    matches = re.findall(pattern, text, flags=re.I | re.S)
    if len(matches) <= index:
        return ""
    value = matches[index]
    return value if isinstance(value, str) else value[0]


def summarize() -> None:
    specs = [
        ("mcp_vs_neale_proxy", "MCP_Johnston2019", "Neale_insomnia_proxy"),
        ("mcp_vs_finngen_osa", "MCP_Johnston2019", "FinnGen_R11_OSA"),
        ("neale_proxy_vs_finngen_osa", "Neale_insomnia_proxy", "FinnGen_R11_OSA"),
    ]
    rows = []
    for stem, trait1, trait2 in specs:
        text = (RESULTS / f"{stem}.log").read_text(encoding="utf-8", errors="replace")
        h2 = re.findall(r"Total Observed scale h2:\s*([^\s]+)\s*\(([^)]+)\)", text)
        intercepts = re.findall(r"Intercept:\s*([^\s]+)\s*\(([^)]+)\)", text)
        ratios = re.findall(r"Ratio:\s*([^\s]+)\s*\(([^)]+)\)", text)
        mean_chi = re.findall(r"Mean Chi\^2:\s*([^\r\n]+)", text)
        lambda_gc = re.findall(r"Lambda GC:\s*([^\r\n]+)", text)
        snps = re.findall(r"Read summary statistics for\s+([0-9,]+) SNPs", text)
        rg = re.search(r"Genetic Correlation:\s*([^\s]+)\s*\(([^)]+)\)", text)
        z_and_p = re.search(r"Genetic Correlation:.*?Z-score:\s*([^\r\n]+).*?P:\s*([^\r\n]+)", text, re.S)
        gencov = re.search(r"Total Observed scale gencov:\s*([^\s]+)\s*\(([^)]+)\)", text)
        if "ERROR computing rg" in text or rg is None:
            raise RuntimeError(f"LDSC scientific result missing for {stem}; process exit code alone is insufficient")
        rows.append(
            {
                "trait1": trait1, "trait2": trait2,
                "h2_trait1": h2[0][0] if len(h2) > 0 else "", "h2_trait1_se": h2[0][1] if len(h2) > 0 else "",
                "h2_trait2": h2[1][0] if len(h2) > 1 else "", "h2_trait2_se": h2[1][1] if len(h2) > 1 else "",
                "intercept_trait1": intercepts[0][0] if len(intercepts) > 0 else "", "intercept_trait1_se": intercepts[0][1] if len(intercepts) > 0 else "",
                "intercept_trait2": intercepts[1][0] if len(intercepts) > 1 else "", "intercept_trait2_se": intercepts[1][1] if len(intercepts) > 1 else "",
                "ratio_trait1": ratios[0][0] if len(ratios) > 0 else "", "ratio_trait1_se": ratios[0][1] if len(ratios) > 0 else "",
                "ratio_trait2": ratios[1][0] if len(ratios) > 1 else "", "ratio_trait2_se": ratios[1][1] if len(ratios) > 1 else "",
                "mean_chisq_trait1": mean_chi[0].strip() if len(mean_chi) > 0 else "", "mean_chisq_trait2": mean_chi[1].strip() if len(mean_chi) > 1 else "",
                "lambda_gc_trait1": lambda_gc[0].strip() if len(lambda_gc) > 0 else "", "lambda_gc_trait2": lambda_gc[1].strip() if len(lambda_gc) > 1 else "",
                "summary_snps_trait1": snps[0].replace(",", "") if len(snps) > 0 else "", "summary_snps_trait2": snps[1].replace(",", "") if len(snps) > 1 else "",
                "rg": rg.group(1) if rg else "", "rg_se": rg.group(2) if rg else "",
                "z": z_and_p.group(1).strip() if z_and_p else "", "pvalue": z_and_p.group(2).strip() if z_and_p else "",
                "genetic_covariance": gencov.group(1) if gencov else "", "genetic_covariance_se": gencov.group(2) if gencov else "",
                "cross_trait_intercept": intercepts[2][0] if len(intercepts) > 2 else "", "cross_trait_intercept_se": intercepts[2][1] if len(intercepts) > 2 else "",
                "source_log": str((RESULTS / f"{stem}.log").relative_to(ROOT)),
            }
        )
    out = ROOT / "原始数据" / "06_ldsc" / "ldsc_global_results_checked.tsv"
    with out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t"); writer.writeheader(); writer.writerows(rows)


def main() -> None:
    MUNGED.mkdir(parents=True, exist_ok=True); RESULTS.mkdir(parents=True, exist_ok=True); LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ); env["PYTHONPATH"] = os.pathsep.join([str(LDSCLIB), str(PYLIB)])
    specs = [
        ("mcp_johnston2019_hm3_checked.tsv", "mcp_johnston2019", ["--N", "387649"]),
        ("insomnia_neale1200_hm3_proxy_checked.tsv", "neale_insomnia_proxy", ["--N", "360738"]),
        ("osa_finngen_r11_hm3_checked.tsv", "finngen_r11_osa", ["--N-cas", "50200", "--N-con", "401484"]),
    ]
    for filename, stem, sample_args in specs:
        command = [str(PYTHON), str(MUNGE_SCRIPT), "--sumstats", str(INPUT / filename), "--out", str(MUNGED / stem), "--merge-alleles", str(HM3), "--snp", "SNP", "--a1", "A1", "--a2", "A2", "--p", "P", "--signed-sumstats", "BETA,0", "--ignore", "N_CAS,N_CON", "--chunksize", "500000", *sample_args]
        run(command, f"munge_{stem}", env)
    pairs = [
        ("mcp_johnston2019", "neale_insomnia_proxy", "mcp_vs_neale_proxy"),
        ("mcp_johnston2019", "finngen_r11_osa", "mcp_vs_finngen_osa"),
        ("neale_insomnia_proxy", "finngen_r11_osa", "neale_proxy_vs_finngen_osa"),
    ]
    for first, second, stem in pairs:
        command = [str(PYTHON), str(LDSC_SCRIPT), "--rg", f"{MUNGED / (first + '.sumstats.gz')},{MUNGED / (second + '.sumstats.gz')}", "--ref-ld-chr", str(REF) + os.sep, "--w-ld-chr", str(REF) + os.sep, "--out", str(RESULTS / stem)]
        run(command, f"rg_{stem}", env)
    summarize()
    print("Global LDSC completed for 3 pre-specified trait pairs")


if __name__ == "__main__":
    main()
