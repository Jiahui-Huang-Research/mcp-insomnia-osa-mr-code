options(stringsAsFactors=FALSE)
root <- normalizePath(getwd(),winslash="/",mustWork=TRUE)
.libPaths(c(file.path(root,"材料方法","environment","R_library"),.libPaths()))
suppressPackageStartupMessages({library(grid); library(svglite)})
reg <- read.delim(file.path(root,"材料方法","figure_art_direction","figure_registry.tsv"),check.names=FALSE)
out <- file.path(root,"材料方法","figure_art_direction","thumbnails")
dir.create(out,recursive=TRUE,showWarnings=FALSE)

draw_option <- function(x0,title,selected=FALSE,variant=1) {
  grid.rect(x=unit(x0,"npc"),y=.47,width=.29,height=.72,
            gp=gpar(fill=if(selected)"#F7F3E8" else "#F5F6F7",col=if(selected)"#B77A2B" else "#9AA5AA",lwd=if(selected)2 else 1))
  grid.text(title,x=unit(x0,"npc"),y=.88,gp=gpar(fontfamily="Arial",fontface="bold",fontsize=8))
  if(variant==1) {
    grid.rect(x=unit(x0,"npc"),y=.56,width=.22,height=.34,gp=gpar(fill="#D8E8E6",col="#56666D"))
    grid.lines(x=unit(c(x0-.09,x0+.09),"npc"),y=unit(c(.35,.35),"npc"),gp=gpar(col="#56666D",lwd=1))
  } else if(variant==2) {
    grid.rect(x=unit(x0,"npc"),y=.66,width=.22,height=.16,gp=gpar(fill="#D8E8E6",col="#56666D"))
    grid.lines(x=unit(c(x0-.09,x0+.09),"npc"),y=unit(c(.48,.48),"npc"),gp=gpar(col="#31596C",lwd=2))
    grid.points(x=unit(x0,"npc"),y=unit(.48,"npc"),pch=21,size=unit(2.2,"mm"),gp=gpar(fill="#7AA6A1",col="#23424E"))
    grid.text("claim first",x=unit(x0,"npc"),y=.30,gp=gpar(fontfamily="Arial",fontsize=6.5,col="#4D5A61"))
  } else {
    for(j in 0:3) grid.rect(x=unit(x0+(-.055+.037*j),"npc"),y=unit(.58-.06*(j%%2),"npc"),width=.032,height=.34,gp=gpar(fill="#E5ECEE",col="#7B898F"))
    grid.text("dense panels",x=unit(x0,"npc"),y=.30,gp=gpar(fontfamily="Arial",fontsize=6.5,col="#4D5A61"))
  }
  if(selected) grid.text("SELECTED",x=unit(x0,"npc"),y=.12,gp=gpar(fontfamily="Arial",fontface="bold",fontsize=7,col="#9A641E"))
}

for(i in seq_len(nrow(reg))) {
  path <- file.path(out,paste0(reg$figure_id[i],"_three_compositions.svg"))
  svglite(path,width=7.1,height=2.4,bg="white",system_fonts=list(sans="Arial"))
  grid.newpage()
  grid.text(paste0(reg$figure_id[i]," — ",reg$figure_title[i]),x=.03,y=.97,just=c("left","top"),gp=gpar(fontfamily="Arial",fontface="bold",fontsize=9))
  draw_option(.17,"Minimal",FALSE,1)
  draw_option(.50,"Claim-emphasis",TRUE,2)
  draw_option(.83,"Closest-reference",FALSE,3)
  dev.off()
}
cat(sprintf("Generated %d three-composition thumbnail sheets\n",nrow(reg)))
