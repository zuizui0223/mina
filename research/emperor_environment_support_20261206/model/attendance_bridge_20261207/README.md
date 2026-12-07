# Historical warm and fresh years and emperor penguin adult attendance

This exploratory comparison asks how the estimated annual growth of a colony's positive latent adult attendance index changes for a temperature–salinity combination that occurred in its historical range. The motivating observation in the Pygoscelis GCB draft is physical: projected austral-summer model fields often lose a local temperature and salinity match together. The emperor comparison uses another species, annual environmental averages and historical measurements. It tests a related biological question with its own spatial and temporal support.

## Findings

The original workbooks contain **111 retained aerial counts and 272 satellite area observations** on the final 27-colony, eight-region roster. They cover 237 measured colony-years during 2009–2018. Of 243 possible one-year transitions across that roster, 189 have a retained measurement at both ends. Among them, 39 transitions in 21 colonies and seven regions followed a locally warm, fresh year. The region-balanced average anomaly in those years was +0.154 °C and −0.142 in the source salinity units. The Amundsen region had six adjacent measured transitions and none with both anomalies. Pointe Géologie accounts for 83 of the 111 aerial records, so observation calibration is geographically uneven.

For that observed combination, the full model's estimated difference in the following annual growth multiplier was **+2.3%** (posterior median, 95% credible interval **−12.6% to +19.2%**, probability of a positive contrast 0.612). Omitting one region at a time yielded medians from −7.7% (omitting the Bellingshausen Sea) to +7.8% (omitting the West Indian Ocean). All eight 95% intervals included zero. Evidence covers a plausible range of decreases and increases in attendance.

In the original prespecified full model, the log-growth coefficients per pooled within-colony SD were −0.016 for temperature (95% credible interval −0.158 to +0.124) and −0.054 for salinity (−0.143 to +0.036). Salinity medians were negative under all eight region deletions, but every interval included zero. Temperature medians changed sign across deletions; every interval included zero. All ten frozen fits passed the run's numerical diagnostics. Cross-region omission measures sensitivity to the training sample; these results establish no out-of-sample prediction of attendance.

![Full model and region-deletion posterior comparisons](warm_fresh_attendance.png)

[Conditional contrasts](conditional_attendance.csv) · [Original coefficients](empirical_coefficients.csv) · [Numerical checks](fit_diagnostics.csv) · [Observed regional support](region_support.csv) · [Source-workbook check](observed_pair_receipt.json).

## Design and sources

We used the [frozen empirical fit](https://github.com/zuizui0223/mina/actions/runs/47729767048) from commit `e3c3c7793ec7d11e360c9439298594ecb6d77f15`. Its likelihood combines dated adult aerial counts and satellite estimates of occupied area and accounts for season, image quality and unobserved states. The local fast-ice measure is from within 3 km. Ocean conditions come from the fixed 2–100 km footprint. Exposure in calendar year t predicts the transition from t to t+1. Source definitions and priors are in the [model protocol](../MODEL_PROTOCOL.md). Biological source: [LaRue et al. measurement archive](https://github.com/davidiles/EMPE_Global/tree/13f71112da43c1fd082273677757b41c550457ed).

We checked the site, date, source row and existence of a finite, nonnegative measurement in both original workbooks against the frozen inclusion flags. We reconstructed each site's annual observation schedule and both endpoints of each adjacent-year pair. This independently checks the linkage after accepting the original inclusion rule. Unequal numbers of surveys do not create extra colony-years.

The next calculation was specified after looking at the two marginal coefficients. It uses the model's existing additive mean structure. First retain transitions with actual surveys at both endpoints, then select exposures above the colony's 2009–2017 mean temperature and below its mean salinity. Average observed anomalies equally by year within each represented colony, then by colony within each represented source region, then equally across those regions. The selection describes an empirical climate contrast. All fitted coefficients still use the original full roster and observations.

For each simultaneous posterior draw compute `100 * expm1(beta_T * mean_zT + beta_S * mean_zS)`. This is the percentage difference in the modeled annual growth multiplier of positive attendance relative to both anomalies set to zero at the same colony, holding ordinary ice, fast ice, site and year terms equal. It excludes occupancy changes. It preserves posterior covariance and expresses a geometric-mean contrast. It does not estimate a temperature-by-salinity interaction or compare observed raw counts between groups. Apply the identical anomaly vector to every already fitted regional deletion to assess sensitivity of the coefficients. These are dependent comparisons and do not measure forecasting skill.

## Reproduction

Run in a checkout containing the pinned source commit, with GitHub CLI access to its archived artifacts, Python with NumPy, pandas and openpyxl, and R. Use a private scratch directory for the posterior extracts.

```sh
python prepare_draws.py /path/to/scratch --rscript Rscript
python check_observed_pairs.py /path/to/mina observed_pair_receipt.json
python analyze_bridge.py /path/to/mina /path/to/scratch .
python plot_bridge.py .
```

The last step uses Matplotlib. The preparation checks the run version, artifact size and SHA-256, reads the nine sets of joint temperature/salinity draws and the ten-fit diagnostic aggregate. The analysis reproduces both marginal interval endpoints and medians per fit before forming a paired contrast. Reproduction after the workflow archives expire requires retained copies with matching hashes. This report shares only aggregate results, code and receipts.
