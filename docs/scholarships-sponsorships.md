# Scholarships & Sponsorships: leadership-provided summary

The Scholarships & Sponsorships navigation item opens the existing support dashboard. The Scholarships & Support sub-tab contains three cards and a funding overview; the workbook-request and community-engagement sub-tabs are unchanged. No additional technical filters or funding-total chart is added.

## Source and structured records

`data/scholarships/leadership_summary.json` preserves the direct source attribution, supplied amounts and beneficiary counts, approximate indicators, reporting periods, funding types, support status and verification notes. `support_data.scholarship_summary()` validates this input and emits an explicit public allowlist in `support-data.json`. Public citations use OSCP leadership-provided summary; the supplied attribution remains in the structured input.

| Support | Amount / estimate | Beneficiaries | Period | Basis |
| --- | --- | --- | --- | --- |
| SLU SOE Tuition Scholarships | ~$25,000 | 10 undergraduate and graduate students | Academic year 2026-27 | Committed partial/full tuition support |
| Outreach Program Scholarships (iSCORE) | $5,000 | 20 sponsored charter school students | Per fiscal year | Reported student support and annual program costs |
| Community sponsorships/donations | ~$100,000 | Approximately 15 community organizations | Per fiscal year | Reported organization-level support |

Tuition and community sponsorship amounts remain approximate; iSCORE is reported as $5,000 per fiscal year without an approximation marker. The community organization count is approximate. Student counts are retained as supplied. The annual summaries do not name a specific fiscal year. A commitment or reported support amount does not establish a payment. Every record therefore retains a null disbursed amount; no recipients, organizations, award dates or payment transactions are invented.

The portal places the two student programs in **Community Impact > Scholarships & Educational Support** and the organization-level estimate in **Community Impact > Community Sponsorships**. Individual workbook requests remain a separate detail view. Legacy sponsorship bookmarks remain available.

## Separation and calculation rules

- No combined amount or beneficiary total is calculated across the three records: academic-year and per-fiscal-year periods differ, and beneficiary units/populations can overlap.
- The ~$100,000 organization-level summary does not reconcile to the workbook's 26 distinct entries or $130,220 in requested amounts. The sources are neither matched nor added.
- The existing 23 community activities, provisional participation instances, plans and programs retain their own definitions and calculations.
- Enrollment, academic performance, demographics and growth are unchanged.
- Workbook/engagement filters do not filter the fixed leadership summary; the UI explicitly states this scope.

## Presentation, validation and limitations

The three cards show beneficiaries alongside approximate amounts, period chips and expandable source notes. The funding table repeats each reporting period and basis instead of implying one paid fiscal-year total. The layout stacks on smaller screens; the overview table scrolls within its card. Existing support hashes remain valid. Print separates the new leadership summary, workbook requests and community engagement into three summary pages; other dashboards are unchanged.

Tests validate the supplied values, approximate flags, periods, null disbursements, source handling, three rendered cards/table rows, navigation, filter independence and unchanged legacy totals. Named fiscal years for annual support, individual awards/recipient lists, transaction dates, payment evidence, source overlap and reconciliation remain unavailable.

UI update: the leadership summary is now the Scholarships & Support sub-tab. Individual requests and community engagement have separate sub-tabs with their own relevant controls. The source figures and funding table are unchanged; print includes all three views.

Latest source update received December 5, 2026: the community sponsorship summary is approximately $100,000 per fiscal year, supporting approximately 15 organizations. This is the source-provided revised estimate, not an arithmetic addition to an earlier summary or a confirmed payment total. Earlier figures and the reported additional sponsorship are retained in ignored internal provenance with a reconciliation question; they are not current public totals.

## Public note projection

Original verification notes remain in the structured input and generated internal support evidence. Published records use concise interpretation notes and an OSCP source description. Funding values, beneficiary counts, periods, approximation flags and commitment/support status are unchanged.

December 10 stakeholder resolution: public titles are SLU SOE Tuition Scholarships, Outreach Program Scholarships (only iSCORE), and Community Sponsorships. Category-specific source notes and metric dialogs retain commitment/support wording. The revised community estimate and approximate organization count include the newly added support and recipient. The individual additional amount requires reconciliation and is not separately published. Raw supplied titles and historical figures remain internal provenance.

Source revision evidence is retained in `data/scholarships/source_updates.json`, outside the public bundle. It explicitly labels the superseded annual estimate, the conflicting individual descriptions and the current summary; none of its historical entries feeds dashboard calculations.
