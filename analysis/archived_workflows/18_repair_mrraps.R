options(stringsAsFactors = FALSE)
root <- normalizePath(getwd(), winslash = "/", mustWork = TRUE)
.libPaths(c(file.path(root, "材料方法", "environment", "R_library"), .libPaths()))
suppressPackageStartupMessages(library(data.table))
inp <- file.path(root, "原始数据", "07_mr", "primary_mr_harmonized_snps_v2_checked.tsv")
outdir <- file.path(root, "原始数据", "08_sensitivity")
d <- fread(inp)
resfile <- file.path(outdir, "mr_full_sensitivity_checked.tsv")
failfile <- file.path(outdir, "sensitivity_failure_log.tsv")
res <- fread(resfile)
fail <- if (file.exists(failfile) && file.info(failfile)$size > 0) fread(failfile) else data.table()
res <- res[method != "MR-RAPS"]
if (nrow(fail)) fail <- fail[method != "MR-RAPS"]
groups <- unique(d[, .(exposure, outcome, pair=ifelse(
  exposure=="MCP_Johnston2019" & outcome=="Neale_insomnia_proxy", "MCP -> Neale insomnia proxy",
  ifelse(exposure=="Jansen_insomnia_liability", "Jansen insomnia liability -> MCP",
  ifelse(outcome=="FinnGen_R11_OSA", "MCP -> FinnGen R11 OSA", "FinnGen R11 OSA -> MCP"))))])
add <- list(); bad <- list()
for (i in seq_len(nrow(groups))) {
  x <- d[exposure == groups$exposure[i] & outcome == groups$outcome[i]]
  z <- data.frame(beta.exposure=x$beta_exposure, beta.outcome=x$beta_outcome,
                  se.exposure=x$se_exposure, se.outcome=x$se_outcome)
  ans <- tryCatch(mr.raps::mr.raps(z, diagnostics=FALSE, over.dispersion=TRUE,
                                  loss.function="huber"), error=identity)
  if (inherits(ans, "error")) {
    bad[[length(bad)+1L]] <- data.table(exposure=groups$exposure[i], outcome=groups$outcome[i],
      method="MR-RAPS", status="Not estimable", message=conditionMessage(ans), datetime=as.character(Sys.time()))
  } else {
    add[[length(add)+1L]] <- data.table(exposure=groups$exposure[i], outcome=groups$outcome[i],
      pair=groups$pair[i], method="MR-RAPS", nsnp=nrow(x), beta=ans$beta.hat, se=ans$beta.se,
      pvalue=2*pnorm(-abs(ans$beta.hat/ans$beta.se)), status="Complete")
  }
}
if (length(add)) res <- rbind(res, rbindlist(add, fill=TRUE), fill=TRUE)
fwrite(res, resfile, sep="\t")
if (length(bad)) fail <- rbind(fail, rbindlist(bad, fill=TRUE), fill=TRUE)
fwrite(fail, failfile, sep="\t")
cat(sprintf("MR-RAPS complete=%d failed=%d\n", length(add), length(bad)))
