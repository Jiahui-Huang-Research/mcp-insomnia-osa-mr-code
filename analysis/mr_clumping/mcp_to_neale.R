# mcp_to_neale.R — 从 Neale 全量统计中提取 MCP clumped 位点的结局统计
# Neale 位点 ID 为 chr:pos:ref:alt（GRCh37），无 rsID；经候选文件的 chr:pos 匹配
# 输出 out_neale_stats.tsv: rs a1 a0 beta se p eaf

cand <- read.delim("cand_mcp_full.tsv", stringsAsFactors = FALSE)
# clumped_mcp.txt 的条目与 cand$rs 完全一致（含 rs 前缀或 chr:pos 编号），原样匹配
clumped <- trimws(readLines("clumped_mcp.txt"))
clumped <- clumped[nzchar(clumped)]
cc <- cand[cand$rs %in% clumped, ]
cc$key <- paste0(cc$chr, ":", cc$pos)

neale_file <- "/workspace/downloads/neale_1200.tsv.bgz"
keys <- unique(cc$key)
# 单一正则交替模式，避免逐键扫描
pat <- paste0("^(", paste(keys, collapse = "|"), "):")

con <- gzfile(neale_file, "rt"); open(con)
readLines(con, n = 1)  # 跳过表头
found <- character(0)
repeat {
  lines <- readLines(con, n = 500000)
  if (!length(lines)) break
  hit <- grepl(pat, lines)
  if (any(hit)) found <- c(found, lines[hit])
}
close(con)

out <- do.call(rbind, lapply(found, function(l) {
  v <- strsplit(l, "\t")[[1]]
  parts <- strsplit(v[1], ":")[[1]]
  key <- paste0(parts[1], ":", parts[2])
  data.frame(rs = key, a1 = v[2], a0 = ifelse(v[2] == parts[3], parts[4], parts[3]),
             beta = as.numeric(v[9]), se = as.numeric(v[10]),
             p = as.numeric(v[12]), eaf = as.numeric(v[3]),
             stringsAsFactors = FALSE)
}))
out <- out[!duplicated(out$rs), ]
# 把 chr:pos 键映射回候选 rsID，便于与暴露统计合并
key2rs <- unique(cc[, c("key", "rs")])
out$rs <- key2rs$rs[match(out$rs, key2rs$key)]
row.names(out) <- NULL
write.table(out, "out_neale_stats.tsv", sep = "\t", quote = FALSE, row.names = FALSE)
cat(sprintf("Neale 结局统计: 请求 %d 个 clumped 位点, 匹配 %d\n", length(clumped), nrow(out)))
