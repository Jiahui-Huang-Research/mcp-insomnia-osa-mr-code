# harmonize_ivw.R — 等位基因协调 + 乘法随机效应 IVW
# 用法: Rscript harmonize_ivw.R <exposure.tsv> <outcome.tsv> <clumped_snps.txt> <out_prefix>
# exposure/outcome TSV 列: rs, a1, a0, beta, se, eaf (eaf 可为 NA)
# clumped_snps.txt: 每行一个 rsID（可带表头）

suppressWarnings(suppressMessages(library(jsonlite)))

args <- commandArgs(trailingOnly = TRUE)
exp_file <- args[1]; out_file <- args[2]; clump_file <- args[3]; prefix <- args[4]

rd <- function(f) {
  d <- read.delim(f, stringsAsFactors = FALSE)
  names(d) <- tolower(names(d))
  d$rs <- sub("^rs", "", d$rs)
  d
}

palindromic <- function(a1, a0) {
  (a1 == "A" & a0 == "T") | (a1 == "T" & a0 == "A") |
    (a1 == "C" & a0 == "G") | (a1 == "G" & a0 == "C")
}

e <- rd(exp_file); o <- rd(out_file)
clumped <- readLines(clump_file)
clumped <- sub("^rs", "", clumped[!grepl("^SNP$", trimws(clumped)) & trimws(clumped) != ""])
clumped <- trimws(clumped[nzchar(clumped)])

m <- merge(e, o, by = "rs", suffixes = c("_x", "_y"))
m <- m[m$rs %in% clumped, ]
n_clumped <- length(clumped)
n_matched <- nrow(m)

# 等位基因协调
m$flip <- NA; m$drop <- FALSE
same <- m$a1_x == m$a1_y & m$a0_x == m$a0_y
swap <- m$a1_x == m$a0_y & m$a0_x == m$a1_y
m$flip[swap] <- TRUE; m$flip[same] <- FALSE
m$drop[!same & !swap] <- TRUE

pal <- palindromic(m$a1_x, m$a0_x)
# 回文位点：用 EAF 对齐；EAF 缺失或对齐后不一致（|dEAF|>0.2）则剔除
m$drop[pal & (is.na(m$eaf_x) | is.na(m$eaf_y))] <- TRUE
idx <- pal & !m$drop & !is.na(m$eaf_x) & !is.na(m$eaf_y)
if (any(idx)) {
  eaf_y_adj <- ifelse(m$flip[idx], 1 - m$eaf_y[idx], m$eaf_y[idx])
  bad <- abs(m$eaf_x[idx] - eaf_y_adj) > 0.2
  m$drop[idx][bad] <- TRUE
}

h <- m[!m$drop, ]
h$beta_y_h <- ifelse(h$flip %in% TRUE, -h$beta_y, h$beta_y)

# IVW（无截距加权回归，乘法随机效应）
w <- 1 / h$se_y^2
bx <- h$beta_x; by <- h$beta_y_h
sw <- sum(w)
b <- sum(w * bx * by) / sum(w * bx^2)
r <- by - b * bx
Q <- sum(w * r^2)
n <- nrow(h)
df <- n - 1
se_fixed <- sqrt(1 / sum(w * bx^2))
se <- se_fixed * sqrt(max(1, Q / df))
z <- b / se
p <- 2 * pnorm(-abs(z))

res <- list(
  prefix = prefix,
  n_clumped = n_clumped, n_matched = n_matched,
  n_dropped_alleles = sum(m$drop),
  n_used = n,
  ivw_beta = b, ivw_se = se, ivw_p = p,
  Q = Q, Q_df = df, Q_p = pchisq(Q, df, lower.tail = FALSE),
  se_fixed = se_fixed,
  snps_used = paste0("rs", h$rs),
  snps_dropped = paste0("rs", m$rs[m$drop])
)
write(toJSON(res, auto_unbox = TRUE, pretty = TRUE), sprintf("%s_ivw.json", prefix))
cat(sprintf("%s: clumped=%d matched=%d used=%d | beta=%.4f se=%.4f P=%.3g | Q=%.1f df=%d P=%.3g\n",
    prefix, n_clumped, n_matched, n, b, se, p, Q, df,
    res$Q_p))
