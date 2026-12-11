"""Independent contracts for requests, ranges, plans and compatible populations."""
import json
from pathlib import Path
import unittest

from support_data import engagement, sponsorships, scholarship_summary

ROOT = Path(__file__).resolve().parent


class SupportDataTests(unittest.TestCase):
    def test_leadership_scholarship_summary_preserves_basis_and_periods(self):
        rows = scholarship_summary()
        self.assertEqual([r['amount'] for r in rows], [25000, 5000, 100000])
        self.assertEqual([r['beneficiary_count'] for r in rows], [10, 20, 15])
        self.assertEqual([r['amount_approximate'] for r in rows], [True, False, True])
        self.assertEqual([r['beneficiary_count_approximate'] for r in rows], [False, False, True])
        self.assertEqual(rows[0]['reporting_period'], 'Academic year 2026\u201327')
        self.assertEqual([r['reporting_period'] for r in rows[1:]], ['Per fiscal year'] * 2)
        self.assertIn('Committed', rows[0]['support_status'])
        self.assertTrue(all(r['disbursed_amount'] is None for r in rows))
        self.assertTrue(all(r['verification_notes'] for r in rows))
        self.assertNotIn('total', rows[0])
        raw = json.loads((ROOT/'data/scholarships/leadership_summary.json').read_text())
        self.assertTrue(all(r['source'] == 'Candi' for r in raw['records']))
        self.assertTrue(all(r['source'] == 'OSCP leadership-provided summary' for r in rows))

    def test_scholarships_are_separate_from_workbook_and_engagement(self):
        packet = json.loads((ROOT/'dist/support-data.json').read_text(encoding='utf-8'))
        for public,original in zip(packet['scholarships'],scholarship_summary()):
            # Stakeholder wording changes affect presentation only; all financial
            # values, counts, periods and commitment/payment fields stay exact.
            for key in ('id','amount','amount_approximate','beneficiary_count','beneficiary_count_approximate','beneficiary_type','reporting_period','disbursed_amount'):
                self.assertEqual(public[key],original[key])
            self.assertTrue(public['interpretation'])
            self.assertNotIn('verification_notes',public)
        self.assertEqual(packet['sponsorships']['summary']['requested_amount'], 130220)
        self.assertIsNone(packet['sponsorships']['summary']['approved_amount'])
        self.assertEqual(packet['engagement']['summary']['participation_instances'], 16860)
        self.assertEqual(len(packet['engagement']['rows']), 23)
        self.assertEqual(len(packet['sponsorships']['rows']), 26)
        self.assertNotIn('combined_funding', packet)
        self.assertNotIn(110000, [r['amount'] for r in packet['scholarships']])
        self.assertNotIn(85000, [r['amount'] for r in packet['scholarships']])

    def test_engagement_populations_and_ranges(self):
        data = engagement()
        summary, rows = data['summary'], data['rows']
        self.assertEqual(summary['activities'], 23)
        self.assertEqual(summary['numeric_activities'], 22)
        self.assertEqual(summary['reported_numeric_activities'], 19)
        self.assertEqual(summary['eligible_activities'], 15)
        self.assertEqual(summary['participation_instances'], 16860)
        self.assertEqual(summary['ongoing_programs'], 2)
        self.assertEqual(summary['planned_activities'], 3)
        self.assertIsNone(summary['unique_students'])
        fair = next(r for r in rows if r['activity'] == 'SLPS College Fair')
        self.assertEqual((fair['participants_min'], fair['participants_max']), (700, 900))
        self.assertEqual(fair['participation_type'], 'estimated_event')
        bee = next(r for r in rows if 'Spelling Bee' in r['activity'])
        self.assertEqual(bee['participants_min'], 200)  # finalist subset never added
        hope = next(r for r in rows if r['activity'] == 'Hope Ignite College Preparation')
        self.assertEqual((hope['status'], hope['participants_min']), ('Planned', 25))
        self.assertTrue(all(r['status'] == 'Planned' for r in rows if r['start_date'] and r['start_date'].startswith('2026-11')))
        garden = next(r for r in rows if 'Black History' in r['activity'])
        self.assertIsNone(garden['participants_min'])
        visit = next(r for r in rows if 'Ferguson' in r['activity'])
        self.assertIsNone(visit['start_date'])
        self.assertIsNone(next(r for r in rows if r['activity'] == 'Student Support Program')['start_date'])

    def test_blank_decisions_never_approve_or_pay(self):
        event = {'record': {'Organization Name': 'Example', 'Amount Requested': 500},
                 'origins': [{'sheet': 'FY26', 'row': 2}, {'sheet': 'FY27', 'row': 2}]}
        result = sponsorships([event])
        row = result['rows'][0]
        self.assertEqual(row['status'], 'Unknown')
        self.assertIsNone(row['fiscal_year'])
        self.assertEqual(row['worksheet_years'], ['FY26', 'FY27'])
        self.assertIsNone(row['approved_amount'])
        self.assertIsNone(result['summary']['approved_entries'])
        self.assertEqual(result['summary']['requested_amount'], 500)
        self.assertEqual(result['summary']['source_rows'], 2)
        self.assertEqual(result['summary']['unique_entries'], 1)
        event['record']['Decision Status'] = 'Approved'
        row = sponsorships([event])['rows'][0]
        self.assertEqual(row['status'], 'Approved')
        self.assertIsNone(row['approved_amount'])  # approval alone is not a dollar amount

    @unittest.skipUnless((ROOT/'qa/event-audit.json').exists(), 'Local workbook evidence required')
    def test_workbook_deduplication_and_safe_allowlist(self):
        source = json.loads((ROOT/'qa/event-audit.json').read_text(encoding='utf-8'))
        result = sponsorships(source['records'])
        s = result['summary']
        self.assertEqual((s['source_rows'], s['unique_entries'], s['duplicate_rows']), (65, 26, 39))
        self.assertEqual((s['requests_with_amount'], s['requested_amount']), (19, 130220))
        self.assertEqual((s['dated_entries'], s['fiscal_year_entries']), (1, 0))
        self.assertTrue(all(r['status'] == 'Unknown' for r in result['rows']))
        serialized = json.dumps(result).casefold()
        for private in ('funding source', 'approval authority', 'invites', 'rationale', 'herrmann'):
            self.assertNotIn(private, serialized)

    def test_public_packet_preserves_separate_enrollment(self):
        packet = json.loads((ROOT/'dist/support-data.json').read_text(encoding='utf-8'))
        original = engagement()
        self.assertEqual(packet['engagement']['summary'], original['summary'])
        for public, before in zip(packet['engagement']['rows'], original['rows']):
            self.assertEqual({k:v for k,v in public.items() if k not in ('notes','missing_reason')}, {k:v for k,v in before.items() if k not in ('notes','missing_reason')})
        summary = json.loads((ROOT/'dist/summary.json').read_text(encoding='utf-8'))
        self.assertEqual(summary['kpi_metrics']['students']['value'], 3953)
        self.assertNotIn('unique_students', summary['kpi_metrics'])


if __name__ == '__main__':
    unittest.main()
