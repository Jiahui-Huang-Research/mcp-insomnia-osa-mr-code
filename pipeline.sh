#!/bin/bash
# 完整流水线 v5（worker-mr）：双参考面板（GRCh37: Jansen/MCP；GRCh38: FinnGen）
# 修复：流式候选匹配（不再全量载入面板）；plink1.9 内存上限 8GB
set -e
PLINK2=/workspace/plink2
PLINK=/workspace/plink
DL=/workspace/downloads
REF37=/workspace/ref_phase3
REF38=/workspace/ref_hg38
W=/workspace/ldclump
cd $W

echo "=== STEP 1: GRCh37 面板 (1000G phase3, EUR, 位置ID) ==="
if [ ! -s merged_eur.bim ]; then
  awk 'NR>1 && $5=="EUR" {print "0", $1}' $REF37/phase3_corrected.psam > eur_samples.txt
  for i in $(seq 1 22); do
    if [ ! -s chr${i}_eur.bed ]; then
      $PLINK2 --pfile $REF37/chr${i}_phase3 vzs --keep eur_samples.txt \
        --max-alleles 2 --set-missing-var-ids '@:#:$r:$a' --new-id-max-allele-len 662 \
        --make-bed --out chr${i}_eur > chr${i}_eur.log 2>&1
    fi
    echo "chr$i: $(wc -l < chr${i}_eur.bim) variants"
  done
  ls chr*_eur.bed | sed 's/\.bed$//' | awk '{print $1".bed", $1".bim", $1".fam"}' > merge_list.txt
  $PLINK2 --pmerge-list merge_list.txt --set-all-var-ids '@:#:$r:$a' \
    --new-id-max-allele-len 662 --make-bed --out merged_eur > merge.log 2>&1
fi
echo "merged37: $(wc -l < merged_eur.bim) variants"

echo "=== STEP 2: GRCh38 面板 (plink2 resources, EUR=phase3 同一 503 样本) ==="
if [ ! -s panel38_eur.bed ]; then
  # 与 GRCh37 面板完全相同的 503 EUR 样本
  awk 'NR>1 && $5=="EUR" {print $1}' $REF37/phase3_corrected.psam | sort > eur37_iids.txt
  awk 'NR>1 {print $1}' $REF38/all_hg38.psam | sort > hg38_iids.txt
  comm -12 eur37_iids.txt hg38_iids.txt | awk '{print "0", $1}' > eur_samples38.txt
  $PLINK2 --pfile $REF38/all_hg38 vzs --keep eur_samples38.txt --max-alleles 2 --make-bed \
    --out panel38_eur > panel38.log 2>&1
fi
echo "panel38: $(wc -l < panel38_eur.bim) variants, $(wc -l < panel38_eur.fam) samples"

echo "=== STEP 3: 候选位点 (P<5e-8) ==="
if [ ! -s cand_osa_full.tsv ]; then
  zcat $DL/finngen_R11_G6_SLEEPAPNO.gz | awk 'NR==1 || $7<5e-8' | \
    awk 'BEGIN{OFS="\t"} NR==1{print "rs","chr","pos","a1","a0","beta","se","p","eaf"} \
         NR>1{print $5,$1,$2,$4,$3,$9,$10,$7,$11}' > cand_osa_full.tsv
  zcat $DL/chronic_pain-bgen.stats.gz | awk 'NR==1 || $16<5e-8' | \
    awk 'BEGIN{OFS="\t"} NR==1{print "rs","chr","pos","a1","a0","beta","se","p","eaf"} \
         NR>1{print $1,$2,$3,$5,$6,$11,$12,$16,$7}' > cand_mcp_full.tsv
  { echo -e "rs\tchr\tpos\ta1\ta0\tbeta\tse\tp\teaf"; awk -F'\t' 'NR>1{printf "%s\t%s\t%s\t%s\t%s\t%.6f\t%s\t%s\t%s\n", $2,$3,$4,$5,$6,log($7),$8,$9,$10}' /mnt/results/数据复现_artifacts/jansen_leadsnps_all.csv; } > cand_jansen_full.tsv
fi
wc -l cand_jansen_full.tsv cand_mcp_full.tsv cand_osa_full.tsv

echo "=== STEP 4: 候选 -> 面板 ID 匹配（流式，仅 GRCh37 方向）==="
python3 match_candidates.py cand_jansen_full.tsv merged_eur.bim cand_jansen_matched.tsv map_jansen.tsv
python3 match_candidates.py cand_mcp_full.tsv    merged_eur.bim cand_mcp_matched.tsv    map_mcp.tsv

echo "=== STEP 5: MAF>0.01 + 候选 子集 ==="
[ -s merged_freq.afreq ] || $PLINK2 --bfile merged_eur --freq --out merged_freq > freq37.log 2>&1
[ -s panel38_freq.afreq ] || $PLINK2 --bfile panel38_eur --freq --out panel38_freq > freq38.log 2>&1
if [ ! -s subset37.bed ]; then
  awk 'NR>1 && ($6>0.01 && $6<0.99) {print $2}' merged_freq.afreq > common37.txt
  cut -f1 map_jansen.tsv map_mcp.tsv | sort -u > cand37_ids.txt
  cat common37.txt cand37_ids.txt | sort -u > subset37_ids.txt
  $PLINK2 --bfile merged_eur --extract subset37_ids.txt --make-bed --out subset37 > subset37.log 2>&1
fi
if [ ! -s subset38.bed ]; then
  awk 'NR>1 && ($6>0.01 && $6<0.99) {print $2}' panel38_freq.afreq > common38.txt
  awk -F'\t' 'NR>1{print $1}' cand_osa_full.tsv | sort -u > cand38_ids.txt
  # 剔除面板中重复 ID 的位点（dbSNP156 同 ID 多位点）
  awk '{print $2}' panel38_eur.bim | sort | uniq -d > dup38_ids.txt
  cat common38.txt cand38_ids.txt | grep -vwFf dup38_ids.txt | sort -u > subset38_ids.txt
  $PLINK2 --bfile panel38_eur --extract subset38_ids.txt --make-bed --out subset38 > subset38.log 2>&1
fi
echo "subset37: $(wc -l < subset37.bim), subset38: $(wc -l < subset38.bim)"

echo "=== STEP 6: clumping (r2<0.001, 10Mb) ==="
for exp in jansen mcp; do
  { echo -e "SNP\tALLELE\tP"; awk -F'\t' 'NR>1{print $10"\tNA\t"$8}' cand_${exp}_matched.tsv; } > clump_in_${exp}.txt
  $PLINK --bfile subset37 --clump clump_in_${exp}.txt --memory 8000 \
    --clump-p1 5e-8 --clump-r2 0.001 --clump-kb 10000 --clump-allow-overlap \
    --out clump_${exp} > clump_${exp}.log 2>&1
  echo "$exp: $(($(wc -l < clump_${exp}.clumped)-1)) independent loci"
done
{ echo -e "SNP\tALLELE\tP"; awk -F'\t' 'NR>1{print $1"\tNA\t"$8}' cand_osa_full.tsv; } > clump_in_osa.txt
$PLINK --bfile subset38 --clump clump_in_osa.txt --memory 8000 --allow-extra-chr \
  --clump-p1 5e-8 --clump-r2 0.001 --clump-kb 10000 --clump-allow-overlap \
  --out clump_osa > clump_osa.log 2>&1
echo "osa: $(($(wc -l < clump_osa.clumped)-1)) independent loci"

echo "=== STEP 7: clumped 面板ID -> rsID ==="
for exp in jansen mcp; do
  awk 'NR>1 && NF{print $3}' clump_${exp}.clumped | sort -u > clumped_${exp}_ids.txt
  python3 - $exp <<'EOF'
import sys
exp = sys.argv[1]
ids = set(open(f"clumped_{exp}_ids.txt").read().split())
rs = []
for line in open(f"map_{exp}.tsv"):
    p = line.split()
    if p[0] in ids:
        rs.append(p[1])
open(f"clumped_{exp}.txt", "w").write("\n".join(sorted(set(rs))) + "\n")
print(f"{exp}: {len(set(rs))} rsIDs from {len(ids)} panel IDs")
EOF
done
awk 'NR>1 && NF{print $3}' clump_osa.clumped | sort -u > clumped_osa.txt

echo "=== STEP 8: 提取结局统计 ==="
(cat clumped_jansen.txt; cat clumped_osa.txt) | sort -u > mcp_outcome_rsids.txt
zcat $DL/chronic_pain-bgen.stats.gz | grep -wFf mcp_outcome_rsids.txt | \
  { echo -e "rs\ta1\ta0\tbeta\tse\tp\teaf"; awk 'BEGIN{OFS="\t"}{print $1,$5,$6,$11,$12,$16,$7}'; } > out_mcp_stats.tsv
sort -u clumped_mcp.txt > osa_outcome_rsids.txt
zcat $DL/finngen_R11_G6_SLEEPAPNO.gz | grep -wFf osa_outcome_rsids.txt | \
  { echo -e "rs\ta1\ta0\tbeta\tse\tp\teaf"; awk 'BEGIN{OFS="\t"}{print $5,$4,$3,$9,$10,$7,$11}'; } > out_osa_stats.tsv
wc -l out_mcp_stats.tsv out_osa_stats.tsv

echo "=== STEP 9: 暴露统计子集 + 协调 + IVW ==="
for exp in jansen mcp osa; do
  head -1 cand_${exp}_full.tsv > exp_${exp}.tsv
  tail -n +2 cand_${exp}_full.tsv | grep -wFf clumped_${exp}.txt >> exp_${exp}.tsv || true
  echo "exp_${exp}: $(( $(wc -l < exp_${exp}.tsv) - 1 )) SNPs"
done

Rscript harmonize_ivw.R exp_jansen.tsv out_mcp_stats.tsv clumped_jansen.txt jansen_to_mcp
Rscript harmonize_ivw.R exp_mcp.tsv    out_osa_stats.tsv clumped_mcp.txt    mcp_to_osa
Rscript harmonize_ivw.R exp_osa.tsv    out_mcp_stats.tsv clumped_osa.txt    osa_to_mcp

echo "=== STEP 10: MCP->Neale（按 chr:pos 匹配）==="
Rscript mcp_to_neale.R
Rscript harmonize_ivw.R exp_mcp.tsv out_neale_stats.tsv clumped_mcp.txt mcp_to_neale

echo "PIPELINE_DONE"
