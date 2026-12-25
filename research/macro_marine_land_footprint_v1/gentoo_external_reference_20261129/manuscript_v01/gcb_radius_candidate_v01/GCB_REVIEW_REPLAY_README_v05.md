# Radius manuscript v0.5: reference and aggregate-replay instructions
The 27-model physical analysis is frozen; this is a bounded technical review, not a new scientific analysis. The prior v0.5 author-review package (run 47129711028, artifact 15734642530) completed with 243/243 metadata hash matches and 81/81 official experiment-collection citation records. Exact SHA256: e08939a3e08bc691fa7a2e9e53ddfa38ed0ef942fab41d10ebd51254fe1809bc.

## Reproduce headline numbers with approved access to the existing aggregates
From an authorized repository session, retrieve these exact artifact archives, confirm their SHA256 and internal manifests, and extract each into a separate folder:
| Folder | Artifact | SHA256 |
|---|---:|---|
| full | 15697027445 | ea75a743b3cc32409033911fc8ad2944a9415f2d30974d43e6087c14ca75ba42 |
| strict | 15733976925 | 0ecd4e72fa926806c041812677c44bb43b6d08dff8caa2535343a16632c768f9 |
| readback | 15732269023 | 48a353d3c52e82ad490063c29e53a895824bdaa2dd48bf126fd14a5a86bf4ba1 |

Run `python replay_radius_headlines.py full strict readback result` with Python 3.12. The script uses only the standard library. It recalculates the main cohort scenario means, signed shifts and same-tile 100/75-km sensitivity from model-level tables, checks the transition partition identities, and checks the archived full-coast block receipt. It does not recalculate spatial blocks from source rows, extract native climate grids or replay GPS/reproductive analyses. Undefined conditional means are not imputed. Artifact links have finite retention and are not an anonymous persistent archive. This workflow does not grant reviewers repository access. Authorized persistent access and data/provider permissions remain a submission gate.

## References
`audit_radius_references.py` queries exact DOI metadata from Crossref and DataCite and reports unresolved or inconsistent entries as HOLD. The DOI roster contains the eleven cited framing articles, the MAPPPD methods paper, and eight source dataset DOI records from the exact earlier provenance. No replacement DOI is inferred. MAPPPD edition and EN4 specific source/version/correction and access receipts remain separate. Registry metadata is not a substitute for dataset licence or source-version verification.

## Publication hold
No new native grids, raw GPS tracks, raw nests or protected colony rows are included in the review audit output. No public data deposit, author approval, reviewer contact, or journal submission. Continue only with author review, appropriate provider/source attribution and a lawful approved reviewer-access route. No additional climate sensitivity or biological outcome search.
