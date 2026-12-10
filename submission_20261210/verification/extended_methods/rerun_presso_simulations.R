# Optional fresh Monte Carlo replay. This script was supplied, not executed in the audit.
args<-commandArgs(TRUE);b<-args[1]
source(file.path(b,'MRPRESSO_1.0_function.R'))
hd<-readRDS(file.path(b,'harmonized_data.rds'))
out<-file.path(b,'presso_simulations_rerun');dir.create(out,showWarnings=FALSE)
for(k in names(hd)){
 h<-hd[[k]];n<-nrow(h);N<-max(2000,ceiling(n/.05)+2000)
 d<-data.frame(by=h$by,bx=h$beta_x,sy=h$se_y,sx=h$se_x)
 fit<-mr_presso(BetaOutcome='by',BetaExposure='bx',SdOutcome='sy',SdExposure='sx',data=d,OUTLIERtest=TRUE,DISTORTIONtest=TRUE,NbDistribution=N,SignifThreshold=.05,seed=42)
 saveRDS(fit,file.path(out,paste0('presso_full_',k,'.rds')))
 cat(k,'completed; simulations',N,'\n')
}
