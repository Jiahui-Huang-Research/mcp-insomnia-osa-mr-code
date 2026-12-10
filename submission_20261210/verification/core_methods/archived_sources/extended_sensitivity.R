# 扩展敏感性：MR-PRESSO、RadialMR、污染混合模型（新 IV 集，四方向）
suppressPackageStartupMessages({library(MRPRESSO); library(RadialMR); library(MendelianRandomization)})
setwd('/workspace/sens')
hd <- readRDS('harmonized_data.rds')

res <- list()
for (d in names(hd)) {
  x <- hd[[d]]
  bx <- x$beta_x; by <- x$by; bxse <- x$se_x; byse <- x$se_y
  n_iv <- nrow(x)

  # ---- MR-PRESSO ----
  nbd <- max(2000, ceiling(n_iv / 0.05) + 2000)
  df <- data.frame(by = by, bx = bx, byse = byse, bxse = bxse)
  pr <- mr_presso(BetaOutcome = 'by', BetaExposure = 'bx',
                  SdOutcome = 'byse', SdExposure = 'bxse',
                  data = df, OUTLIERtest = TRUE, DISTORTIONtest = TRUE,
                  NbDistribution = nbd, SignifThreshold = 0.05, seed = 42)
  main <- pr$`Main MR results`
  gt_p <- pr$`MR-PRESSO results`$`Global Test`$Pvalue
  outl <- pr$`MR-PRESSO results`$`Outlier Test`
  n_out <- sum(outl$Pvalue < 0.05, na.rm = TRUE)
  dt <- pr$`MR-PRESSO results`$`Distortion Test`
  res[[paste0(d, '_presso_raw')]] <- data.frame(direction = d, item = 'MR-PRESSO raw',
    estimate = main$`Causal Estimate`[1], se = main$Sd[1], p = main$`P-value`[1])
  if (n_out > 0) {
    res[[paste0(d, '_presso_corr')]] <- data.frame(direction = d, item = 'MR-PRESSO outlier-corrected',
      estimate = main$`Causal Estimate`[2], se = main$Sd[2], p = main$`P-value`[2])
  }
  res[[paste0(d, '_presso_gt')]] <- data.frame(direction = d, item = 'MR-PRESSO global test',
    estimate = NA, se = NA, p = gt_p)
  res[[paste0(d, '_presso_nout')]] <- data.frame(direction = d, item = 'MR-PRESSO n_outliers',
    estimate = n_out, se = NA, p = if (is.null(dt)) NA else dt$Pvalue)

  # ---- RadialMR IVW 离位识别 ----
  rdat <- RadialMR::format_radial(BXG = bx, BYG = by, seBXG = bxse, seBYG = byse,
                                  RSID = as.character(x$rs))
  rr <- RadialMR::ivw_radial(rdat, alpha = 0.05)
  n_rad_out <- sum(rr$data$Outliers.S1, na.rm = TRUE)
  rad_est <- rr$coef[1, 1]; rad_se <- rr$coef[1, 2]; rad_p <- rr$coef[1, 4]
  res[[paste0(d, '_radial')]] <- data.frame(direction = d, item = 'RadialMR IVW (outlier-removed)',
    estimate = rad_est, se = rad_se, p = rad_p)
  res[[paste0(d, '_radial_nout')]] <- data.frame(direction = d, item = 'RadialMR n_outliers',
    estimate = n_rad_out, se = NA, p = NA)

  # ---- 污染混合模型 ----
  inp <- mr_input(bx = bx, bxse = bxse, by = by, byse = byse)
  cm <- tryCatch(mr_conmix(inp), error = function(e) {
    message(d, ' conmix: ', conditionMessage(e)); NULL })
  if (!is.null(cm)) {
    # MRConMix 槽位：Estimate, CILower, CIUpper, Pvalue
    est <- cm@Estimate
    se <- (cm@CIUpper - cm@CILower) / (2 * 1.96)
    res[[paste0(d, '_conmix')]] <- data.frame(direction = d, item = 'Contamination mixture',
      estimate = est, se = se, p = cm@Pvalue)
  }
}

out <- do.call(rbind, res)
out$estimate <- round(out$estimate, 4); out$se <- round(out$se, 4)
out$p <- suppressWarnings(signif(as.numeric(out$p), 3))
write.csv(out, 'extended_sensitivity.csv', row.names = FALSE)
print(out, digits = 4)
