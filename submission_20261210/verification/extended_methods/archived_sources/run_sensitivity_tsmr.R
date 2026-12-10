#!/bin/env Rscript
# 敏感性算法核对：TwoSampleMR 统一口径 vs 旧 sensitivity_suite.R 口径
# 输入：/mnt/results/LDclumping重做/harmonized_data.rds（新工具集 158/28/22/43）
# 输出：sensitivity_tsmr.csv（新版）、逐方向逐方法对照表、逐 SNP 协调明细
.libPaths('/workspace/.Rlib')
suppressPackageStartupMessages({library(TwoSampleMR); library(data.table)})
setwd('/workspace/rebuild')

hd <- readRDS('/mnt/results/LDclumping重做/harmonized_data.rds')

# TwoSampleMR 格式：暴露效应统一为 a1_x 方向（harmonized 已统一），结局 beta_y 已对齐
# 注意：harmonized_data.rds 中 beta_y 已按协调后等位基因方向给出（flip 列记录翻转）
build_dat <- function(x, d) {
  # flip=TRUE 的位点：结局效应与等位基因需取反以对齐暴露方向
  by <- ifelse(x$flip, -x$beta_y, x$beta_y)
  a1y <- ifelse(x$flip, x$a0_y, x$a1_y)
  a0y <- ifelse(x$flip, x$a1_y, x$a0_y)
  eafy <- ifelse(x$flip, 1 - x$eaf_y, x$eaf_y)
  dat <- data.frame(
    SNP = as.character(x$rs),
    beta.exposure = x$beta_x, se.exposure = x$se_x,
    beta.outcome = by, se.outcome = x$se_y,
    effect_allele.exposure = x$a1_x, other_allele.exposure = x$a0_x,
    effect_allele.outcome = a1y, other_allele.outcome = a0y,
    eaf.exposure = x$eaf_x, eaf.outcome = eafy,
    p.exposure = x$p_x, p.outcome = x$p_y
  )
  dat$exposure <- d; dat$outcome <- d
  dat$id.exposure <- paste0(d, '_exp'); dat$id.outcome <- paste0(d, '_out')
  dat$mr_keep <- TRUE  # 已协调，全部保留
  dat
}

methods <- c('mr_ivw', 'mr_egger_regression', 'mr_weighted_median', 'mr_weighted_mode')
res_all <- list()
loo_all <- list()
detail_all <- list()
loo_all <- list()
detail_all <- list()
for (d in names(hd)) {
  dat <- build_dat(hd[[d]], d)
  # 直接调用 mr()（不经 harmonise_data：数据已协调，避免二次协调改变 IV 集）
  res <- TwoSampleMR::mr(dat, method_list = c('mr_ivw', 'mr_egger_regression',
                                              'mr_weighted_median', 'mr_weighted_mode', 'mr_raps'))
  res$direction <- d
  res_all[[d]] <- res
  # Egger 截距
  int <- try(TwoSampleMR::mr_pleiotropy_test(dat), silent = TRUE)
  if (!inherits(int, 'try-error') && nrow(int) > 0) {
    res_all[[paste0(d, '_int')]] <- data.frame(direction = d,
      egger_intercept = int$egger_intercept, se = int$se, p = int$pval)
  }
  # 留一
  loo <- try(TwoSampleMR::mr_leaveoneout(dat), silent = TRUE)
  if (!inherits(loo, 'try-error')) { loo$direction <- d; loo_all[[d]] <- loo }
  # 逐 SNP 明细（供归因）
  detail_all[[d]] <- dat
}

res <- rbindlist(res_all, fill = TRUE)
fwrite(res, 'sensitivity_tsmr.csv')
loo <- rbindlist(loo_all, fill = TRUE)
fwrite(loo, 'loo_tsmr.csv')
saveRDS(detail_all, 'tsmr_input_detail.rds')

cat('=== TwoSampleMR 复算结果 ===\n')
print(res[, c('direction', 'method', 'nsnp', 'b', 'se', 'pval')])
cat('\n=== Egger 截距 ===\n')
print(rbindlist(res_all[grep('_int$', names(res_all))], fill = TRUE))
