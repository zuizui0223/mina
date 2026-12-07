args <- commandArgs(trailingOnly=TRUE)
src <- args[1]; out <- args[2]
dir.create(out,recursive=TRUE,showWarnings=FALSE)
suppressPackageStartupMessages(library(jsonlite))
e <- new.env()
stopifnot("sites" %in% load(file.path(src,"sites.rda"),envir=e))
stopifnot("penguin_obs" %in% load(file.path(src,"penguin_obs.rda"),envir=e))
s <- as.data.frame(e$sites); o <- as.data.frame(e$penguin_obs)
stopifnot(nrow(s)==729,nrow(o)==5487,!anyDuplicated(s$site_id))
stopifnot(all(c("region","site_id","latitude")%in%names(s)))
stopifnot(all(c("site_id","species_id","type","count","year","month","day","vantage","accuracy","season")%in%names(o)))
regions <- c("South Shetland Islands","South Orkney Islands")
sp <- c("ADPE","CHPE","GEPE")
num <- function(x) suppressWarnings(as.numeric(as.character(x)))
chr <- function(x) trimws(as.character(x))
o$year <- num(o$year); o$month <- num(o$month); o$day <- num(o$day)
o$accuracy <- num(o$accuracy); o$vantage <- chr(o$vantage)
o$valid_count <- is.finite(num(o$count)) & num(o$count)>=0
# Remove raw counts from the working data before any grouping or output.
o$count <- NULL
a <- merge(o,s[,c("site_id","region")],by="site_id",all.x=TRUE)
a <- a[a$species_id%in%sp & a$type=="nests" & a$valid_count,,drop=FALSE]
known <- c("ground","aerial","ground photo","aerial photo","uav","vhr","offshore vessel","sentinel","landsat","landsat satellite","sentinel satellite")
res <- list()
for (r in regions) for (k in sp) {
  b <- a[a$region%in%r & a$species_id%in%k,,drop=FALSE]
  for (p in c("nov_dec","jan_feb")) {
    yrs <- if (p=="nov_dec") c(1999,2018) else c(2000,2019)
    mo <- if (p=="nov_dec") c(11,12) else c(1,2)
    q0 <- b[b$year%in%yrs[1],,drop=FALSE];q1 <- b[b$year%in%yrs[2],,drop=FALSE]
    allmatch <- intersect(unique(q0$site_id),unique(q1$site_id))
    u0 <- q0[q0$month%in%mo,,drop=FALSE];u1 <- q1[q1$month%in%mo,,drop=FALSE]
    ids <- intersect(unique(u0$site_id),unique(u1$site_id))
    sing <- ids[vapply(ids,function(id) sum(u0$site_id==id)==1 && sum(u1$site_id==id)==1,logical(1))]
    z <- merge(u0[u0$site_id%in%sing,c("site_id","vantage","month","day","accuracy")],u1[u1$site_id%in%sing,c("site_id","vantage","month","day","accuracy")],by="site_id")
    method <- !is.na(z$vantage.x) & !is.na(z$vantage.y) & z$vantage.x%in%known & z$vantage.x==z$vantage.y
    same_month <- method & !is.na(z$month.x) & !is.na(z$month.y) & z$month.x==z$month.y
    strict <- same_month & z$accuracy.x%in%c(1,2)&z$accuracy.y%in%c(1,2)
    day <- strict & !is.na(z$day.x)&!is.na(z$day.y)&z$day.x>=1&z$day.x<=31&z$day.y>=1&z$day.y<=31
    res[[length(res)+1]] <- list(region=r,species=k,period=p,year0=yrs[1],year1=yrs[2],annual_common=length(allmatch),
       month_known_common=length(ids),unique_rows_each=length(sing),same_known_vantage=sum(method),
       same_month_and_vantage=sum(same_month),strict_accuracy=sum(strict),strict_day_known=sum(day))
  }
}
d <- list(status="METADATA_ONLY",source_sites=nrow(s),source_observations=nrow(o),
          original_region_counts=as.list(table(s$region)),north_of_60_sites=sum(s$latitude> -60,na.rm=TRUE),
          all_original_species_regions=res,counts_summarized=FALSE,model_fits=0,
          limit="Two island-labelled regions only; no exact acoustic-stratum/foraging-area validation.")
write_json(d,file.path(out,"support.json"),auto_unbox=TRUE,pretty=TRUE)
cat("REGIONAL_BREEDING_SUPPORT ",toJSON(d,auto_unbox=TRUE),"\n",sep="")
