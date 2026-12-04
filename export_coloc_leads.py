"""Export the delivered LD-clumped MCP and OSA lead variants with source stats."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "方案二材料提交" / "Biomni_lab_downloads_20261111_133415" / "LDclumping重做"
OUTPUT = Path(__file__).resolve().parent / "共定位起始位点_MCP44_OSA32.tsv"

rows = []
for trait, build, expected in (("MCP", "GRCh37", 44), ("OSA", "GRCh38", 32)):
    name = trait.lower()
    leads = [x.strip() for x in (SOURCE / f"clumped_{name}.txt").read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    with (SOURCE / f"cand_{name}_full.tsv").open(encoding="utf-8-sig", newline="") as handle:
        candidates = {r["rs"]: r for r in csv.DictReader(handle, delimiter="\t") if r["rs"] in leads}
    assert len(leads) == len(set(leads)) == len(candidates) == expected
    for lead in leads:
        r = candidates[lead]
        rows.append({"exposure": trait, "genome_build": build, "lead_id": lead,
                     "chr": r["chr"], "pos": r["pos"], "effect_allele": r["a1"],
                     "other_allele": r["a0"], "beta": r["beta"], "se": r["se"],
                     "p": r["p"], "eaf": r["eaf"]})

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)
print(f"Wrote {len(rows)} lead variants: {OUTPUT}")
