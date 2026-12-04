# Independent-cohort, single-causal-signal coloc.abf for 44 MCP-led regions.
# Usage: Rscript script.R matched.csv coverage.csv output_dir r_library
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==4)
.libPaths(c(args[4], .libPaths()))
suppressPackageStartupMessages(library(coloc))
input <- read.csv(args[1], stringsAsFactors=FALSE, check.names=FALSE, fileEncoding="UTF-8-BOM")
coverage <- read.csv(args[2], stringsAsFactors=FALSE, check.names=FALSE, fileEncoding="UTF-8-BOM")
dir.create(args[3], recursive=TRUE, showWarnings=FALSE)

selected <- coverage$lead_id[coverage$lift_status=="mapped" & coverage$matched_quality_pass>100]
stopifnot(length(selected)==44)
summary_rows <- list()
prior_rows <- list()
snp_rows <- list()
for (lead in selected) {
  in_region <- vapply(strsplit(input$regions, ";", fixed=TRUE),
                      function(ids) lead %in% ids, logical(1))
  a <- input[in_region, ]
  h <- a[tolower(as.character(a$quality_pass))=="true", ]
  initial_snps <- paste(h$chr38,h$pos38,pmin(h$mcp_a1_38,h$mcp_a0_38),
                        pmax(h$mcp_a1_38,h$mcp_a0_38),sep=":")
  duplicate_lifted_snp <- duplicated(initial_snps) | duplicated(initial_snps,fromLast=TRUE)
  n_excluded_duplicate_lifted_snp <- sum(duplicate_lifted_snp)
  h <- h[!duplicate_lifted_snp, ]
  stopifnot(nrow(h)>100, all(h$chr38==h$chr38[1]),
            all(is.finite(h$mcp_beta)), all(is.finite(h$finngen_beta_aligned_to_mcp_a1)),
            all(h$mcp_se>0), all(h$finngen_se>0),
            all(h$mcp_af>0 & h$mcp_af<1),
            all(h$finngen_af_alt>0 & h$finngen_af_alt<1))
  snps <- paste(h$chr38,h$pos38,pmin(h$mcp_a1_38,h$mcp_a0_38),
                pmax(h$mcp_a1_38,h$mcp_a0_38),sep=":")
  stopifnot(!anyDuplicated(snps))
  d1 <- list(beta=h$mcp_beta, varbeta=h$mcp_se^2, snp=snps,
             position=h$pos38, type="quant", N=387649,
             MAF=pmin(h$mcp_af,1-h$mcp_af))
  d2 <- list(beta=h$finngen_beta_aligned_to_mcp_a1,
             varbeta=h$finngen_se^2, snp=snps,
             position=h$pos38, type="cc", N=5763+445483,
             s=5763/(5763+445483),
             MAF=pmin(h$finngen_af_alt,1-h$finngen_af_alt))
  sd_mcp <- suppressWarnings(coloc:::sdY.est(d1$varbeta,d1$MAF,d1$N))
  stopifnot(is.finite(sd_mcp),sd_mcp>0)
  d1$sdY <- sd_mcp
  suppressWarnings(coloc::check_dataset(d1, warn.minp=5e-8))
  suppressWarnings(coloc::check_dataset(d2, warn.minp=5e-8))
  results_by_prior <- list()
  for (prior in c(1e-6,1e-5,1e-4)) {
    invisible(capture.output(results_by_prior[[as.character(prior)]] <-
       suppressWarnings(coloc::coloc.abf(d1,d2,p1=1e-4,p2=1e-4,p12=prior))))
    result <- results_by_prior[[as.character(prior)]]
    prior_rows[[length(prior_rows)+1]] <- data.frame(
      lead_id=lead, n_used=nrow(h), p1=1e-4,p2=1e-4,p12=prior,
      PP_H0=unname(result$summary["PP.H0.abf"]),
      PP_H1=unname(result$summary["PP.H1.abf"]),
      PP_H2=unname(result$summary["PP.H2.abf"]),
      PP_H3=unname(result$summary["PP.H3.abf"]),
      PP_H4=unname(result$summary["PP.H4.abf"]),row.names=NULL)
  }
  result <- results_by_prior[[as.character(1e-5)]]
  pp <- unname(result$summary[paste0("PP.H",0:4,".abf")])
  top <- result$results[which.max(result$results$SNP.PP.H4), ]
  summary_rows[[length(summary_rows)+1]] <- data.frame(
    lead_id=lead, chr38=h$chr38[1], n_region=nrow(a), n_used=nrow(h),
    n_excluded_duplicate_lifted_snp=n_excluded_duplicate_lifted_snp,
    mcp_min_p_matched_quality=min(h$mcp_p),
    finngen_min_p_matched_quality=min(h$finngen_p),
    both_traits_p_lt_5e8=(min(h$mcp_p)<5e-8 && min(h$finngen_p)<5e-8),
    n_low_info=sum(a$mcp_info<0.8), n_af_difference_gt_0_2=sum(a$af_difference>0.2),
    sdY_mcp_estimated=sd_mcp, finngen_cases=5763,
    finngen_controls=445483, PP_H0=pp[1],PP_H1=pp[2],PP_H2=pp[3],
    PP_H3=pp[4],PP_H4=pp[5],H4_over_H3=pp[5]/pp[4],
    top_joint_snp=top$snp,top_joint_snp_pp_h4=top$SNP.PP.H4,
    p1=1e-4,p2=1e-4,p12=1e-5,
    model="coloc.abf_single_causal_signal",row.names=NULL)
  z <- result$results[,c("snp","SNP.PP.H4")]
  z$lead_id <- lead
  snp_rows[[length(snp_rows)+1]] <- z
}
write.csv(do.call(rbind,summary_rows),file.path(args[3],"mcp_to_finngen_insomnia_all44_coloc_abf.csv"),row.names=FALSE)
write.csv(do.call(rbind,prior_rows),file.path(args[3],"mcp_to_finngen_insomnia_all44_prior_sensitivity.csv"),row.names=FALSE)
write.csv(do.call(rbind,snp_rows),file.path(args[3],"mcp_to_finngen_insomnia_all44_snp_posteriors.csv"),row.names=FALSE)
cat("coloc version",as.character(packageVersion("coloc")),"\n")
print(do.call(rbind,summary_rows)[,c("lead_id","n_used","sdY_mcp_estimated","PP_H3","PP_H4")])


