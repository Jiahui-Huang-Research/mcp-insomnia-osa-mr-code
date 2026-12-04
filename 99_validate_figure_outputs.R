options(stringsAsFactors=FALSE)
root <- normalizePath(getwd(),winslash="/",mustWork=TRUE)
reg <- read.delim(file.path(root,"材料方法","figure_art_direction","figure_registry.tsv"),check.names=FALSE)
rows <- list()
for(i in seq_len(nrow(reg))) {
  base <- file.path(root,reg$output_base[i])
  files <- paste0(base,c(".pdf",".svg",".tiff",".png"))
  script <- file.path(root,reg$dedicated_plot_script[i])
  data <- file.path(root,reg$plotting_data[i])
  code <- if(file.exists(script)) readLines(script,warn=FALSE,encoding="UTF-8") else character()
  script_fig_ids <- unique(unlist(regmatches(code,gregexpr("FigureS?[0-9]+",code,perl=TRUE))))
  script_fig_ids <- script_fig_ids[nzchar(script_fig_ids)]
  rows[[i]] <- data.frame(
    figure_id=reg$figure_id[i],
    dedicated_plot_script_count=sum(reg$dedicated_plot_script==reg$dedicated_plot_script[i]),
    distinct_logical_figures_in_script=length(unique(script_fig_ids)),
    script_exists=file.exists(script),
    plotting_data_exists=file.exists(data),
    plotting_data_rows=if(file.exists(data))nrow(read.csv(data,check.names=FALSE)) else NA_integer_,
    pdf_exists=file.exists(files[1]) && file.info(files[1])$size>0,
    svg_exists=file.exists(files[2]) && file.info(files[2])$size>0,
    tiff_exists=file.exists(files[3]) && file.info(files[3])$size>0,
    png_exists=file.exists(files[4]) && file.info(files[4])$size>0,
    standalone_runnable=grepl("normalizePath\\(getwd",paste(code,collapse="\n")),
    validation_status="Pending",
    stringsAsFactors=FALSE)
  ok <- with(rows[[i]],dedicated_plot_script_count==1 && distinct_logical_figures_in_script==1 &&
               script_exists && plotting_data_exists && plotting_data_rows>0 && pdf_exists && svg_exists && tiff_exists && png_exists && standalone_runnable)
  rows[[i]]$validation_status <- if(ok)"PASS" else "FAIL"
}
out <- do.call(rbind,rows)
write.table(out,file.path(root,"材料方法","figure_art_direction","figure_validation_R.tsv"),sep="\t",row.names=FALSE,quote=FALSE,fileEncoding="UTF-8")
if(any(out$validation_status!="PASS")) stop("Figure validation failed")
cat(sprintf("R figure validation PASS: %d/%d\n",sum(out$validation_status=="PASS"),nrow(out)))
