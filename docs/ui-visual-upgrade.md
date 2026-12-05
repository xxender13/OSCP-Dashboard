# Portal visual and interaction upgrade

December 5, 2026.

The portal keeps its four dashboard areas and existing static GitHub Pages architecture. This release changes presentation and interaction, not source values.

## Problems found

- Academic plots shared a fixed panel height despite different school counts, wrapped labels and series counts.
- Achievement levels combined eight reading/math categories, making the legend unnecessarily complex.
- Missing-result annotations and reference labels competed with the plotted data.
- Narrow screens clipped some school names even when the canvas stayed inside its card. Geometry tests alone did not catch this.
- Filter details, uniform-height KPI cards and unfinished table controls occupied space without helping visitors interpret the results.
- Supplied SVG lockups use the former office name; they are unsuitable for the current office identity without modifying official artwork.

## Implemented changes

### Charts

- Reading and math now share a primary, full-width proficiency comparison with two clearly distinguished series. Missouri references retain their subject-specific values and are explained outside the plot.
- Desktop/tablet plot heights depend on row count, wrapped-label lines and series count. Fourteen-record comparisons receive the required vertical space. Long labels wrap, unambiguous display prefixes are shortened, and tooltips retain full source names.
- Below 600px, horizontal analytical bars use a shared HTML/CSS renderer built from the same chart models. Full school names appear above the bars, with explicit values and reporting status. Stacked distributions retain their source proportions and category legend. Line plots retain Chart.js and gain a wrapping HTML series legend.
- Math detail, grade/course comparisons and achievement distributions are expandable advanced views. Legacy anchors open their containing section.
- Achievement distributions show one subject at a time with four category colors. A row requires all four published counts/percentages and category counts summing to its reportable denominator. Missing categories are never recovered.
- Missing results produce no value bar. Reporting notes and accessible tables distinguish unpublished, untested and unavailable results.
- Growth comparisons use a full-width reading layout, analytical cards no longer stretch to the height of unrelated neighboring charts, and value labels use reserved space beyond bars.
- A resize callback checks that its chart still exists before resizing, avoiding a race during rapid filter changes.

### Branding and visual system

- Integrated the supplied transparent School of Education PNG in the header, hero, About OSCP introduction and footer. The current office name stays in live text.
- Preserved the supplied PNG and all SVG variants unchanged. The published PNG recompresses its IDAT stream losslessly: 5,461,836 bytes becomes 54,540 bytes, with identical decompressed scanlines and metadata.
- Retained SVG variants as source assets only because their rendered office name is outdated. No separate current OSCP mark was fabricated.
- Added a 1200 × 630 social preview composed in `branding/social-preview.html`, using the unchanged official artwork. The wide institutional lockup is unsuitable as a tiny favicon, so it is not cropped into one.
- Fixed blue-on-blue titles in static views and kept sorting indicators out of exported column names.
- Added shared surface, spacing, typography, border, shadow, button and motion styles. Main navigation stays on one row on small phones. KPI cards use natural row heights.
- The homepage adds a concise engagement highlight linking to the existing Community Impact view.

### Interactions and accessibility

- Important metric cards open a reusable native dialog with the displayed value, reporting period, published basis, numerator/denominator when present, source, interpretation notes and a related-dashboard link. Percentage figures have a labeled meter; available related charts have a preview.
- Dialogs support Escape, backdrop dismissal, a persistent close control, Tab/Shift+Tab containment and focus restoration. Contents scroll within the mobile viewport.
- Funding details retain commitment/support definitions and separate reporting periods. They do not imply payments or a combined annual total.
- Frequent filters remain visible; grade, subgroup, sort and year controls move into Advanced filters where available. URL filters, reset actions and active chips remain intact. Phone filter bars do not cover the charts.
- Larger tables gain labeled local search, row counts, clear no-match states and keyboard-operable sorting with `aria-sort`. Small funding summaries avoid unnecessary search controls. Chart/table controls and CSV/PNG exports remain available.
- Dialog and dashboard transitions respect reduced-motion preferences. Focus indicators remain visible.

## Visual evidence

Before images come from published commit `e8915b2`; after images come from the updated browser suite.

| View | Before | After |
| --- | --- | --- |
| Homepage | [Desktop](ui-visual-upgrade/before/home-1440.png) | [Desktop](dashboard-screenshots/home-1440.png) |
| Academic Outcomes | [Desktop](ui-visual-upgrade/before/learning-1440.png) | [Desktop](dashboard-screenshots/learning-1440.png) |
| Academic Outcomes on phone | [Phone](ui-visual-upgrade/before/learning-390.png) | [Phone](dashboard-screenshots/learning-390.png) |
| Fourteen school records | — | [320px](dashboard-screenshots/academic-buildings-320.png), [768px](dashboard-screenshots/academic-buildings-768.png), [1440px](dashboard-screenshots/academic-buildings-1440.png) |
| Metric details | — | [375px dialog](dashboard-screenshots/metric-dialog-375.png) |
| Student Demographics | [Desktop](ui-visual-upgrade/before/students-1440.png) | [Desktop](dashboard-screenshots/students-1440.png) |
| Growth | [Desktop](ui-visual-upgrade/before/growth-1440.png) | [Desktop](dashboard-screenshots/growth-1440.png) |
| Enrollment updates | [Desktop](ui-visual-upgrade/before/enrollment-updates-1440.png) | [Desktop](dashboard-screenshots/enrollment-updates-1440.png) |
| Educational support | [Desktop](ui-visual-upgrade/before/sponsorships-1440.png) | [Desktop](dashboard-screenshots/sponsorships-1440.png) |

The screenshot directory also includes 1024px/1920px academic comparisons, desktop/phone community views, presentation captures and PDFs.

## Validation

- Python build and 63 Python regression tests, including lossless branding and public packaging checks.
- JavaScript syntax validation for source and published scripts.
- Original 11-workbook integrity verification and both reviewed enrollment submissions checked.
- Browser checks at 320, 375, 390, 768, 1024, 1440 and 1920px.
- Fourteen-record chart layouts, complete mobile names, two-series proficiency, four-category distribution legends and missing-value regressions.
- Dialog dismissal, focus cycle/restoration, mobile sizing and logo loading.
- Dashboard and legacy navigation, filters, source coverage, local table search/sort, CSV/PNG export, presentation, PDF content, embeds and Chart.js failure fallbacks.
- Published data packets retain their existing bytes; a regenerated summary timestamp is not included in this visual-only release.

## Limits and maintenance

- The supplied screenshot was not present as a separate image attachment; the review used freshly rendered repository views and the prior published screenshots.
- Source suppression, partial enrollment reporting, provisional participation and differing funding periods remain data limitations. The redesign does not fill those gaps.
- Small-screen bars are a deliberate alternate rendering of the same models, not a second calculation pipeline. Source tables and downloads retain full values.
- Presentation and print use compact layouts. Screen comparisons provide the fullest label spacing; detailed downloads remain available.
- The social preview is a static asset. Re-render its source page at 1200 × 630 when its composition changes; keep the official logo untouched.

## Logo correction

The user explicitly selected `branding/logos/primary/slu-soe-primary-blue.svg` for OSCP branding. That exact SVG now appears in the header, hero, introduction, footer and updated sharing image, on white clear space. Its artwork and embedded office name remain unchanged. The prior School of Education PNG is no longer published. Earlier branding selection notes describe the superseded release.

The subsequent logo/background correction uses the authorized primary white SVG on the unchanged blue hero and sharing background. The blue SVG stays in the plain white navbar. Asset URL versions prevent older cached styles and logo references from carrying over.

Current background correction screenshots: [phone](dashboard-screenshots/logo-background-375.png) and [desktop](dashboard-screenshots/logo-background-1440.png).
