# Read only the published serialized data; do not source original scripts.
args <- commandArgs(trailingOnly=TRUE)
src <- args[1]; out <- args[2]
suppressPackageStartupMessages(library(jsonlite))
files <- c("unetPredatorEncountersClean.RDS","vesselPositionData.RDS","krillFleetMovement.RDS","processedFilesProps20240502.csv")
schema <- function(x, depth=0) {
  o <- list(class=class(x),length=length(x),dim=dim(x),names=names(x))
  if (is.data.frame(x)) {
    o$columns <- lapply(names(x),function(k) {
      v <- x[[k]]
      # No raw IDs, positions, timestamps or response magnitudes printed.
      list(name=k,class=class(v),type=typeof(v),nonmissing=sum(!is.na(v)),
           attribute_names=names(attributes(v)))
    })
  } else if (is.list(x) && depth<2 && length(x)<=50) {
    o$children <- lapply(x,function(z) schema(z,depth+1))
  }
  o
}
res <- list()
for(n in files) {
  x <- if(grepl("\\.RDS$",n)) readRDS(file.path(src,n)) else read.csv(file.path(src,n),check.names=FALSE)
  res[[n]] <- schema(x)
  cat("FISHERY_SCHEMA ",toJSON(list(file=n,schema=res[[n]]),auto_unbox=TRUE,null="null"),"\n",sep="")
  rm(x);gc()
}
write_json(list(status="SCHEMA_ONLY",effect_estimates_computed=FALSE,schemas=res),file.path(out,"rds_schema.json"),auto_unbox=TRUE,pretty=TRUE,null="null")
