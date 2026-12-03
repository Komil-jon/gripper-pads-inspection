# RSS 2027 submission: Stage 1 extended abstract

**Title:** Toward Load-Capacity Assessment of Robotic Gripper Pads via Camera-Guided Laser Profiling

**Deadline:** 4 December 2026, 11:59 pm AoE (Stage 1 extended abstract), through OpenReview:
https://openreview.net/group?id=roboticsfoundation.org/RSS/2027/Conference

## Files

- `rss2027-paper-overleaf.zip`: upload this to Overleaf (New Project → Upload Project). Compiler: **pdfLaTeX** (the Overleaf default), so the `times` package gives Times with Type 1 fonts.
- `overleaf/`: the same project unzipped (`main.tex`, `references.bib`, the official RSS `IEEEtran.cls`, `figures/`).
- `rss2027-paper-preview.pdf`: a local preview built with a Times clone. It is 6 pages: content ends on page 5 and references finish on page 6.
- `figure-src/`: scripts that redraw every figure from the repository's data and results (`pstyle.py` holds the shared style; `render_cell.py` and `render3d.py` render the cell CAD; `render_gripper.py` renders the two-finger gripper with the Robotiq Hand-E fingertip CAD from `assets/`, on a simplified body). Figure 3 and Fig. 4a are schematics. Run them from `figure-src/`:

```bash
cd figure-src
python3 fig1_gripper.py ../overleaf/figures/fig1_gripper.png
python3 fig2_overview.py ../overleaf/figures/fig2_overview.png
python3 fig3_loadcase.py ../overleaf/figures/fig3_loadcase.png
python3 fig4_hardware.py ../overleaf/figures/fig4_hardware.png
python3 fig5_vision.py ../overleaf/figures/fig5_vision.png
python3 fig6_positioning.py ../overleaf/figures/fig6_positioning.png
python3 fig7_appearance.py ../overleaf/figures/fig7_appearance.png
```

## RSS 2027 rules that shape this paper

- Two-stage review. Stage 1 is a 6-page extended abstract: up to 5 pages of content plus 1 page of references. Reviewers score **value of the hypothesis** and **feasibility of the conclusion**. Experiments may be preliminary.
- Stage 1 decision on 5 Feb 2027, rebuttal by 12 Feb, Extension Charter on 26 Feb. The final paper (up to 8 pages plus references) is due 16 Apr 2027.
- Double-blind review: no names, affiliations, acknowledgements or links (GitHub, YouTube) in the PDF. Write self-citations in the third person. PDF metadata must be anonymous.
- Use the official template unchanged, with no page numbers or "draft" marks. PDF only, Type 1 fonts.
- No supplementary material at Stage 1.
- LLM use is allowed. Disclosure is encouraged but not required. Hallucinated references lead to desk rejection: every DOI in `references.bib` (linked from each title) was checked against Crossref on 27 Nov 2026. References are numbered in order of first citation (`unsrtnat`), with the template's default spacing.
- Dual submission is forbidden. The author list is fixed at Stage 1.
