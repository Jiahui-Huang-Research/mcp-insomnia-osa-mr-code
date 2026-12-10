Sys.setlocale('LC_CTYPE','English_United States.utf8')
args<-commandArgs(TRUE);base<-args[1]
if (!requireNamespace('rootSolve',quietly=TRUE)) stop('Install rootSolve 1.8.2.4 before running this script.')
env<-new.env(parent=globalenv());env$multiroot<-rootSolve::multiroot
src<-file.path(base,'raps_source','mr.raps-master')
for(f in c('loss.R','core.R','shrinkage.R')) sys.source(file.path(src,'R',f),envir=env)
stopifnot(read.dcf(file.path(src,'DESCRIPTION'))[1,'Version']=='0.4.3')
d<-read.csv(file.path(base,'current_harmonised.csv'),stringsAsFactors=FALSE)
results<-list();objs<-list()
for(k in unique(d$direction)) {
 h<-d[d$direction==k,];set.seed(20261112)
 fit<-env$mr.raps.shrinkage(h$beta_x,h$beta_y_h,h$se_x,h$se_y,over.dispersion=TRUE,loss.function='huber',shrinkage=FALSE,diagnostics=FALSE)
 objs[[k]]<-fit
 results[[k]]<-data.frame(direction=k,n_iv=nrow(h),method='MR-RAPS',beta=fit$beta.hat,se=fit$beta.se,statistic=fit$beta.hat/fit$beta.se,p=2*pnorm(-abs(fit$beta.hat/fit$beta.se)),ci_low=fit$beta.hat-qnorm(.975)*fit$beta.se,ci_high=fit$beta.hat+qnorm(.975)*fit$beta.se)
 print(results[[k]])
}
write.csv(do.call(rbind,results),file.path(base,'verified','raps_verified.csv'),row.names=FALSE)
saveRDS(objs,file.path(base,'verified','raps_method_objects.rds'))
writeLines(c('mr.raps source version 0.4.3; upstream R/loss.R, R/core.R and R/shrinkage.R sourced without edits; package not fully installed.',paste('rootSolve',packageVersion('rootSolve')),'over.dispersion TRUE; loss.function huber; shrinkage FALSE; diagnostics FALSE; se.method sandwich; seed 20261112'),file.path(base,'verified','raps_execution_note.txt'))
