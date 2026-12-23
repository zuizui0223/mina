# GCB-08r8 · Submission preflight (author review)

**Vertical foraging flexibility can partly buffer climate exposure in breeding penguins**

The scientific estimates and r7 compact SI structure are frozen. This revision harmonises the panel labels in Figures 2 and 4, aligns body/caption/SI references, and separates the six cover-letter answers from internal reviewer suggestions. Plot changes are restricted to panel-label regions; the build asserts zero changed pixels outside those regions. The complete 76-page archive remains available.

- [Manuscript PDF](mina_GCB_manuscript.pdf) · [Word](mina_GCB_manuscript.docx) · [Consolidated SI](mina_GCB_supporting_information.pdf) · [Technical archive](mina_GCB_technical_archive.pdf)
- [Cover responses](mina_GCB_cover_letter.pdf) · [Author sign-off (internal)](author_review/AUTHOR_SIGNOFF.md) · [Source clearance](author_review/SOURCE_CLEARANCE.csv) · [Indexed evidence inventory](author_review/INDEXED_EVIDENCE_INVENTORY.csv) · [Deposit preflight](author_review/DEPOSIT_PREFLIGHT.json)
- [Build and verification](https://github.com/zuizui0223/mina/actions/runs/51289768284). The first preflight correctly detected that the public snapshot intentionally omits its data files. The private `mina_v023_author_review.zip` was recovered and independently checked (409/409 original manifest hashes, 71/71 indexed rows; no missing entries). The revised build cross-checks the local verification metadata against the index; no private data are uploaded. B2 code is pinned to `6456804f3d93c39d12f205d1c9fd1b585703e4f9` on its analysis branch. See Actions before using generated files.
- No journal submission or public persistent deposit has been performed. Author approval, permissions, code licence, DOI and reviewer access remain unresolved. GCB submission is free format; see [author instructions](https://onlinelibrary.wiley.com/page/journal/13652486/homepage/forauthors.html) for current requirements.

## Historical r7 record

# GCB-08r7 · Consolidated supporting information (author review)

**Vertical foraging flexibility can partly buffer climate exposure in breeding penguins**

The reviewer-facing SI is now a single PDF with a linked contents page: physical and regional methods summary, complete biological analyses (including null results and all sensitivity analyses), and directly cited supporting figures and table. The full four r6 appendices (76 original pages) remain intact in the separately bookmarked technical archive. Source r6 is frozen on its own branch. No climate, movement or statistical estimates have been changed.

- [Main manuscript PDF](mina_GCB_manuscript.pdf) · [Word](mina_GCB_manuscript.docx)
- [Consolidated SI](mina_GCB_supporting_information.pdf) · [Technical archive](mina_GCB_technical_archive.pdf) · [Editable biological section](mina_GCB_biology_review.docx)
- [Submission responses](mina_GCB_cover_letter.pdf) · [Manifest](SI_MANIFEST.json) · [Build code](consolidate_si.py) · [Actions](https://github.com/zuizui0223/mina/actions/runs/51001690559)
- Correction: 36.4% versus 8.2% is the paired 25% depth/radius comparison across **12** Adélie deployments; the distinct repeated-dive analysis has **11** qualifying deployments. Corrected abstract, results and Figure 3, not estimates.
- For submission, use the consolidated SI as the primary supplement and make the technical archive and indexed original tables accessible to reviewers; if access to GitHub is restricted, upload them as additional reviewer-accessible material. Permanent DOI, reuse permissions, licence, author declarations and final author approval remain pending. No external deposit or journal submission was made.

## Historical r6 record

# GCB-08r6 · Submission candidate (author review)

Current title: **Vertical foraging flexibility can partly buffer climate exposure in breeding penguins**

- [Build workflow](../../.github/workflows/gcb08-r6.yml) / [Revision code](submit_r6.py) / [Actions run](https://github.com/zuizui0223/mina/actions/runs/50996376977).
- Source: checksum-verified 08r5 artifact, no new climate or movement estimates. Four numbered main figures focus on vertical displacement, observed foraging depth, directional opportunity and time, and residual exposure/spatial support. Original main figures 3–6 are preserved in extended supporting figures E1–E4.
- Main text, Biology supplement, regional appendix, extended figures and cover letter are rendered by Actions. Download its artifact after the run succeeds.
- Author-review status: author names/affiliations/contact, ORCID, funding, competing interests, authorship/contributions, AI disclosure verification, conflict checks for provisional reviewers, and permanent archive DOI/licence/permissions remain pending. The original 30-page physical supplement is included unchanged by the current workflow. Its machine-readable tables and source versions remain at [physical supplement table index](../GCB-02/support/v0.23/TABLE_INDEX.csv); check these links and permissions in the final submission package.
- GCB checklist: https://onlinelibrary.wiley.com/pb-assets/assets/13652486/docs/GCB-initial-submission-checklist-DEC%202025-1764746800740.pdf
- No submission, public data deposit, or reviewer contact was undertaken.

## Supporting information reading guide

1. Physical supplement: original ST/SR definitions and Tables S1–S14, including S6–S7 source inventory; [original PDF](../GCB-02/support/v0.23/mina_v023_supporting_information.pdf).
2. Biology supplement: B1–B11 (including B1a), observed dive/feeding data, B2 null and time budgets; sections 15–16 contain the local native/coarsened results.
3. Regional appendix: geographic and physical sensitivity, including Ross Sea Table R1.
4. Extended figures E1–E4: repeated-dive sensitivity and broad surface context previously in main Figures 3–6.

These files preserve distinct reference populations. They are not independent replicates or a single pooled analysis. SI compression and final citation/permission checks remain author-review tasks.

## Previous versions (historical record)

# Vertical foraging flexibility can partly buffer climate exposure in breeding penguins

Global Change Biology · Draft 08r5 for author review · 20 December 2026

|Document|Read|Edit|
|---|---|---|
|Main text|[PDF](mina_GCB_manuscript.pdf)|[Word](mina_GCB_manuscript.docx)|
|Biology supplement including Tables B4–B11|[PDF](mina_GCB_biology.pdf)|[Word](mina_GCB_biology.docx)|
|Cover letter (08r3, unchanged)|[PDF](mina_GCB_cover_letter.pdf)|[Word](mina_GCB_cover_letter.docx)|
|Regional appendix unchanged from 06|[PDF](mina_GCB_regional_appendix.pdf)|[Word](mina_GCB_regional_appendix.docx)|

## Revision 08r5 · Same-model spatial grain

The same 23 chinstrap trips and exact CESM-HR fields were scored at native grain and 0.25°, 0.5° and 1° wet-area aggregation, at two origins. Fixed native references, tolerance, trip geometry and time costs; no interpolation or change in model/scenarios. Native scores reproduced. Five-column support dropped from 19 to 6/3 at 0.25°, 1/1 at 0.5°, 0/0 at 1°. Under the standard q90 tolerance 0.25° paired median loss was unchanged. Under half-q90 tolerance, the two-column matched-trip paired loss increase at 0.25° was +3.9 [0.8, 7.0] or +6.0 [2.6, 9.1] percentage points (8 or 17 trips). Both origins had greater depth-over-radius efficiency advantage. This is a representation effect, not dynamic-model resolution attribution. Full results in section 16 and Tables B10–B11. The cover letter is unchanged and needs title alignment before submission.

[Coarsening Actions run](https://github.com/zuizui0223/mina/actions/runs/50627859936) · [Analysis code](../../research/signy_highres/coarsen.py) · [Result JSON](coarsen_results.json) · [Trip scores](coarsen_trip_scores.csv) · [Integration script](grain.py)

## Revision 08r4 · Central-place foraging and optimal diving

The introduction, abstract, methods, results and discussion now link central-place foraging and optimal diving to time costs in the *same* 23 Signy chinstrap excursions. The regional SSP ensemble remains primary for climate exposure; the single-member CESM-HR RCP test is a local sensitivity, not a replacement. At genuine local resolution, 22/23 excursions gained distinct native columns on horizontal expansion, and 19 met the five-column threshold. Under the pre-fixed primary local tolerance, 17/19 had no high-emissions loss to recover. With the pre-fixed narrower tolerance, high-only recovery was 83.9% for depth versus 21.4% for distance, and the deployment-weighted paired unconditional advantage was 116.5 percentage points per additional hour (95% interval 66.1–152.0). These are time-normalised physical opportunities, not prey intake or an energetic optimum. Supplement section 15, Tables B8–B9, presents all tolerance choices, sample support and season-deletion sensitivity. The regional appendix and 08r3 cover letter are unchanged.

[Local high-resolution analysis](../../research/signy_highres/RESULTS.md) · [Direct replay](https://github.com/zuizui0223/mina/actions/runs/50605501898) · [Independent exact replay](https://github.com/zuizui0223/mina/actions/runs/50606121918) · [Integration script](foraging.py) · [Aggregate data](highres_results.json) · [Build workflow](../../.github/workflows/gcb08-r4.yml)

To rebuild, run build.py, revise_b2.py, streamline.py, ecology.py, then foraging.py in this directory with the archived inputs. The script checks the aggregate checksum and primary denominators before editing. Render only the two revised files; keep the 08r3 cover letter and regional appendix unchanged.

## Revision 08r3 · Author review

[Internal reading guide and provisional reviewer list in Japanese](SUPERVISOR_REVIEW_JA.md) — exclude from submission. Conflicts have yet to be checked against the complete author list.

How can a parent keep foraging near its chick as ocean conditions change? The 205-word abstract and cover letter compare deeper dives with longer journeys. In the Adélie comparison, increasing depth by 25% recovered 36.4% of conditions lost under high emissions alone, versus 8.2% for increasing radius by 25%. Both recovered less than 3% of conditions lost in both scenarios. These are projected opportunities, with no assumption of equal energetic cost.

[Build 08r3](https://github.com/zuizui0223/mina/actions/runs/50596571403) · [Workflow](../../.github/workflows/gcb08-r3.yml) · [Ecological revision](ecology.py) · [08r2 archive](https://github.com/zuizui0223/mina/tree/4b1c3f632127c54823b26ae05ef43180a5d93d1d/manuscript/GCB-08)

For 08r3, run ecology.py after streamline.py before rendering the documents using the 08r3 workflow.

## Revision 08r2 The manuscript is now 22 pages. Biology Supplement sections 11–14 retain regional detail and sensitivity analyses. No new analyses were run. The 99.9% result is conditional on recovery at another depth near Palmer. The scenario comparison uses the wider 90-tile region. Neither result predicts feeding success.

[Build 08r2](https://github.com/zuizui0223/mina/actions/runs/50590612689) · [Workflow](../../.github/workflows/gcb08-r2.yml) · [Editing script](streamline.py) · [Previous version 08r1](https://github.com/zuizui0223/mina/tree/f5233312d6b7e5793960d57789096e88d9bbc383/manuscript/GCB-08)

To rebuild 08r2, run build.py, revise_b2.py and streamline.py in order from this directory with the archived inputs and draft 06 templates. Follow the 08r2 workflow to render the three revised documents and verify the outputs. The regional appendix is unchanged.

## Revision 08r1 · Signy daily mixed-layer analysis

The abstract, introduction, methods, results, discussion and data statement now distinguish depth overlap from daily adjustment of dive depth. Biology Supplement section 10 describes why the original pooled resampling failed before outcome access. Tables B6 and B7 report both exploratory time assumptions and all season omissions. The cover letter and regional appendix retain the earlier text.

At Signy the estimated changes in median dive maximum per 10 m of mixed-layer deepening were −0.04 m (95% interval −6.10 to 6.06 m) and +0.62 m (−4.53 to 5.21 m). The archived time zone remains unresolved. Neither scenario establishes the direction of association or rules out a biologically meaningful response.

[Analysis record](https://github.com/zuizui0223/mina/blob/6456804f3d93c39d12f205d1c9fd1b585703e4f9/research/signy_b2/DUAL_RESULTS.md) · [Aggregate input](B2_report.json) · [Revision script](revise_b2.py) · [Document workflow](../../.github/workflows/gcb08-b2.yml) · [Build 08r1](https://github.com/zuizui0223/mina/actions/runs/50589935579) · [Original draft 08](https://github.com/zuizui0223/mina/tree/5eb0b58e1712273cab077b4fb527e45fb0f07e9f/manuscript/GCB-08)

To restore 08r1 from the archived camera tables, run build.py followed by revise_b2.py in this directory and render the manuscript and biology supplement with LibreOffice. The revision checks the B2 report against its archived digest. Use the 08r1 workflow to preserve the original cover letter and regional appendix.

## Camera analysis inherited from draft 08

Of 34 filmed chinstrap penguins entering 40 to <50 m, 28 showed apparent captures there on multiple dives. Nearly half of all apparent captures in that band occurred on dives reaching 50 m or deeper (1,190/2,613). The denominator is events. The corresponding dive count is 240 of 560 dives reaching at least 50 m and entering the band.

The [event-depth comparison](../../research/signy_camera/effort.md) is exploratory. The camera sites at Monroe and Powell are distinct from Signy and Palmer. Directed head strikes can be counted without confirmed ingestion. The timing check reduces 34 birds with at least one event to 33 in either shift. Comparisons with adjacent bands do not establish preference or predict future feeding success.

## Original camera replay

[Actions run](https://github.com/zuizui0223/mina/actions/runs/50553677187) · [Workflow](../../.github/workflows/gcb08.yml) · [Camera replay](replay.R) · [Document builder](build.py)

The workflow fetches the [published input revision](https://github.com/ChrisOosthuizen/PenguinWiggles/tree/54d33724231ad45ab8a0eed0ed41f274935690f3) from Oosthuizen et al. (2025), doi:10.1016/j.jembe.2025.152115. It runs orkney.R via effort.R, reconciles all 2,458 dives, checks the new counts and rates, and renders Word and PDF files. Re-run the build from Actions or push changes to a listed source path. The original camera workflow targets review/gcb-08. No Dryad login or Signy camera files are needed.

As in [draft 07](../GCB-07/README.md), the builder uses the verified [06 templates](../GCB-06/README.md). Earlier ocean calculations are inherited. The checksums validate the supplied files, while dates and PDF metadata may differ between builds.

[Depth bands](bands.csv) · [Maximum depth](maxdepth.csv) · [Birds by band](bird_band.csv) · [Rates](rates.csv) · [Paired contrasts](paired.csv) · [Timing](timing.csv) · [Checksums](SHA256SUMS)

Author details, declarations, data permissions and submission approval remain pending.
