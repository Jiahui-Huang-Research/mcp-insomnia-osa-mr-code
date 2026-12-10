# Run from this script's directory: Rscript render.R
Sys.setlocale("LC_CTYPE","English_United States.utf8")
script <- sub("^--file=","",grep("^--file=",commandArgs(),value=TRUE)[1])
setwd(dirname(normalizePath(script)))
read <- function(n) read.csv(file.path("inputs",paste0(n,".csv")), stringsAsFactors=FALSE, fileEncoding="UTF-8")
out <- "../01_Supporting_Figures"
qc <- "../05_Quality_Control"
dirs <- c("jansen_to_mcp","mcp_to_neale","mcp_to_osa","osa_to_mcp")
titles <- c("Jansen insomnia → MCP","MCP → Neale insomnia","MCP → OSA","OSA → MCP")
units <- c("Pain-site count","Questionnaire score","OSA log odds","Pain-site count")
traits <- c(MCP_Johnston2019="MCP",Neale_insomnia_proxy="Neale proxy",FinnGen_R11_OSA="OSA")
blue <- "#2F6684"; rust <- "#A4522B"; grey <- "#62747C"
h <- read("harmonised"); loo <- read("loo"); q <- read("heterogeneity")
m <- read("methods"); iv <- subset(read("ivw"),method=="IVW_multiplicative_RE")
iv <- iv[match(dirs,iv$direction),]; q <- q[match(dirs,q$direction),]
stopifnot(all(table(factor(h$direction,levels=dirs))==c(158,43,28,22)),
          all(abs(h$F_approx-(h$beta_x/h$se_x)^2)<1e-8))
canvas <- function(n, rows=1, cols=1, width=9, height=5.6, margins=c(4.0,4.3,2.4,1.0)){
  state$n<-n;state$panels<-list()
  cairo_pdf(file.path(out,sprintf("S%d_fig.pdf",n)),width=width,height=height,
            family="Arial",bg="white",onefile=FALSE)
  par(mfrow=c(rows,cols),mar=margins,mgp=c(2.35,.55,0),tcl=-.22,
      family="Arial",cex=1,cex.axis=.84,cex.lab=.90,las=1,bty="l",
      col.axis="black",col.lab="black",fg="black")
}
state<-new.env()
header <- function(i,title){
  mtext(if(state$n %in% c(12,17))title else paste(LETTERS[i],title,sep="    "),side=3,adj=0,line=.7,font=2,cex=.97)
  u<-par("usr");xx<-grconvertX(u[1:2],"user","inches")*72
  if(par("xlog"))xx<-grconvertX(10^u[1:2],"user","inches")*72
  yy<-grconvertY(u[3:4],"user","inches")*72
  state$panels[[i]]<-list(id=LETTERS[i],bbox_pt=c(xx[1],yy[1],xx[2],yy[2]),
     panel_label_anchor_pt=c(xx[1],yy[2]+.7*par("csi")*72))
  if(state$n %in% c(2,4,5,6,8,9,13,14,16)){
    nc<-if(state$n==14)3 else 2
    for(j in seq_along(state$panels)){
      if(state$n==13 && j==4)next # Descriptive table has no quantitative axis.
      row<-(j-1)%/%nc;col<-(j-1)%%nc
      state$panels[[j]]<-c(state$panels[[j]][c("id","bbox_pt","panel_label_anchor_pt")],
         list(grid_id="axes",row_start=row,row_stop=row+1,col_start=col,col_stop=col+1))
    }
    dims<-dev.size("in")*72
    jsonlite::write_json(list(schema_version=1,backend="R base graphics",figure=list(width_pt=dims[1],height_pt=dims[2]),
      panels=state$panels),file.path(qc,paste0("S",state$n,"_layout.json")),auto_unbox=TRUE,digits=10)
  }
}
grid_y <- function(){abline(h=axTicks(2),col="#E3E8EA",lwd=.6)}
tab <- function(i,title,heads,rows,x,align=rep(0,length(x)),size=.94){
  par(mar=c(1,1,2.4,1)); plot.new();plot.window(c(0,1),c(0,1),xaxs="i",yaxs="i")
  header(i,title); ys <- seq(.82,.11,length.out=nrow(rows))
  if(nrow(rows)==1)ys <- .66
  for(j in seq_along(heads)) text(x[j],.95,heads[j],adj=c(align[j],.5),font=2,cex=size*.90)
  segments(0,.89,1,.89,col=grey)
  for(k in seq_along(ys)){
    for(j in seq_along(x))text(x[j],ys[k],as.character(rows[k,j]),adj=c(align[j],.5),cex=size)
  }
}
forest <- function(b,se,labs,xlab,ci=1.96){
  y<-rev(seq_along(b));low<-b-ci*se;high<-b+ci*se
  plot(NA,xlim=range(c(0,low,high)),ylim=c(.55,max(y)+.45),xlab=xlab,ylab="",yaxt="n")
  abline(v=0,lty=2,col=grey);axis(2,at=y,labels=labs,las=1)
  segments(low,y,high,y,col=blue,lwd=1.8);points(b,y,col=blue,pch=16)
}
niceout <- function(v)unname(traits[v])
num <- function(x)format(x,big.mark=",",scientific=FALSE,trim=TRUE)

# S1. Cohort and file metadata have different denominators.
s<-read("sources"); meta<-read("integrity")
stopifnot(nrow(meta)==70,all(meta$existence_status=="PASS"),
          s$sample_size[s$source_id=="UKB_Neale_field1200"]==360738)
canvas(1,height=6); layout(matrix(c(1,1,2,3),2,2,byrow=TRUE),heights=c(1.6,1))
names_s<-c("MCP (Johnston)","Insomnia (Jansen)","Interleukin-6","TNF-α","C-reactive protein",
           "Insomnia (Neale field 1200)","OSA (FinnGen R11)","Gut microbiome (MiBioGen)","Whole-blood cis-eQTL (eQTLGen)")
role<-c("GWAS cohort","Published meta-analysis","GWAS cohort","GWAS cohort","Published GWAS maximum",
        "Complete questionnaire records","Cases + controls","Curated associations","Significant cis-eQTLs")
full<-ifelse(tolower(s$full_summary_available)=="true","Available","Selected records")
tab(1,"Study populations and available association data",c("Source","Reported N","Meaning of N","Local summary data"),
    data.frame(names_s,ifelse(is.na(s$sample_size),"Not reported",num(s$sample_size)),role,full),c(.02,.38,.53,.80),size=.86)
f<-sort(table(meta$file_format),decreasing=TRUE)
par(mar=c(3,3.8,2.6,.9));barplot(f,col=blue,border=NA,ylab="Files",cex.names=.76);header(2,"Formats of the 70 archived files")
tab(3,"File presence checks",c("File set","Passed / tracked"),
    data.frame(c("LDSC reference","Project sources"),c("49 / 49","21 / 21")),c(.05,.59))
stopifnot(sum(meta$source_class=="LDSC reference")==49);dev.off()

# Four-direction diagnostics: one harmonised SNP per direction and row.
for(n in c(2,4,5,6)){
  canvas(n,2,2,9,6.6)
  for(i in seq_along(dirs)){
    z<-h[h$direction==dirs[i],]; base<-iv$beta[i]; r<-z$beta_y_h/z$beta_x; se<-z$se_y/abs(z$beta_x)
    if(n==2){
      breaks<-pretty(range(c(10,z$F_approx)),n=14)
      hist(z$F_approx,breaks=breaks,main="",col=blue,border="white",xlab="Approximate F statistic",ylab="Instrument count",
           xlim=range(c(8,breaks)));abline(v=10,lty=2,col=rust)
    } else if(n==4){
      zz<-loo[loo$direction==dirs[i],];stopifnot(setequal(z$rs,zz$excluded_snp))
      for(k in seq_len(nrow(zz))){
        keep<-z[z$rs!=zz$excluded_snp[k],];w<-1/keep$se_y^2
        b<-sum(w*keep$beta_x*keep$beta_y_h)/sum(w*keep$beta_x^2)
        Q<-sum(w*(keep$beta_y_h-b*keep$beta_x)^2)
        ss<-sqrt(max(1,Q/(nrow(keep)-1))/sum(w*keep$beta_x^2))
        stopifnot(abs(b-zz$beta[k])<1e-9,abs(ss-zz$se[k])<1e-9)
      }
      x<-seq_len(nrow(zz)); low<-zz$beta-1.96*zz$se;high<-zz$beta+1.96*zz$se
      plot(x,zz$beta,type="n",ylim=range(c(low,high,0)),xlab="Omitted SNP (input order)",ylab=units[i])
      abline(h=0,col=grey);abline(h=base,lty=2,col=rust)
      cols<-ifelse(zz$p>=.05,rust,blue);segments(x,low,x,high,col=adjustcolor(cols,alpha.f=.47),lwd=.7)
      points(x,zz$beta,pch=16,cex=.56,col=cols)
    } else if(n==5){
      plot(se,r,type="n",xlab="Wald ratio standard error",ylab=units[i]);grid_y()
      abline(h=base,col=rust,lty=2);points(se,r,pch=16,cex=.7,col=blue)
    } else {
      plot(r,1/se,type="n",xlab=paste("Wald ratio:",units[i]),ylab="Precision (1 / SE)");grid_y()
      abline(v=base,col=rust,lty=2);points(r,1/se,pch=16,cex=.7,col=blue)
    }
    header(i,paste0(titles[i],"  (",nrow(z)," SNPs)"))
  };dev.off()
}

ad<-read.csv("S8/s12_stratified_removal.csv",fileEncoding="UTF-8",stringsAsFactors=FALSE)
canvas(8,2,2,10.8,6.7,margins=c(4,9,2.4,1));for(i in 1:4){
  v<-ad[ad$direction==dirs[i],]
  # Preserve all four source rows; find the BMI-only and waist/body-fat-only rows explicitly.
  idx<-match(c("original","仅剔除BMI相关位点","仅剔除腰围/体脂相关位点","三类全部剔除"),v$analysis)
  stopifnot(!anyNA(idx));v<-v[idx,];y<-4:1
  plot(NA,xlim=range(c(0,v$ci_lo,v$ci_hi)),ylim=c(.4,4.6),xlab=units[i],ylab="",yaxt="n");abline(v=0,lty=2,col=grey)
  axis(2,y,paste0(c("All instruments","BMI only","Waist / body fat","All matches")," (",v$retained_n,")"),cex.axis=.82)
  segments(v$ci_lo,y,v$ci_hi,y,lwd=1.8,col=blue);points(v$beta,y,pch=16,col=blue);header(i,titles[i])
};dev.off()
l<-read("ldsc"); pair<-c("MCP / Neale","MCP / OSA","Neale / OSA")
canvas(3,width=10,height=6.3);layout(matrix(c(1,1,2,3),2,2,byrow=TRUE),heights=c(1,1.5))
tab(1,"GWAS samples and LDSC input coverage",c("GWAS","Source N","Role in LDSC"),
 data.frame(c("Jansen insomnia","MCP","Neale field 1200","FinnGen R11 OSA"),c("1,331,010","387,649","360,738","451,684"),
 c("Selected associations only; excluded","Genome-wide summary statistics","Genome-wide summary statistics","Genome-wide summary statistics")),c(.03,.37,.54))
par(mar=c(4,9,2.4,1));labs<-as.vector(rbind(niceout(l$trait1),niceout(l$trait2)))
labs<-paste(labs,rep(pair,each=2),sep=" | ")
forest(as.vector(rbind(l$h2_trait1,l$h2_trait2)),as.vector(rbind(l$h2_trait1_se,l$h2_trait2_se)),labs,"Observed-scale SNP heritability",ci=1);header(2,"Heritability by pairwise fit (±1 SE)")
par(mar=c(4,6.8,2.4,1));y<-3:1
plot(NA,xlim=c(0,max(l$rg_se)*1.2),ylim=c(.4,3.9),yaxt="n",xlab="Standard error",ylab="")
axis(2,y,pair);points(l$rg_se,y+.12,pch=16,col=blue);points(l$cross_trait_intercept_se,y-.12,pch=17,col=rust)
legend("topright",c("Genetic correlation","Cross-trait intercept"),col=c(blue,rust),pch=c(16,17),bty="n",cex=.76)
header(3,"Precision of pairwise estimates");dev.off()

a<-read("mrlap");canvas(9,1,2,10,4.35,margins=c(5.1,6,2.4,.8))
for(i in 1:2){
  forest(c(a$observed_effect[i],a$corrected_effect[i]),c(a$observed_effect_se[i],a$corrected_effect_se[i]),
         c("Observed","Corrected"),"Standardized effect (95% CI)")
  header(i,paste0(c("MCP → Neale","Neale → MCP")[i],"  (",a$m_IVs[i]," SNPs)"))
  mtext(sprintf("Difference test P = %.3f     LDSC intercept = %.3f",a$p_difference[i],a$ldsc_cross_trait_intercept[i]),side=1,line=3.2,cex=.78)
};dev.off()

scr<-read("screen");crp<-read("crp");ex<-read("relaxed")
allinfl<-rbind(crp[,c("outcome","pvalue","fdr_bh")],ex[,c("outcome","pvalue","fdr_bh")])
check_bh<-function(d){for(o in unique(d$outcome)){x<-subset(d,outcome==o);stopifnot(max(abs(p.adjust(x$pvalue,"BH")-x$fdr_bh))<1e-10)}}
check_bh(allinfl)
counts<-sapply(scr$inflammation_instrument_counts,function(x)unlist(jsonlite::fromJSON(x)))
canvas(10,width=10,height=5.2);layout(matrix(c(1,2,1,3),2,2,byrow=TRUE))
tab(1,"Eligible exposure instruments",c("Marker","Strict","Exploratory"),
    data.frame(c("IL-6","TNF-α","CRP"),counts[,1],counts[,2]),c(.06,.44,.71))
for(i in 1:2){
 par(mar=c(3.6,3.0,2.3,1.3));z<-crp[crp$outcome==names(traits)[i],]
 forest(z$beta,z$se,"IVW",c("Pain-site count","Questionnaire score")[i])
 header(i+1,paste("CRP →",niceout(names(traits)[i]),"(26 SNPs)"))
};dev.off()

u<-read("immune");cluster<-read("families");check_bh(u);stopifnot(nrow(u)==367,sum(u$fdr_bh<.05)==sum(cluster$candidate_count))
canvas(11,1,2,10,4.3);plot(NA,xlim=c(0,max(table(u$outcome))),ylim=range(c(0,-log10(u$fdr_bh))),xlab="Rank within outcome",ylab="−log10(BH-adjusted P)")
for(i in 1:2){x<-sort(u$fdr_bh[u$outcome==names(traits)[i]]);points(seq_along(x),-log10(x),col=c(blue,rust)[i],pch=c(16,2)[i],cex=.60)}
abline(h=-log10(.05),lty=2,col=grey);legend("topright",c("MCP","Neale proxy"),col=c(blue,rust),pch=c(16,2),bty="n",cex=.80);header(1,"Immune phenotypes by outcome")
tt<-xtabs(candidate_count~cell_family+outcome,cluster)
tab(2,"Candidates with BH-adjusted P < 0.05",c("Cell family","MCP","Neale"),
 data.frame(rownames(tt),tt[,1],tt[,2]),c(.03,.64,.82));dev.off()

f<-read("feasibility");stopifnot(all(f$candidate_instruments==c(0,6,7)),all(f$status=="Not estimable"))
canvas(12,width=9.1,height=4)
tab(1,"Regional colocalization inputs for cytokines and expression targets",
  c("Analysis","Candidate SNPs","Missing requirement","PP.H0–H4"),
  data.frame(c("Strict IL-6 / TNF","Relaxed IL-6 / TNF","Target cis-eQTLs"),f$candidate_instruments,
    c("Eligible locus","Regional data and MAF or variance","Dense cis-eQTLs and compatible MAF"),rep("Not estimable",3)),
  c(.025,.24,.45,.84));dev.off()

t<-read("targets");av<-read("availability");canvas(13,2,2,10,7,margins=c(4,6.3,2.4,1))
for(i in 1:3){
 x<-t[t$outcome==names(traits)[i],];x<-x[order(x$target_gene),]
  forest(x$beta,x$se,x$target_gene,c("Pain-site count","Questionnaire score","OSA log odds")[i]);header(i,paste("Expression proxy →",niceout(names(traits)[i])))
}
tab(4,"Eligibility by prespecified gene group",c("Group","Eligible","Without instrument"),
  data.frame(c("Drug target","Circadian"),c("4 / 5","3 / 5"),c("TNF","PER1, PER2")),c(.03,.42,.62))
stopifnot(sum(av$status=="Estimable")==7,nrow(t)==20,
  !any(t$target_gene=="PER3" & t$outcome=="Neale_insomnia_proxy"));dev.off()
e<-read("eqtl");e<-e[order(e$target_gene),];canvas(14,1,3,12,4.6,margins=c(4,6.25,2.4,.9))
y<-7:1
dot<-function(v,labs,xlab,xlim=range(v),log=""){
  plot(v,y,xlim=xlim,ylim=c(.6,7.4),yaxt="n",ylab="",xlab=xlab,pch=16,col=blue,log=log)
  axis(2,y,labs)
}
dot(e$F,e$target_gene,"F statistic (log scale)",log="x");header(1,"Instrument strength")
forest(e$beta_expression,e$se_expression,e$target_gene,"Effect on expression (95% CI)");header(2,"Expression effects")
dot(e$eaf,e$target_gene,"Effect-allele frequency",c(0,1));text(e$eaf,y,labels=num(e$N),pos=4,cex=.76)
header(3,"Allele frequency and N");dev.off()

g<-read("catalog");cv<-read("coverage");canvas(15,width=12,height=8)
layout(matrix(c(1,2,3,4),2,2,byrow=TRUE));par(mar=c(4,10,2.4,1))
barchart<-function(x,label){
 x<-sort(x);barplot(x,horiz=TRUE,las=1,col=blue,border=NA,names.arg=names(x),xlab=label,cex.names=.78)
}
barchart(table(g$category),"Direction-specific Catalog records");header(1,"Reported trait class")
top<-head(sort(table(g$rs),decreasing=TRUE),15)
groups<-c("Other","Adiposity / metabolic","Study phenotype","Neurobehavioural","Skeletal / body size","Cardiovascular","Immune / inflammatory")
bubbles<-subset(g,rs %in% names(top))
nn<-aggregate(p~rs+category,bubbles,length);mp<-aggregate(p~rs+category,bubbles,min);stopifnot(all(nn$rs==mp$rs),all(nn$category==mp$category))
plot(NA,xlim=c(.5,7.5),ylim=c(.4,15.7),xlab="Trait class (see caption)",ylab="",xaxt="n",yaxt="n")
axis(1,1:7,1:7);axis(2,15:1,names(top),cex.axis=.74)
shade<-cut(-log10(pmax(mp$p,.Machine$double.xmin)),breaks=c(-Inf,10,30,Inf),labels=FALSE)
points(match(nn$category,groups),16-match(nn$rs,names(top)),pch=21,
   cex=.48+.48*log10(1+nn$p),bg=c("#D2E7EF","#77A8BE","#20516A")[shade],col=blue,lwd=.55)
header(2,"Top 15 variants by trait class")
freq<-head(sort(table(g$trait),decreasing=TRUE),6)
wrap<-function(x)paste(strwrap(x,width=38),collapse="\n")
par(mar=c(4,3,2.4,1));tab(3,"Most frequently reported traits",c("Reported trait","Records"),
 data.frame(vapply(names(freq),wrap,""),as.integer(freq)),c(.02,.88),size=.86)
tab(4,"Coverage by direction",c("Direction","With records","No record"),
 data.frame(titles,cv$n_annotated[match(dirs,cv$direction)],cv$n_unannotated[match(dirs,cv$direction)]),c(.02,.53,.80),size=.84)
dev.off()

eg<-m[m$method=="MR-Egger intercept",];eg<-eg[match(dirs,eg$direction),]
stopifnot(max(abs(eg$p-q$Egger_intercept_p))<1e-10)
canvas(16,1,2,10,4.2,margins=c(4,9.5,2.4,1))
for(i in 1:2){
  p<-if(i==1)q$IVW_Q_p else eg$p
  plot(-log10(p),4:1,yaxt="n",xlim=c(0,1.08*max(-log10(c(.05,p)))),ylim=c(.4,4.6),
       xlab="−log10(P)",ylab="",pch=16,col=blue);axis(2,4:1,titles,cex.axis=.75)
  abline(v=-log10(.05),col=rust,lty=2);header(i,c("Cochran’s Q","MR-Egger intercept")[i])
};dev.off()

# Current manuscript Table 5: 44 MCP-led windows per reported endpoint.
co<-lapply(c("coloc_osa","coloc_insomnia"),read)
for(i in 1:2){
 z<-co[[i]]; mx<-sapply(c(1e-5,1e-6),function(p)max(z$PP_H4[z$p12==p]))
 stopifnot(all(round(mx,3)==list(c(.890,.447),c(.246,.032))[[i]]))
}
canvas(17,width=11,height=7.5)
status<-rbind(
 c("MCP / OSA","Dense regions","Performed","44 windows","Prior-sensitive"),
 c("MCP / FinnGen insomnia","Dense regions","Performed","44 windows","Low PP.H4"),
 c("MCP / Neale","Overlapping sample","Outside formal report","Not reported","Not assessed"),
 c("MRlap (MCP ↔ Neale)","Genome-wide","Performed","Both directions","Difference tests P ≥ 0.05"),
 c("Strict IL-6 / TNF MR","No eligible IV","Screened","Not estimable","Not assessed"),
 c("Relaxed IL-6 / TNF MR","Lead variants","Performed","4 estimates","None at FDR < 0.05"),
 c("CRP as exposure","Lead variants","Performed","2 estimates","None at FDR < 0.05"),
 c("Strict cytokine coloc","No eligible locus","Not performed","Not estimable","Not assessed"),
 c("Relaxed cytokine coloc","Partial","Not performed","Not estimable","Not assessed"),
 c("Target cis-eQTL coloc","Partial","Not performed","Not estimable","Not assessed"),
 c("GTEx / Azimuth enrichment","Reference unavailable","Not performed","Not estimated","Not assessed"),
 c("Enrichr pathways","No result rows","No auditable result","Not reported","Not assessed"),
 c("VEP variant annotation","Variant records","Performed","Descriptive","Not applicable"),
 c("Open Targets annotation","No returned records","No auditable result","Not reported","Not assessed"))
tab(1,"Evidence status within the reported analysis scope",c("Analysis","Input status","Execution / reporting","Output","Interpretation"),
    as.data.frame(status),c(.01,.255,.447,.644,.776),size=.83);dev.off()
