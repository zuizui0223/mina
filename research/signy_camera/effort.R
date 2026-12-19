# Exploratory follow-up to GCB-07, after seeing the original band counts.
# Working directory: pinned PenguinWiggles. Load and verify original cohort.
source(file.path(Sys.getenv("GITHUB_WORKSPACE"),"research/signy_camera/orkney.R"))
set.seed(20261220)
options(width=190)
v <- v[order(v$id,v$date.time),]
v$band <- floor(v$depth/10)*10
v$events <- v$PCE_1hz
v$seconds <- 1
v$site <- substr(v$id,1,4)
u <- subset(v,band %in% c(30,40,50))
a <- aggregate(cbind(events,seconds)~id+site+key+band,u,sum)
a$hit <- as.integer(a$events>0)
a$dives <- 1
a$maxdepth <- d$maxdep[match(a$key,d$key)]
stopifnot(!anyNA(a),sum(a$events[a$band==40])==2613)
birds <- function(b){
  z <- aggregate(cbind(events,seconds,hit,dives)~id+site+band,b,sum)
  z$rate <- z$events*60/z$seconds
  z
}
y <- birds(a)
write.csv(y,"bird_band.csv",row.names=FALSE)
bygroup <- function(z,g){
  do.call(rbind,lapply(split(z,g),function(h){
    loo <- (sum(h$events)-h$events)*60/(sum(h$seconds)-h$seconds)
    c(n=nrow(h),events=sum(h$events),seconds=sum(h$seconds),pooled=sum(h$events)*60/sum(h$seconds),
      mean_bird=mean(h$rate),median_bird=median(h$rate),loo_low=min(loo),loo_high=max(loo),
      multiple=sum(h$hit>=2),five=sum(h$hit>=5),ten=sum(h$hit>=10))
  }))
}
rates <- rbind(bygroup(y,y$band),bygroup(y,paste(y$site,y$band)))
z <- subset(a,band==40)
deep <- bygroup(birds(subset(z,maxdepth>=50)),rep("deep",length(unique(z$id[z$maxdepth>=50]))))
print("EFFORT")
print(rates)
print(deep)
print(colSums(subset(z,maxdepth>=50,c(events,hit,dives))))
write.csv(rbind(rates,deep),"rates.csv")
# Same three bands per bird. In sensitivity check require all three on each dive.
paired <- function(dat,scope){
 b <- birds(dat)
 b <- b[b$id %in% names(which(table(b$id)==3)),]
 w <- reshape(b[c('id','site','band','rate')],idvar=c('id','site'),timevar='band',direction='wide')
 dif <- cbind(shallow=w$rate.40-w$rate.30,deeper=w$rate.40-w$rate.50)
 grp <- split(seq_len(nrow(w)),w$site)
 boot <- replicate(10000,{
   ix <- unlist(lapply(grp,function(i)i[sample.int(length(i),length(i),replace=TRUE)]))
   colMeans(dif[ix,,drop=FALSE])
 })
 ci <- t(apply(boot,1,quantile,c(.025,.975)))
 data.frame(scope=scope,contrast=colnames(dif),n=nrow(w),positive=colSums(dif>0),
            mean=colMeans(dif),low=ci[,1],high=ci[,2],median=apply(dif,2,median),
            Monroe=colMeans(dif[w$site=='2022',,drop=FALSE]),Powell=colMeans(dif[w$site=='2023',,drop=FALSE]))
}
same <- a[a$key %in% names(which(table(a$key)==3)),]
print(length(unique(same$key)))
comparisons <- rbind(paired(a,"all"),paired(same,"same_dives"))
print(comparisons)
write.csv(comparisons,"paired.csv",row.names=FALSE)
# Shift assigned depths only within contiguous one-second runs of the same dive.
timing <- do.call(rbind,lapply(-1:1,function(lag){
  i <- seq_len(nrow(v))
  j <- i+lag
  ok <- j>0 & j<=nrow(v)
  i <- i[ok]; j <- j[ok]
  good <- v$key[i]==v$key[j] & as.numeric(v$date.time[j])-as.numeric(v$date.time[i])==lag & v$band[j]==40
  p <- v[i[good & v$events[i]>0],]
  c(lag=lag,events=sum(p$events),dives=length(unique(p$key)),birds=length(unique(p$id)))
}))
print(timing)
write.csv(timing,"timing.csv",row.names=FALSE)
