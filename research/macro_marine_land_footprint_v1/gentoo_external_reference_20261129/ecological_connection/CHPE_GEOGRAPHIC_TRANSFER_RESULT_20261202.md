# Stage-mixed CHPE geographic transfer — executed 2026-12-02
Separate stage-mixed breeding-period diagnostic, frozen code 6077310debe73c77bd2a9dcbe793b71816aff9b1/workflow 8022a97c18f4b085d30154288df34d8714679d10. Successful run 46891129702/job 143495221883; artifact 15609156995 (9837 bytes; SHA256 f7cf18b0559acc07e77c85301eb56d23c19d3d7a003e6e463166b9a54d85136c). Published colony coordinates from Phillips et al. 2021 author's code. Same EN4 snapshot, OSI grid, distance-ring conditional likelihood and weighting as earlier niche transfer. Exact unique metadata IDs; both endpoints within 10km of source colony; no stage imputation. 194 eligible before environment, 193 after (Laurie 43, Monroe 43, Signy 107).
| Held site | train/test n | linear gain | quadratic gain | marginal coverage |
|---|---:|---:|---:|---:|
| Laurie |150/43|-.033261|-.006970|1|
| Monroe |150/43|+.000913|-.109232|1|
| Signy |86/107|+.006979|-.294153|.753145|
Primary gate FAILED; quadratic 0/3 positive. Gains in nats per fix relative to ring-uniform baseline, not significance. 
| Train -> held | season | train/test n | linear gain | quadratic gain | marginal coverage |
|---|---:|---:|---:|---:|---:|
| Signy -> Laurie |2011|10/43|-.132019|-.054927|.626266|
| Laurie -> Signy |2011|43/10|-.011606|+.032993|1|
| Signy -> Monroe |2015|21/43|+.004621|-.492903|1|
| Monroe -> Signy |2015|43/21|+.016464|-.060853|.988931|
Same-season linear gains 2/4 positive but small, 2/4 negative. Stage composition still confounded. Signy-only stage-known temporal transfer preserved separately; no evidence for stage-specific geographic transfer. No independent study replication (same BAS archive). 
Source QC: 313 files; 68 Powell files with PI### prefix have no exact ID match but metadata has 68 PIC### IDs. Two SIC005 duplicates excluded. This is a plausible provider naming discrepancy, not a verified join; check full ID normalization AND both instrument identifiers AND deployment dates/return anchor before any Powell outcome. Existing exact-ID results remain frozen even if repaired. No raw rows or future SDM. Literature guard: Warwick-Evans et al. 2018 established static-geometric habitat model transfer; their models are not refitted here. No claim that all habitat models fail, only this conditional climate-only model. No manuscript change.
