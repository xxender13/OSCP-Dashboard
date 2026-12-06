# Public views and technical evidence

December 6, 2026.

The GitHub Pages artifact is `dist/`. Public pages now contain school information, statistics, reporting periods, concise source descriptions, definitions and material limitations. Extraction evidence is retained separately and is not packaged into that artifact.

## Removed from public output

- Original workbook/PDF filenames and unused raw source URLs.
- Source checksums, extraction checksums, PDF page/row/bounding-box references, worksheet names and cell coordinates.
- Raw source record counts, duplicate-row diagnostics, worksheet-year membership, build timestamps and development-only configuration descriptions.
- Enrollment extraction notes and technical submission history panels. Curated historical enrollment counts remain available as analytical data; the complete append-only record remains internal.
- Sponsorship worksheet/row columns in the page and CSV. Fiscal-year and request/payment distinctions remain explicit.
- Internal scholarship verification notes. Public cards and dialogs instead use short interpretation notes about commitments, reporting periods and unavailable payment totals.
- Repeated logo placements, footer logo/title blocks, Back to top links and duplicated whole-view export/print buttons.

This is a packaging and rendering change, not CSS concealment. The generic public packager removes technical fields recursively; enrollment has an explicit public field projection. The full source records are written before sanitization.

## Retained evidence

| Evidence | Location |
| --- | --- |
| Complete DESE data and original source annotations | `docs/internal/dashboard-data.json` |
| Enrollment filenames, hashes, extraction positions and review records | `data/enrollment_submissions/2026-27/reviewed.json` and generated `docs/internal/enrollment-submissions-evidence.json` |
| Sponsorship source rows, duplicate diagnostics and original verification notes | Generated `docs/internal/community-support-evidence.json` and `qa/event-audit.json` |
| Workbook integrity and build validation | Existing verification scripts and `qa/` outputs |
| Full dashboard/filter documentation configuration | `config/dashboards.json`; unused development descriptions are omitted from the published copy |

The existing internal directories and raw files remain outside the Pages bundle. No original workbook or enrollment submission is changed.

## Public experience

Enrollment remains chart-first, with school status cards showing K–12, preschool and readable dates. The public total remains **1,629 K–12 across two of six schools**, separate from the **3,953-student 2025–26 preliminary baseline**. Missing submissions never become zero. A short expandable explanation preserves the membership/active-enrollment definitions and distinguishes grade-level preschool from state-aid membership.

Every page has one institutional header and one footer. The footer provides one current-view **Print / PDF**, one **Export this view**, and Presentation view. **Print all dashboards** remains available under More options. Panel-specific CSV/PNG/table menus remain functional.

About retains definitions, reporting years, organization source links, interpretation limits and citation guidance. Its text cards no longer receive unrelated school/report-count/year badges.

Scripts, styles and data requests use the new release URL version so older cached payloads and controls are not mixed with the cleaned interface.

## Verification

- Full Python build and 66 Python tests, including public-field exclusion and retained-evidence checks.
- Existing numerical regression contracts, including the complete verified baseline hash.
- Original 11-workbook integrity check and reviewed enrollment-source verification.
- Chrome checks across 320, 375, 390, 768, 1024, 1440 and 1920px: dashboards, filters, dialogs, tables, CSV/PNG exports, legacy links, embeds, presentation and chart-failure fallback.
- DOM checks for one header, footer, institutional image and current-view export/print action, with no footer logo or Back to top element.
- Recursive scan of every published JSON file for original filenames, hashes and extraction fields, including hidden/nested records.
- All eleven print PDFs scanned for technical extraction text.
- Desktop and mobile captures refreshed in [dashboard screenshots](dashboard-screenshots/).
