project_root <- normalizePath(getwd(), winslash="/", mustWork=TRUE)
.libPaths(c(file.path(project_root,"材料方法","environment","R_library"),.libPaths()))

suppressPackageStartupMessages({
  library(ggplot2)
  library(grid)
})

theme_paper <- function(base_size=8, base_family="Arial") {
  theme_minimal(base_size=base_size,base_family=base_family) %+replace%
    theme(
      text=element_text(color="#17252C",family=base_family),
      plot.title=element_text(face="bold",size=rel(1.12),hjust=0,margin=margin(b=4)),
      plot.subtitle=element_text(size=rel(.92),color="#4D5A61",hjust=0,margin=margin(b=7)),
      plot.caption=element_text(size=rel(.78),color="#5C686E",hjust=0,margin=margin(t=5)),
      strip.text=element_text(face="bold",size=rel(.90),color="#1D3038"),
      strip.background=element_rect(fill="#EFF2F3",color=NA),
      axis.title=element_text(size=rel(.92)),
      axis.text=element_text(size=rel(.86),color="#27373E"),
      panel.grid.major=element_line(color="#E4E8EA",linewidth=.3),
      panel.grid.minor=element_blank(),
      panel.spacing=unit(5,"mm"),
      legend.title=element_text(face="bold",size=rel(.85)),
      legend.text=element_text(size=rel(.82)),
      legend.key.height=unit(3.8,"mm"),
      legend.key.width=unit(5,"mm"),
      plot.margin=margin(7,9,7,8)
    )
}

format_p <- function(x) {
  ifelse(is.na(x),"NA",ifelse(x<0.001,format(x,scientific=TRUE,digits=2),sprintf("%.3f",x)))
}

pair_label <- function(e,o) {
  if(e=="MCP_Johnston2019" && o=="Neale_insomnia_proxy") return("MCP → Neale insomnia proxy")
  if(e=="Jansen_insomnia_liability" && o=="MCP_Johnston2019") return("Jansen insomnia liability → MCP")
  if(e=="MCP_Johnston2019" && o=="FinnGen_R11_OSA") return("MCP → FinnGen R11 OSA")
  if(e=="FinnGen_R11_OSA" && o=="MCP_Johnston2019") return("FinnGen R11 OSA → MCP")
  paste(e,o,sep=" → ")
}

render_figure <- function(p, out_base, figure_id, width_mm, height_mm) {
  args <- commandArgs(trailingOnly=TRUE)
  if(length(args) && args[1]=="first") {
    first_dir <- file.path(project_root,"材料方法","figure_art_direction","first_renders")
    dir.create(first_dir,recursive=TRUE,showWarnings=FALSE)
    ragg::agg_png(file.path(first_dir,paste0(figure_id,"_first.png")),width=width_mm,height=height_mm,
                  units="mm",res=300,background="white")
    print(p); dev.off()
    return(invisible(TRUE))
  }
  dir.create(dirname(out_base),recursive=TRUE,showWarnings=FALSE)
  grDevices::cairo_pdf(paste0(out_base,".pdf"),width=width_mm/25.4,height=height_mm/25.4,
                       family="Arial",onefile=TRUE)
  print(p); dev.off()
  svglite::svglite(paste0(out_base,".svg"),width=width_mm/25.4,height=height_mm/25.4,
                   bg="white",system_fonts=list(sans="Arial"))
  print(p); dev.off()
  ragg::agg_tiff(paste0(out_base,".tiff"),width=width_mm,height=height_mm,units="mm",res=600,
                 compression="lzw",background="white")
  print(p); dev.off()
  ragg::agg_png(paste0(out_base,".png"),width=width_mm,height=height_mm,units="mm",res=300,
                background="white")
  print(p); dev.off()
  invisible(TRUE)
}
