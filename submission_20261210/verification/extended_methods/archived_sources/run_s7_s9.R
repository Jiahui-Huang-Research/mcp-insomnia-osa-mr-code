#!/bin/env Rscript
# S7/S9：MR-PRESSO 与 RadialMR 完整输出（新工具集 158/28/22/43）
# 产出：逐 SNP 离群检验、全局检验、扭曲检验、剔除前后 IVW（原始/仅PRESSO/仅Radial/并集）
# 注意：harmonized_data.rds 的 beta_y 为原始方向，flip=TRUE 需取反后再传入
.libPaths('/workspace/.Rlib')
suppressPackageStartupMessages({library(MRPRESSO); library(RadialMR); library(data.table)})
setwd('/workspace/rebuild')

hd <- readRDS('/mnt/results/LDclumping重做/harmonized_data.rds')
ivw_est <- function(bx, by, byse) {
  # 乘法随机效应 IVW（与主分析一致：SE 乘 sqrt(max(1, Q/df))）
  w <- 1/byse^2
  b <- sum(w*bx*by)/sum(w*bx^2)
  Q <- sum(w*(by - b*bx)^2); df <- length(bx) - 1
  se <- sqrt(1/sum(w*bx^2)) * sqrt(max(1, Q/df))
  c(beta=b, se=se, p=2*pnorm(-abs(b/se)), lo=b-1.96*se, hi=b+1.96*se)
}
parse_gt_p <- function(s) {
  # MRPRESSO 全局检验 P 为字符串，如 "<0.000193..." 或数值
  if (is.null(s)) return(NA_real_)
  s <- as.character(s)
  ifelse(startsWith(s, '<'), as.numeric(sub('<', '', s)), as.numeric(s))
}

presso_all <- list(); radial_all <- list(); combined_all <- list(); presso_snp_all <- list()
for (d in names(hd)) {
  x <- hd[[d]]
  bx <- x$beta_x
  by <- ifelse(x$flip, -x$beta_y, x$beta_y)   # 协调到暴露方向
  bxse <- x$se_x; byse <- x$se_y
  rs <- as.character(x$rs); n_iv <- nrow(x)
  nbd <- max(2000, ceiling(n_iv/0.05) + 2000)
  set.seed(42)
  df <- data.frame(by=by, bx=bx, byse=byse, bxse=bxse)
  pr <- mr_presso(BetaOutcome='by', BetaExposure='bx', SdOutcome='byse', SdExposure='bxse',
                  data=df, OUTLIERtest=TRUE, DISTORTIONtest=TRUE,
                  NbDistribution=nbd, SignifThreshold=0.05)
  saveRDS(pr, file=paste0('presso_full_', d, '.rds'))
  main <- pr$`Main MR results`
  gt <- pr$`MR-PRESSO results`$`Global Test`
  outl <- pr$`MR-PRESSO results`$`Outlier Test`
  dt <- pr$`MR-PRESSO results`$`Distortion Test`
  # 逐 SNP 离群检验（每 SNP 一行，P<0.05 判为离群）
  psnp <- data.frame(direction=d, rs=rs,
                     outlier_test_p=as.numeric(outl$Pvalue),
                     flagged=as.numeric(outl$Pvalue) < 0.05)
  presso_snp_all[[d]] <- psnp
  n_out <- sum(psnp$flagged, na.rm=TRUE)
  gt_p <- parse_gt_p(gt$Pvalue)
  gt_is_upper_bound <- if (is.character(gt$Pvalue) && startsWith(as.character(gt$Pvalue), '<')) TRUE else FALSE
  presso_all[[d]] <- data.frame(direction=d, n_iv=n_iv, nb_distribution=nbd,
    raw_beta=main$`Causal Estimate`[1], raw_se=main$Sd[1], raw_p=main$`P-value`[1],
    global_RSSobs=gt$RSSobs, global_p=gt_p, global_p_is_upper_bound=gt_is_upper_bound,
    n_outliers=n_out,
    distortion_p=if (is.null(dt$Pvalue)) NA else as.numeric(dt$Pvalue),
    corr_beta=if (n_out>0) main$`Causal Estimate`[2] else NA_real_,
    corr_se=if (n_out>0) main$Sd[2] else NA_real_,
    corr_p=if (n_out>0) main$`P-value`[2] else NA_real_)
  cat(d, ': global P', as.character(gt$Pvalue), '; n_outliers =', n_out, '\n')

  # RadialMR
  rdat <- RadialMR::format_radial(BXG=bx, BYG=by, seBXG=bxse, seBYG=byse, RSID=rs)
  rr <- RadialMR::ivw_radial(rdat, alpha=0.05)
  rdat2 <- as.data.frame(rr$data)
  rad_out <- rdat2[rdat2$Outliers == 'Outlier', ]
  radial_all[[d]] <- data.frame(direction=d, n_iv=n_iv,
    n_outliers=nrow(rad_out),
    outlier_rsids=paste(rad_out$SNP, collapse=';'),
    radial_beta=rr$coef[1,1], radial_se=rr$coef[1,2], radial_p=rr$coef[1,4])
  fwrite(rdat2, paste0('radial_snp_', d, '.csv'))

  # 剔除前后 IVW：原始 / 仅PRESSO / 仅Radial / 并集
  p_rs <- psnp$rs[psnp$flagged & !is.na(psnp$flagged)]
  r_rs <- rad_out$SNP
  u_rs <- union(p_rs, r_rs)
  row4 <- function(analysis, keep) {
    k <- !rs %in% keep
    e <- ivw_est(bx[k], by[k], byse[k])
    data.frame(direction=d, analysis=analysis,
               removed_rsids=paste(keep, collapse=';'), removed_n=length(keep),
               retained_n=sum(k), beta=e[1], se=e[2], p=e[3], ci_lo=e[4], ci_hi=e[5])
  }
  combined_all[[d]] <- rbind(
    row4('original', character(0)),
    row4('PRESSO-only', p_rs),
    row4('Radial-only', r_rs),
    row4('combined', u_rs))
}

rbindlist(presso_all, fill=TRUE) |> fwrite('s9_presso_summary.csv')
rbindlist(presso_snp_all, fill=TRUE) |> fwrite('s9_presso_per_snp.csv')
rbindlist(radial_all, fill=TRUE) |> fwrite('s9_radial_summary.csv')
rbindlist(combined_all, fill=TRUE) |> fwrite('s9_combined_reestimation.csv')
cat('S7/S9 analysis done\n')
