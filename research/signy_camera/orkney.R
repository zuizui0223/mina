# Oosthuizen et al. 2025, doi:10.1016/j.jembe.2025.152115
# Run from the pinned PenguinWiggles checkout. No upstream scripts executed.
Sys.setenv(TZ="GMT")
x <- readRDS('output/divedat.rds')
d <- readRDS('output/result_df_quant.rds')
x <- x[order(x$id,x$date.time),]
d <- d[order(d$id,d$begdesc),]
x$key <- NA_character_
for (id in unique(x$id)) {
  if (!id %in% d$id) next
  ix <- which(x$id==id)
  dd <- d[d$id==id,]
  j <- findInterval(as.numeric(x$date.time[ix]),as.numeric(dd$begdesc))
  ok <- j>0 & x$date.time[ix]<=dd$enddive[pmax(1,j)]
  x$key[ix[ok]] <- paste(id,dd$dive.nr[j[ok]],sep='/')
}

d$key <- paste(d$id,d$dive.nr,sep='/')
stopifnot(nrow(d)==2458,!anyDuplicated(d$key))
v <- subset(x,!is.na(key) & InDive!='X')
print(c(ids=length(unique(v$id)),dives=length(unique(v$key)),pce=sum(v$PCE_1hz),expected=sum(d$video_pce_IN),duplicated=sum(duplicated(v[c('id','date.time')]))))
tot <- tapply(v$PCE_1hz,v$key,sum)
stopifnot(length(unique(v$id))==37, !anyDuplicated(v[c("id","date.time")]),
          all(tot[d$key]==d$video_pce_IN),sum(v$PCE_1hz)==17513)
summ <- function(z) {
  pos <- z[z$PCE_1hz>0,]
  c(seconds=nrow(z),captures=sum(z$PCE_1hz),positive_seconds=nrow(pos),
    dives=length(unique(z$key)),positive_dives=length(unique(pos$key)),
    records=length(unique(z$id)),positive_records=length(unique(pos$id)),
    top_share=max(c(0,tapply(pos$PCE_1hz,pos$id,sum)))/sum(pos$PCE_1hz))
}
bands <- do.call(rbind,lapply(c(30,40,50),function(lo) summ(subset(v,depth>=lo & depth<lo+10))))
rownames(bands) <- c("30-40","40-50","50-60")
print(bands)
z <- subset(v,depth>=40 & depth<50)
print(summ(subset(z,darkvid==0)))
print(summ(subset(z,depth>=41 & depth<49)))
print(tapply(z$PCE_1hz,z$id,sum))
print(table(substr(z$id,1,4),z$PCE_1hz))
write.csv(bands,"bands.csv")
write.csv(do.call(rbind,lapply(split(z,z$id),summ)),"records.csv")

stopifnot(sum(z$PCE_1hz)==2613,length(unique(z$key[z$PCE_1hz>0]))==370)
write.csv(do.call(rbind,lapply(split(z,substr(z$id,1,4)),summ)), "site_year.csv")
write.csv(rbind(no_dark_frames=summ(subset(z,darkvid==0)),interior=summ(subset(z,depth>=41 & depth<49))),"sensitivity.csv")
print(read.csv("site_year.csv"))
