Sys.setlocale('LC_CTYPE','English_United States.utf8')
a<-commandArgs(TRUE);b<-a[1];d<-read.csv(file.path(b,'verified','outlier_removal_ivw_verified.csv'),stringsAsFactors=FALSE)
out<-file.path(b,'figures');dir.create(out,showWarnings=FALSE)
dirs<-c('jansen_to_mcp','mcp_to_neale','mcp_to_osa','osa_to_mcp')
titles<-c('Jansen insomnia -> MCP','MCP -> Neale insomnia proxy','MCP -> OSA','OSA -> MCP')
scales<-c('Pain-site count (beta)','Questionnaire score (beta)','OSA log odds ratio','Pain-site count (beta)')
draw<-function(){
par(mfrow=c(2,2),mar=c(4.2,11.2,3.2,1.5),family='Arial',cex=.85)
for(i in seq_along(dirs)){
 h<-d[d$direction==dirs[i],];h<-h[match(c('original','PRESSO-only','Radial-only','combined'),h$analysis),]
 labs<-paste0(c('All instruments','PRESSO excluded','Radial excluded','Union excluded'),' (n=',h$retained_n,')')
 lim<-range(c(0,h$ci_lo,h$ci_hi));pad<-diff(lim)*.07;ys<-4:1
 plot(h$beta,ys,ylim=c(.5,4.5),xlim=lim+c(-pad,pad),yaxt='n',ylab='',xlab=scales[i],pch=16,col='#235A81',main=paste0(LETTERS[i],'  ',titles[i]),bty='l')
 abline(v=0,lty=2,col='#777777');axis(2,at=ys,labels=labs,las=1,cex.axis=.78)
 segments(h$ci_lo,ys,h$ci_hi,ys,lwd=1.5,col=c('#235A81',rep('#C56A16',3)))
 points(h$beta,ys,pch=16,col=c('#235A81',rep('#C56A16',3)))
}
}
cairo_pdf(file.path(out,'S7_fig.pdf'),width=11,height=6.4,family='Arial');draw();dev.off()
png(file.path(out,'S7_fig.png'),width=2640,height=1536,res=240,type='cairo',bg='white');draw();dev.off()
tiff(file.path(out,'S7_fig.tif'),width=11,height=6.4,units='in',res=600,compression='lzw',type='cairo',bg='white');draw();dev.off()
