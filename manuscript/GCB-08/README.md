# Vertical ocean structure shapes how much familiar water breeding penguins can reach

Global Change Biology · Draft 08r2 for author review · 20 December 2026

|Document|Read|Edit|
|---|---|---|
|Main text|[PDF](mina_GCB_manuscript.pdf)|[Word](mina_GCB_manuscript.docx)|
|Biology supplement including Tables B4–B7|[PDF](mina_GCB_biology.pdf)|[Word](mina_GCB_biology.docx)|
|Cover letter|[PDF](mina_GCB_cover_letter.pdf)|[Word](mina_GCB_cover_letter.docx)|
|Regional appendix unchanged from 06|[PDF](mina_GCB_regional_appendix.pdf)|[Word](mina_GCB_regional_appendix.docx)|

## Revision 08r2 · Author review

[Internal reading guide and provisional reviewer list in Japanese](SUPERVISOR_REVIEW_JA.md) — exclude from submission. Conflicts have yet to be checked against the complete author list.

The 204-word abstract and one-page cover letter ask how search depth changes physical exposure within a fixed radius. The manuscript is now 22 pages. Biology Supplement sections 11–14 retain regional detail and sensitivity analyses. No new analyses were run. The 99.9% result is conditional on recovery at another depth near Palmer. The scenario comparison uses the wider 90-tile region. Neither result predicts feeding success.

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
