# Convert original documented fields for a runner-local support join only.
# No raw rows in artifacts, no evaluation of biological associations.
args <- commandArgs(trailingOnly=TRUE)
src <- args[1]; out <- args[2]
suppressPackageStartupMessages(library(jsonlite))
p <- as.data.frame(readRDS(file.path(src,"unetPredatorEncountersClean.RDS")))
e <- as.data.frame(readRDS(file.path(src,"vesselPositionData.RDS")))
stopifnot(nrow(p)==24983,nrow(e)==246157)
audit <- list(vessels=as.list(table(e$vessel)),predator_vessels=as.list(table(p$vessel)),
  types=as.list(table(p$type)),whale_flag=as.list(table(p$whale,useNA="always")),
  bubble_flag=as.list(table(p$bubbleTrail,useNA="always")),
  effort_time_zone=lapply(e[c("timeStart","timeStop")],function(x) attr(x,"tzone")),
  predator_time_zone=lapply(p[c("timeStart","timeStop","startTime_UTC","xmin","xmax")],function(x) attr(x,"tzone")))
write_json(audit,file.path(out,"source_labels_and_clocks.json"),auto_unbox=TRUE,pretty=TRUE,null="null")
cat("VESSEL_METADATA ",toJSON(audit,auto_unbox=TRUE,null="null"),"\n",sep="")
# Use POSIX epoch numeric values rather than locale-dependent time strings.
ecols <- c("vessel","fileName","latitude","longitude","timeStart","timeStop","fileDurationMins")
pcols <- c(ecols,"type","xmin","xmax","xRangeSeconds","whale","bubbleTrail")
stopifnot(all(ecols%in%names(e)),all(pcols%in%names(p)))
e <- e[,ecols]; p <- p[,pcols]
for (k in c("timeStart","timeStop")) e[[k]] <- as.numeric(e[[k]])
for (k in c("timeStart","timeStop","xmin","xmax")) p[[k]] <- as.numeric(p[[k]])
write.csv(e,file.path(src,"effort_local.csv"),row.names=FALSE,na="")
write.csv(p,file.path(src,"predator_local.csv"),row.names=FALSE,na="")
