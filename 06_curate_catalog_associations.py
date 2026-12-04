from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PYLIB = ROOT / "材料方法" / "environment" / "python_packages"
sys.path.insert(0, str(PYLIB))
from scipy import stats  # noqa: E402

SOURCE = ROOT / "原始数据" / "00_source_data" / "gwas_catalog_metadata"
LIVE = ROOT / "原始数据" / "01_source_metadata" / "live_api_cache"
OUT = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current"
ACCESSIONS = ["GCST008512", "GCST007988", "GCST004446", "GCST004426", "GCST007614"]


def derive_se(beta: float, pvalue: float) -> float | None:
    if not math.isfinite(beta) or beta == 0 or not (0 < pvalue < 1):
        return None
    z = float(stats.norm.isf(pvalue / 2))
    return abs(beta / z) if math.isfinite(z) and z > 0 else None


def choose_source(accession: str, suffix: str) -> tuple[Path, str]:
    live = LIVE / f"{accession}_{suffix}_live.json"
    if live.exists() and live.stat().st_size > 0:
        try:
            json.loads(live.read_text(encoding="utf-8"))
            return live, "live_official_api"
        except Exception:
            pass
    return SOURCE / f"{accession}_{suffix}.json", "verified_local_official_api_cache"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, object]] = []
    study_rows: list[dict[str, object]] = []
    for accession in ACCESSIONS:
        assoc_path, provenance = choose_source(accession, "associations")
        study_path, study_provenance = choose_source(accession, "study")
        study = json.loads(study_path.read_text(encoding="utf-8"))
        publication = study.get("publicationInfo", {})
        ancestry = study.get("ancestries", [])
        n = next((a.get("numberOfIndividuals") for a in ancestry if a.get("type") == "initial"), None)
        study_rows.append(
            {
                "accession": accession,
                "trait": study.get("diseaseTrait", {}).get("trait", ""),
                "sample_size": n,
                "initial_sample_size_text": study.get("initialSampleSize", ""),
                "full_pvalue_set": study.get("fullPvalueSet", ""),
                "pmid": publication.get("pubmedId", ""),
                "publication_date": publication.get("publicationDate", ""),
                "journal": publication.get("publication", ""),
                "title": publication.get("title", ""),
                "author": publication.get("author", {}).get("fullname", ""),
                "source_json": str(study_path.relative_to(ROOT)),
                "provenance": study_provenance,
            }
        )
        associations = json.loads(assoc_path.read_text(encoding="utf-8")).get("_embedded", {}).get("associations", [])
        for assoc_index, assoc in enumerate(associations, start=1):
            pvalue = assoc.get("pvalue")
            try:
                pvalue = float(pvalue)
            except (TypeError, ValueError):
                continue
            beta = assoc.get("betaNum")
            effect_type = "beta"
            if beta is None and assoc.get("orPerCopyNum") not in (None, ""):
                try:
                    beta = math.log(float(assoc["orPerCopyNum"]))
                    effect_type = "log_OR"
                except (TypeError, ValueError):
                    beta = None
            try:
                beta = float(beta)
            except (TypeError, ValueError):
                beta = None
            se = assoc.get("standardError")
            try:
                se = float(se)
            except (TypeError, ValueError):
                se = derive_se(beta, pvalue) if beta is not None else None
            se_source = "reported" if assoc.get("standardError") not in (None, "") else "derived_from_two_sided_p"
            loci = assoc.get("loci") or []
            for locus_index, locus in enumerate(loci or [{}], start=1):
                genes = ";".join(
                    sorted({g.get("geneName", "") for g in locus.get("authorReportedGenes", []) if g.get("geneName")})
                )
                risk_alleles = locus.get("strongestRiskAlleles") or []
                for risk_index, risk in enumerate(risk_alleles or [{}], start=1):
                    name = risk.get("riskAlleleName", "")
                    match = re.match(r"^(rs\d+)-([ACGT?]+)$", name, re.IGNORECASE)
                    rsid = match.group(1) if match else name.split("-")[0]
                    allele = match.group(2).upper() if match else (name.rsplit("-", 1)[-1].upper() if "-" in name else "")
                    all_rows.append(
                        {
                            "accession": accession,
                            "association_index": assoc_index,
                            "locus_index": locus_index,
                            "risk_index": risk_index,
                            "trait": study.get("diseaseTrait", {}).get("trait", ""),
                            "rsid": rsid,
                            "effect_allele": allele,
                            "other_allele": "",
                            "risk_frequency": risk.get("riskFrequency") or assoc.get("riskFrequency") or "",
                            "beta": beta if beta is not None else "",
                            "se": se if se is not None else "",
                            "se_source": se_source if se is not None else "not_estimable",
                            "effect_type": effect_type if beta is not None else "not_estimable",
                            "reported_or": assoc.get("orPerCopyNum") or "",
                            "pvalue": pvalue,
                            "pvalue_description": assoc.get("pvalueDescription") or "",
                            "genes": genes,
                            "source_json": str(assoc_path.relative_to(ROOT)),
                            "provenance": provenance,
                        }
                    )
    fields = list(all_rows[0])
    with (OUT / "primary_curated_associations_current.tsv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(all_rows)
    with (OUT / "study_metadata_current.tsv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(study_rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(study_rows)
    summary = {
        "associations": len(all_rows),
        "studies": len(study_rows),
        "jansen_public_associations": sum(r["accession"] == "GCST007988" for r in all_rows),
        "jansen_combined_gws_estimable": sum(
            r["accession"] == "GCST007988"
            and not str(r["pvalue_description"]).strip()
            and float(r["pvalue"]) < 5e-8
            and r["beta"] != ""
            and r["se"] != ""
            for r in all_rows
        ),
    }
    (OUT / "catalog_curation_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
