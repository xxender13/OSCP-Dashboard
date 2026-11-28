# Charter School Partnerships Dashboard

Saint Louis University - Office of School and Community Partnerships

Explore six sponsored charter schools, their 14 school buildings at 12 street addresses, and reported student results. Missouri is a separate comparison. These descriptive figures do not establish an effect of SLU sponsorship.

Nine dashboards share one configuration: Home, Schools, Students, 2026-27 Enrollment, Learning, Growth, Scholarships & Sponsorships, Explore Data and About. Home contains the introduction, six headline tiles, school scorecard and dashboard directory. Students, Learning and Growth use four-panel analytical views. Every dashboard uses level and year labels, shared filters and export controls. `explorer.html` opens the detailed reporting workspace directly.

`config/dashboards.json` supplies navigation, titles, questions, panels, filter definitions and directory cards. Filter selections remain in the URL hash. Search accepts accented and unaccented names; `/` focuses it. Old Overview and Programs links redirect to Home and Scholarships & Sponsorships.

Learning offers published student groups and grade/course choices. Unpublished choices remain visible and disabled. Pooled MAP percentages describe only the three reporting schools and display a computed coverage label. Demographic pooling requires complete compatible values from all six schools; IEP values remain school-specific. Missing values retain their labels and never become zero. Race compositions show published categories without normalizing or inferring missing shares.

The **Scholarships & Sponsorships** tab has three sub-tabs: **Scholarships & Support**, **Sponsorship Requests** and **Community Engagement**. Only the selected view and its relevant filters are shown; `#sponsorships?view=requests` and `#sponsorships?view=engagement` open the corresponding views directly. The default view includes three leadership-provided scholarship/program/sponsorship cards and a funding overview, followed by Sponsorships & Community Support and Community Engagement & Student Participation. Workbook requests remain separate from approvals/payments; 2026 activity counts are provisional participation instances, not unique students or enrollment. See [scholarship summary definitions](docs/scholarships-sponsorships.md), [sponsorship definitions](docs/sponsorship-integration.md) and [engagement definitions](docs/community-engagement-data.md). Source rows, ranges, planned activities and program enrollment retain their distinctions.

Each panel menu offers PNG, CSV and a table view. **Export this view** captures the dashboard with self-hosted html2canvas. **Presentation view** starts with Home and gives each dashboard one slide; arrows navigate and Escape exits. **Print / PDF** prints a dashboard in landscape (the expanded support dashboard has three summary pages). The footer print control prepares all nine dashboards. See [embedding instructions](EMBED.md).

Build and check locally:

```text
python -m pip install -r requirements.txt
python build.py --report
python -m unittest discover
node --check app.js
node --check analytics.js
node --check dashboard.js
python scripts/audit_excel_sources.py verify
python test_dashboard.py
python -m http.server 8000 --directory dist
```

The optional `--report` flag generates `docs/internal/OSCP_Dashboard_Report.docx` from the configuration, full local data, input templates and verification outputs. That directory is ignored; the report is neither committed nor copied into the website. Existing tracked internal files are retained for review rather than deleted. Browser checks require Chrome and the packages in `requirements-audit.txt`.

Host only `dist/`. It contains the public application, initial summary, data slices loaded on demand, and self-hosted Chart.js and html2canvas. Original workbooks, local reports and verification outputs stay outside the site. The numerical baseline and source-workbook hashes remain checked.

[Change history](docs/CHANGELOG.md) - [Dashboard screenshots](docs/dashboard-screenshots/)

Charts use consistent larger panels, with extra space for longer school-building comparisons. KPI cards wrap into readable rows. Secondary support filters and Learning grade/group filters are expandable. All underlying data and downloads are retained.

**2026-27 Enrollment Updates** is a separate rolling-submission view. It currently covers two schools and keeps its partial K-12 total separate from the 2025-26 baseline. See [source validation and update workflow](docs/enrollment-updates.md) before adding reports; local staging does not automatically publish.

The 2026-27 enrollment dashboard uses charts and status cards instead of tables: school and grade bars, a report-coverage donut and available K-12 demographic bars. Chart value lists and source-based CSV downloads retain access to the figures.
