#!/usr/bin/env Rscript
# Minimal runner: only rjags, coda, jsonlite. It never silently opens a source
# workbook; it consumes one explicitly prepared/pinned JSON data contract.
# Source-model provenance and interpretation are documented in MODEL_PROTOCOL.md.

options(warn = 1)

parse_cli <- function(args) {
  defaults <- list(input = NULL, output = NULL, model = "full", omit_region = NULL,
                   chains = 3L, adapt = 2000L, burnin = 5000L, iterations = 20000L,
                   thin = 10L, seed = 20261206L, fit = FALSE, aggregate = FALSE)
  allowed <- c("input", "output", "model", "omit-region", "chains", "adapt",
               "burnin", "iterations", "thin", "seed")
  i <- 1L
  while (i <= length(args)) {
    key <- args[[i]]
    if (key %in% c("--fit", "--aggregate")) {
      defaults[[substring(key, 3L)]] <- TRUE
      i <- i + 1L
      next
    }
    if (!startsWith(key, "--") || !(substring(key, 3L) %in% allowed)) {
      stop("Unknown argument: ", key)
    }
    if (i == length(args)) stop("Missing value for ", key)
    name <- gsub("-", "_", substring(key, 3L), fixed = TRUE)
    defaults[[name]] <- args[[i + 1L]]
    i <- i + 2L
  }
  if (defaults$fit == defaults$aggregate) stop("Choose exactly one execution mode: --fit or --aggregate")
  if (is.null(defaults$input) || is.null(defaults$output)) {
    stop("Required: --input prepared.json --output result_directory --fit; or --input fits_directory --output summary_directory --aggregate")
  }
  if (!(defaults$model %in% c("ice", "full"))) stop("--model must be ice or full")
  for (name in c("chains", "adapt", "burnin", "iterations", "thin", "seed")) {
    x <- suppressWarnings(as.numeric(defaults[[name]]))
    if (length(x) != 1L || !is.finite(x) || x != floor(x) || x < 1 || x > .Machine$integer.max - 100L) {
      stop("Invalid positive integer --", name)
    }
    defaults[[name]] <- as.integer(x)
  }
  if (defaults$chains < 2L) stop("At least two chains are required for Rhat diagnostics")
  if (defaults$iterations < defaults$thin) stop("iterations must be at least thin")
  defaults
}

need <- function(object, name) {
  if (is.null(object[[name]])) stop("Missing data-contract field: ", name)
  object[[name]]
}

num_vector <- function(x, name, integer = FALSE, lower = -Inf, upper = Inf) {
  if (!is.list(x) && !is.atomic(x)) stop("Invalid array: ", name)
  y <- unlist(x, use.names = FALSE)
  if (!is.numeric(y) || any(!is.finite(y)) || any(y < lower | y > upper)) stop("Invalid numeric array: ", name)
  if (integer && any(y != floor(y))) stop("Noninteger value in: ", name)
  if (integer) as.integer(y) else as.numeric(y)
}

chars <- function(x, name) {
  y <- unlist(x, use.names = FALSE)
  if (!is.character(y) || anyNA(y) || any(!nzchar(y))) stop("Invalid character array: ", name)
  y
}

read_contract <- function(path, omit_region, model_kind) {
  raw <- jsonlite::fromJSON(path, simplifyVector = FALSE)
  if (!identical(raw$contract_version, "emperor_lagged_attendance_v1")) stop("Unexpected contract version")
  if (!(raw$status %in% c("EMPIRICAL_INPUTS_READY", "SYNTHETIC_INPUTS_READY"))) stop("Input is not ready for a fit")
  years <- num_vector(need(raw, "years"), "years", integer = TRUE)
  transitions <- num_vector(need(raw, "transition_years"), "transition_years", integer = TRUE)
  if (!identical(years, 2009:2018) || !identical(transitions, 2009:2017)) stop("Unexpected fixed calendar")
  sites <- chars(need(raw, "site_ids"), "site_ids")
  regions <- chars(need(raw, "region_labels"), "region_labels")
  if (anyDuplicated(sites) || length(regions) != length(sites) || length(sites) < 2L) stop("Invalid site/region roster")
  # Enforce the frozen support gate before deletion. A region-deletion diagnostic
  # may itself have one fewer region and must not silently change the input gate.
  if (length(unique(regions)) < 5L) stop("Full input roster does not meet the original minimum of five regions")
  terms <- chars(need(raw, "environmental_terms"), "environmental_terms")
  expected <- c("sic_linear", "sic_quadratic", "fastice", "temperature", "salinity")
  if (!identical(terms, expected)) stop("Fixed environmental terms or order differ")
  E <- need(raw, "environment")
  if (length(E) != length(sites)) stop("Environmental site dimension mismatch")
  env <- array(NA_real_, dim = c(length(sites), length(transitions), length(terms)))
  for (s in seq_along(sites)) {
    if (length(E[[s]]) != length(transitions)) stop("Environmental year dimension mismatch")
    for (t in seq_along(transitions)) {
      values <- num_vector(E[[s]][[t]], "environment")
      if (length(values) != length(terms)) stop("Missing fixed environmental term, including fast ice")
      env[s, t, ] <- values
    }
  }
  if (any(!is.finite(env))) stop("Missing/nonfinite environmental value; no substitution is allowed")
  observations <- need(raw, "observations")
  aerial <- need(observations, "aerial")
  satellite <- need(observations, "satellite")
  a <- list(y = num_vector(need(aerial, "adult_count"), "aerial counts", TRUE, 0),
            site = num_vector(need(aerial, "site"), "aerial site", TRUE, 1, length(sites)),
            year = num_vector(need(aerial, "year"), "aerial year", TRUE, 1, length(years)),
            dos = num_vector(need(aerial, "day_of_season"), "aerial day of season", lower = -45, upper = 45))
  b <- list(y = num_vector(need(satellite, "area_m2"), "satellite area", lower = 0),
            site = num_vector(need(satellite, "site"), "satellite site", TRUE, 1, length(sites)),
            year = num_vector(need(satellite, "year"), "satellite year", TRUE, 1, length(years)),
            dos = num_vector(need(satellite, "day_of_season"), "satellite day of season", lower = -45, upper = 45),
            quality = num_vector(need(satellite, "image_quality"), "image quality", TRUE, 1, 3))
  if (length(unique(lengths(a))) != 1L || length(unique(lengths(b))) != 1L) stop("Observation arrays differ in length")
  retained <- rep(TRUE, length(sites))
  if (!is.null(omit_region)) {
    if (!(omit_region %in% regions)) stop("Requested omitted region is absent")
    retained <- regions != omit_region
  }
  if (sum(retained) < 2L) stop("Too few retained sites after omission")
  old_to_new <- rep(NA_integer_, length(sites))
  old_to_new[retained] <- seq_len(sum(retained))
  filter_obs <- function(x) {
    keep <- retained[x$site]
    x <- lapply(x, function(v) v[keep])
    x$site <- old_to_new[x$site]
    x
  }
  a <- filter_obs(a)
  b <- filter_obs(b)
  if (!length(a$y) || !length(b$y)) stop("Both observation types are required after omission; no calibration substitute")
  observed_sites <- sort(unique(c(a$site, b$site)))
  if (!identical(observed_sites, seq_len(sum(retained)))) stop("A retained site has no observation")
  term_index <- if (identical(model_kind, "ice")) 1:3 else 1:5
  env <- env[retained, , term_index, drop = FALSE]
  quality_mask <- outer(1:3, b$quality, FUN = "==") * 1
  dat <- list(n_sites = sum(retained), n_years = length(years), n_transitions = length(transitions),
              n_terms = length(term_index), environment = env,
              n_obs_aerial = length(a$y), adult_count = a$y, aerial_site = a$site,
              aerial_year = a$year, aerial_DoS = a$dos,
              n_obs_satellite = length(b$y), satellite = b$y, satellite_site = b$site,
              satellite_year = b$year, satellite_DoS = b$dos, img_qual = b$quality,
              quality_mask = quality_mask, n_quality = as.integer(rowSums(quality_mask)))
  list(data = dat, site_ids = sites[retained], regions = regions[retained], terms = terms[term_index],
       status = raw$status, years = years, transition_years = transitions,
       original_n_sites = length(sites), manifest = need(raw, "manifest"))
}

write_json <- function(object, file) {
  jsonlite::write_json(object, file, pretty = TRUE, auto_unbox = TRUE, null = "null", na = "null", digits = 16)
}

file_hash <- function(path) {
  list(md5 = unname(tools::md5sum(path)))
}

fit_main <- function(opt) {
  for (p in c("rjags", "coda", "jsonlite")) {
    if (!requireNamespace(p, quietly = TRUE)) stop("Missing required R package: ", p)
  }
  dir.create(opt$output, recursive = TRUE, showWarnings = FALSE)
  output <- normalizePath(opt$output, mustWork = TRUE)
  if (file.exists(file.path(output, "joint_posterior.rds"))) stop("Refusing to overwrite an existing fitted posterior; choose an empty output directory")
  full_args <- commandArgs(trailingOnly = FALSE)
  script_arg <- full_args[startsWith(full_args, "--file=")]
  if (length(script_arg) != 1L) stop("Cannot locate runner script")
  script <- normalizePath(substring(script_arg, 8L), mustWork = TRUE)
  jags_file <- file.path(dirname(script), "model_state_space.jags")
  if (!file.exists(jags_file)) stop("Missing companion JAGS model")
  input <- normalizePath(opt$input, mustWork = TRUE)
  contract <- read_contract(input, opt$omit_region, opt$model)
  dat <- contract$data
  started <- Sys.time()
  info <- list(status = "SAMPLING_STARTED", contract_version = "emperor_lagged_attendance_v1",
               input_status = contract$status, model = opt$model, omitted_region = opt$omit_region,
               site_ids = contract$site_ids, region_labels = contract$regions,
               terms = contract$terms, n_sites = dat$n_sites, n_aerial = dat$n_obs_aerial,
               n_satellite = dat$n_obs_satellite, satellite_quality_counts = dat$n_quality,
               original_n_sites = contract$original_n_sites, years = contract$years,
               transition_years = contract$transition_years, mcmc = opt,
               input_file = input, input_hash = file_hash(input), runner_hash = file_hash(script),
               jags_hash = file_hash(jags_file), source_manifest = contract$manifest,
               started_utc = format(started, tz = "UTC", usetz = TRUE),
               packages = as.list(vapply(c("rjags", "coda", "jsonlite"), function(p) as.character(utils::packageVersion(p)), "")),
               R_version = R.version.string, JAGS_version = as.character(rjags::jags.version()),
               numerical_criteria = list(max_nonconstant_Rhat = 1.05, minimum_key_parameter_ESS = 400,
                                          explanation = "Constant nodes identical across all draws/chains have no Rhat; divergent constant chains are nonconstant jointly and fail diagnostics."),
               biological_interpretation = "Lagged association with positive latent adult attendance, not reproduction, recruitment, survival or a causal substrate effect.")
  write_json(info, file.path(output, "fit_status.json"))
  inits <- lapply(seq_len(opt$chains), function(chain) {
    set.seed(opt$seed + chain)
    list(.RNG.name = "base::Mersenne-Twister", .RNG.seed = opt$seed + chain,
         X1_mean = 5000, logX1_tau = 1, r_mean_grandmean_mu = 0,
         r_mean_grandmean_tau = 100, r_tau = 100,
         r_mean = rnorm(dat$n_sites, 0, 0.03),
         log_X = matrix(log(5000), nrow = dat$n_sites, ncol = dat$n_years),
         z_occ = matrix(1, nrow = dat$n_sites, ncol = dat$n_years),
         beta = rep(0, dat$n_terms), sigma_year = 0.1, year_raw = rep(0, dat$n_transitions),
         prob_occ = 0.98, DoS_slope = 0, aerial_tau = 4,
         sat_slope = rep(1, 3), sat_CV = rep(0.2, 3))
  })
  model <- rjags::jags.model(jags_file, data = dat, inits = inits,
                            n.chains = opt$chains, n.adapt = 0, quiet = FALSE)
  adapted <- isTRUE(rjags::adapt(model, n.iter = opt$adapt, end.adaptation = TRUE))
  stats::update(model, n.iter = opt$burnin, progress.bar = "none")
  monitor <- c("beta", "log_X", "N", "z_occ", "r_mean", "year_effect", "sigma_year",
               "X1_mean", "logX1_mean", "logX1_sigma", "r_mean_grandmean_mu", "r_mean_grandmean_sigma",
               "r_sigma", "prob_occ", "DoS_slope", "aerial_sigma", "sat_slope", "sat_CV",
               "RMSE_aerial_observed", "RMSE_aerial_replicated", "zeros_aerial_observed", "zeros_aerial_replicated",
               "RMSE_satellite_observed", "RMSE_satellite_replicated", "RMSE_satellite_observed_quality",
               "RMSE_satellite_replicated_quality", "satellite_occupancy_implied_zeros")
  draws <- rjags::coda.samples(model, variable.names = monitor, n.iter = opt$iterations,
                               thin = opt$thin, progress.bar = "none")
  # The saved object contains simultaneous, labelled draws; annual covariance is preserved.
  saveRDS(list(draws = draws, site_ids = contract$site_ids, region_labels = contract$regions,
               years = contract$years, terms = contract$terms, provenance = info),
          file.path(output, "joint_posterior.rds"), compress = "gzip")
  m <- as.matrix(draws)
  parameters <- colnames(m)
  nonconstant <- vapply(seq_along(parameters), function(j) length(unique(m[, j])) > 1L, logical(1))
  finite_draws <- all(is.finite(m))
  rhat <- setNames(rep(NA_real_, length(parameters)), parameters)
  rhat_upper <- rhat
  ess <- rhat
  diagnostic_errors <- character()
  if (any(nonconstant)) {
    nc <- coda::as.mcmc.list(lapply(draws, function(ch) coda::mcmc(as.matrix(ch)[, nonconstant, drop = FALSE],
                                                                  start = start(ch), thin = coda::thin(ch))))
    gd <- tryCatch(coda::gelman.diag(nc, autoburnin = FALSE, multivariate = FALSE),
                   error = function(e) {diagnostic_errors <<- c(diagnostic_errors, conditionMessage(e)); NULL})
    if (!is.null(gd)) {
      rhat[names(rhat)[nonconstant]] <- gd$psrf[, 1]
      rhat_upper[names(rhat)[nonconstant]] <- gd$psrf[, 2]
    }
    ee <- tryCatch(coda::effectiveSize(nc),
                   error = function(e) {diagnostic_errors <<- c(diagnostic_errors, conditionMessage(e)); NULL})
    if (!is.null(ee)) ess[names(ess)[nonconstant]] <- ee
  }
  qs <- apply(m, 2, stats::quantile, probs = c(0.025, 0.5, 0.975), names = FALSE)
  summary <- data.frame(parameter = parameters, mean = colMeans(m), sd = apply(m, 2, stats::sd),
                        q025 = qs[1, ], median = qs[2, ], q975 = qs[3, ],
                        Rhat = unname(rhat), Rhat_upper = unname(rhat_upper), ESS = unname(ess),
                        constant_across_all_chains = !nonconstant, row.names = NULL)
  summary$MCSE_mean <- with(summary, ifelse(is.finite(ESS) & ESS > 0, sd/sqrt(ESS), NA_real_))
  utils::write.csv(summary, file.path(output, "summary.csv"), row.names = FALSE)
  beta_names <- paste0("beta[", seq_along(contract$terms), "]")
  if (!all(beta_names %in% parameters)) stop("Expected coefficients are absent from sampled variables")
  coefficients <- summary[match(beta_names, summary$parameter), , drop = FALSE]
  coefficients$term <- contract$terms
  coefficients$prob_positive <- vapply(beta_names, function(k) mean(m[, k] > 0), numeric(1))
  coefficients$prob_negative <- vapply(beta_names, function(k) mean(m[, k] < 0), numeric(1))
  coefficients$interval_excludes_zero <- with(coefficients, q025 > 0 | q975 < 0)
  utils::write.csv(coefficients, file.path(output, "coefficients.csv"), row.names = FALSE)

  make_ppc <- function(label, actual, replicated, n) {
    if (n == 0L) return(data.frame(group = label, observations = 0L, observed_discrepancy_median = NA_real_,
                                   replicated_q025 = NA_real_, replicated_median = NA_real_, replicated_q975 = NA_real_,
                                   posterior_tail_probability = NA_real_, diagnostic = "No observations in this quality group"))
    q <- stats::quantile(m[, replicated], c(.025, .5, .975), names = FALSE)
    data.frame(group = label, observations = n, observed_discrepancy_median = stats::median(m[, actual]),
                replicated_q025 = q[1], replicated_median = q[2], replicated_q975 = q[3],
                posterior_tail_probability = mean(m[, replicated] >= m[, actual]),
                diagnostic = "Pr(replicated discrepancy >= observed discrepancy | data)")
  }
  ppc <- rbind(make_ppc("aerial_RMSE", "RMSE_aerial_observed", "RMSE_aerial_replicated", dat$n_obs_aerial),
               make_ppc("aerial_exact_zero_count", "zeros_aerial_observed", "zeros_aerial_replicated", dat$n_obs_aerial),
               make_ppc("satellite_RMSE", "RMSE_satellite_observed", "RMSE_satellite_replicated", dat$n_obs_satellite))
  for (q in 1:3) {
    ppc <- rbind(ppc, make_ppc(paste0("satellite_quality", q, "_RMSE"),
                              paste0("RMSE_satellite_observed_quality[", q, "]"),
                              paste0("RMSE_satellite_replicated_quality[", q, "]"), dat$n_quality[q]))
  }
  utils::write.csv(ppc, file.path(output, "ppc.csv"), row.names = FALSE)

  keys <- c(beta_names, "r_mean_grandmean_mu", "r_mean_grandmean_sigma", "logX1_mean", "logX1_sigma",
            "r_sigma", "prob_occ", "sigma_year", "DoS_slope", "aerial_sigma",
            paste0("sat_slope[", 1:3, "]"), paste0("sat_CV[", 1:3, "]"))
  all_key_present <- all(keys %in% parameters)
  nonconstant_rhat_ok <- any(nonconstant) && all(is.finite(rhat[nonconstant])) && all(rhat[nonconstant] <= 1.05)
  key_ess_ok <- all_key_present && all(is.finite(ess[keys])) && all(ess[keys] >= 400)
  converged <- adapted && finite_draws && nonconstant_rhat_ok && key_ess_ok
  info$status <- if (converged) "FIT_COMPLETE_NUMERICAL_CRITERIA_PASS" else "FIT_COMPLETE_NUMERICAL_CRITERIA_NOT_MET"
  info$inferential_ready <- converged
  info$adaptation_complete <- adapted
  info$retained_draws_per_chain <- vapply(draws, nrow, integer(1))
  info$finite_draws <- finite_draws
  info$all_key_parameters_present <- all_key_present
  info$maximum_nonconstant_Rhat <- if (any(is.finite(rhat[nonconstant]))) max(rhat[nonconstant], na.rm = TRUE) else NA_real_
  info$minimum_key_parameter_ESS <- if (all_key_present && any(is.finite(ess[keys]))) min(ess[keys], na.rm = TRUE) else NA_real_
  info$constant_nodes <- parameters[!nonconstant]
  info$nonfinite_Rhat_nodes <- parameters[nonconstant & !is.finite(rhat)]
  info$diagnostic_errors <- diagnostic_errors
  info$finished_utc <- format(Sys.time(), tz = "UTC", usetz = TRUE)
  info$elapsed_seconds <- as.numeric(difftime(Sys.time(), started, units = "secs"))
  info$satellite_zero_check <- list(observed_exact_zero_records = sum(dat$satellite == 0),
                                    posterior_occupancy_implied_zero_median = stats::median(m[, "satellite_occupancy_implied_zeros"]),
                                    explanation = "Posterior structural-state check, not a continuous-Normal exact-zero PPC.")
  info$inference_caveat <- "Numerical convergence alone is not ecological validation. Inspect PPC and every predeclared region-deletion fit; preserve failures and intervals. No held-out predictive skill or CMIP6 biological projection is established."
  write_json(info, file.path(output, "fit_status.json"))
  capture.output(utils::sessionInfo(), file = file.path(output, "session_info.txt"))
  message(info$status)
  message("Saved simultaneous posterior draws and all coefficient/diagnostic summaries.")
  invisible(info)
}

aggregate_main <- function(opt) {
  if (!requireNamespace("jsonlite", quietly = TRUE)) stop("Missing required R package: jsonlite")
  input <- normalizePath(opt$input, mustWork = TRUE)
  if (!dir.exists(input)) stop("Aggregation input must be a directory containing fit output directories")
  status_files <- list.files(input, pattern = "^fit_status[.]json$", recursive = TRUE, full.names = TRUE)
  if (!length(status_files)) stop("No fit status files found")
  records <- lapply(status_files, function(path) jsonlite::fromJSON(path, simplifyVector = TRUE))
  scalar <- function(x, fallback = NA_character_) {
    if (is.null(x) || length(x) != 1L) fallback else as.character(x)
  }
  fits <- do.call(rbind, lapply(seq_along(records), function(i) {
    x <- records[[i]]
    data.frame(fit_directory = dirname(status_files[i]), model = scalar(x$model),
               omitted_region = scalar(x$omitted_region), status = scalar(x$status),
               input_status = scalar(x$input_status), n_sites = scalar(x$n_sites),
               n_aerial = scalar(x$n_aerial), n_satellite = scalar(x$n_satellite),
               max_Rhat = scalar(x$maximum_nonconstant_Rhat), min_key_ESS = scalar(x$minimum_key_parameter_ESS),
               stringsAsFactors = FALSE)
  }))
  primary <- which(fits$model == "full" & is.na(fits$omitted_region))
  if (length(primary) != 1L) stop("Aggregation requires exactly one primary full-model status, even if that fit failed")
  ready_status <- unique(stats::na.omit(fits$input_status))
  if (length(ready_status) > 1L) stop("Do not aggregate empirical and synthetic runs together")
  expected_regions <- sort(unique(unlist(records[[primary]]$region_labels, use.names = FALSE)))
  if (!length(expected_regions)) stop("Primary fit did not retain region metadata; report its input/compile failure first")
  retained_terms <- unlist(records[[primary]]$terms, use.names = FALSE)
  if (!length(retained_terms)) stop("Primary fit is missing the environmental-term metadata")
  collected <- list()
  pp <- list()
  for (i in seq_along(records)) {
    cf <- file.path(fits$fit_directory[i], "coefficients.csv")
    if (file.exists(cf)) {
      x <- utils::read.csv(cf, stringsAsFactors = FALSE, check.names = FALSE)
      x <- cbind(fits[rep(i, nrow(x)), , drop = FALSE], x)
      rownames(x) <- NULL
      collected[[length(collected) + 1L]] <- x
    }
    pf <- file.path(fits$fit_directory[i], "ppc.csv")
    if (file.exists(pf)) {
      x <- utils::read.csv(pf, stringsAsFactors = FALSE, check.names = FALSE)
      pp[[length(pp) + 1L]] <- cbind(fits[rep(i, nrow(x)), , drop = FALSE], x)
    }
  }
  coefficient_table <- if (length(collected)) do.call(rbind, collected) else data.frame()
  region_rows <- list()
  for (region in expected_regions) {
    idx <- which(fits$model == "full" & !is.na(fits$omitted_region) & fits$omitted_region == region)
    if (length(idx) > 1L) stop("Multiple full-model results for omitted region: ", region)
    for (term in retained_terms) {
      main_row <- if (nrow(coefficient_table)) coefficient_table[coefficient_table$fit_directory == fits$fit_directory[primary] & coefficient_table$term == term, , drop = FALSE] else data.frame()
      omit_row <- if (length(idx) && nrow(coefficient_table)) coefficient_table[coefficient_table$fit_directory == fits$fit_directory[idx] & coefficient_table$term == term, , drop = FALSE] else data.frame()
      val <- function(x, key) if (nrow(x) == 1L && key %in% names(x)) x[[key]][1L] else NA_real_
      main_mean <- val(main_row, "mean")
      omit_mean <- val(omit_row, "mean")
      region_rows[[length(region_rows) + 1L]] <- data.frame(
        omitted_region = region, term = term,
        status = if (length(idx)) fits$status[idx] else "MISSING_PREDECLARED_RUN",
        numerical_criteria_pass = length(idx) == 1L && identical(fits$status[idx], "FIT_COMPLETE_NUMERICAL_CRITERIA_PASS"),
        primary_mean = main_mean, omitted_mean = omit_mean,
        omitted_q025 = val(omit_row, "q025"), omitted_q975 = val(omit_row, "q975"),
        omitted_prob_positive = val(omit_row, "prob_positive"), omitted_prob_negative = val(omit_row, "prob_negative"),
        same_posterior_mean_sign = if (is.finite(main_mean) && is.finite(omit_mean)) sign(main_mean) == sign(omit_mean) else NA,
        stringsAsFactors = FALSE)
    }
  }
  regional <- do.call(rbind, region_rows)
  stability <- do.call(rbind, lapply(retained_terms, function(term) {
    x <- regional[regional$term == term, , drop = FALSE]
    available <- is.finite(x$omitted_mean)
    data.frame(term = term, expected_regions = length(expected_regions),
               available_regional_coefficients = sum(available),
               numerically_passed_region_fits = sum(x$numerical_criteria_pass),
               same_sign_as_primary = sum(x$same_posterior_mean_sign %in% TRUE),
               complete_regional_coefficients = all(available),
               all_regional_numerical_criteria_pass = all(x$numerical_criteria_pass),
               all_regional_posterior_mean_signs_agree = all(available) && all(x$same_posterior_mean_sign %in% TRUE))
  }))
  dir.create(opt$output, recursive = TRUE, showWarnings = FALSE)
  utils::write.csv(fits, file.path(opt$output, "fit_statuses.csv"), row.names = FALSE)
  utils::write.csv(coefficient_table, file.path(opt$output, "all_coefficients.csv"), row.names = FALSE)
  utils::write.csv(regional, file.path(opt$output, "region_deletion_coefficients.csv"), row.names = FALSE)
  utils::write.csv(stability, file.path(opt$output, "region_deletion_stability.csv"), row.names = FALSE)
  if (length(pp)) utils::write.csv(do.call(rbind, pp), file.path(opt$output, "all_ppc.csv"), row.names = FALSE)
  receipt <- list(status = "AGGREGATED_ALL_DISCOVERED_RUNS", primary_fit = fits$fit_directory[primary],
                  expected_regions = expected_regions, fit_directories = fits$fit_directory,
                  primary_numerical_criteria_pass = identical(fits$status[primary], "FIT_COMPLETE_NUMERICAL_CRITERIA_PASS"),
                  missing_region_runs = unique(regional$omitted_region[regional$status == "MISSING_PREDECLARED_RUN"]),
                  failed_or_nonconverged_fit_directories = fits$fit_directory[fits$status != "FIT_COMPLETE_NUMERICAL_CRITERIA_PASS"],
                  caveat = "Every result is retained, including failure. Mean-sign stability is not interval exclusion, held-out predictive skill or biological validation; ice is a reference model. No CMIP6 biological projection is permitted.")
  write_json(receipt, file.path(opt$output, "aggregation_status.json"))
  message("Saved all fits, coefficients, PPC and predeclared region-deletion completeness/sign summaries.")
  invisible(receipt)
}

opt <- parse_cli(commandArgs(trailingOnly = TRUE))
if (opt$aggregate) {
  tryCatch(aggregate_main(opt), error = function(e) {
    message("Aggregation failed: ", conditionMessage(e))
    quit(status = 1L)
  })
  quit(status = 0L)
}
# Do not let a failed repeat invocation overwrite the status of an existing
# posterior. Failures during this new invocation still retain their own status.
posterior_existed_before_call <- file.exists(file.path(opt$output, "joint_posterior.rds"))
tryCatch(fit_main(opt), error = function(e) {
  dir.create(opt$output, recursive = TRUE, showWarnings = FALSE)
  if (!posterior_existed_before_call && requireNamespace("jsonlite", quietly = TRUE)) {
    status_path <- file.path(opt$output, "fit_status.json")
    failure <- if (file.exists(status_path)) tryCatch(jsonlite::fromJSON(status_path, simplifyVector = FALSE), error = function(e) list()) else list()
    failure$status <- "FIT_EXECUTION_FAILED"
    failure$inferential_ready <- FALSE
    failure$error <- conditionMessage(e)
    failure$model <- opt$model
    failure$omitted_region <- opt$omit_region
    failure$occurred_utc <- format(Sys.time(), tz = "UTC", usetz = TRUE)
    jsonlite::write_json(failure, file.path(opt$output, "fit_status.json"), auto_unbox = TRUE,
                         pretty = TRUE, null = "null", na = "null")
  }
  message("Fit failed: ", conditionMessage(e))
  quit(status = 1L)
})
