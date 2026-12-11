"""Stakeholder policy regressions against published records and source values."""
import json
from pathlib import Path
import subprocess
import unittest

from display_names import DISPLAY_NAMES

ROOT = Path(__file__).resolve().parent


class StakeholderTests(unittest.TestCase):
    def packet(self, name):
        return json.loads((ROOT / 'dist' / name).read_text(encoding='utf-8'))

    def test_all_six_start_years_and_both_states(self):
        schools = self.packet('summary.json')['schools']
        expected = {'048914': 2022, '115926': 2025, '115911': 2008,
                    '048922': 2023, '048905': 2025, '048925': 2022}
        self.assertEqual({r['DESE LEA']: r['SLU sponsor since'] for r in schools}, expected)
        source = (ROOT/'analytics.js').read_text(encoding='utf-8').split('// Shared analytical views')[0]
        script = 'global.window={}; const data=' + json.dumps({'schools': schools}) + ';\n' + source
        script += '''
const h=window.SponsorshipHistory;
for(const school of data.schools) for(const year of [school['SLU sponsor since']-1,school['SLU sponsor since'],school['SLU sponsor since']+1]) {
 const r={lea:school['DESE LEA'],year};
 if(h.include(r,{}) !== (year>=school['SLU sponsor since'])) throw Error('default period');
 if(!h.include(r,{history_period:'earlier'})) throw Error('earlier period');
 if(year<school['SLU sponsor since'] && !h.phase(r).startsWith('Before SLU sponsorship')) throw Error('missing phase');
}
'''
        subprocess.run(['node', '-e', script], check=True, capture_output=True, text=True)

    def test_every_grade_subject_group_matches_original(self):
        original = json.loads((ROOT/'docs/internal/dashboard-data.json').read_text(encoding='utf-8'))
        rows = self.packet('canvas-learning.json')['grades']
        self.assertEqual({r['grade'] for r in rows}, {'3','4','5','6','7','8','A1','A2','B1','E1','E2','GV'})
        self.assertEqual({r['subject'] for r in rows}, {'Eng. Language Arts','Mathematics','Science','Social Studies'})
        identity = lambda r: tuple(str(r.get(k)) for k in ('lea','building','grade','subject','category','group'))
        original_by_key = {identity(r):r for r in original['matched_map']['grade_slices']}
        self.assertEqual(len(original_by_key), len(original['matched_map']['grade_slices']))
        self.assertEqual({identity(r) for r in rows}, set(original_by_key))
        for row in rows:
            before = original_by_key[identity(row)]
            for key in ('lea','building','level','year','subject','grade','category','group',
                        'school_pct','school_numerator','school_denominator',
                        'state_pct','state_numerator','state_denominator','statuses'):
                self.assertEqual(row.get(key), before.get(key), (key, row))

    def test_funding_labels_values_counts_and_separate_requests(self):
        packet = self.packet('support-data.json')
        rows = packet['scholarships']
        self.assertEqual([r['title'] for r in rows], ['SLU SOE Tuition Scholarships','Outreach Program Scholarships','Community Sponsorships'])
        self.assertEqual([r['amount'] for r in rows], [25000,5000,100000])
        self.assertEqual([r['beneficiary_count'] for r in rows], [10,20,15])
        self.assertEqual([r['amount_approximate'] for r in rows], [True,False,True])
        self.assertIn('iSCORE', rows[1]['support_status'])
        self.assertTrue(all(r['disbursed_amount'] is None for r in rows))
        self.assertEqual(packet['sponsorships']['summary']['requested_amount'], 130220)
        self.assertEqual(packet['engagement']['summary']['participation_instances'], 16860)

    def test_verified_display_reference_and_ids(self):
        summary = self.packet('summary.json')
        self.assertEqual(len(summary['directory']), 14)
        self.assertEqual(len(summary['schools']), 6)
        names = {r['name'] for r in summary['directory']}
        self.assertFalse(set(DISPLAY_NAMES).intersection(names))
        directory = {(r['lea'], r['building']): r['name'] for r in summary['directory']}
        self.assertEqual(directory['048914','1920'], 'Académie Lafayette Armour IHS')
        self.assertEqual(directory['048914','1910'], 'Académie Lafayette Armour IMS')
        for r in summary['buildings']:
            self.assertEqual(r['Building name'], directory[r['DESE LEA'],r['Building code']])
        for r in self.packet('canvas-learning.json')['grades']:
            if r['building']:
                self.assertEqual(r['name'], directory[r['lea'],r['building']])

    def test_mary_exact_activity_corrections_preserve_counts(self):
        rows = {r['id']:r for r in self.packet('support-data.json')['engagement']['rows']}
        self.assertEqual(rows['E-011']['notes'], 'Students in the program as of September; April event attendance is not confirmed; date is the note reference date.')
        self.assertEqual(rows['E-021']['notes'], 'Expected students; three SLU student facilitators are excluded. Attendance is unconfirmed.')
        self.assertEqual(rows['E-021']['status'], 'Planned')


if __name__ == '__main__':
    unittest.main()
