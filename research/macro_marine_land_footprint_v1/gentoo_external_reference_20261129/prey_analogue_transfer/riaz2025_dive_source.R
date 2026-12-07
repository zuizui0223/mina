# Metadata admission only. Load archived data into a separate environment.
args <- commandArgs(trailingOnly=TRUE)
src <- args[1]; out <- args[2]
dir.create(out,recursive=TRUE,showWarnings=FALSE)
suppressPackageStartupMessages(library(jsonlite))
res <- list()
for(fn in c("DiveALL_A_Hunt.RData","sum_water.RData")){
  env<-new.env(parent=emptyenv())
  nms<-load(file.path(src,fn),envir=env)
  obj<-lapply(nms,function(nm){
    x<-get(nm,envir=env)
    z<-list(name=nm,class=class(x),dim=dim(x),length=length(x),names=names(x))
    if(is.data.frame(x)){
      z$columns<-lapply(names(x),function(k){
        v<-x[[k]]
        list(name=k,class=class(v),type=typeof(v),nonmissing=sum(!is.na(v)),attributes=names(attributes(v)),tzone=attr(v,"tzone"),units=attr(v,"units"))
      })
    }
    z
  })
  res[[fn]]<-obj
  if(fn=="DiveALL_A_Hunt.RData"){
    stopifnot("Dive_hunt"%in%nms)
    d<-as.data.frame(env$Dive_hunt)
    req<-c("ID","Trip","Year","start","dep","dur","hunt","lon","lat")
    stopifnot(all(req%in%names(d)))
    num<-function(x)suppressWarnings(as.numeric(as.character(x)))
    valid<-is.finite(num(d$hunt))&num(d$hunt)>=0&num(d$hunt)==floor(num(d$hunt))
    vd<-is.finite(num(d$dur))&num(d$dur)>0
    vp<-is.finite(num(d$dep))&num(d$dep)>=0
    vg<-is.finite(num(d$lon))&is.finite(num(d$lat))&abs(num(d$lon))<=180&num(d$lat)>=-90&num(d$lat)<=-45
    years<-sort(unique(as.character(d$Year[!is.na(d$Year)])))
    meta<-lapply(years,function(y){
      i<-which(as.character(d$Year)==y)
      a<-d[i,c("ID","Trip","start"),drop=FALSE]
      key<-paste(a$ID,a$Trip,sep="\034")
      p<-table(key)
      # Original start time is inspected only by class and uniqueness; do not infer clock.
      list(season=y,rows=length(i),distinct_ID=length(unique(a$ID[!is.na(a$ID)])),distinct_ID_Trip=length(unique(key)),
           trip_length_quantiles=unname(quantile(as.numeric(p),c(0,.25,.5,.75,1))),valid_hunt_flags=sum(valid[i]),
           valid_positive_duration=sum(vd[i]),valid_depth=sum(vp[i]),valid_geo=sum(vg[i]),all_flags_valid=sum(valid[i]&vd[i]&vp[i]&vg[i]),
           duplicate_ID_Trip_start_extra=sum(duplicated(a)),start_class=class(a$start),start_tzone=attr(a$start,"tzone"),missing_start=sum(is.na(a$start)))
    })
    res$metadata<-meta
    res$ID_label_seasons<-as.list(table(vapply(split(as.character(d$Year),as.character(d$ID)),function(s) length(unique(s[!is.na(s)])),integer(1))))
    res$missing_identity<-sum(is.na(d$ID)|is.na(d$Trip)|is.na(d$Year))
  }
}
result<-list(status="METADATA_ONLY",source=res,effects_computed=FALSE)
write_json(result,file.path(out,"riaz2025_schema.json"),auto_unbox=TRUE,pretty=TRUE,null="null")
cat("RIAZ2025_SCHEMA ",toJSON(result,auto_unbox=TRUE,null="null"),"\n",sep="")
