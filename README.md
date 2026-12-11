# School & Community Impact Portal

Saint Louis University - Office of School and Community Partnerships

Explore six sponsored charter schools, their 14 school buildings at 12 street addresses, and reported student results. Missouri is a separate comparison. These descriptive figures do not establish an effect of SLU sponsorship.

The **School & Community Impact Portal** opens with an SLU-inspired homepage introducing OSCP, verified scope indicators, five work areas and four dashboard cards. Main navigation is **Home, Dashboards, Schools, About**. The four dashboard areas are **Enrollment & Schools**, **Student Demographics**, **Academic Outcomes** and **Community Impact**. Each area keeps the existing detailed reports, filters and downloads available. Enrollment & Schools includes rolling 2026-27 updates, the preserved 2025-26 baseline scorecard and school profiles; Academic Outcomes contains Learning and Growth. `explorer.html` still opens advanced reporting directly.

`config/dashboards.json` supplies navigation, titles, questions, panels, filter definitions and directory cards. Filter selections remain in the URL hash. Search accepts accented and unaccented names; `/` focuses it. Legacy Overview, Programs and report bookmarks continue to work; `#home/home-scorecard` opens the preserved baseline scorecard.

Learning opens with a full-width reading/math proficiency comparison. Math detail, grade/course comparisons and single-subject achievement distributions are expandable. Small screens use full-name bar rows from the same chart models. Learning offers published student groups and grade/course choices. All source grade/course and group choices remain selectable; unavailable combinations display an explanation. Pooled MAP percentages describe only the three reporting schools and display a computed coverage label. Demographic pooling requires complete compatible values from all six schools; IEP values remain school-specific. Missing values retain their labels and never become zero. Race compositions show published categories without normalizing or inferring missing shares.

**Community Impact** has three primary areas: **Student Engagement**, **Scholarships & Educational Support** and **Community Sponsorships**. Its portal card opens engagement; legacy `#sponsorships` opens educational support. The separate Individual sponsorship requests control retains the workbook records and filters. Deep links such as `#sponsorships?view=community` and `#sponsorships?view=requests` remain shareable. Commitments, estimated annual support, workbook requests, provisional participation instances and unique students are distinct. See [scholarship definitions](docs/scholarships-sponsorships.md), [sponsorship definitions](docs/sponsorship-integration.md) and [engagement definitions](docs/community-engagement-data.md).

Each panel menu offers PNG, CSV and a table view. **Export this view** captures the dashboard with self-hosted html2canvas. **Presentation view** starts with Home and gives each dashboard one slide; arrows navigate and Escape exits. **Print / PDF** prints a dashboard in landscape (the homepage uses two pages and the expanded support dashboard has four separate summary pages). The single footer print/export controls apply to the current view. More options retains Print all dashboards. Technical extraction evidence stays outside the public bundle; see [public presentation and evidence boundaries](docs/public-presentation.md). See [embedding instructions](EMBED.md).

Metric cards open accessible detail dialogs. Larger table alternatives support local search and sorting; advanced filters keep the primary toolbar compact. See [visual upgrade details and before/after images](docs/ui-visual-upgrade.md).

Build and check locally:

```text
python -m pip install -r requirements.txt
python build.py --report
python -m unittest discover
node --check premium.js
node --check portal.js
node --check app.js
node --check analytics.js
node --check dashboard.js
python scripts/audit_excel_sources.py verify
python test_dashboard.py
python -m http.server 8000 --directory dist
```

The optional `--report` flag generates `docs/internal/OSCP_Dashboard_Report.docx` from the configuration, full local data, input templates and verification outputs. That directory is ignored; the report is neither committed nor copied into the website. Existing tracked internal files are retained for review rather than deleted. Browser checks require Chrome and the packages in `requirements-audit.txt`.

Host only `dist/`. It contains the public application, initial summary, data slices loaded on demand, and self-hosted Chart.js and html2canvas. Original workbooks, local reports and verification outputs stay outside the site. The numerical baseline and source-workbook hashes remain checked. The portal uses SLU Blue (#003DA5) and the user-selected OSCP blue SVG on the plain navbar and white SVG on the unchanged blue hero, both preserved byte-for-byte; no external PRiME content is introduced.

[Change history](docs/CHANGELOG.md) - [Dashboard screenshots](docs/dashboard-screenshots/)

Charts use consistent larger panels, with extra space for longer school-building comparisons. KPI cards wrap into readable rows. Secondary support filters remain expandable. Learning Grade and Student group filters remain visible in the primary toolbar. All underlying data and downloads are retained.

**2026-27 Enrollment Updates** is a separate rolling-submission view. It currently covers two schools and keeps its partial K-12 total separate from the 2025-26 baseline. See [source validation and update workflow](docs/enrollment-updates.md) before adding reports; local staging does not automatically publish.

The 2026-27 enrollment dashboard uses charts and status cards instead of tables: school and grade bars, a report-coverage donut and available K-12 demographic bars. Chart value lists and source-based CSV downloads retain access to the figures.

Stakeholder resolution: history defaults to each network's documented SLU sponsorship start, with an optional gray/dashed earlier-history view. Academic Outcomes has primary Grade and Student group controls, All Available Grades, twelve grade/course codes, and Reading, Mathematics, Science and Social Studies. Individual grades use exact-year/subject/grade/group Missouri values; unavailable achievement-level distributions are explained. [Change register and validation](docs/stakeholder-feedback-resolution.md).

Final remediation: source-backed grade achievement distributions now carry original category counts and reportable denominators separately from the preserved proficiency packet. Historical composition and missing-value labels retain sponsorship phase; building links open accessible detail dialogs. Official DESE portal/APR links and the full 85-item release status are documented in [final verification](docs/final-verification-report.md).

Candi public wording update: the approved office name is **Office of School and Community Partnerships, Saint Louis University**. The homepage includes the separate annual community sponsorship estimate; school lists, grade spans, City Garden acronyms and source-backed directory addresses use consistent public presentation. See the [review register and evidence](docs/candi-ui-wording-review.md).
