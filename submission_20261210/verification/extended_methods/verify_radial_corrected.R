Sys.setlocale('LC_CTYPE','English_United States.utf8')
args<-commandArgs(TRUE);b<-args[1]
source(file.path(b,'RadialMR_1.2.4_functions.R'))
version<-read.dcf(file.path(b,'RadialMR_official_DESCRIPTION'))[1,'Version'];stopifnot(version=='1.2.5')
env<-new.env(parent=globalenv());sys.source(file.path(b,'RadialMR_official_ivw_radial.R'),envir=env)
x<-read.csv(file.path(b,'current_harmonised.csv'),stringsAsFactors=FALSE)
a<-readRDS(file.path(b,'harmonized_data.rds'))
results<-list();checks<-list()
for(k in names(a)) {
 ids<-paste0('rs',a[[k]]$rs);h<-x[x$direction==k,];h<-h[match(ids,h$rs),]
 stopifnot(all(!is.na(h$rs)))
 set.seed(42);r<-env$ivw_radial(format_radial(h$beta_x,h$beta_y_h,h$se_x,h$se_y,h$rs),alpha=.05,weights=3,tol=.0001,summary=FALSE)
 old<-readRDS(file.path(b,'verified',paste0('radial_',k,'.rds')))
 stopifnot(max(abs(r$coef[1,1:3]-old$coef[1,1:3]))<1e-10,identical(as.character(r$data$Outliers),as.character(old$data$Outliers)))
 beta<-r$coef[1,1];se<-r$coef[1,2];df<-nrow(h)-1;p<-2*pt(-abs(beta/se),df)
 stopifnot(abs(p-r$coef[1,4])<1e-12)
 saveRDS(r,file.path(b,'verified',paste0('radial_corrected_',k,'.rds')))
 results[[k]]<-data.frame(direction=k,n_iv=nrow(h),stage='All instruments before outlier removal',beta=beta,se=se,statistic=beta/se,p=p,df=df,ci_low=beta-qt(.975,df)*se,ci_high=beta+qt(.975,df)*se,n_outliers=sum(r$data$Outliers=='Outlier'))
 checks[[k]]<-data.frame(direction=k,archived_p=read.csv(file.path(b,'archived_sources','s9_radial_summary.csv'))$radial_p[match(k,read.csv(file.path(b,'archived_sources','s9_radial_summary.csv'))$direction)],p_t=p,p_legacy_normal=old$coef[1,4],beta_difference=beta-old$coef[1,1],se_difference=se-old$coef[1,2],outlier_set_identical=TRUE)
}
write.csv(do.call(rbind,results),file.path(b,'verified','radial_t_verified.csv'),row.names=FALSE)
write.csv(do.call(rbind,checks),file.path(b,'verified','radial_version_check.csv'),row.names=FALSE)
