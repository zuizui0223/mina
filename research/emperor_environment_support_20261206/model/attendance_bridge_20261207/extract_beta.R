# Export the paired environmental coefficients only, preserving chain and draw order.
args <- commandArgs(trailingOnly = TRUE)
posterior <- readRDS(args[1])
stopifnot(identical(tail(as.character(posterior$terms), 2), c("temperature", "salinity")),
          length(posterior$draws) == 3)
parts <- lapply(seq_along(posterior$draws), function(chain) {
    mat <- posterior$draws[[chain]]
    stopifnot(nrow(mat) == 10000)
    data.frame(chain = chain, draw = seq_len(nrow(mat)),
               temperature = as.numeric(mat[, "beta[4]"]), salinity = as.numeric(mat[, "beta[5]"]))
})
out <- do.call(rbind, parts)
stopifnot(all(is.finite(as.matrix(out))))
write.csv(out, args[2], row.names = FALSE)
