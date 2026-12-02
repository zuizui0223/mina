# DDI v0.18 exposure totals and GLORYS source check

2 December 2026. This audit concerns the climate exposure figures and Table 1 carried into manuscript v0.18.

| Period | Mapped rock area meeting the criterion, SSP2-4.5 / SSP5-8.5 | Recorded breeding tiles meeting the criterion, SSP2-4.5 / SSP5-8.5 |
|---|---:|---:|
| 2041–2060 | 20.375% / 24.246% | 37 / 46 |
| 2081–2100 | 32.652% / 49.432% | 56 / 77 |

At least 22 of 27 models had to flag joint marine climate novelty. Area percentages weight each of the 1,362 coastal tiles by its projected mapped rock area (2,924.778 km² in total). Breeding-record counts give each of 108 distinct recorded tiles one vote. The late-period count partitions into 56 meeting the criterion under both scenarios, 21 under high emissions only, zero under moderate emissions only and 31 under neither. All 21 high-only tiles required sea-ice concentration clipping in at least one late scenario/model field. Species labels overlap.

The archived tile flags were joined to mapped areas and breeding records by tile ID. Recalculated percentages agreed with the archived primary summary to within 1e-9 percentage points. The SVG numeric labels and Table 1 were checked in the archived v0.11 package. The v0.18 change record documents the retained climate figures and table. The final v0.18 Word text and layout were outside this check. The [full-precision totals](verified_totals.json) give scenario values in SSP2-4.5, SSP5-8.5 order. Each species entry gives those two counts followed by its recorded-tile denominator.

Sources: [27-model projection](https://github.com/zuizui0223/mina/actions/runs/46583945938/artifacts/15457205010), [figure and table archive](https://github.com/zuizui0223/mina/actions/runs/46621258948/artifacts/15471329958), [input frame and archive digests](https://github.com/zuizui0223/mina/blob/c3f99ed7/.github/workflows/ddi-first-shot-v11.yml), [v0.18 revision record](V18_MANUSCRIPT_AND_REPLAY_RESULT.md).

## Copernicus Marine

The Licence link on the [GLORYS12V1 product page](https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/description) led to the full [service agreement and licence annex](https://marine.copernicus.eu/user-corner/service-commitments-and-licence). Direct retrieval returned HTTP 200. SHA-256 of the retrieved HTML was `fa471fd30817544a726f6da23473993aa902a85e7a44b53bb67d34a65b18b9f9`.

Annex sections 1 and 2.2 cover creation and distribution of value-added products and derivative works under the licence terms. Sections 2.3–2.4 require attribution and DOI credit, with visible credit on the home or product-access page. Section 2.6 requires records tracing use, availability of those records on reasonable notice, and propagation of the requirement in downstream licences. The EU retains rights in the source product under section 3. The relevant product DOI is [10.48670/moi-00021](https://doi.org/10.48670/moi-00021). Use the [official credit guidance](https://help.marine.copernicus.eu/en/articles/4444611-citing-copernicus-marine-products-and-services) for publication and derived data.

The published terms are now documented. The candidate repository still needs the applicable notices, contributor approvals and verification of anonymous download before submission.
