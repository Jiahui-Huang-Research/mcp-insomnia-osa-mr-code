"""Lift MCP GRCh37 SNPs to GRCh38 and match dense FinnGen R11 insomnia diagnosis stats.

Run with the project Python runtime. Only biallelic single-base A/C/G/T variants
are matched; indels and ambiguous or unmapped liftOver positions are audited.
"""

import csv
import gzip
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "共定位_步骤3_MCP_FinnGen" / "vendor"))
from pyliftover import LiftOver  # noqa: E402

SOURCE = ROOT / "共定位_原始GWAS"
CLUMP = ROOT / "方案二材料提交" / "Biomni_lab_downloads_20261111_133415" / "LDclumping重做"
DNA = set("ACGT")
COMPLEMENT = str.maketrans("ACGT", "TGCA")
N_MCP = 387649


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def p_from_beta(beta, se):
    return math.erfc(abs(beta / se) / math.sqrt(2))


def single_lift(lo, chrom, pos1):
    hits = lo.convert_coordinate("chr" + str(chrom), pos1 - 1) or []
    if len(hits) != 1:
        return None, "unmapped" if not hits else "ambiguous_liftover"
    new_chrom, pos0, strand, score = hits[0]
    if new_chrom != "chr" + str(chrom) or strand not in ("+", "-"):
        return None, "different_chromosome_or_strand"
    return (new_chrom[3:], int(pos0) + 1, strand, score), "mapped"


def write_csv(name, rows, fields):
    with (HERE / name).open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    lo = LiftOver(str(SOURCE / "hg19ToHg38.over.chain.gz"))
    with (CLUMP / "cand_mcp_full.tsv").open(encoding="utf-8-sig", newline="") as f:
        candidate_by_id = {row["rs"]: row for row in csv.DictReader(f, delimiter="\t")}
    lead_ids = [line.strip() for line in (CLUMP / "clumped_mcp.txt").read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    assert len(lead_ids) == 44 and len(set(lead_ids)) == 44
    leads = []
    by_chrom37 = defaultdict(list)
    by_chrom38 = defaultdict(list)
    for lead_id in lead_ids:
        candidate = candidate_by_id[lead_id]
        chrom, pos37 = candidate["chr"], int(candidate["pos"])
        lifted, status = single_lift(lo, chrom, pos37)
        lead = {"lead_id": lead_id, "chr37": chrom, "pos37": pos37,
                "start37": max(1, pos37 - 500000), "end37": pos37 + 500000,
                "chr38": lifted[0] if lifted else "", "pos38": lifted[1] if lifted else "",
                "strand": lifted[2] if lifted else "", "lift_status": status,
                "start38": max(1, lifted[1] - 500000) if lifted else "",
                "end38": lifted[1] + 500000 if lifted else ""}
        leads.append(lead)
        by_chrom37[chrom].append(lead)
        if lifted:
            by_chrom38[lifted[0]].append(lead)
    write_csv("lead_regions_hg37_hg38.csv", leads, list(leads[0]))

    qc = Counter()
    mcp_by_key = {}
    lifted_audit = []
    lifted_by_position = defaultdict(list)
    lift_cache = {}
    mcp_region_counts = Counter()
    lifted_region_counts = Counter()
    mcp_min_p = {}
    with gzip.open(SOURCE / "chronic_pain-bgen.stats.gz", "rt", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        idx = {name: i for i, name in enumerate(next(reader))}
        for row in reader:
            qc["mcp_all_rows"] += 1
            chrom = row[idx["CHR"]]
            try:
                pos37 = int(row[idx["BP"]])
            except ValueError:
                continue
            regions37 = [r for r in by_chrom37[chrom] if r["start37"] <= pos37 <= r["end37"]]
            if not regions37:
                continue
            qc["mcp_region_rows"] += 1
            for r in regions37:
                mcp_region_counts[r["lead_id"]] += 1
            a1, a0 = row[idx["ALLELE1"]].upper(), row[idx["ALLELE0"]].upper()
            if len(a1) != 1 or len(a0) != 1 or a1 not in DNA or a0 not in DNA or a1 == a0:
                qc["mcp_non_snp"] += 1
                continue
            beta, se, af, info = (number(row[idx[k]]) for k in ("BETA", "SE", "A1FREQ", "INFO"))
            if beta is None or se is None or se <= 0 or af is None or not 0 < af < 1 or info is None:
                qc["mcp_invalid_stats"] += 1
                continue
            source_key = (chrom, pos37, tuple(sorted((a1, a0))))
            if source_key in mcp_by_key:
                qc["mcp_duplicate_source_key"] += 1
                continue
            if (chrom, pos37) not in lift_cache:
                lift_cache[(chrom, pos37)] = single_lift(lo, chrom, pos37)
            lifted, status = lift_cache[(chrom, pos37)]
            audit = {"mcp_id": row[idx["SNP"]], "chr37": chrom, "pos37": pos37,
                     "mcp_a1_37": a1, "mcp_a0_37": a0, "chr38": lifted[0] if lifted else "",
                     "pos38": lifted[1] if lifted else "", "strand": lifted[2] if lifted else "",
                     "lift_status": status, "regions37": ";".join(r["lead_id"] for r in regions37)}
            if lifted:
                regions38 = [r for r in regions37 if r["chr38"] == lifted[0] and r["start38"] <= lifted[1] <= r["end38"]]
                if not regions38:
                    audit["lift_status"] = "outside_corresponding_hg38_window"
                else:
                    a1_38 = a1 if lifted[2] == "+" else a1.translate(COMPLEMENT)
                    a0_38 = a0 if lifted[2] == "+" else a0.translate(COMPLEMENT)
                    mcp = {**audit, "mcp_a1_38": a1_38, "mcp_a0_38": a0_38,
                           "mcp_beta": beta, "mcp_se": se, "mcp_af": af, "mcp_info": info,
                           "mcp_p": p_from_beta(beta, se), "mcp_N": N_MCP,
                           "regions": [r["lead_id"] for r in regions38]}
                    mcp_by_key[source_key] = mcp
                    lifted_by_position[(lifted[0], lifted[1])].append(mcp)
                    for r in regions38:
                        rid = r["lead_id"]
                        lifted_region_counts[rid] += 1
                        mcp_min_p[rid] = min(mcp_min_p.get(rid, 1), mcp["mcp_p"])
            lifted_audit.append(audit)
            qc["mcp_" + audit["lift_status"]] += 1
    write_csv("mcp_liftover_audit.csv", lifted_audit,
              ["mcp_id", "chr37", "pos37", "mcp_a1_37", "mcp_a0_37", "chr38", "pos38", "strand", "lift_status", "regions37"])
    print("MCP scanned and lifted:", dict(qc), flush=True)

    finngen_region_counts = Counter()
    finngen_min_p = {}
    matched_by_mcp = {}
    mismatches = []
    with gzip.open(SOURCE / "finngen_R11_F5_INSOMNIA.gz", "rt", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        idx = {name: i for i, name in enumerate(next(reader))}
        for row in reader:
            qc["finngen_all_rows"] += 1
            chrom = row[idx["#chrom"]]
            try:
                pos38 = int(row[idx["pos"]])
            except ValueError:
                continue
            regions = [r for r in by_chrom38[chrom] if r["start38"] <= pos38 <= r["end38"]]
            if not regions:
                continue
            qc["finngen_region_rows"] += 1
            fp = number(row[idx["pval"]])
            for r in regions:
                rid = r["lead_id"]
                finngen_region_counts[rid] += 1
                if fp is not None and 0 <= fp <= 1:
                    finngen_min_p[rid] = min(finngen_min_p.get(rid, 1), fp)
            candidates = lifted_by_position.get((chrom, pos38), [])
            if not candidates:
                continue
            ref, alt = row[idx["ref"]].upper(), row[idx["alt"]].upper()
            if len(ref) != 1 or len(alt) != 1 or ref not in DNA or alt not in DNA or ref == alt:
                qc["finngen_non_snp_at_mcp_position"] += 1
                continue
            beta, se, af = (number(row[idx[k]]) for k in ("beta", "sebeta", "af_alt"))
            if beta is None or se is None or se <= 0 or af is None or not 0 < af < 1 or fp is None or not 0 <= fp <= 1:
                qc["finngen_invalid_stats_at_mcp_position"] += 1
                continue
            for mcp in candidates:
                if {ref, alt} != {mcp["mcp_a1_38"], mcp["mcp_a0_38"]}:
                    mismatches.append({"mcp_id": mcp["mcp_id"], "chr38": chrom, "pos38": pos38,
                                       "mcp_alleles": mcp["mcp_a1_38"] + "/" + mcp["mcp_a0_38"],
                                       "finngen_alleles": ref + "/" + alt})
                    qc["coordinate_match_allele_mismatch"] += 1
                    continue
                mk = (mcp["chr37"], mcp["pos37"], mcp["mcp_a1_37"], mcp["mcp_a0_37"])
                if mk in matched_by_mcp:
                    matched_by_mcp[mk]["duplicate_finngen_match"] = True
                    qc["duplicate_finngen_match"] += 1
                    continue
                same = mcp["mcp_a1_38"] == alt
                aligned_beta = beta if same else -beta
                aligned_af = af if same else 1 - af
                freq_diff = abs(mcp["mcp_af"] - aligned_af)
                rsids = row[idx["rsids"]]
                mcp_rsid = mcp["mcp_id"] if mcp["mcp_id"].startswith("rs") else ""
                rsid_agreement = ("yes" if mcp_rsid in rsids.replace(";", ",").split(",") else "no") if mcp_rsid and rsids else "not_assessable"
                matched_by_mcp[mk] = {
                    **{k: v for k, v in mcp.items() if k != "regions"},
                    "regions": ";".join(mcp["regions"]), "finngen_rsids": rsids,
                    "finngen_ref": ref, "finngen_alt": alt, "finngen_beta_alt": beta,
                    "finngen_beta_aligned_to_mcp_a1": aligned_beta, "finngen_se": se,
                    "finngen_af_alt": af, "finngen_af_aligned_to_mcp_a1": aligned_af,
                    "finngen_p": fp, "af_difference": freq_diff,
                    "mcp_finngen_rsid_agreement": rsid_agreement,
                    "palindromic": {ref, alt} in ({"A", "T"}, {"C", "G"}),
                    "duplicate_finngen_match": False,
                }
    matches = list(matched_by_mcp.values())
    for row in matches:
        row["quality_pass"] = row["mcp_info"] >= 0.8 and row["af_difference"] <= 0.2 and not row["duplicate_finngen_match"]
    fields = list(matches[0]) if matches else ["mcp_id", "chr37", "pos37", "chr38", "pos38", "regions"]
    write_csv("mcp_finngen_insomnia_matched.csv", matches, fields)
    write_csv("allele_mismatches.csv", mismatches,
              ["mcp_id", "chr38", "pos38", "mcp_alleles", "finngen_alleles"])

    coverage = []
    for r in leads:
        rid = r["lead_id"]
        region_matches = [x for x in matches if rid in x["regions"].split(";")]
        good = [x for x in region_matches if x["quality_pass"]]
        coverage.append({**r, "mcp_region_all": mcp_region_counts[rid],
                         "mcp_lifted_valid_snps": lifted_region_counts[rid],
                         "finngen_region_all": finngen_region_counts[rid],
                         "matched_snps": len(region_matches), "matched_quality_pass": len(good),
                         "mcp_min_p": mcp_min_p.get(rid, ""),
                         "finngen_min_p": finngen_min_p.get(rid, ""),
                         "both_traits_p_lt_5e8": bool(mcp_min_p.get(rid, 1) < 5e-8 and finngen_min_p.get(rid, 1) < 5e-8),
                         "matched_quality_mcp_min_p": min((x["mcp_p"] for x in good), default=""),
                         "matched_quality_finngen_min_p": min((x["finngen_p"] for x in good), default=""),
                         "both_traits_p_lt_5e8_in_matched_quality": bool(good and min(x["mcp_p"] for x in good) < 5e-8 and min(x["finngen_p"] for x in good) < 5e-8)})
    write_csv("region_coverage.csv", coverage, list(coverage[0]))
    print("FinnGen scan and match:", dict(qc), flush=True)
    print("Leads:", len(leads), "lifted:", sum(r["lift_status"] == "mapped" for r in leads), flush=True)
    print("Unique matched SNPs:", len(matches), "quality pass:", sum(x["quality_pass"] for x in matches), flush=True)
    print("Regions with both GWAS p < 5e-8:", sum(x["both_traits_p_lt_5e8"] for x in coverage), flush=True)


if __name__ == "__main__":
    main()

