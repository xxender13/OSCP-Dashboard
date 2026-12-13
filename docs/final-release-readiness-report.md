# Final release-readiness report — RR-01 validation

## Final publication authorization — December 13, 2026

The repository owner explicitly approved committing, pushing main and deploying this release to GitHub Pages. Final pre-push validation was executed again: build exit 0; 86 Python tests; 16 JavaScript syntax checks; complete browser suite including 2,448 assessment cases, 128 action instances, 14 building dialogs, seven responsive widths, CSV/PNG/PDF, presentation/dark/fallback and actual RR-01 PDF glyph validation. All passed. The 11 original workbooks, original enrollment sources, 15 SVGs, nine JSON packets and complete 34-file public package remain unchanged; unrelated local work is preserved.

This authorization supersedes the earlier approval-related HOLD. LP01/LP02/LP03, B08/X01, the $25,000/$2,500 discrepancy and missing older enrollment workbooks remain disclosed and unchanged. These limitations are accepted for today's release. This is a pre-push validation/authorization record; deployment success must be established by the GitHub Pages workflow and live-asset verification, not inferred from approval.

The validated implementation ends at `3be921a0bd4e9003f5e923f7ab3040632d0b62fe`; this publication adds only documentation of approval and repeats validation. The release contains 74 distinct changed files from remote baseline `1a56a95c7254fafd064488e856294660234d8307`. Exact list: `qa/final-publication/release-files.json`; final execution logs: `qa/final-publication/`. Public package bytes match the validated implementation. The final response records the pushed commit and deployment workflow URL.


December 13, 2026. **RR-01 acceptance met. Release remains HOLD; no deployment authorized or performed.** Q19 is DONE for the Academic Outcomes correction requested in this cycle. Older non-Academic PDF limitations are separately disclosed below; this is not an all-PDF visual PASS.

## Requirements

| Status | Before | After |
|---|---:|---:|
| DONE | 102 | 103 |
| PARTIALLY DONE | 1 | 0 |
| NOT DONE | 0 | 0 |
| BLOCKED | 2 | 2 |
| Total | 105 | 105 |

Completion: **98.10%**. Q19 changed only after rendered-PDF assertions and actual raster inspection. B08 and X01 stay BLOCKED. The canonical [tracker](stakeholder-feedback-tracker.md) and [machine evidence](stakeholder-feedback-evidence.json), especially `rr01_validation`, retain the original phase-1 and earlier failed audit history.

## Actual root cause

After entering/exiting Presentation mode, Academic Outcomes retained a tick limit of two from compact/hidden chart construction. The print handler changed the tick font to 18px and resized to 640 × 280, but label fitting measured sampled Lafayette/Genesis ticks rather than every school. Hope required about **212.57px** while its right anchor was about **122.44px**, extending approximately **90.13px** outside the canvas. Instrumentation demonstrates the negative edge. Calling `update()` alone did not repair sampling; disabling sampling measured all six labels correctly. Reproduction and isolated original code are under `qa/rr01/`, without replacing the working tree.

Secondary print panels also competed within the fixed landscape page. Grade-filtered four-card summaries retained a six-column print grid; final raster inspection exposed this additional width problem and it was corrected before the final run.

## Targeted correction

- `app.js:setup` beforeprint measures every Academic Outcomes label, uses full names, fits dimensions to row count and updates synchronously. A WeakMap restores original fonts, callbacks, tick limits and responsiveness after printing.
- `premium.css` print rules show the primary selected Reading/Math comparison with source notes, avoid competing secondary panels, and size the KPI row to its actual card count. Interactive advanced views and exports remain available.
- Other dashboards retain their existing print sizing and formatting. All ten non-Academic PDF exports compare pixel-identical against an isolated pre-fix copy.

## Rendered validation and screenshots

The browser generates the actual PDF; PyMuPDF rasterizes it at **216 DPI**. Actual painted glyph bounds and PDF font/origin coordinates locate isolated glyph stencils in the raster. Every sampled opaque glyph pixel must survive (97% minimum; two raster pixels allow font hinting). Full-name equality, left/right/top/bottom bounds, label/bar centers, row collisions and KPI-column counts are asserted. **PDF text extraction alone cannot pass this test.**

Four cases cover six networks / 14 buildings at all grades and grade 3. All passed with **100% of sampled glyph pixels matched**. The negative control obscures the first third of Hope's name: text extraction still contains the complete name, while the raster check rejects it (approximately 69% match). Original options are restored after each print.

- [Before: clipped school labels](rr01-screenshots/before.png).
- [After: all six full school names](rr01-screenshots/after.png).
- [After: all 14 buildings and grade-3 KPI row](rr01-screenshots/after-buildings-grade3.png).
- [Persistent rendered validation results](rr01-screenshots/rendered-validation.json).

Actual generated rasters were manually inspected, including the final grade-filtered output. Four additional Python tests reject negative left bounds, right/bar overlap, displaced bars and colliding label rows. No OCR engine was required: the PDF preserves rendered font coordinates, and pixel validation independently checks their visible glyphs.

## Executed regression results

| Check | Actual result |
|---|---|
| `python build.py --report` | Exit 0; known missing-older-enrollment-source warning preserved |
| `python -m unittest discover -v` | **86 passed** (82 existing + 4 new) |
| `node --check` root and dist scripts | **16 passed** |
| `python test_dashboard.py` | Full suite exit 0 |
| Assessment filters | **2,448** exact source-population combinations passed |
| Export/table interactions | **128** instances passed |
| Building dialogs | All **14** passed |
| Responsive | 320, 375, 390, 768, 1024, 1440 and 1920 passed |
| Other behavior | CSV/PNG/PDF, dark preference, navigation, presentation, loading/empty/fallback passed |
| Rendered Academic Outcomes PDFs | Four cases passed; intentionally clipped negative control rejected |
| Other PDF regression comparison | Ten exports pixel-identical to original code |

Final logs: `qa/rr01/python.log`, `browser.log`, `build.log`, `javascript.json`; PDF case evidence: `qa/configured-dashboards/learning*-raster.json`. An initial new harness assertion tried to serialize a circular Chart.js object; it was corrected and the full suite rerun successfully. Final visual review also prompted the four-card KPI width correction and another full final run. No failed intermediate run is presented as successful.

## Other PDF review: existing limitations, not regressions

All 14 pages of the ten other exports were rasterized and inspected. Baseline-vs-corrected raster comparisons show exact parity for these ten exports. The review nevertheless found older issues:

- **LP01 / Growth:** table columns clip at the right and the dense points chart is crowded in the one-page print.
- **LP02 / Students:** the historical legend is crowded/cut in the one-page print.
- **LP03 / Rolling Enrollment:** grade and race-chart labels are crowded in the one-page print.

These are outside the requested RR-01 correction and remain OPEN as legacy print limitations. They are disclosed rather than silently certified resolved. Q19's requested RR-01 acceptance is complete; broader print polish still needs review before an unconditional portal-wide visual approval. Evidence: `qa/rr01/other-pdf-comparison.json`, `before-growth.png`, `before-students.png`, and `other-pdf-rasters/`.

## Integrity, sources and approvals

All **11 original Excel workbooks**, original enrollment submissions, **15 SVG assets**, **nine public JSON datasets** and existing KPI/funding values remain unchanged. All 63 protected initial hashes match; the numerical-baseline regression passes. The 34-file public package matches current sources. The unrelated internal JSON was restored byte-for-byte after report generation; both unrelated Markdown files and the screenshot ZIP remain untouched.

Preserved: **3,953 + 197 = 4,150** bridge; SLU SOE **10 / approximately $25,000 committed**; iSCORE **20 / source-reported $5,000/FY**; community **approximately 15 / approximately $100,000/FY**. Periods, populations, denominators, missing statuses and commitment/payment distinctions remain unchanged.

- **B08 BLOCKED:** executed sponsorship effective dates needed; calendar joining years do not establish exact academic-year transitions.
- **X01 BLOCKED:** SLU site-owner/marketing approval and CMS authorization needed for embedding.
- The individual **$25,000 versus $2,500** sponsorship discrepancy remains unreconciled. Neither is added again to the confirmed approximate $100,000 summary.
- `District-Charter Preliminary Enrollment.xlsx` and `Building Preliminary Enrollment.xlsx` remain missing; existing verified extracted baseline remains available.

The local parent is `ce35aefaaeb856209dd8095e44b839d57dda029b`. Remote main remains `1a56a95c7254fafd064488e856294660234d8307`; the existing live deployment is unchanged. No force push, push, merge, publication or deployment occurred. A scoped local commit may contain this validated correction; its exact hash is supplied in the final response. Explicit deployment approval is still required.

## Exact changed files

- `app.js`
- `dist/app.js`
- `premium.css`
- `dist/premium.css`
- `test_dashboard.py`
- `pdf_visual_checks.py`
- `test_pdf_visual.py`
- `docs/stakeholder-feedback-tracker.md`
- `docs/stakeholder-feedback-implementation-report.md`
- `docs/stakeholder-feedback-evidence.json`
- `docs/final-release-readiness-report.md`
- `docs/rr01-screenshots/before.png`
- `docs/rr01-screenshots/after.png`
- `docs/rr01-screenshots/after-buildings-grade3.png`
- `docs/rr01-screenshots/rendered-validation.json`

Ignored local QA files are evidence artifacts, not source/public data or additional release files. No original source workbook or approved artwork is included in the change.
