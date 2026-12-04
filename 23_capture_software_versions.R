options(stringsAsFactors=FALSE)
root <- normalizePath(getwd(),winslash="/",mustWork=TRUE)
.libPaths(c(file.path(root,"材料方法","environment","R_library"),.libPaths()))
dir.create(file.path(root,"材料方法","software_versions"),recursive=TRUE,showWarnings=FALSE)
packages <- c("data.table","ggplot2","ragg","svglite","patchwork","MendelianRandomization",
              "MRPRESSO","RadialMR","mr.raps","coloc","TwoSampleMR","GenomicSEM","ieugwasr",
              "MRlap","openxlsx")
rows <- lapply(packages,function(p){
  ok <- requireNamespace(p,quietly=TRUE)
  data.frame(component=p,version=if(ok)as.character(packageVersion(p)) else NA_character_,
             installed=ok,library=if(ok)dirname(find.package(p,quiet=TRUE)) else NA_character_,
             role="R package",stringsAsFactors=FALSE)
})
out <- do.call(rbind,rows)
rrow <- data.frame(component="R",version=paste(R.version$major,R.version$minor,sep="."),installed=TRUE,
                   library=R.home(),role="runtime",stringsAsFactors=FALSE)
out <- rbind(rrow,out)
write.table(out,file.path(root,"材料方法","software_versions","R_software_versions.tsv"),sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
writeLines(capture.output(sessionInfo()),file.path(root,"材料方法","software_versions","R_sessionInfo.txt"))
cat(sprintf("Captured %d R/runtime version records\n",nrow(out)))
