# Signy behaviour | feasibility and reproduction

The [fixed analysis plan](../signy_behaviour_plan/) and the GCB 06 candidate are unchanged. The [workflow](../../.github/workflows/signy-ab.yml) runs independent jobs. A successful runner can report insufficient coverage or blocked access. Read the summary before interpreting results. A code or download error is a technical failure.

## A — bottom undulations

Follow the workflow from a clean checkout with Python 3.12. The BAS source manifest has 325 SHA-256 checks. inventory.py reports timing and numeric increments without using behavioural endpoints. A minimum numeric increment is not verified pressure resolution. The selected deployment header, pressure units and calibration must be checked independently. The source descriptions list multiple instrument configurations. Do not guess them from tag identifiers or substitute a setting from a different study.

The analysis reruns the original Table B1 counts and checks the 111/150 benchmark. build.py uses the checksum-pinned code of signy_band/check.py to generate evaluate.py inside the temporary work directory. It retains the earliest maximum of tied eligible excursions and the associated complete pressure segment. The timestamp, position and raw pressure series stay on the runner. The test suite uses synthetic profiles. Never publish raw GPS or pressure series.

verified.csv is intentionally empty pending documentation. A row requires deployment, instrument and configuration, source-confirmed resolution in dbar, UTC verification and a reference to documentation. Verify pressure units before adding rows. Keep only audited rows. Do not score based on nominal one-second sampling alone. Re-run from an audited commit without changing thresholds.

In cascade.csv, band is the number of qualifying dive maxima. cadence, unverified, missing, short, none and event are mutually exclusive counts in that order. n, timely10, eligible and positive count deployments. timely10 counts deployments with at least ten dives meeting timing requirements, prior to the instrument gate. With no eligible deployments, event and positive columns are structural zeroes and no proportion can be estimated.

## B — subset access only

Use Copernicus Marine account credentials in private Actions secrets COPERNICUSMARINE_SERVICE_USERNAME and COPERNICUSMARINE_SERVICE_PASSWORD. Never commit credentials or paste them into an issue. Run the workflow on a trusted branch. Without credentials the workflow checks only the public catalogue and explicitly reports the block. With credentials it requests GLORYS12V1 mlotst around Signy for November through March in four seasons. It checks daily coverage, metres and some valid ocean data. Only metadata and checksums are logged. No slope is fitted. Check returned version, attributes, time basis and spatial match coverage before any pairing.

## Documentation

* BAS release https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F02020
* Instrument options https://cefastechnology.co.uk/products/data-storage-tags/g5
* Separate camera study https://doi.org/10.5061/dryad.x69p8czmk
* Daily ocean product https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/services

## 18 December 2026 result

[Actions run 50261037191](https://github.com/zuizui0223/mina/actions/runs/50261037191) ran [this code](../signy_ab/) at 8422f7815fdf878b17adab2030f6b350b640caef. The source files passed all 325 checks, synthetic tests passed and the B1a summary was byte-identical. Downloaded artifact SHA-256 511fe33f117f9862261f330a91a538d4a147cf923abc9ccdc5a910a7b61be2f6.

A failed its coverage requirement even before pressure verification. Of 6,245 qualifying maxima in 105 deployments, 5,090 failed timing. Only 19 deployments (3 in 2011/12, 16 in 2015/16) had ten or more of the remaining 1,155 dives. The plan requires at least 20. Additional checks can only decrease this number. No deployment-specific confirmation of pressure resolution was available. No undulation outcome was estimated. See cascade.csv. The previous figure of 81 deployments refers to repeat maxima before timing checks.

B found mlotst in the 202311 version of cmems_mod_glo_phy_my_0.083deg_P1D-m. Neither Actions credential was configured. No ocean data were downloaded or slopes estimated. The camera study public metadata describes 770 dives and 2-second sampling. No study outcome was scored. It must remain separate from A.
