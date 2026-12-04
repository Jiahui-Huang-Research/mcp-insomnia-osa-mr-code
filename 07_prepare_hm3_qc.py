from __future__ import annotations

import gzip
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE_SCRIPT = ROOT / "材料方法" / "historical_script_templates" / "Python" / "02_format_and_QC_summary_stats.py"


def load_module():
    spec = importlib.util.spec_from_file_location("bottom_level_qc_template", SOURCE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    module.ROOT = ROOT
    module.REF = ROOT / "原始数据" / "06_ldsc" / "reference" / "eur_w_ld_chr_checked" / "eur_w_ld_chr"
    module.OUT = ROOT / "原始数据" / "06_ldsc" / "inputs"
    module.prepare_mcp.__globals__["ROOT"] = ROOT
    module.prepare_insomnia.__globals__["ROOT"] = ROOT
    module.prepare_osa.__globals__["ROOT"] = ROOT
    original_paths = {
        "mcp": ROOT / "原始数据" / "00_source_data" / "mcp" / "GCST008512_chronic_pain-bgen.stats.gz",
        "insomnia": ROOT / "原始数据" / "00_source_data" / "insomnia" / "Neale1200_gwas_imputed_v3_both_sexes.tsv.bgz",
        "osa": ROOT / "原始数据" / "00_source_data" / "osa" / "finngen_R11_G6_SLEEPAPNO.gz",
    }
    # Replace only the source-file constructors; all calculations remain those in the audited template.
    def prepare_mcp(hm3):
        target = module.OUT / "mcp_johnston2019_hm3_checked.tsv.gz"
        counts = {"total": 0, "hm3": 0, "written": 0, "invalid": 0, "duplicate_output_rsid": 0}
        seen = set()
        import csv
        with gzip.open(original_paths["mcp"], "rt", encoding="utf-8") as src, gzip.open(target, "wt", encoding="utf-8") as dst:
            reader = csv.DictReader(src, delimiter="\t"); module.write_header(dst)
            for row in reader:
                counts["total"] += 1; snp = row["SNP"]
                if snp not in hm3: continue
                counts["hm3"] += 1; a1, a2 = row["ALLELE1"].upper(), row["ALLELE0"].upper()
                try: p, beta, se = float(row["P_BOLT_LMM"]), float(row["BETA"]), float(row["SE"])
                except ValueError: counts["invalid"] += 1; continue
                if not module.valid_alleles(a1, a2) or not (0 < p <= 1) or se <= 0: counts["invalid"] += 1; continue
                if snp in seen: counts["duplicate_output_rsid"] += 1; continue
                seen.add(snp); dst.write(f"{snp}\t{a1}\t{a2}\t{p:.12g}\t{beta:.12g}\t{se:.12g}\t387649\t\t\n"); counts["written"] += 1
        return counts
    def prepare_insomnia(hm3, position_to_snp):
        target = module.OUT / "insomnia_neale1200_hm3_proxy_checked.tsv.gz"
        counts = {"total": 0, "hm3": 0, "written": 0, "invalid": 0, "low_confidence": 0, "duplicate_output_rsid": 0}
        seen = set(); import csv
        with gzip.open(original_paths["insomnia"], "rt", encoding="utf-8") as src, gzip.open(target, "wt", encoding="utf-8") as dst:
            reader = csv.DictReader(src, delimiter="\t"); module.write_header(dst)
            for row in reader:
                counts["total"] += 1; parts = row["variant"].split(":")
                if len(parts) != 4: counts["invalid"] += 1; continue
                chrom, pos, ref, alt = parts; snp = position_to_snp.get((chrom, pos))
                if snp is None: continue
                counts["hm3"] += 1
                if row["low_confidence_variant"].lower() == "true": counts["low_confidence"] += 1; continue
                a1 = row["minor_allele"].upper(); ref, alt = ref.upper(), alt.upper(); a2 = alt if a1 == ref else ref if a1 == alt else ""
                try: p, beta, se = float(row["pval"]), float(row["beta"]), float(row["se"])
                except ValueError: counts["invalid"] += 1; continue
                if not module.valid_alleles(a1, a2) or not (0 < p <= 1) or se <= 0: counts["invalid"] += 1; continue
                if snp in seen: counts["duplicate_output_rsid"] += 1; continue
                seen.add(snp); dst.write(f"{snp}\t{a1}\t{a2}\t{p:.12g}\t{beta:.12g}\t{se:.12g}\t360738\t\t\n"); counts["written"] += 1
        return counts
    def prepare_osa(hm3):
        target = module.OUT / "osa_finngen_r11_hm3_checked.tsv.gz"
        counts = {"total": 0, "hm3": 0, "written": 0, "invalid": 0, "duplicate_output_rsid": 0}
        seen = set(); import csv
        with gzip.open(original_paths["osa"], "rt", encoding="utf-8") as src, gzip.open(target, "wt", encoding="utf-8") as dst:
            reader = csv.DictReader(src, delimiter="\t"); module.write_header(dst)
            for row in reader:
                counts["total"] += 1; candidates = (row.get("rsids") or "").replace(",", ";").split(";"); snp = next((x for x in candidates if x in hm3), None)
                if snp is None: continue
                counts["hm3"] += 1; a1, a2 = row["alt"].upper(), row["ref"].upper()
                try: p, beta, se = float(row["pval"]), float(row["beta"]), float(row["sebeta"])
                except ValueError: counts["invalid"] += 1; continue
                if not module.valid_alleles(a1, a2) or not (0 < p <= 1) or se <= 0: counts["invalid"] += 1; continue
                if snp in seen: counts["duplicate_output_rsid"] += 1; continue
                seen.add(snp); dst.write(f"{snp}\t{a1}\t{a2}\t{p:.12g}\t{beta:.12g}\t{se:.12g}\t451684\t50200\t401484\n"); counts["written"] += 1
        return counts
    module.prepare_mcp = prepare_mcp; module.prepare_insomnia = prepare_insomnia; module.prepare_osa = prepare_osa
    return module


def main() -> None:
    module = load_module(); module.main()
    for compressed in sorted(module.OUT.glob("*_checked.tsv.gz")):
        plain = compressed.with_suffix("")
        with gzip.open(compressed, "rt", encoding="utf-8") as src, plain.open("w", encoding="utf-8", newline="") as dst:
            for chunk in iter(lambda: src.read(1024 * 1024), ""): dst.write(chunk)
    note = {
        "build_boundary": {"MCP": "GRCh37 as distributed", "Neale_proxy": "GRCh37 variant IDs", "FinnGen_R11_OSA": "GRCh38 source; matched to HM3 rsID and allele, no coordinate-only liftover"},
        "ld_boundary": "HM3 inclusion is not LD clumping. Downstream instruments use pre-specified 10 Mb physical pruning because no genotype LD panel is available.",
        "template_origin": str(SOURCE_SCRIPT),
        "actual_runner": str(Path(__file__).resolve()),
    }
    (ROOT / "原始数据" / "02_qc" / "summary_statistics_qc_boundary.json").write_text(json.dumps(note, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
