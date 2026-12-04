#!/usr/bin/env python3
# match_candidates.py <cand.tsv> <panel.bim> <out_matched.tsv> <out_map.tsv>
# 流式匹配：候选位点（约数千个）载入内存，逐行扫描面板 bim，内存占用极小
import sys

cand_file, bim_file, out_matched, out_map = sys.argv[1:5]

# 1. 候选 -> (chr,pos) 索引
cands = {}  # (chr,pos) -> list of [rs, a1, a0]
with open(cand_file) as f:
    header = f.readline().rstrip("\n").split("\t")
    for line in f:
        p = line.rstrip("\n").split("\t")
        rs, chrom, pos, a1, a0 = p[0], p[1], p[2], p[3].upper(), p[4].upper()
        cands.setdefault((chrom, pos), []).append([rs, a1, a0])

# 2. 流式扫描面板
matched = {}  # rs -> panel_id
with open(bim_file) as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        key = (p[0], p[3])
        if key not in cands:
            continue
        vid, ref, alt = p[1], p[4].upper(), p[5].upper()
        for c in cands[key]:
            if c[1] in (ref, alt) and c[2] in (ref, alt) and {c[1], c[2]} == {ref, alt}:
                matched[c[0]] = vid

# 3. 按候选文件顺序输出
n_tot = 0
with open(cand_file) as f, open(out_matched, "w") as fo, open(out_map, "w") as fm:
    header = f.readline().rstrip("\n").split("\t")
    fo.write("\t".join(header + ["panel_id"]) + "\n")
    fm.write("panel_id\trs\n")
    for line in f:
        p = line.rstrip("\n").split("\t")
        n_tot += 1
        if p[0] in matched:
            fo.write(line.rstrip("\n") + "\t" + matched[p[0]] + "\n")
            fm.write(matched[p[0]] + "\t" + p[0] + "\n")

print(f"{cand_file}: {len(matched)}/{n_tot} matched to panel")
