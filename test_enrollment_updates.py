"""Source controls, approval gates and partial-population contracts."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from enrollment_updates import (REGISTRY, digest, extract, finish, latest_records,
                                public_packet, reviewed_records)


class EnrollmentUpdatesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = reviewed_records(verify_sources=False)
        cls.schools = json.loads(Path('summary.json').read_text(encoding='utf-8'))['schools']

    def test_source_control_totals_and_preschool_definitions(self):
        rows = {e['extraction']['school_id']: e['extraction'] for e in self.entries}
        g, a = rows['048905'], rows['048914']
        self.assertEqual((g['k12'], g['preschool'], g['state_aid_preschool'], g['reported_all_grades']), (176, 14, 10, 190))
        self.assertEqual([r['count'] for r in g['grades']], [14, 17, 20, 18, 19, 20, 21, 23, 19, 19])
        self.assertIsNone(g['report_date'])
        self.assertEqual(g['reporting_period'], '2026-09')
        self.assertEqual((a['k12'], a['preschool'], a['reported_all_grades']), (1453, 13, 1466))
        self.assertEqual([r['count'] for r in a['grades']], [13, 168, 173, 164, 143, 162, 161, 133, 107, 109, 47, 34, 22, 30])
        self.assertEqual(a['report_date'], '2026-11-05')
        self.assertEqual(list(a['demographic_totals'].values()), [16, 330, 7, 0, 806, 153, 153, 1])
        self.assertIn('Supplied school attribution', a['school_mapping'])

    def test_partial_coverage_missing_is_not_zero_and_baseline_separate(self):
        packet = public_packet(self.schools, 3953, self.entries)
        self.assertEqual((packet['partial_k12'], packet['reporting_schools'], packet['total_schools']), (1629, 2, 6))
        self.assertEqual(packet['baseline']['k12'], 3953)
        self.assertFalse(packet['comparison_available'])
        lafayette=next(r for r in packet['schools'] if r['school_id']=='048914')
        self.assertEqual(list(lafayette['demographics_k12'].values()),[16,321,7,0,805,152,152,0])
        self.assertEqual(sum(lafayette['demographics_k12'].values()),1453)
        self.assertIsNone(next(r for r in packet['schools'] if r['school_id']=='048905')['demographics_k12'])
        missing = [r for r in packet['schools'] if r['submission'] is None]
        self.assertEqual({r['school'] for r in missing}, {'The Biome School', 'City Garden Montessori', 'Frontier Schools', 'Hope Leadership Academy'})
        self.assertTrue(all(r['status'] == 'Awaiting updated enrollment' for r in missing))

    def test_extractions_cannot_change_after_review(self):
        entries = copy.deepcopy(self.entries)
        entries[0]['extraction']['k12'] += 1
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'reviewed.json'
            path.write_text(json.dumps({'submissions': entries}))
            with self.assertRaisesRegex(ValueError, 'changed after review'):
                reviewed_records(path, verify_sources=False)

    def test_unapproved_submission_never_enters_public_counts(self):
        entries = copy.deepcopy(self.entries)
        entries[0]['review']['status'] = 'needs_review'
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'reviewed.json'
            path.write_text(json.dumps({'submissions': entries}))
            accepted = reviewed_records(path, verify_sources=False)
        self.assertEqual(len(accepted), 1)
        self.assertEqual(len(latest_records(accepted)), 1)

    def test_duplicate_files_and_reexported_identical_submissions_rejected(self):
        for semantic in (False, True):
            entries = copy.deepcopy(self.entries)
            duplicate = copy.deepcopy(entries[0])
            duplicate['id'] += '-copy'
            if semantic:
                duplicate['extraction']['source_sha256'] = 'a' * 64
                duplicate['extraction']['source_file'] = 'Renamed re-export.xlsx'
                duplicate['review']['extraction_sha256'] = digest(duplicate['extraction'])
            entries.append(duplicate)
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp)/'reviewed.json'
                path.write_text(json.dumps({'submissions': entries}))
                with self.assertRaisesRegex(ValueError, 'Duplicate'):
                    reviewed_records(path, verify_sources=False)

    def test_grade_corruption_year_and_period_inconsistency_fail(self):
        mutations = [lambda r: r['grades'][0].update(count=r['grades'][0]['count']+1),
                     lambda r: r.update(academic_year='2027-28'),
                     lambda r: r.update(reporting_period='2025-11-05'),
                     lambda r: r.update(report_date='2026-11-06')]
        for mutate in mutations:
            row = copy.deepcopy(self.entries[1]['extraction']); mutate(row)
            with self.assertRaises(ValueError): finish(row)

    def test_later_period_keeps_history_and_same_period_requires_revision(self):
        old = copy.deepcopy(self.entries[1])
        new = copy.deepcopy(old); new['id'] += '-later'
        new['extraction'].update(report_date='2026-12-05', reporting_period='2026-12-05')
        latest = latest_records([old, new])
        self.assertEqual(latest['048914']['id'], new['id'])
        packet = public_packet(self.schools, 3953, [old, new])
        self.assertEqual(len(packet['history']), 2)
        self.assertEqual(packet['partial_k12'], 1453)  # never sums successive reports
        new['extraction'].update(report_date='2026-11-05', reporting_period='2026-11-05')
        with self.assertRaisesRegex(ValueError, 'Ambiguous'): latest_records([old, new])
        new['supersedes'] = old['id']
        self.assertEqual(latest_records([old, new])['048914']['id'], new['id'])

    @unittest.skipUnless((REGISTRY.parent/'originals').exists() and importlib.util.find_spec('pymupdf'), 'Original local reports and PDF parser needed')
    def test_reextract_both_originals_and_verify_byte_identity(self):
        rows = reviewed_records()
        self.assertEqual(len(rows), 2)
        for entry in rows:
            result = extract(REGISTRY.parent/entry['source_path'], entry['extraction']['school_id'])
            self.assertEqual(result, entry['extraction'])


if __name__ == '__main__':
    unittest.main()
