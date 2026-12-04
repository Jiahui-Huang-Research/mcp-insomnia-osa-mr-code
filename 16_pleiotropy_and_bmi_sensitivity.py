from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

HARMONIZED = ROOT / "原始数据" / "07_mr" / "primary_mr_harmonized_snps_v2_checked.tsv"
ARCHIVE = ROOT / "原始数据" / "00_source_data" / "gwas_catalog_bulk" / "gwas-catalog-associations-full_2026-08-03.zip"
OUT = ROOT / "原始数据" / "10_pleiotropy_bmi"


def read(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write(path: Path, rows: list[dict[str, object]], fields: list[str] | None = None) -> None:
    if fields is None:
        fields = list(rows[0]) if rows else ["status"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore"); writer.writeheader(); writer.writerows(rows)


def ivw(rows: list[dict[str, str]]) -> dict[str, float]:
    bx = np.array([float(r["beta_exposure"]) for r in rows]); by = np.array([float(r["beta_outcome"]) for r in rows]); sy = np.array([float(r["se_outcome"]) for r in rows])
    w = 1 / sy**2; denominator = np.sum(w * bx**2); beta = np.sum(w * bx * by) / denominator
    q = np.sum(w * (by - beta * bx)**2); phi = max(1, q / max(1, len(rows)-1)); se = math.sqrt(phi / denominator)
    return {"beta": beta, "se": se, "ci_lower": beta-1.96*se, "ci_upper": beta+1.96*se, "pvalue": 2*stats.norm.sf(abs(beta/se))}


def phenoscanner_probe(rsids: list[str]) -> dict[str, object]:
    url = "http://www.phenoscanner.medschl.cam.ac.uk/api/?" + urllib.parse.urlencode({"snp": ",".join(rsids[:20]), "catalogue": "GWAS"})
    requested = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "pain-sleep-audit/2026-08-23"})
        with urllib.request.urlopen(req, timeout=45) as response:
            payload = response.read()
            (OUT / "phenoscanner_probe_response.bin").write_bytes(payload)
            return {"requested_at_utc": requested, "url": url, "http_status": response.status, "bytes": len(payload), "error": "", "status": "Complete"}
    except Exception as exc:
        return {"requested_at_utc": requested, "url": url, "http_status": getattr(exc, "code", ""), "bytes": 0, "error": repr(exc), "status": "Partial"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    harmonized = read(HARMONIZED); instruments = sorted({r["rsid"] for r in harmonized})
    probe = phenoscanner_probe(instruments)
    write(OUT / "phenoscanner_probe_status.tsv", [probe])
    flag_re = re.compile(r"body mass|\bbmi\b|obes|waist|hip circumference|adiposity|depress|anxiety|neurotic|smok|physical activity|exercise|sleep duration|pain|inflamm", re.I)
    bmi_re = re.compile(r"body mass|\bbmi\b|obes|waist|hip circumference|adiposity", re.I)
    all_rows, flagged, bmi = [], [], []
    with zipfile.ZipFile(ARCHIVE) as archive:
        member = next(name for name in archive.namelist() if name.lower().endswith((".tsv", ".txt")))
        with archive.open(member) as raw:
            lines = (line.decode("utf-8-sig", errors="replace") for line in raw)
            for row in csv.DictReader(lines, delimiter="\t"):
                text = " ".join(str(row.get(key, "")) for key in ("SNPS", "STRONGEST SNP-RISK ALLELE", "SNP_ID_CURRENT"))
                hits = sorted(set(instruments).intersection(re.findall(r"rs\d+", text)))
                if not hits: continue
                trait = row.get("DISEASE/TRAIT", "")
                for rsid in hits:
                    rec = {"rsid":rsid,"disease_trait":trait,"study_accession":row.get("STUDY ACCESSION", ""),"pubmedid":row.get("PUBMEDID", ""),"p_value":row.get("P-VALUE", ""),"effect":row.get("OR or BETA", ""),"reported_gene":row.get("REPORTED GENE(S)", ""),"source":"GWAS Catalog associations release 2026-08-03","annotation_role":"Transparent fallback; not PhenoScanner"}
                    all_rows.append(rec)
                    if flag_re.search(trait): flagged.append(rec)
                    if bmi_re.search(trait): bmi.append(rec)
    fields = list(all_rows[0]) if all_rows else ["rsid","disease_trait","study_accession","pubmedid","p_value","effect","reported_gene","source","annotation_role"]
    write(OUT / "gwas_catalog_pleiotropy_annotation.tsv", all_rows, fields); write(OUT / "gwas_catalog_pleiotropy_flags.tsv", flagged, fields); write(OUT / "bmi_adiposity_related_snps.tsv", bmi, fields)
    bmi_rsids = {r["rsid"] for r in bmi}; groups = defaultdict(list)
    for row in harmonized: groups[(row["exposure"],row["outcome"])].append(row)
    sensitivity = []
    removed_rows = []
    for (exposure,outcome), rows in groups.items():
        kept = [r for r in rows if r["rsid"] not in bmi_rsids]; removed = [r for r in rows if r["rsid"] in bmi_rsids]
        for row in removed:
            removed_rows.append({"exposure":exposure,"outcome":outcome,"rsid":row["rsid"],"removal_basis":"GWAS Catalog BMI/obesity/waist/adiposity annotation; fixed keyword family","database":"GWAS Catalog release 2026-08-03"})
        result = ivw(kept) if len(kept)>=2 else {key:math.nan for key in ("beta","se","ci_lower","ci_upper","pvalue")}
        sensitivity.append({"exposure":exposure,"outcome":outcome,"original_nsnp":len(rows),"removed_nsnp":len(removed),"removed_rsids":";".join(r["rsid"] for r in removed),"retained_nsnp":len(kept),**result,"status":"Estimable" if len(kept)>=2 else "Not estimable"})
    write(OUT / "bmi_adiposity_exclusion_removed_snps.tsv", removed_rows, ["exposure","outcome","rsid","removal_basis","database"])
    write(OUT / "bmi_adiposity_exclusion_sensitivity.tsv", sensitivity)
    mvmr = [
        {"analysis":"Jansen insomnia liability -> MCP adjusted for mood/BMI","status":"Not estimable","required_input":"direction-coordinated beta/SE/alleles for Jansen exposure, covariates, and MCP on a common SNP set plus LD and conditional strength","available_input":"Jansen public lead associations and outcome MCP only","impact":"BMI SNP deletion is sensitivity analysis and is not MVMR"},
        {"analysis":"MCP -> FinnGen R11 OSA adjusted for BMI/smoking/physical activity","status":"Not estimable","required_input":"direction-coordinated beta/SE/alleles for MCP, covariates, and OSA on a common SNP set plus LD and conditional strength","available_input":"MCP and OSA summary statistics; no complete covariate summary inputs in package","impact":"No direct-effect multivariable estimate"},
    ]
    write(OUT / "mvmr_estimability.tsv", mvmr)
    summary = {"instrument_snps":len(instruments),"phenoscanner_status":probe["status"],"catalog_annotations":len(all_rows),"flagged_annotations":len(flagged),"bmi_annotated_snps":len(bmi_rsids),"mvmr_status":"Not estimable"}
    (OUT / "pleiotropy_bmi_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))


if __name__ == "__main__":
    main()
