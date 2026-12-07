# Original pinned MAPPPD metadata only.
args <- commandArgs(trailingOnly=TRUE)
e <- new.env()
stopifnot("sites" %in% load(args[1],envir=e))
s <- e$sites
ids <- c("CHIS","CORM","HUMB","LITC","TORG")
stopifnot(all(c("site_id","site_name","latitude","longitude") %in% names(s)))
a <- s[s$site_id%in%ids,c("site_id","site_name","latitude","longitude")]
stopifnot(nrow(a)==5,setequal(a$site_id,ids),all(is.finite(a$latitude)),all(is.finite(a$longitude)))
write.csv(a,args[2],row.names=FALSE)
