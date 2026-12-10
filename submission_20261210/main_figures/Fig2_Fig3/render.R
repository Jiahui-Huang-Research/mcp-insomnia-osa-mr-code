Sys.setlocale('LC_CTYPE','English_United States.utf8')
args<-commandArgs(TRUE);b<-args[1]
d<-read.csv(file.path(b,'current_harmonised.csv'),stringsAsFactors=FALSE)
r<-read.csv(file.path(b,'verified','unified_methods.csv'),stringsAsFactors=FALSE)
out<-file.path(b,'figures');dir.create(out,showWarnings=FALSE)
dirs<-c('jansen_to_mcp','mcp_to_neale','mcp_to_osa','osa_to_mcp')
titles<-c('Jansen insomnia -> MCP','MCP -> Neale insomnia proxy','MCP -> OSA','OSA -> MCP')
effect_labels<-c('Pain-site count (beta)','Questionnaire score (beta)','OSA log-odds','Pain-site count (beta)')
scatter_y<-c('MCP outcome effect (β ± SE)','Questionnaire outcome effect (β ± SE)','OSA log odds effect (β ± SE)','MCP outcome effect (β ± SE)')
draw_scatter<-function(){
 par(mfrow=c(2,2),mar=c(4.6,5.7,3.5,1.5),oma=c(0,0,1,0),family='Arial',cex=.85,las=1,mgp=c(3.1,.7,0))
 for(i in seq_along(dirs)) {
  h<-d[d$direction==dirs[i],];sg<-ifelse(h$beta_x<0,-1,1)
  x<-abs(h$beta_x);y<-h$beta_y_h*sg
  plot(x,y,xlim=range(c(x-h$se_x,x+h$se_x)),ylim=range(c(y-h$se_y,y+h$se_y)),xlab='Exposure effect (β ± SE)',ylab=scatter_y[i],pch=16,col='#235A81',cex=.6,main=paste0(LETTERS[i],'  ',titles[i],' (n = ',nrow(h),')'),cex.main=.72,bty='l')
  segments(x-h$se_x,y,x+h$se_x,y,col='#9AB6CA',lwd=.5)
  segments(x,y-h$se_y,x,y+h$se_y,col='#9AB6CA',lwd=.5)
  points(x,y,pch=16,col='#235A81',cex=.6)
  est<-r[r$direction==dirs[i],]
  v<-est$beta[est$method=='IVW']; e<-est$beta[est$method=='MR-Egger']; it<-est$beta[est$method=='MR-Egger intercept']
  abline(a=0,b=v,col='#C56A16',lwd=1.8)
  abline(a=it,b=e,col='#318160',lwd=1.8,lty=2)
  legend('topleft',c('IVW','MR-Egger with intercept'),col=c('#C56A16','#318160'),lty=c(1,2),lwd=1.8,bty='n',cex=.7)
 }
}
draw_forest<-function(){
 par(mfrow=c(2,2),mar=c(4.6,8.3,3.5,1.5),oma=c(0,0,1,0),family='Arial',cex=.85)
 methods<-c('IVW','MR-Egger','Weighted median','Weighted mode','MR-RAPS')
 for(i in seq_along(dirs)) {
  h<-r[r$direction==dirs[i]&r$method%in%methods,];h<-h[match(methods,h$method),]
  yy<-5:1; xx<-range(c(0,h$ci_low,h$ci_high));pad<-diff(xx)*.06
  plot(h$beta,yy,xlim=xx+c(-pad,pad),ylim=c(.4,5.6),xlab=effect_labels[i],ylab='',yaxt='n',pch=16,col='#235A81',cex=.9,main=paste0(LETTERS[i],'  ',titles[i],' (n = ',h$n_iv[1],')'),cex.main=.62,bty='l')
  axis(2,at=yy,labels=methods,las=1,cex.axis=.85)
  abline(v=0,lty=2,col='#777777')
  segments(h$ci_low,yy,h$ci_high,yy,col='#235A81',lwd=1.4)
  segments(h$ci_low,yy-.07,h$ci_low,yy+.07,col='#235A81')
  segments(h$ci_high,yy-.07,h$ci_high,yy+.07,col='#235A81')
  points(h$beta,yy,pch=16,col='#235A81')
 }
}

for(spec in list(list(name="Fig2",fun=draw_scatter),list(name="Fig3",fun=draw_forest))) {
 cairo_pdf(file.path(out,paste0(spec$name,".pdf")),width=7.2,height=5.76,family="Arial");spec$fun();dev.off()
 tiff(file.path(out,paste0(spec$name,".tif")),width=7.2,height=5.76,units="in",res=600,compression="lzw",type="cairo",bg="white");spec$fun();dev.off()
 png(file.path(out,paste0(spec$name,".png")),width=7.2,height=5.76,units="in",res=600,type="cairo",bg="white");spec$fun();dev.off()
}
