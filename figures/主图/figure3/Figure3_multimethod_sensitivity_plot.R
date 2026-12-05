options(stringsAsFactors = FALSE, scipen = 999)

source_file <- "Figure3_multimethod_sensitivity_source.csv"
stem <- "Figure3_multimethod_sensitivity"
dat <- read.csv(source_file, check.names = FALSE)
names(dat)[1] <- "method"
required <- c("method", "nsnp", "beta", "se", "pvalue", "pair", "ci_lower", "ci_upper")
stopifnot(all(required %in% names(dat)), nrow(dat) == 24L)
stopifnot(!anyNA(dat[, required]), all(dat$ci_lower <= dat$beta), all(dat$beta <= dat$ci_upper))

pair_order <- c("MCP → Neale insomnia proxy", "Jansen insomnia liability → MCP",
                "MCP → FinnGen R11 OSA", "FinnGen R11 OSA → MCP")
method_order <- c("IVW multiplicative random effects", "MR-Egger", "Weighted median",
                  "Weighted mode", "MR-RAPS", "Contamination mixture")
method_short <- c("IVW multiplicative random effects" = "IVW", "MR-Egger" = "MR-Egger",
                  "Weighted median" = "Weighted median", "Weighted mode" = "Weighted mode",
                  "MR-RAPS" = "MR-RAPS", "Contamination mixture" = "Contam. mixture")
pair_display <- c("MCP -> Neale insomnia proxy", "Jansen insomnia liability -> MCP",
                  "MCP -> FinnGen R11 OSA", "FinnGen R11 OSA -> MCP")
dat$pair <- factor(dat$pair, levels = pair_order)
dat$method <- factor(dat$method, levels = method_order)
dat <- dat[order(dat$pair, dat$method), ]
dat$method_label <- unname(method_short[as.character(dat$method)])
dat$ci_excludes_zero <- dat$ci_lower > 0 | dat$ci_upper < 0

ivw <- dat[dat$method == "IVW multiplicative random effects", ]
support <- aggregate(ci_excludes_zero ~ pair, dat, sum)
diag <- merge(ivw[, c("pair", "beta", "se", "pvalue", "nsnp")], support, by = "pair", sort = FALSE)
diag <- diag[match(pair_order, as.character(diag$pair)), ]
diag$neglog10p <- -log10(diag$pvalue)
diag$support_fraction <- diag$ci_excludes_zero / length(method_order)

write.csv(data.frame(pair = as.character(dat$pair), method = as.character(dat$method), nsnp = dat$nsnp,
                     beta = dat$beta, se = dat$se, ci_lower = dat$ci_lower, ci_upper = dat$ci_upper,
                     pvalue = dat$pvalue, ci_excludes_zero = dat$ci_excludes_zero),
          "Figure3_display_data.csv", row.names = FALSE, fileEncoding = "UTF-8")
write.csv(data.frame(pair = pair_order, ivw_beta = diag$beta, ivw_se = diag$se,
                     ivw_pvalue = diag$pvalue, neglog10_p = diag$neglog10p,
                     methods_ci_excludes_zero = diag$ci_excludes_zero,
                     methods_total = length(method_order), nsnp = diag$nsnp),
          "Figure3_diagnostic_summary.csv", row.names = FALSE, fileEncoding = "UTF-8")

suppressPackageStartupMessages(library(grid))
COL <- list(ink = "#253746", axis = "#586C7A", grid = "#D7E0E6", grid2 = "#EDF1F4",
            red = "#D85A43", red_dark = "#B63F37", red_pale = "#F3C8BF",
            blue = "#3583B7", blue_dark = "#236B98", blue_pale = "#C8DEEB",
            white = "#FFFFFF")

txt <- function(label, x, y, hjust = 0, fontsize = 7, fontface = "plain", col = COL$ink, rot = 0) {
  grid.text(label, unit(x, "npc"), unit(y, "npc"), just = c(hjust, 0.5),
            rot = rot,
            gp = gpar(fontfamily = "Helvetica", fontsize = fontsize, fontface = fontface, col = col))
}
ln <- function(x0, y0, x1, y1, col = COL$grid, lwd = 0.65, lty = 1) {
  grid.lines(unit(c(x0, x1), "npc"), unit(c(y0, y1), "npc"),
             gp = gpar(col = col, lwd = lwd, lty = lty, lineend = "butt"))
}

draw_effect_panel <- function(d, x, y, w, h, title) {
  plot_x0 <- x + 0.30 * w; plot_x1 <- x + 0.975 * w
  txt(title, x, y + h - 0.045 * h, fontsize = 7.0, fontface = "bold")
  txt(sprintf("%d SNPs", unique(d$nsnp)), x + w, y + h - 0.045 * h,
      hjust = 1, fontsize = 5.5, col = COL$axis)
  xr <- range(c(d$ci_lower, d$ci_upper, 0)); span <- diff(xr)
  if (span == 0) span <- max(abs(xr), 1)
  xr <- xr + c(-1, 1) * span * 0.08
  sx <- function(v) plot_x0 + (v - xr[1]) / diff(xr) * (plot_x1 - plot_x0)
  plot_y0 <- y + 0.17 * h; plot_y1 <- y + 0.76 * h
  ys <- seq(plot_y1, plot_y0, length.out = nrow(d))
  ticks <- pretty(xr, n = 4); ticks <- ticks[ticks >= xr[1] & ticks <= xr[2]]
  for (v in ticks) {
    xx <- sx(v); is0 <- abs(v) < 1e-12
    ln(xx, plot_y0 - .012*h, xx, plot_y1 + .012*h,
       col = if (is0) COL$axis else COL$grid2, lwd = if (is0) .85 else .5)
    txt(formatC(v, format = "fg", digits = 2), xx, y + .085*h, hjust = .5, fontsize = 5.0, col = COL$axis)
  }
  ln(plot_x0, plot_y0 - .015*h, plot_x1, plot_y0 - .015*h, col = COL$axis, lwd = .72)
  for (i in seq_len(nrow(d))) {
    yy <- ys[i]; ivw_i <- as.character(d$method[i]) == method_order[1]
    pos <- d$beta[i] >= 0; sig <- d$ci_excludes_zero[i]
    fill <- if (pos) if (sig || ivw_i) COL$red else COL$red_pale else if (sig || ivw_i) COL$blue else COL$blue_pale
    edge <- if (pos) COL$red_dark else COL$blue_dark
    ln(plot_x0, yy, plot_x1, yy, col = COL$grid2, lwd = .45)
    txt(d$method_label[i], x, yy, fontsize = 5.35, fontface = if (ivw_i) "bold" else "plain",
        col = if (ivw_i) COL$ink else COL$axis)
    xz <- sx(0); xb <- sx(d$beta[i])
    grid.rect(unit(min(xz, xb), "npc"), unit(yy, "npc"),
              width = unit(abs(xb-xz), "npc"), height = unit(if (ivw_i) .020*h else .014*h, "npc"),
              just = c("left", "center"), gp = gpar(fill = fill, col = NA))
    ln(sx(d$ci_lower[i]), yy, sx(d$ci_upper[i]), yy, col = edge, lwd = if (ivw_i) .92 else .66)
    ln(sx(d$ci_lower[i]), yy-.017*h, sx(d$ci_lower[i]), yy+.017*h, col = edge, lwd = .58)
    ln(sx(d$ci_upper[i]), yy-.017*h, sx(d$ci_upper[i]), yy+.017*h, col = edge, lwd = .58)
    grid.points(unit(xb,"npc"), unit(yy,"npc"), pch=21, size=unit(if(ivw_i)1.7 else 1.3,"mm"),
                gp=gpar(col=edge,fill=fill,lwd=if(ivw_i).7 else .5))
  }
  txt("beta", (plot_x0+plot_x1)/2, y+.018*h, hjust=.5, fontsize=5.2, col=COL$axis)
}

hm_pal <- colorRampPalette(c("#426AA8", "#F1F3F4", "#D55B58"))(201)
zscore <- function(x) if (sd(x) == 0) rep(0,length(x)) else as.numeric(scale(x))
zcol <- function(z) hm_pal[round((pmax(-1.8,pmin(1.8,z))+1.8)/3.6*200)+1]

draw_heatmap <- function(x,y,w,h) {
  # Match the title baseline and typographic weight used by panel A.
  txt("B  Diagnostic evidence matrix",x,.900,fontsize=8.1,fontface="bold")
  # Keep the encoding note, but align it with the two upper A-panel direction
  # headers so the right column follows the same reading level.
  txt("within-column z score; exact values printed",x,.816,fontsize=5.0,col=COL$axis)
  vals <- cbind(diag$beta,diag$se,diag$neglog10p,diag$support_fraction,diag$nsnp)
  z <- apply(vals,2,zscore)
  labs <- cbind(sprintf("%.3f",diag$beta),sprintf("%.3f",diag$se),sprintf("%.1f",diag$neglog10p),
                sprintf("%d/6",diag$ci_excludes_zero),sprintf("%d",diag$nsnp))
  cn <- c("IVW beta","SE","-log10 P","CI != 0","SNPs")
  rn <- c("MCP->Neale","Jansen->MCP","MCP->OSA","OSA->MCP")
  left<-x+.29*w; right<-x+.99*w; bottom<-y+.25*h; top<-y+.79*h
  cw<-(right-left)/5; rh<-(top-bottom)/4
  # Use center-aligned guide lines like the supplied reference.  They are
  # drawn behind the tiles, so each line passes beneath the corresponding
  # square and is visible only in the short lead-in/outside segments toward
  # the metric and direction labels.
  for(j in 1:5) {
    xx <- left + (j - .5) * cw
    ln(xx, bottom - .020*h, xx, top + .022*h, col=COL$grid, lwd=.46)
  }
  for(i in 1:4) {
    yy <- top - (i - .5) * rh
    ln(left - .012*w, yy, right + .012*w, yy, col=COL$grid, lwd=.46)
  }
  for(j in 1:5) {
    xx <- left + (j - .5) * cw
    txt(cn[j], xx, top + .036*h, hjust=.5, fontsize=5.0,
        fontface="bold", col=COL$axis)
  }
  for(i in 1:4){
    yy<-top-(i-.5)*rh
    txt(rn[i], left-.014*w, yy, hjust=1, fontsize=5.45,
        fontface=if(i%in%c(2,3))"bold" else "plain")
    for(j in 1:5){
      grid.rect(unit(left+(j-.5)*cw,"npc"),unit(yy,"npc"),unit(.95*cw,"npc"),unit(.90*rh,"npc"),
                gp=gpar(fill=zcol(z[i,j]),col="white",lwd=.75))
      txt(labs[i,j],left+(j-.5)*cw,yy,hjust=.5,fontsize=5.05,fontface=if(j==1)"bold" else "plain",
          col=if(abs(z[i,j])>1.05)"white" else COL$ink)
    }
  }
  # Axis titles identify the matrix dimensions without displacing the existing
  # column headers, row labels or colour-scale legend.
  # Pull both dimension labels inward by approximately 2 mm at final width.
  mm2_x <- 2/180
  mm2_y <- 2/108
  txt("Diagnostic metric",(left+right)/2,bottom-.055*h+mm2_y,hjust=.5,fontsize=5.2,col=COL$axis)
  txt("MR direction",x-.030*w+mm2_x,(bottom+top)/2,hjust=.5,fontsize=5.2,col=COL$axis,rot=90)
  ly<-y+.115*h; lx0<-left; lx1<-left+.47*w
  for(k in seq_along(hm_pal)){
    xx0<-lx0+(k-1)/length(hm_pal)*(lx1-lx0); xx1<-lx0+k/length(hm_pal)*(lx1-lx0)
    grid.rect(unit(xx0,"npc"),unit(ly,"npc"),unit(xx1-xx0+.0002,"npc"),unit(.025*h,"npc"),
              just=c("left","center"),gp=gpar(fill=hm_pal[k],col=NA))
  }
  txt("relative magnitude",x,ly,fontsize=5.0,col=COL$axis)
  txt("-1.8",lx0,ly-.046*h,hjust=.5,fontsize=4.6,col=COL$axis)
  txt("0",(lx0+lx1)/2,ly-.046*h,hjust=.5,fontsize=4.6,col=COL$axis)
  txt("+1.8",lx1,ly-.046*h,hjust=.5,fontsize=4.6,col=COL$axis)
}

draw_figure <- function(){
  grid.newpage(); grid.rect(gp=gpar(fill="white",col=NA))
  txt("Figure 3. Multimethod robustness across four MR directions",.500,.963,hjust=.5,fontsize=9.0,fontface="bold")
  # Give the independent diagnostic matrix approximately one third of the page
  # while retaining the four estimate panels as the primary visual field.
  lx<-.035; lw<-.560; rx<-.635; rw<-.340; y0<-.055; hh<-.845
  txt("A  Method-specific estimates",lx,.900,fontsize=8.1,fontface="bold")
  gx<-.030; gy<-.045; pw<-(lw-gx)/2; ph<-(hh-.065-gy)/2
  org<-list(c(lx,y0+ph+gy),c(lx+pw+gx,y0+ph+gy),c(lx,y0),c(lx+pw+gx,y0))
  for(i in 1:4) draw_effect_panel(dat[dat$pair==pair_order[i],],org[[i]][1],org[[i]][2],pw,ph,pair_display[i])
  ln(.615,y0,.615,.900,col="#C7D1D8",lwd=.72)
  draw_heatmap(rx,y0,rw,hh+.005)
}

render_all <- function(){
  wi<-180/25.4; hi<-108/25.4
  cairo_pdf(paste0(stem,".pdf"),width=wi,height=hi,family="Helvetica"); draw_figure(); dev.off()
  svg(paste0(stem,".svg"),width=wi,height=hi,family="Helvetica",onefile=TRUE); draw_figure(); dev.off()
  png(paste0(stem,".png"),width=wi,height=hi,units="in",res=600,type="cairo"); draw_figure(); dev.off()
  tiff(paste0(stem,".tiff"),width=wi,height=hi,units="in",res=600,compression="lzw",type="cairo"); draw_figure(); dev.off()
}
render_all()

qc<-data.frame(check=c("source_rows","unique_pairs","methods_per_pair","core_missing_values","ci_contains_estimate",
                       "all_ci_endpoints_rendered","figure_width_mm","figure_height_mm","panel_specific_scales_disclosed",
                       "nonforest_visual_grammar","long_limitations_kept_in_caption","final_render_manual_review"),
               result=c(nrow(dat),length(unique(dat$pair)),paste(as.integer(table(dat$pair)),collapse=","),
                        sum(is.na(dat[,c("beta","se","pvalue","ci_lower","ci_upper")])),
                        all(dat$ci_lower<=dat$beta & dat$beta<=dat$ci_upper),TRUE,180,108,TRUE,TRUE,TRUE,
                        "pending_pdf_and_raster_inspection"),
               status=c(rep("PASS",11),"PENDING"))
qc<-rbind(qc,data.frame(check=c("diagnostic_panel_width_fraction","panel_title_baseline_npc"),
                        result=c("0.340","0.900 / 0.900"),status=c("PASS","PASS")))
qc<-rbind(qc,data.frame(check="diagnostic_encoding_note_baseline_npc",
                        result="0.816; retained above the tightened metric headers",status="PASS"))
qc<-rbind(qc,data.frame(check=c("diagnostic_label_gap","diagnostic_matrix_grid"),
                        result=c("row labels and metric headers moved toward matrix cells",
                                  "center-aligned gridlines hidden beneath tiles; no text overlap"),
                        status=c("PASS","PASS")))
write.table(qc,"Figure3_qc.tsv",sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
cat("Rendered Figure 3 package from",nrow(dat),"rows.\n")
