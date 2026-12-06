# Rolling 2026-27 enrollment submissions

This collection supplements, and never replaces, the 3,953-student 2025-26 preliminary K-12 baseline. There is no configured access to the shared folder. An operator must copy/download each report locally and stage it explicitly. Nothing is ingested from a cloud folder automatically.

## Current verified submissions

| School | DESE identifier | Report period | K-12 | Grade-level preschool | Source total |
| --- | --- | --- | --- | --- | --- |
| Genesis School Inc. | 048905 | September 2026 membership; exact day not printed | 176 | 14 | 190 |
| Academie Lafayette | 048914 | November 5, 2026 active enrollments | 1,453 | 13 PK4 | 1,466 |

The **1,629 K-12** partial total covers **2 of 6 schools**. The Biome, City Garden Montessori, Frontier and Hope have no reviewed 2026-27 submission and display **Awaiting updated enrollment**, never zero. The reports have different dates and definitions; this is neither a common-date count nor a complete six-school total. No year-over-year difference is computed.

Genesis's Weighted Avg Membership Calc sheet also prints **10 PK membership claimed for state aid**. This is a separate measure, not its **14 grade-level full-time PK students**. Only the grade counts determine the published K-12 and preschool columns. The District and School 1945 worksheets repeat the same population: the pipeline cross-checks them and does not add them together.

The Lafayette PDF does not print a school name or DESE identifier. Its association with 048914 is the explicitly supplied school attribution, recorded as such. The parser does not pretend to extract an identifier from the report. Its published grade and demographic totals are checked against every grade row; printed M/F subtotals provide an additional independent arithmetic check. No suppressed values are reconstructed. The existing 2025 demographic/academic views are unchanged.

## Directory layout and public boundary

- `data/enrollment_submissions/2026-27/originals/<sha256>/<original filename>`: immutable local copies, ignored and never deployed.
- `data/enrollment_submissions/2026-27/staging/<sha256>.json`: local review drafts, ignored and never deployed.
- `data/enrollment_submissions/2026-27/reviewed.json`: append-only reviewed snapshots, source hashes, reporting definitions, grade/race counts, source cell/page positions and review metadata. This aggregate-only input is committed so public checks can reproduce the approved data contract.
- `enrollment_updates.py`: strict extraction, validation, latest-selection and deployment packaging.
- `tools/ingest_enrollment.py`: explicit staging/review commands.
- `enrollment-updates.json`: public approved-only packet, loaded when the new dashboard opens. No raw reports, private paths or reviewer identity enter the public packet.

## Repeatable update process

Install `requirements.txt`, then copy a report from the shared folder into any local location. Keep the original untouched.

```text
python tools/ingest_enrollment.py stage "C:/local/report.xlsx" --school 048905
python tools/ingest_enrollment.py stage "C:/local/report.pdf" --school 048914
```

These commands extract but **do not publish**. Open the printed draft path and original report. Check the school attribution, year, reporting date/precision, report population, every grade, preschool, control totals, available demographic totals and source references. For reports without a printed school identifier, independently confirm the supplied school attribution. An unsupported layout, missing control or disagreement stops extraction; update/review the adapter instead of filling gaps by hand.

Approve only after that review:

```text
python tools/ingest_enrollment.py approve "data/enrollment_submissions/2026-27/staging/HASH.json" --reviewer-role "Enrollment data reviewer" --reviewed-on YYYY-MM-DD
python tools/ingest_enrollment.py verify
python build.py --report
python -m unittest discover
python scripts/audit_excel_sources.py verify
python test_dashboard.py
```

Review the resulting website and changes before committing the reviewed registry and public assets. Raw originals and drafts remain ignored. The initial two submissions were checked against the original reports and reviewed through this same explicit gate by the assistant; no school/leadership approval beyond the supplied attribution is implied.

## Deduplication, history and periods

Identical file bytes are duplicate submissions even if renamed. Re-exported reports with the same school/year/period, report definition and grade/count content are also duplicates. Neither enters counts twice. Changed counts in an existing period require an explicit `--supersedes EXISTING_SUBMISSION_ID` review reference. The original record remains in history. Cyclic and ambiguous revision references fail validation.

A later reporting period appends a new record, retaining older periods. The dashboard selects the latest non-superseded approved submission per school, not the sum of all submissions. Month-only dates are kept month-only. Same-month monthly and exact-day reports cannot be silently ordered as though the unknown day were known; the pipeline stops for clarification. Different periods and definitions are never automatically matched for year-over-year analysis.

The supported adapters are the supplied SAR080R September membership workbook (one reported school-building section, matching repeated school sheet) and the supplied tabular PowerSchool Federal Ethnicity and Race PDF. New layouts/multi-building workbooks require an explicit adapter review; no positional guessing or silent table aggregation is performed. New reports in these supported formats can be staged with the same commands. The collection is explicitly limited to academic year 2026-27.

## Publication checks

Builds re-extract each approved local original, compare byte and extraction hashes with its review snapshot, validate grade/control totals and package only approved entries. Public-only CI can validate the committed reviewed snapshots without distributing raw reports. Tests cover both actual sources locally, PK/state-aid separation, review tampering, unapproved exclusion, duplicate/re-export rejection, grade totals, year/date consistency, revisions, retained history, partial coverage, missing values and the unchanged baseline. Browser checks cover the ninth navigation item, source-aware school filter, missing-school states, CSV, mobile/presentation/print and all existing dashboards.

## Chart-first presentation

The enrollment dashboard contains no tables, including its accessible value alternatives. It uses school-level K-12 horizontal bars, a donut for school submission coverage (reports, not students), grouped K-12 grade bars and K-12 race/ethnicity bars for complete submitted data only. School status cards retain preschool counts and reporting periods. Missing schools have status cards and no fabricated zero bars. The 2025-26 baseline is a separate KPI rather than a comparison bar or inferred change.

Demographic chart totals sum the complete K-12 grade rows only, excluding PK4. These derived totals are included in the public packet for traceability. Genesis has no demographic dataset in its report and is omitted from that chart, not represented by zero. Chart values and blocked-chart fallbacks are readable lists; source provenance and history use expandable notes/lists. The source-based CSV remains available without reading an HTML table.

## Public presentation boundary

The public packet now projects only school identifiers, reporting periods, population definitions, enrollment counts and grade/demographic data. Original filenames, checksums, extraction positions and review records remain in the registry and generated internal evidence, not public JSON or CSV. The page uses a short source explanation and dated school cards; no technical submission log is rendered. See [the public presentation boundary](public-presentation.md).
