Sys.setlocale('LC_CTYPE','English_United States.utf8')
args<-commandArgs(TRUE);base<-args[1]
library(MendelianRandomization);source(file.path(base,'RadialMR_1.2.4_functions.R'))
v<-file.path(base,'verified');dir.create(v,showWarnings=FALSE)
h<-read.csv(file.path(base,'current_harmonised.csv'),stringsAsFactors=FALSE)
arch<-readRDS(file.path(base,'harmonized_data.rds'))
sink(file.path(v,'mr_conmix_native_source.txt'));print(getMethod('mr_conmix','MRInput'));sink()
parse_p<-function(x) {
 s<-as.character(x);lim<-grepl('^<',s)
 data.frame(p_raw=s,p_bound=lim,p_numeric=suppressWarnings(as.numeric(sub('^<','',s))))
}
ivw<-function(x,y,s) {
 w<-1/s^2;b<-sum(w*x*y)/sum(w*x^2);Q<-sum(w*(y-b*x)^2);df<-length(x)-1;se<-sqrt(max(1,Q/df)/sum(w*x^2))
 c(beta=b,se=se,p=2*pnorm(-abs(b/se)),lo=b-qnorm(.975)*se,hi=b+qnorm(.975)*se)
}
cm_rows<-list();rad_rows<-list();pr_rows<-list();sets<-list();snps<-list();checks<-list()
for(k in names(arch)) {
 a<-arch[[k]];x<-h[h$direction==k,];j<-match(sub('^rs','',a$rs),sub('^rs','',x$rs));stopifnot(all(!is.na(j)))
 x<-x[j,];stopifnot(max(abs(a$beta_x-x$beta_x))<1e-12,max(abs(a$by-x$beta_y_h))<1e-12)
 bx<-x$beta_x;by<-x$beta_y_h;sx<-x$se_x;sy<-x$se_y;n<-nrow(x);ids<-x$rs
 inp<-mr_input(bx=bx,bxse=sx,by=by,byse=sy,snps=ids)
 cm<-mr_conmix(inp)
 saveRDS(cm,file.path(v,paste0('conmix_',k,'.rds')))
 slot_info<-capture.output(str(cm));writeLines(slot_info,file.path(v,paste0('conmix_',k,'_slots.txt')))
 cm_rows[[k]]<-data.frame(direction=k,n_iv=n,beta=cm@Estimate,ci_low=cm@CILower,ci_high=cm@CIUpper,p=cm@Pvalue,derived_nominal_se=(cm@CIUpper-cm@CILower)/(2*1.96),psi=cm@Psi,cimin=cm@CIMin,cimax=cm@CIMax,cistep=cm@CIStep)
 set.seed(42)
 rr<-ivw_radial(format_radial(bx,by,sx,sy,ids),alpha=.05,weights=3,tol=.0001,summary=FALSE)
 saveRDS(rr,file.path(v,paste0('radial_',k,'.rds')))
 write.csv(rr$data,file.path(v,paste0('radial_per_snp_',k,'.csv')),row.names=FALSE)
 rout<-as.character(rr$data$SNP[rr$data$Outliers=='Outlier']);ridx<-match(rout,ids);stopifnot(all(!is.na(ridx)))
 rad_rows[[k]]<-data.frame(direction=k,n_iv=n,fit_stage='All instruments before outlier removal',model=rownames(rr$coef)[1],beta=rr$coef[1,1],se=rr$coef[1,2],statistic=rr$coef[1,3],p=rr$coef[1,4],n_flagged=length(rout),flagged_rsids=paste(rout,collapse=';'),Q=rr$qstatistic,Q_df=rr$df)
 pr<-readRDS(file.path(base,'archived_sources',paste0('presso_full_',k,'.rds')))
 saveRDS(pr,file.path(v,paste0('presso_native_',k,'.rds')))
 m<-pr$`Main MR results`;result<-pr$`MR-PRESSO results`;gp<-parse_p(result$`Global Test`$Pvalue)
 op<-parse_p(result$`Outlier Test`$Pvalue);op$flagged<-op$p_numeric<.05
 # Package replaces exact zero with an upper bound below the same .05 threshold.
 stopifnot(all(op$p_numeric[op$p_bound]<.05))
 pi<-which(op$flagged);dt<-result$`Distortion Test`;native_pi<-dt$`Outliers Indices`
 stopifnot(is.numeric(native_pi),identical(as.integer(pi),as.integer(native_pi)))
 # Independently verify native PRESSO raw/corrected regression and test statistics.
 same<-function(row,keep){
   fit<-summary(lm(by[keep]~0+bx[keep],weights=1/sy[keep]^2))$coefficients
   c(beta_diff=unname(m$`Causal Estimate`[row]-fit[1,1]),se_diff=unname(m$Sd[row]-fit[1,2]),p_diff=unname(m$`P-value`[row]-fit[1,4]))
 }
 e1<-same(1,seq_len(n));e2<-same(2,setdiff(seq_len(n),pi));stopifnot(max(abs(c(e1,e2)))<1e-10)
 # Independent leave-one-out RSS used by the global test and per-SNP observed residuals.
 sg<-sign(bx);xx<-bx*sg;yy<-by*sg;ww<-1/sy^2
 loo<-(sum(ww*xx*yy)-ww*xx*yy)/(sum(ww*xx^2)-ww*xx^2)
 rss<-sum(ww*(yy-loo*xx)^2)
 obs_snp<-(yy-loo*xx)^2
 rss_diff<-rss-result$`Global Test`$RSSobs
 obs_diff<-max(abs(obs_snp-result$`Outlier Test`$RSSobs))
 stopifnot(abs(rss_diff)<1e-7,obs_diff<1e-10)
 nbd<-max(2000,ceiling(n/.05)+2000)
 pr_rows[[k]]<-data.frame(direction=k,n_iv=n,nb_distribution=nbd,raw_beta=m$`Causal Estimate`[1],raw_se=m$Sd[1],raw_p=m$`P-value`[1],raw_df=n-1,global_rss=result$`Global Test`$RSSobs,global_p_raw=gp$p_raw,global_p_is_upper_bound=gp$p_bound,global_p_numeric=gp$p_numeric,n_outliers=length(pi),retained_n=n-length(pi),corr_beta=m$`Causal Estimate`[2],corr_se=m$Sd[2],corr_p=m$`P-value`[2],corr_df=n-length(pi)-1,corr_ci_low=m$`Causal Estimate`[2]-qt(.975,n-length(pi)-1)*m$Sd[2],corr_ci_high=m$`Causal Estimate`[2]+qt(.975,n-length(pi)-1)*m$Sd[2],distortion_p_raw=as.character(dt$Pvalue),outlier_rsids=paste(ids[pi],collapse=';'))
 snps[[k]]<-data.frame(direction=k,rs=ids,rss_observed=obs_snp,p_raw=op$p_raw,p_is_upper_bound=op$p_bound,p_numeric=op$p_numeric,flagged=op$flagged)
 pout<-ids[pi]
 tmp<-list();exclusions<-list(original=character(0),`PRESSO-only`=pout,`Radial-only`=rout,combined=union(pout,rout))
 for(s in names(exclusions)) {
  rem<-exclusions[[s]];keep<-!ids%in%rem;z<-ivw(bx[keep],by[keep],sy[keep])
  tmp[[s]]<-data.frame(direction=k,analysis=s,removed_n=length(rem),retained_n=sum(keep),removed_rsids=paste(rem,collapse=';'),beta=z['beta'],se=z['se'],p=z['p'],ci_lo=z['lo'],ci_hi=z['hi'])
 }
 sets[[k]]<-do.call(rbind,tmp)
 checks[[k]]<-data.frame(direction=k,raw_beta_diff=e1[1],raw_se_diff=e1[2],raw_p_diff=e1[3],corr_beta_diff=e2[1],corr_se_diff=e2[2],corr_p_diff=e2[3],global_rss_diff=rss_diff,outlier_rss_max_diff=obs_diff)
 cat('Completed',k,'ConMix',cm@Estimate,cm@Pvalue,'PRESSO',length(pi),'Radial',length(rout),'\n')
}
for(spec in list(list('conmix_verified.csv',cm_rows),list('radial_verified.csv',rad_rows),list('presso_verified.csv',pr_rows),list('outlier_removal_ivw_verified.csv',sets),list('presso_per_snp_verified.csv',snps),list('presso_independent_checks.csv',checks)))write.csv(do.call(rbind,spec[[2]]),file.path(v,spec[[1]]),row.names=FALSE)
sink(file.path(v,'sessionInfo.txt'));print(sessionInfo());sink()
