if (!requireNamespace('TwoSampleMR',quietly=TRUE) || as.character(packageVersion('TwoSampleMR'))!='0.7.9') stop('Install TwoSampleMR 0.7.9 before running this script.')
Sys.setlocale('LC_CTYPE','English_United States.utf8')
args<-commandArgs(TRUE)
base<-args[1]; dir.create(file.path(base,'verified'),showWarnings=FALSE)
out<-file.path(base,'verified')
d<-read.csv(file.path(base,'current_harmonised.csv'),stringsAsFactors=FALSE)
arch<-readRDS(file.path(base,'archived_sources','harmonized_data.rds'))
sink(file.path(out,'sessionInfo.txt')); print(sessionInfo());sink()
sink(file.path(out,'native_method_source.txt'))
for(f in c('mr_egger_regression','mr_weighted_median','mr_weighted_mode','weighted_median_bootstrap','mr_mode')) {cat('\n',f,'\n');print(get(f,asNamespace('TwoSampleMR')))}
print(MendelianRandomization::mr_median)
sink()
params<-TwoSampleMR::default_parameters();params$nboot<-1000
res<-list();eq<-list();raw<-list();cmp<-list()
for(k in names(arch)) {
 h<-d[d$direction==k,]; a<-arch[[k]]
 j<-match(sub('^rs','',h$rs),sub('^rs','',a$rs))
 eq[[k]]<-data.frame(direction=k,n_current=nrow(h),n_archive=nrow(a),all_ids_match=all(!is.na(j)),max_bx_diff=max(abs(h$beta_x-a$beta_x[j])),max_by_diff=max(abs(h$beta_y_h-a$by[j])),max_sx_diff=max(abs(h$se_x-a$se_x[j])),max_sy_diff=max(abs(h$se_y-a$se_y[j])))
 stopifnot(all(!is.na(j)),nrow(h)==nrow(a),max(abs(h$beta_x-a$beta_x[j]))<1e-12,max(abs(h$beta_y_h-a$by[j]))<1e-12)
 bx<-h$beta_x; by<-h$beta_y_h; sx<-h$se_x; sy<-h$se_y
 eg<-TwoSampleMR::mr_egger_regression(bx,by,sx,sy,params)
 set.seed(20261112); med<-TwoSampleMR::mr_weighted_median(bx,by,sx,sy,params)
 set.seed(20261112); mode<-TwoSampleMR::mr_weighted_mode(bx,by,sx,sy,params)
 unorient<-summary(lm(by~bx,weights=1/sy^2))$coefficients
 inp<-MendelianRandomization::mr_input(bx=bx,bxse=sx,by=by,byse=sy,snps=h$rs)
 set.seed(20261112); mm<-MendelianRandomization::mr_median(inp,iterations=1000)
 raw[[k]]<-list(egger=eg,median=med,mode=mode,mr_median=mm,unoriented_egger=unorient,parameters=params,seed=20261112)
 add<-function(method,b,se,p,df=NA,ci_type='normal Wald') {
  q<-if(is.na(df))qnorm(.975) else qt(.975,df)
  data.frame(direction=k,n_iv=nrow(h),method=method,beta=b,se=se,statistic=b/se,p=p,ci_low=b-q*se,ci_high=b+q*se,df=df,ci_type=ci_type)
 }
 res[[k]]<-rbind(add('MR-Egger',eg$b,eg$se,eg$pval,nrow(h)-2,'t Wald'),add('MR-Egger intercept',eg$b_i,eg$se_i,eg$pval_i,nrow(h)-2,'t Wald'),add('Weighted median',med$b,med$se,med$pval),add('Weighted mode',mode$b,mode$se,mode$pval))
 cmp[[k]]<-data.frame(direction=k,unoriented_slope=unorient[2,1],unoriented_se=unorient[2,2],unoriented_p=unorient[2,4],unoriented_intercept=unorient[1,1],unoriented_intercept_p=unorient[1,4],oriented_slope=eg$b,oriented_intercept=eg$b_i,oriented_p=eg$pval,n_negative_exposure=sum(bx<0),MR_package_median=mm@Estimate)
 cat(k,'n=',nrow(h),'Egger=',eg$b,'median=',med$b,'mode=',mode$b,'\n')
}
write.csv(do.call(rbind,eq),file.path(out,'archive_input_comparison.csv'),row.names=FALSE)
write.csv(do.call(rbind,res),file.path(out,'native_verified_methods.csv'),row.names=FALSE)
write.csv(do.call(rbind,cmp),file.path(out,'orientation_diagnostic.csv'),row.names=FALSE)
saveRDS(raw,file.path(out,'native_method_objects.rds'))
writeLines(c(paste('R',getRversion()),paste('TwoSampleMR',packageVersion('TwoSampleMR')),paste('MendelianRandomization',packageVersion('MendelianRandomization')),paste('bootstrap_n',params$nboot),'seed_per_method_and_direction 20261112'),file.path(out,'versions_and_parameters.txt'))
sink(file.path(out,'sessionInfo.txt')); print(sessionInfo());sink()
