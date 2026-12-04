from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "材料方法" / "environment" / "python_packages"))
from scipy import stats  # noqa: E402

ARCHIVE = ROOT / "原始数据" / "00_source_data" / "gwas_catalog_bulk" / "gwas-catalog-associations-full_2026-08-03.zip"
OUT = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current" / "immune_bulk_curated_associations_current.tsv"
SUMMARY = ROOT / "原始数据" / "01_source_metadata" / "catalog_curated_current" / "immune_bulk_curation_summary.json"


def main() -> None:
    rows = []
    with zipfile.ZipFile(ARCHIVE) as archive:
        member = next(name for name in archive.namelist() if name.lower().endswith(".tsv"))
        with archive.open(member) as raw:
            lines = (line.decode("utf-8") for line in raw)
            for source in csv.DictReader(lines, delimiter="\t"):
                if source.get("PUBMEDID") != "32929287":
                    continue
                name = source.get("STRONGEST SNP-RISK ALLELE", "")
                match = re.match(r"^(rs\d+)-([ACGT?]+)$", name, re.I)
                if not match:
                    continue
                try:
                    pvalue = float(source["P-VALUE"])
                    reported = float(source["OR or BETA"])
                except (TypeError, ValueError):
                    continue
                direction_text = source.get("95% CI (TEXT)", "").lower()
                beta = -abs(reported) if "decrease" in direction_text else abs(reported) if "increase" in direction_text else reported
                if not (0 < pvalue < 1) or beta == 0:
                    continue
                z = float(stats.norm.isf(pvalue / 2))
                se = abs(beta / z) if math.isfinite(z) and z > 0 else math.nan
                if not math.isfinite(se) or se <= 0:
                    continue
                rows.append(
                    {
                        "accession": "",
                        "accession_range": "GCST90001391-GCST90002121",
                        "accession_mapping_status": "trait-specific accession unavailable in v1.0 bulk; publication and range verified",
                        "pubmed_id": source["PUBMEDID"],
                        "trait": source["DISEASE/TRAIT"],
                        "rsid": match.group(1),
                        "effect_allele": match.group(2).upper(),
                        "other_allele": "",
                        "eaf": source.get("RISK ALLELE FREQUENCY", ""),
                        "beta": beta,
                        "se_derived_from_beta_p": se,
                        "pvalue": pvalue,
                        "effect_direction_source": "95% CI text" if "increase" in direction_text or "decrease" in direction_text else "reported signed beta",
                        "ci_text": source.get("95% CI (TEXT)", ""),
                        "chr": source.get("CHR_ID", ""),
                        "position": source.get("CHR_POS", ""),
                        "mapped_gene": source.get("MAPPED_GENE", ""),
                        "sample_size_text": source.get("INITIAL SAMPLE SIZE", ""),
                        "source_archive_member": member,
                        "source_release_date": "2026-08-03",
                    }
                )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t"); writer.writeheader(); writer.writerows(rows)
    summary = {
        "design_traits": 731,
        "publication_pmid": "32929287",
        "association_rows_curated": len(rows),
        "traits_with_at_least_one_catalog_lead_association": len({row["trait"] for row in rows}),
        "accession_specific_mapping": "Partial because the downloaded official v1.0 bulk lacks accession; the verified accession range is retained without inventing a mapping.",
        "input": str(ARCHIVE.relative_to(ROOT)),
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
