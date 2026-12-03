# GCB radius manuscript v0.6 — internal author-review and portable aggregate replay
This is the same frozen scientific analysis as v0.5. The author-review manuscript adds 12 checked article references and eight DOI dataset records, and retains the already reconciled 81 CMIP6 collection references and 243 input-store records. Nine articles were registry-verified; three were resolved using publisher/public catalogue records after Crossref throttling (original failures retained in reference_receipt_v06.json). Dataset registry identity is not source-edition or licence clearance. MAPPPD and EN4 edition/access details remain open.

## Run the portable replay
Within the extracted internal review package:
```sh
cd aggregate_replay
python replay_radius_headlines.py full strict readback fresh_result
```
Python 3.12; standard library only, no external downloads required. The three inputs are the already verified model-level summary tables and full-coast readback receipt. The output must agree with result/aggregate_replay_receipt.json. It checks scenario means, transition identities, signed conditional distance estimates, 100/75-km shared-tile summaries, and the archived block receipt. It does not recompute spatial blocks, native fields, GPS tracking or reproduction. The package contains aggregate model-level summaries only; no individual observations, exact colony rows, raw native grids or marine centre arrays. Keep this internal until source and contributor clearance; the package is not an approved public deposit.

## Submission status
Primary physical analysis complete. No new scientific hypotheses or biological response claims. Author approval, correct affiliation/funding/CRediT/competing interests/AI disclosure, journal-specific review requirements, exact source-specific credits and lawful persistent reviewer access remain outstanding. Full anonymous/native-source replay is not established. No public deposit or submission. Prior GCB/DDI and radius versions preserved. Source artifact receipts in the evidence ledger and earlier audit; figure bytes preserved from v0.5. 
