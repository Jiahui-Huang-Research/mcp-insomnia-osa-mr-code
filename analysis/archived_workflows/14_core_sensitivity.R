options(stringsAsFactors = FALSE)
root <- normalizePath(file.path(getwd()), winslash = "/", mustWork = TRUE)
lib <- file.path(root, "材料方法", "environment", "R_library")
.libPaths(c(lib, .libPaths()))
suppressPackageStartupMessages(library(data.table))
set.seed(20260823)

input <- file.path(root, "原始数据", "07_mr", "primary_mr_harmonized_snps_v2_checked.tsv")
primary_file <- file.path(root, "原始数据", "07_mr", "primary_mr_results_v2_checked.tsv")
out <- file.path(root, "原始数据", "08_sensitivity")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
dat <- fread(input)
primary <- fread(primary_file)

pair_label <- function(e, o) {
  if (e == "MCP_Johnston2019" && o == "Neale_insomnia_proxy") return("MCP -> Neale insomnia proxy")
  if (e == "Jansen_insomnia_liability" && o == "MCP_Johnston2019") return("Jansen insomnia liability -> MCP")
  if (e == "MCP_Johnston2019" && o == "FinnGen_R11_OSA") return("MCP -> FinnGen R11 OSA")
  if (e == "FinnGen_R11_OSA" && o == "MCP_Johnston2019") return("FinnGen R11 OSA -> MCP")
  paste(e, o, sep = " -> ")
}

ivw_re <- function(d) {
  w <- 1 / d$se_outcome^2
  b <- sum(w * d$beta_exposure * d$beta_outcome) / sum(w * d$beta_exposure^2)
  q <- sum(w * (d$beta_outcome - b * d$beta_exposure)^2)
  phi <- max(1, q / max(1, nrow(d) - 1))
  se <- sqrt(phi / sum(w * d$beta_exposure^2))
  c(beta = b, se = se, pvalue = 2 * pnorm(-abs(b / se)), Q = q,
    Q_pvalue = pchisq(q, max(1, nrow(d) - 1), lower.tail = FALSE))
}

groups <- unique(dat[, .(exposure, outcome)])
methods <- list(); single <- list(); loo <- list(); presso_summary <- list(); radial_summary <- list()
presso_out <- list(); radial_out <- list(); corrected <- list(); failures <- list()

add_failure <- function(e, o, method, status, message) {
  failures[[length(failures) + 1L]] <<- data.table(exposure=e, outcome=o, method=method,
    status=status, message=as.character(message), datetime=as.character(Sys.time()))
}

for (i in seq_len(nrow(groups))) {
  e <- groups$exposure[i]; o <- groups$outcome[i]
  d <- dat[exposure == e & outcome == o]
  pair <- pair_label(e, o)

  for (j in seq_len(nrow(d))) {
    ratio <- d$beta_outcome[j] / d$beta_exposure[j]
    ratio_se <- abs(d$se_outcome[j] / d$beta_exposure[j])
    single[[length(single)+1L]] <- data.table(exposure=e, outcome=o, pair=pair,
      rsid=d$rsid[j], beta=ratio, se=ratio_se,
      ci_lower=ratio-1.96*ratio_se, ci_upper=ratio+1.96*ratio_se,
      pvalue=2*pnorm(-abs(ratio/ratio_se)), precision=1/ratio_se)
    if (nrow(d) > 2) {
      x <- ivw_re(d[-j])
      loo[[length(loo)+1L]] <- data.table(exposure=e, outcome=o, pair=pair,
        omitted_rsid=d$rsid[j], nsnp=nrow(d)-1L, beta=x["beta"], se=x["se"],
        ci_lower=x["beta"]-1.96*x["se"], ci_upper=x["beta"]+1.96*x["se"], pvalue=x["pvalue"])
    }
  }

  if (requireNamespace("mr.raps", quietly=TRUE)) {
    raps_data <- data.frame(beta.exposure=d$beta_exposure, beta.outcome=d$beta_outcome,
      se.exposure=d$se_exposure, se.outcome=d$se_outcome)
    ans <- tryCatch(mr.raps::mr.raps(raps_data, diagnostics=FALSE,
      over.dispersion=TRUE, loss.function="huber"), error=identity)
    if (inherits(ans, "error")) add_failure(e,o,"MR-RAPS","Not estimable",conditionMessage(ans)) else
      methods[[length(methods)+1L]] <- data.table(exposure=e,outcome=o,pair=pair,method="MR-RAPS",
        nsnp=nrow(d),beta=ans$beta.hat,se=ans$beta.se,
        pvalue=2*pnorm(-abs(ans$beta.hat/ans$beta.se)),status="Complete")
  } else add_failure(e,o,"MR-RAPS","Not executed","mr.raps package unavailable in project library")

  if (requireNamespace("MendelianRandomization", quietly=TRUE)) {
    ans <- tryCatch({
      inp <- MendelianRandomization::mr_input(bx=d$beta_exposure, bxse=d$se_exposure,
        by=d$beta_outcome, byse=d$se_outcome, snps=d$rsid)
      MendelianRandomization::mr_conmix(inp, psi=0, CIMin=-5, CIMax=5, CIStep=0.005)
    }, error=identity)
    if (inherits(ans, "error")) add_failure(e,o,"Contamination mixture","Not estimable",conditionMessage(ans)) else {
      slots <- slotNames(ans); b <- if("Estimate" %in% slots) as.numeric(slot(ans,"Estimate")) else NA_real_
      se <- if("StdError" %in% slots) as.numeric(slot(ans,"StdError")) else if(all(c("CILower","CIUpper") %in% slots))
        (as.numeric(slot(ans,"CIUpper"))-as.numeric(slot(ans,"CILower")))/(2*qnorm(.975)) else NA_real_
      p <- if("Pvalue" %in% slots) as.numeric(slot(ans,"Pvalue")) else if(is.finite(b)&&is.finite(se)&&se>0) 2*pnorm(-abs(b/se)) else NA_real_
      methods[[length(methods)+1L]] <- data.table(exposure=e,outcome=o,pair=pair,method="Contamination mixture",
        nsnp=nrow(d),beta=b,se=se,pvalue=p,status="Complete")
    }
  } else add_failure(e,o,"Contamination mixture","Not executed","MendelianRandomization package unavailable")

  if (requireNamespace("MRPRESSO", quietly=TRUE) && nrow(d) >= 4) {
    ans <- tryCatch(MRPRESSO::mr_presso(BetaOutcome="beta_outcome", BetaExposure="beta_exposure",
      SdOutcome="se_outcome", SdExposure="se_exposure", data=as.data.frame(d), OUTLIERtest=TRUE,
      DISTORTIONtest=TRUE, SignifThreshold=.05, NbDistribution=2000, seed=20260823+i), error=identity)
    if (inherits(ans,"error")) add_failure(e,o,"MR-PRESSO","Not estimable",conditionMessage(ans)) else {
      gt <- ans$`MR-PRESSO results`$`Global Test`; ot <- ans$`MR-PRESSO results`$`Outlier Test`
      ids <- character()
      if(!is.null(ot) && nrow(as.data.frame(ot))>0) {
        od <- as.data.frame(ot); pc <- intersect(names(od),c("Pvalue","P-value","P.value"))
        if(length(pc)) { pv <- suppressWarnings(as.numeric(gsub("^[<>]=?","",as.character(od[[pc[1]]])))); ix <- which(is.finite(pv)&pv<.05)
          ri <- suppressWarnings(as.integer(rownames(od)[ix])); ri <- ri[is.finite(ri)&ri>=1&ri<=nrow(d)]; ids <- d$rsid[ri] }
      }
      if(length(ids)) presso_out[[length(presso_out)+1L]] <- data.table(exposure=e,outcome=o,rsid=ids,source="MR-PRESSO")
      gp <- suppressWarnings(as.numeric(gsub("^[<>]=?","",as.character(gt$Pvalue[1]))))
      presso_summary[[length(presso_summary)+1L]] <- data.table(exposure=e,outcome=o,pair=pair,
        global_RSSobs=suppressWarnings(as.numeric(gt$RSSobs[1])),global_pvalue=gp,outlier_count=length(ids),status="Complete")
    }
  } else add_failure(e,o,"MR-PRESSO",if(nrow(d)<4) "Not estimable" else "Not executed",
    if(nrow(d)<4) "fewer than 4 harmonized instruments" else "MRPRESSO package unavailable")

  if (requireNamespace("RadialMR", quietly=TRUE) && nrow(d)>=3) {
    ans <- tryCatch({ri <- RadialMR::format_radial(d$beta_exposure,d$beta_outcome,d$se_exposure,d$se_outcome,d$rsid)
      RadialMR::ivw_radial(ri,alpha=.05,weights=3,tol=1e-4,summary=FALSE)}, error=identity)
    if(inherits(ans,"error")) add_failure(e,o,"Radial MR","Not estimable",conditionMessage(ans)) else {
      od <- tryCatch(as.data.table(ans$outliers),error=function(x)data.table()); ids <- character()
      if(nrow(od)) {sc <- intersect(names(od),c("SNP","RSID","rsid")); if(length(sc)) ids <- as.character(od[[sc[1]]])}
      if(length(ids)) radial_out[[length(radial_out)+1L]] <- data.table(exposure=e,outcome=o,rsid=ids,source="RadialMR")
      radial_summary[[length(radial_summary)+1L]] <- data.table(exposure=e,outcome=o,pair=pair,outlier_count=length(ids),status="Complete")
    }
  } else add_failure(e,o,"Radial MR",if(nrow(d)<3) "Not estimable" else "Not executed",
    if(nrow(d)<3) "fewer than 3 harmonized instruments" else "RadialMR package unavailable")
}

presso_out_dt <- if(length(presso_out)) rbindlist(presso_out,fill=TRUE) else data.table(exposure=character(),outcome=character(),rsid=character(),source=character())
radial_out_dt <- if(length(radial_out)) rbindlist(radial_out,fill=TRUE) else data.table(exposure=character(),outcome=character(),rsid=character(),source=character())
for(i in seq_len(nrow(groups))) {
  e <- groups$exposure[i]; o <- groups$outcome[i]; d <- dat[exposure==e & outcome==o]
  pids <- unique(presso_out_dt[exposure==e & outcome==o,rsid]); rids <- unique(radial_out_dt[exposure==e & outcome==o,rsid])
  sets <- list(original=character(), `PRESSO-only`=pids, `Radial-only`=rids, combined=union(pids,rids))
  for(nm in names(sets)) { dr <- d[!rsid %in% sets[[nm]]]; x <- if(nrow(dr)>=2) ivw_re(dr) else rep(NA_real_,5)
    corrected[[length(corrected)+1L]] <- data.table(exposure=e,outcome=o,pair=pair_label(e,o),analysis=nm,
      original_nsnp=nrow(d),removed_nsnp=length(sets[[nm]]),removed_rsids=paste(sets[[nm]],collapse=";"),
      retained_nsnp=nrow(dr),beta=x["beta"],se=x["se"],pvalue=x["pvalue"],status=if(nrow(dr)>=2)"Estimable" else "Not estimable") }
}

primary[, pair := mapply(pair_label, exposure, outcome)]
primary[, status := "Complete"]
extra <- if(length(methods)) rbindlist(methods,fill=TRUE) else data.table()
fwrite(rbind(primary,extra,fill=TRUE),file.path(out,"mr_full_sensitivity_checked.tsv"),sep="\t")
fwrite(rbindlist(single,fill=TRUE),file.path(out,"single_snp_checked.tsv"),sep="\t")
fwrite(rbindlist(loo,fill=TRUE),file.path(out,"leave_one_out_checked.tsv"),sep="\t")
fwrite(presso_out_dt,file.path(out,"mr_presso_outliers_checked.tsv"),sep="\t")
fwrite(radial_out_dt,file.path(out,"radial_mr_outliers_checked.tsv"),sep="\t")
fwrite(if(length(presso_summary))rbindlist(presso_summary,fill=TRUE) else data.table(),file.path(out,"mr_presso_global_checked.tsv"),sep="\t")
fwrite(if(length(radial_summary))rbindlist(radial_summary,fill=TRUE) else data.table(),file.path(out,"radial_mr_results_checked.tsv"),sep="\t")
fwrite(rbindlist(corrected,fill=TRUE),file.path(out,"outlier_corrected_mr_checked.tsv"),sep="\t")
fwrite(if(length(failures))rbindlist(failures,fill=TRUE) else data.table(),file.path(out,"sensitivity_failure_log.tsv"),sep="\t")
writeLines(capture.output(sessionInfo()),file.path(out,"R_sessionInfo_core_sensitivity.txt"))
