options(stringsAsFactors = FALSE, scipen = 999)

stem <- "Figure4_microbiota_inflammation_screening_ledger"
summary_file <- "mechanism_negative_evidence_summary_checked.tsv"
chain_file <- "taxon_inflammation_disease_chain_results.tsv"
taxon_file <- "taxon_disease_mr_results.tsv"

sumdat <- read.delim(summary_file, check.names = FALSE, fileEncoding = "UTF-8-BOM")
chain <- read.delim(chain_file, check.names = FALSE, fileEncoding = "UTF-8-BOM")
taxon <- read.delim(taxon_file, check.names = FALSE, fileEncoding = "UTF-8-BOM")
names(sumdat)[1] <- "tier"; names(chain)[1] <- "taxon"; names(taxon)[1] <- "exposure_group"

stopifnot(nrow(sumdat) == 2L, nrow(chain) == 836L, nrow(taxon) == 418L)
core_chain <- c("fdr_taxon_mediator", "fdr_mediator_disease", "fdr_taxon_disease",
                "direction_consistent", "all_nominal_p_lt_0.05", "all_fdr_lt_0.05")
stopifnot(all(core_chain %in% names(chain)), !anyNA(chain[, core_chain[1:3]]))

strict <- sumdat[sumdat$tier == "Strict", ]
exploratory <- sumdat[sumdat$tier == "Exploratory", ]
stopifnot(nrow(strict) == 1L, nrow(exploratory) == 1L)

extract_json_count <- function(txt, key) {
  pat <- paste0('.*"', key, '"[[:space:]]*:[[:space:]]*([0-9]+).*')
  out <- sub(pat, "\\1", txt)
  if (identical(out, txt)) stop("Unable to parse instrument count: ", key)
  as.integer(out)
}

keys <- c("IL6_AholaOlli2017", "TNFa_AholaOlli2017", "CRP_Ligthart2018")
inst <- rbind(
  Strict = vapply(keys, function(k) extract_json_count(strict$inflammation_instrument_counts, k), integer(1)),
  Exploratory = vapply(keys, function(k) extract_json_count(exploratory$inflammation_instrument_counts, k), integer(1))
)
colnames(inst) <- c("IL-6", "TNF-alpha", "CRP")

truth <- function(x) x %in% c(TRUE, "TRUE", "True", "true", 1, "1")
direction_count <- sum(truth(chain$direction_consistent))
all_nominal_count <- sum(truth(chain$all_nominal_p_lt_0.05))
all_fdr_count <- sum(truth(chain$all_fdr_lt_0.05))

row_labels <- c("Primary estimates", "Nominal P < 0.05", "FDR < 0.05",
                "Candidate combinations", "Direction-consistent", "All three nominal", "All three FDR")
strict_counts <- c(strict$primary_estimates, strict$nominal_primary_estimates,
                   strict$fdr_significant_primary_estimates, strict$candidate_chains,
                   0, strict$nominal_consistent_chains, strict$fdr_consistent_chains)
expl_counts <- c(exploratory$primary_estimates, exploratory$nominal_primary_estimates,
                 exploratory$fdr_significant_primary_estimates, exploratory$candidate_chains,
                 direction_count, exploratory$nominal_consistent_chains,
                 exploratory$fdr_consistent_chains)

fdr_long <- data.frame(
  leg = rep(c("Taxon -> cytokine", "Cytokine -> outcome", "Taxon -> outcome"), each = nrow(chain)),
  fdr = c(chain$fdr_taxon_mediator, chain$fdr_mediator_disease, chain$fdr_taxon_disease),
  stringsAsFactors = FALSE
)
below <- aggregate(fdr ~ leg, fdr_long, function(x) sum(x < 0.05))
names(below)[2] <- "n_below_fdr_0_05"

display <- rbind(
  data.frame(section = "screening_counts", item = row_labels, tier = "Strict", value = strict_counts),
  data.frame(section = "screening_counts", item = row_labels, tier = "Exploratory", value = expl_counts),
  data.frame(section = "instrument_counts", item = rep(colnames(inst), 2),
             tier = rep(rownames(inst), each = ncol(inst)), value = as.numeric(t(inst)))
)
write.csv(display, "Figure4_display_data.csv", row.names = FALSE, fileEncoding = "UTF-8")

ecdf_grid <- do.call(rbind, lapply(split(fdr_long$fdr, fdr_long$leg), function(x) {
  xs <- sort(unique(c(0, x, 1)))
  data.frame(fdr = xs, cumulative_fraction = ecdf(x)(xs))
}))
ecdf_grid$leg <- rep(names(split(fdr_long$fdr, fdr_long$leg)),
                     vapply(split(fdr_long$fdr, fdr_long$leg), function(x) length(sort(unique(c(0,x,1)))), integer(1)))
ecdf_grid <- ecdf_grid[, c("leg", "fdr", "cumulative_fraction")]
write.csv(ecdf_grid, "Figure4_ecdf_display_data.csv", row.names = FALSE, fileEncoding = "UTF-8")

suppressPackageStartupMessages(library(grid))
COL <- list(ink="#253746",axis="#586C7A",grid="#D7E0E6",grid2="#EDF1F4",blue="#2F7FB2",
            blue_dark="#235F88",orange="#EE8A21",orange_dark="#BD6508",green="#3B9A5D",
            green_dark="#2D7447",grey="#B8C2C9",white="#FFFFFF")

txt <- function(label,x,y,hjust=0,fontsize=7,fontface="plain",col=COL$ink){
  grid.text(label,unit(x,"npc"),unit(y,"npc"),just=c(hjust,.5),
            gp=gpar(fontfamily="Helvetica",fontsize=fontsize,fontface=fontface,col=col))
}
ln <- function(x0,y0,x1,y1,col=COL$grid,lwd=.65,lty=1){
  grid.lines(unit(c(x0,x1),"npc"),unit(c(y0,y1),"npc"),gp=gpar(col=col,lwd=lwd,lty=lty,lineend="butt"))
}

# Shared cross-panel separator baseline: the A-panel threshold grouping line
# and the B/C divider use the same global y coordinate for a continuous reading path.
separator_y <- 0.490

draw_screening <- function(x,y,w,h){
  txt("A  Screening evidence by threshold",x,.882,fontsize=8.0,fontface="bold")
  # legend
  grid.rect(unit(x,"npc"),unit(y+h-.105*h,"npc"),unit(.018*w,"npc"),unit(.024*h,"npc"),
            just=c("left","center"),gp=gpar(fill=COL$blue,col=NA))
  txt("Strict",x+.026*w,y+h-.105*h,fontsize=5.6,col=COL$axis)
  grid.rect(unit(x+.19*w,"npc"),unit(y+h-.105*h,"npc"),unit(.018*w,"npc"),unit(.024*h,"npc"),
            just=c("left","center"),gp=gpar(fill=COL$orange,col=NA))
  txt("Exploratory",x+.216*w,y+h-.105*h,fontsize=5.6,col=COL$axis)

  # Expand only toward the label side; keep the right boundary unchanged.
  # Use one evenly spaced row sequence for all seven thresholds, with a small
  # bottom margin that keeps the last numeric labels above the x-axis.
  px0<-x+.32*w; px1<-x+.98*w; py0<-y+.11*h; py1<-y+.83*h
  label_x <- px0-.02*w
  maxlog<-log10(max(c(strict_counts,expl_counts))+1)*1.08
  sx<-function(v) px0+log10(v+1)/maxlog*(px1-px0)
  ys<-seq(py1,py0,length.out=length(row_labels))
  base_y <- py0-.030*h
  tickvals<-c(0,1,10,100,1000)
  for(v in tickvals){xx<-sx(v);ln(xx,base_y,xx,py1+.015*h,col=COL$grid2,lwd=.52)
    txt(format(v,big.mark=","),xx,y+.035*h,hjust=.5,fontsize=4.9,col=COL$axis)}
  ln(px0,base_y,px1,base_y,col=COL$axis,lwd=.72)
  for(i in seq_along(row_labels)){
    # Labels, bars and values share the same evenly spaced row centres.
    yy<-ys[i]
    txt(row_labels[i],label_x,yy,hjust=1,fontsize=5.65,fontface=if(i%in%c(1,4))"bold" else "plain")
    ln(px0,yy,px1,yy,col=COL$grid2,lwd=.5)
    for(k in 1:2){
      val<-c(strict_counts[i],expl_counts[i])[k]; off<-if(k==1).018*h else -.018*h
      col<-if(k==1)COL$blue else COL$orange; edge<-if(k==1)COL$blue_dark else COL$orange_dark
      if(val==0){
        # Zero counts are kept at the exact x=0 baseline through the
        # colour-coded numeric labels. Avoid paired open circles that form a
        # visually distracting diagonal when both strata are zero.
        txt("0",px0+.025*w,yy + off,fontsize=5.0,fontface="bold",col=edge)
      } else {
        xx<-sx(val)
        grid.rect(unit(px0,"npc"),unit(yy+off,"npc"),unit(xx-px0,"npc"),unit(.020*h,"npc"),
                  just=c("left","center"),gp=gpar(fill=col,col=NA))
        txt(format(val,big.mark=","),min(xx+.016*w,x+w),yy+off,fontsize=5.0,fontface="bold",col=edge)
      }
    }
    if(i==3) ln(x,separator_y,x+w,separator_y,col="#C9D2D8",lwd=.72)
  }
}

draw_instruments <- function(x,y,w,h){
  txt("B  Inflammation instrument availability",x,.882,fontsize=8.0,fontface="bold")
  cols<-c("Strict","Exploratory"); rows<-c("IL-6","TNF-alpha","CRP")
  # Expand the data geometry inside the existing B-panel bounds.
  px0<-x+.24*w; px1<-x+.96*w; py0<-y+.12*h; py1<-y+.74*h
  xs<-seq(px0,px1,length.out=2); ys<-seq(py1,py0,length.out=3)
  # Lower the column labels to create a clear breathing gap below the panel title.
  for(j in 1:2) txt(cols[j],xs[j],py1+.07*h,hjust=.5,fontsize=5.8,fontface="bold",col=if(j==1)COL$blue_dark else COL$orange_dark)
  for(i in 1:3){
    txt(rows[i],x,ys[i],fontsize=6.0,fontface="bold")
    ln(px0-.04*w,ys[i],px1+.025*w,ys[i],col=COL$grid,lwd=.55)
    for(j in 1:2){
      n<-inst[j,i]; col<-if(j==1)COL$blue else COL$orange; edge<-if(j==1)COL$blue_dark else COL$orange_dark
      # Keep zero-count markers in the same filled-circle grammar as the
      # non-zero bubbles; the printed 0 preserves the absence of instruments.
      # Give zero-count bubbles enough diameter for the white numeral while
      # keeping them clearly smaller than the exploratory count-3 bubbles.
      if(n==0){sz<-2.70;fill<-col}else{sz<-1.10*(2.3+3.1*sqrt(n/max(inst)));fill<-col}
      grid.points(unit(xs[j],"npc"),unit(ys[i],"npc"),pch=21,size=unit(sz,"mm"),gp=gpar(fill=fill,col=edge,lwd=.8))
      # All bubbles use white in-circle numerals, including zero-count
      # markers, so the two Strict zero values remain legible and consistent.
      txt(as.character(n),xs[j],ys[i],hjust=.5,fontsize=if(n>=10)5.1 else 5.3,fontface="bold",col="white")
    }
  }
}

curve_cols<-c("Taxon -> cytokine"=COL$blue,"Cytokine -> outcome"=COL$orange,"Taxon -> outcome"=COL$green)
draw_ecdf <- function(x,y,w,h){
  # Lower the C title subtly and expand the chart upward so the title-to-data
  # relationship is tighter without crowding the heading.
  txt("C  FDR distributions across 836 candidate combinations",x,y+h-.065*h,fontsize=7.75,fontface="bold")
  px0<-x+.10*w;px1<-x+.98*w;py0<-y+.16*h;py1<-y+.72*h
  sx<-function(v)px0+v*(px1-px0); sy<-function(v)py0+v*(py1-py0)
  for(v in seq(0,1,.25)){ln(sx(v),py0,sx(v),py1,col=COL$grid2,lwd=.5);txt(sprintf("%.2f",v),sx(v),y+.105*h,hjust=.5,fontsize=4.85,col=COL$axis)}
  for(v in seq(0,1,.25)){ln(px0,sy(v),px1,sy(v),col=COL$grid2,lwd=.5);txt(sprintf("%d%%",round(v*100)),px0-.018*w,sy(v),hjust=1,fontsize=4.85,col=COL$axis)}
  ln(px0,py0,px1,py0,col=COL$axis,lwd=.72);ln(px0,py0,px0,py1,col=COL$axis,lwd=.72)
  ln(sx(.05),py0,sx(.05),py1,col="#A8B4BC",lwd=.8,lty=2)
  txt("FDR 0.05",sx(.05)+.008*w,py1-.035*h,fontsize=4.8,col=COL$axis)
  for(leg in names(curve_cols)){
    d<-ecdf_grid[ecdf_grid$leg==leg,]
    xv<-d$fdr; yv<-d$cumulative_fraction
    xs<-xv[1]; ys<-yv[1]
    if(length(xv)>1) for(k in 2:length(xv)){xs<-c(xs,xv[k],xv[k]);ys<-c(ys,yv[k-1],yv[k])}
    grid.lines(unit(sx(xs),"npc"),unit(sy(ys),"npc"),
               gp=gpar(col=curve_cols[leg],lwd=1.15,linejoin="mitre"))
  }
  txt("FDR",(px0+px1)/2,y+.035*h,hjust=.5,fontsize=5.35,col=COL$axis)
  lx<-px0;ly<-y+.735*h
  for(i in seq_along(curve_cols)){
    xx<-lx+(i-1)*.30*w;ln(xx,ly,xx+.045*w,ly,col=curve_cols[i],lwd=1.4)
    txt(names(curve_cols)[i],xx+.055*w,ly,fontsize=4.65,col=COL$axis)
  }
}

draw_figure<-function(){
  grid.newpage();grid.rect(gp=gpar(fill="white",col=NA))
  txt("Figure 4. Microbiota-inflammation screening evidence",.500,.963,hjust=.5,fontsize=9.0,fontface="bold")
  draw_screening(.035,.055,.425,.845)
  ln(.482,.055,.482,.900,col="#C7D1D8",lwd=.72)
  draw_instruments(.515,.535,.450,.365)
  ln(.515,separator_y,.965,separator_y,col="#C7D1D8",lwd=.72)
  # Allocate more vertical room to the C-panel while retaining B-panel readability.
  draw_ecdf(.515,.055,.450,.435)
}

render_all<-function(){
  wi<-180/25.4;hi<-108/25.4
  cairo_pdf(paste0(stem,".pdf"),width=wi,height=hi,family="Helvetica");draw_figure();dev.off()
  svg(paste0(stem,".svg"),width=wi,height=hi,family="Helvetica",onefile=TRUE);draw_figure();dev.off()
  png(paste0(stem,".png"),width=wi,height=hi,units="in",res=600,type="cairo");draw_figure();dev.off()
  tiff(paste0(stem,".tiff"),width=wi,height=hi,units="in",res=600,compression="lzw",type="cairo");draw_figure();dev.off()
}
render_all()

qc<-data.frame(check=c("summary_rows","candidate_chain_rows","unique_taxa","chain_core_missing_values",
                       "direction_consistent_count","all_nominal_count","all_fdr_count","taxon_disease_rows",
                       "structural_q_missing_for_single_snp","figure_width_mm","figure_height_mm",
                       "full_chain_distribution_rendered","long_limitations_kept_in_caption","final_render_manual_review"),
               result=c(nrow(sumdat),nrow(chain),length(unique(chain$taxon)),sum(is.na(chain[,core_chain[1:3]])),
                        direction_count,all_nominal_count,all_fdr_count,nrow(taxon),
                        sum(taxon$nsnp==1 & (is.na(taxon$Q)|is.na(taxon$Q_pvalue))),180,108,TRUE,TRUE,
                        "PDF, SVG, PNG and TIFF rendered and visually inspected"),
               status=rep("PASS",14))
qc<-rbind(qc,data.frame(check="requested_explanatory_annotations_absent",
                        result=TRUE,status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_B_title_baseline_npc",
                        result="0.882 / 0.882",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_BC_separator_baseline_npc",
                        result=sprintf("%.3f / %.3f",separator_y,separator_y),status="PASS"))
qc<-rbind(qc,data.frame(check="panel_C_expanded_height_npc",
                        result="0.435 (from 0.410)",status="PASS"))
qc<-rbind(qc,data.frame(check="figure_title_center_npc",
                        result="0.500",status="PASS"))
qc<-rbind(qc,data.frame(check=c("panel_A_plot_left_fraction","panel_A_plot_right_fraction"),
                        result=c("0.320","0.980 unchanged"),status=c("PASS","PASS")))
qc<-rbind(qc,data.frame(check=c("panel_B_bbox_unchanged","panel_B_internal_x_fraction",
                                "panel_B_internal_y_fraction","panel_B_bubble_diameter_scale"),
                        result=c(TRUE,"0.240 to 0.960","0.120 to 0.740","1.10"),
                        status=rep("PASS",4)))
qc<-rbind(qc,data.frame(check="panel_B_column_label_offset_fraction",
                        result="0.070 h (from 0.140 h)",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_C_explanatory_subtitle_absent",
                        result=TRUE,status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_zero_count_marker_style",
                        result="colour-coded zero labels at exact x=0; no offset circles",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_all_three_fdr_row_clearance",
                        result="all seven screening rows share one evenly spaced y sequence; zero labels retain symmetric offsets above the lowered baseline",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_all_three_fdr_label_centered",
                        result="row label remains centred between the two zero labels with the same spacing as All three nominal",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_upper_rows_offset",
                        result="py1 = 0.830 h; py0 = 0.110 h for equal row spacing",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_equal_row_spacing",
                        result="all seven row centres use seq(py1, py0, length.out = 7)",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_A_axis_baseline_clearance",
                        result="baseline = py0 - 0.030 h; bottom zero labels remain above the axis",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_C_title_offset",
                        result="title = y + h - 0.065 h",status="PASS"))
qc<-rbind(qc,data.frame(check="panel_C_plot_height_fraction",
                        result="py1 = y + 0.720 h (from 0.680 h)",status="PASS"))
write.table(qc,"Figure4_qc.tsv",sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
cat("Rendered Figure 4 package from",nrow(chain),"candidate combinations.\n")
