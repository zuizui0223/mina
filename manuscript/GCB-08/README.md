# Vertical ocean structure shapes how much familiar water breeding penguins can reach

Global Change Biology · Draft 08 for author review · 20 December 2026

|Document|Read|Edit|
|---|---|---|
|Main text|[PDF](mina_GCB_manuscript.pdf)|[Word](mina_GCB_manuscript.docx)|
|Biology supplement including Tables B4 and B5|[PDF](mina_GCB_biology.pdf)|[Word](mina_GCB_biology.docx)|
|Cover letter|[PDF](mina_GCB_cover_letter.pdf)|[Word](mina_GCB_cover_letter.docx)|
|Regional appendix unchanged from 06|[PDF](mina_GCB_regional_appendix.pdf)|[Word](mina_GCB_regional_appendix.docx)|

## What changes in draft 08

Of 34 filmed chinstrap penguins entering 40 to <50 m, 28 showed apparent captures there on multiple dives. Nearly half of all apparent captures in that band occurred on dives reaching 50 m or deeper (1,190/2,613). The denominator is events. The corresponding dive count is 240 of 560 dives reaching at least 50 m and entering the band.

The [event-depth comparison](../../research/signy_camera/effort.md) is exploratory. The camera sites at Monroe and Powell are distinct from Signy and Palmer. Directed head strikes can be counted without confirmed ingestion. The timing check reduces 34 birds with at least one event to 33 in either shift. Comparisons with adjacent bands do not establish preference or predict future feeding success.

## Reproduction

[Actions run](https://github.com/zuizui0223/mina/actions/runs/50553677187) · [Workflow](../../.github/workflows/gcb08.yml) · [Camera replay](replay.R) · [Document builder](build.py)

The workflow fetches the [published input revision](https://github.com/ChrisOosthuizen/PenguinWiggles/tree/54d33724231ad45ab8a0eed0ed41f274935690f3) from Oosthuizen et al. (2025), doi:10.1016/j.jembe.2025.152115. It runs orkney.R via effort.R, reconciles all 2,458 dives, checks the new counts and rates, and renders Word and PDF files. Re-run the build from Actions or push changes to a listed source path. Publication to this review branch runs only on a push. No Dryad login or Signy camera files are needed.

As in [draft 07](../GCB-07/README.md), the builder uses the verified [06 templates](../GCB-06/README.md). Earlier ocean calculations are inherited. The checksums validate the supplied files, while dates and PDF metadata may differ between builds.

[Depth bands](bands.csv) · [Maximum depth](maxdepth.csv) · [Birds by band](bird_band.csv) · [Rates](rates.csv) · [Paired contrasts](paired.csv) · [Timing](timing.csv) · [Checksums](SHA256SUMS)

Author details, declarations, data permissions and submission approval remain pending.
