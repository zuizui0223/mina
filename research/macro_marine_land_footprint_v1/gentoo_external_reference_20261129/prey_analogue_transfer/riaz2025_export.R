# Runner-local derived pair table. Source records never uploaded.
args<-commandArgs(trailingOnly=TRUE)
e<-new.env();stopifnot("Dive_hunt"%in%load(args[1],envir=e))
d<-e$Dive_hunt
stopifnot(nrow(d)==106482,inherits(d$start,"POSIXct"),identical(attr(d$start,"tzone"),"GMT"))
d<-d[d$Year%in%c("2019/20","2021/22"),c("Year","ID","Trip","start","dur","dep","lat","lon","hunt","rowid")]
d$start<-as.numeric(d$start)
write.csv(d,args[2],row.names=FALSE)
