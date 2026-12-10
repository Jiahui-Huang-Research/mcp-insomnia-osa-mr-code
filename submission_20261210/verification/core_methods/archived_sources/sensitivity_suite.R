# sensitivity_suite.R — 四方向完整敏感性分析（新工具集）
# 方法：IVW(乘法随机效应)、MR-Egger(+截距)、加权中位数、加权众数(bootstrap 1000)、
#       MR-RAPS(overdispersed, huber)、留一法、Cochran Q
suppressWarnings(suppressMessages({library(jsonlite); library(mr.raps)}))

set.seed(20261112)
rd <- function(f) {
  d <- read.delim(f, stringsAsFactors = FALSE)
  names(d) <- tolower(names(d))
  d$rs <- sub("^rs", "", d$rs)
  d
}
palindromic <- function(a1, a0) {
  (a1=="A"&a0=="T")|(a1=="T"&a0=="A")|(a1=="C"&a0=="G")|(a1=="G"&a0=="C")
}

harmonize <- function(exp_file, out_file, clump_file) {
  e <- rd(exp_file); o <- rd(out_file)
  cl <- trimws(sub("^rs","",readLines(clump_file))); cl <- cl[nzchar(cl)]
  m <- merge(e, o, by = "rs", suffixes = c("_x","_y"))
  m <- m[m$rs %in% cl, ]
  same <- m$a1_x == m$a1_y & m$a0_x == m$a0_y
  swap <- m$a1_x == m$a0_y & m$a0_x == m$a1_y
  m$flip <- !same & swap
  m$drop <- !same & !swap
  pal <- palindromic(m$a1_x, m$a0_x)
  m$drop[pal & (is.na(m$eaf_x) | is.na(m$eaf_y))] <- TRUE
  idx <- pal & !m$drop & !is.na(m$eaf_x) & !is.na(m$eaf_y)
  if (any(idx)) {
    eaf_adj <- ifelse(m$flip[idx], 1 - m$eaf_y[idx], m$eaf_y[idx])
    m$drop[idx][abs(m$eaf_x[idx] - eaf_adj) > 0.2] <- TRUE
  }
  h <- m[!m$drop, ]
  h$by <- ifelse(h$flip, -h$beta_y, h$beta_y)
  h
}

ivw <- function(bx, by, sey) {
  w <- 1/sey^2
  b <- sum(w*bx*by)/sum(w*bx^2)
  Q <- sum(w*(by - b*bx)^2); df <- length(bx)-1
  se <- sqrt(1/sum(w*bx^2)) * sqrt(max(1, Q/df))
  c(b = b, se = se, p = 2*pnorm(-abs(b/se)), Q = Q, Q_df = df,
    Q_p = pchisq(Q, df, lower.tail = FALSE))
}

egger <- function(bx, by, sey) {
  w <- 1/sey^2
  fit <- lm(by ~ bx, weights = w)
  s <- summary(fit)$coefficients
  c(beta = s[2,1], se = s[2,2], p = s[2,4],
    intercept = s[1,1], intercept_se = s[1,2], intercept_p = s[1,4])
}

wmedian <- function(bx, by, sey, B = 1000) {
  w <- 1/sey^2
  ratio <- by/bx
  o <- order(ratio)
  cumw <- cumsum(w[o]) - 0.5*w[o]
  b <- ratio[o][which.min(abs(cumw - sum(w)/2))]
  bs <- replicate(B, {
    i <- sample.int(length(bx), replace = TRUE)
    r <- (by/bx)[i]; ww <- w[i]
    oo <- order(r); cw <- cumsum(ww[oo]) - 0.5*ww[oo]
    r[oo][which.min(abs(cw - sum(ww)/2))]
  })
  c(beta = b, se = sd(bs), p = 2*pnorm(-abs(b/sd(bs))))
}

wmode <- function(bx, by, sey, B = 1000) {
  w <- 1/sey^2
  ratio <- by/bx
  d <- density(ratio, weights = w/sum(w))
  b <- d$x[which.max(d$y)]
  bs <- replicate(B, {
    i <- sample.int(length(bx), replace = TRUE)
    r <- (by/bx)[i]; ww <- w[i]
    dd <- density(r, weights = ww/sum(ww))
    dd$x[which.max(dd$y)]
  })
  c(beta = b, se = sd(bs), p = 2*pnorm(-abs(b/sd(bs))))
}

dirs <- list(
  jansen_to_mcp = c("exp_jansen.tsv", "out_mcp_stats.tsv", "clumped_jansen.txt"),
  mcp_to_osa    = c("exp_mcp.tsv",    "out_osa_stats.tsv", "clumped_mcp.txt"),
  osa_to_mcp    = c("exp_osa.tsv",    "out_mcp_stats.tsv", "clumped_osa.txt"),
  mcp_to_neale  = c("exp_mcp.tsv",    "out_neale_stats.tsv", "clumped_mcp.txt")
)

rows <- list(); loo_all <- list(); hdata <- list()
for (d in names(dirs)) {
  h <- harmonize(dirs[[d]][1], dirs[[d]][2], dirs[[d]][3])
  hdata[[d]] <- h
  bx <- h$beta_x; by <- h$by; sey <- h$se_y
  v_ivw <- ivw(bx, by, sey)
  v_eg <- egger(bx, by, sey)
  v_wm <- wmedian(bx, by, sey)
  v_wm0 <- wmode(bx, by, sey)
  raps <- mr.raps.shrinkage(bx, by, se_exp = sqrt(pmax(h$se_x^2, 1e-12)), se_out = sey,
                            over.dispersion = TRUE, loss.function = "huber",
                            shrinkage = FALSE, diagnostics = FALSE)
  raps_p <- 2*pnorm(-abs(raps$beta.hat/raps$beta.se))
  rows[[d]] <- data.frame(
    direction = d, n_iv = length(bx),
    method = c("IVW","MR-Egger","Weighted median","Weighted mode","MR-RAPS"),
    beta = round(c(v_ivw[1], v_eg[1], v_wm[1], v_wm0[1], raps$beta.hat), 4),
    se = round(c(v_ivw[2], v_eg[2], v_wm[2], v_wm0[2], raps$beta.se), 4),
    p = signif(c(v_ivw[3], v_eg[3], v_wm[3], v_wm0[3], raps_p), 3),
    egger_intercept = c(NA, v_eg[4], NA, NA, NA),
    egger_intercept_p = c(NA, v_eg[6], NA, NA, NA),
    Q = v_ivw[4], Q_df = v_ivw[5], Q_p = signif(v_ivw[6], 3)
  )
  # 留一法
  loo <- do.call(rbind, lapply(seq_along(bx), function(i) {
    keep <- -i
    v <- ivw(bx[keep], by[keep], sey[keep])
    data.frame(direction = d, excluded_snp = paste0("rs", h$rs[i]),
               beta = v[1], se = v[2], p = v[3])
  }))
  loo_all[[d]] <- loo
  cat(sprintf("%s: IVW=%.4f Egger=%.4f(int P=%.3g) WM=%.4f WMo=%.4f RAPS=%.4f | LOO P range [%.3g, %.3g], n(P>=0.05)=%d/%d\n",
      d, v_ivw[1], v_eg[1], v_eg[6], v_wm[1], v_wm0[1], raps$beta.hat,
      min(loo$p), max(loo$p), sum(loo$p >= 0.05), nrow(loo)))
}

sens <- do.call(rbind, rows)
write.csv(sens, "sensitivity_all_directions.csv", row.names = FALSE)
loo <- do.call(rbind, loo_all)
cat("DEBUG: loo_all lengths:", paste(sapply(loo_all, nrow), collapse=","), "| rbind nrow:", nrow(loo), "\n")
write.csv(loo, "loo_all_directions.csv", row.names = FALSE)
write.csv(loo[loo$direction == "mcp_to_neale",], "loo_mcp_to_neale.csv", row.names = FALSE)
saveRDS(hdata, "harmonized_data.rds")
cat("SENS_DONE\n")
