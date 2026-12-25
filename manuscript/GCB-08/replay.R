source(file.path(Sys.getenv("GITHUB_WORKSPACE"),"research/signy_camera/effort.R"))
deeper <- subset(z,maxdepth>=50)
stopifnot(nrow(deeper)==560, sum(deeper$events)==1190, sum(deeper$hit)==240,
          length(unique(same$key))==560, nrow(z)==732, sum(z$hit)==370,
          sum(deeper$events)/sum(z$events)*100 > 45.45,
          round(sum(deeper$events)/sum(z$events)*100,1)==45.5)
write.csv(aggregate(cbind(events,hit,dives,seconds)~reached50,
          transform(z,reached50=maxdepth>=50),sum),"maxdepth.csv",row.names=FALSE)
