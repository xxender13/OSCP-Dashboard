"""Source-backed regressions for final verification failures; no workbook writes."""
import json
import hashlib
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent


class FinalRemediationTests(unittest.TestCase):
    def test_original_grade_reference_workbooks_match_recorded_hashes(self):
        source = json.loads((ROOT/'reference-data/dese-2025-independent.json').read_text(encoding='utf-8'))
        records = [r for r in source['sources'] if r['local_path'].endswith('_grade.xlsx')]
        self.assertEqual(len(records), 3)
        if not all((ROOT/r['local_path']).is_file() for r in records):
            self.skipTest('Local original grade-reference files are not installed; tracked source snapshot is tested separately')
        for r in records:
            self.assertEqual(hashlib.sha256((ROOT/r['local_path']).read_bytes()).hexdigest(), r['sha256'])

    def test_every_grade_distribution_matches_original_population_and_counts(self):
        source = json.loads((ROOT/'reference-data/dese-2025-independent.json').read_text(encoding='utf-8'))
        rows = json.loads((ROOT/'dist/canvas-learning.json').read_text(encoding='utf-8'))['distributions']
        raw = [r for r in source['grade_records'] if r['level'] != 'State']
        self.assertEqual(len(rows), len(raw))
        complete = 0
        # Public presentation groups networks alphabetically; compare exact population keys.
        raw_key = lambda r: (str(r['lea']),str(r['building']),str(r['GRADE_LEVEL']),r['CONTENT_AREA'],r['CATEGORY'],r['TYPE'])
        source_by_key = {raw_key(r): r for r in raw}
        self.assertEqual(len(source_by_key), len(raw))
        for row in rows:
            before = source_by_key[(str(row['lea']),str(row['building']),str(row['grade']),row['subject'],row['category'],row['group'])]
            for key, sourcekey in [('lea','lea'),('building','building'),('grade','GRADE_LEVEL'),('subject','CONTENT_AREA'),('category','CATEGORY'),('group','TYPE')]:
                self.assertEqual(str(row[key]), str(before[sourcekey]))
            for key in ('REPORTABLE','BELOW_BASIC','BASIC','PROFICIENT','ADVANCED'):
                value = before[key]
                self.assertEqual(row[key], value if isinstance(value,(int,float)) else None)
                if value == '*': self.assertEqual(row['statuses'][key], 'withheld')
            for key in ('BELOW_BASIC','BASIC','PROFICIENT','ADVANCED'):
                if row[key] is not None and row['REPORTABLE'] is not None and row['REPORTABLE'] > 0:
                    self.assertAlmostEqual(row[key+'_PCT'], 100*row[key]/row['REPORTABLE'])
                else: self.assertIsNone(row[key+'_PCT'])
            if all(row[k] is not None for k in ('BELOW_BASIC','BASIC','PROFICIENT','ADVANCED','REPORTABLE')) and sum(row[k] for k in ('BELOW_BASIC','BASIC','PROFICIENT','ADVANCED')) == row['REPORTABLE']:
                complete += 1
        self.assertEqual(complete, 403)

    def test_lafayette_grade_three_distribution_regression(self):
        rows = json.loads((ROOT/'dist/canvas-learning.json').read_text(encoding='utf-8'))['distributions']
        r = next(r for r in rows if r['lea']=='048914' and r['building'] is None and r['grade']=='3' and r['subject']=='Eng. Language Arts' and r['category']=='Total' and r['group']=='Total')
        self.assertEqual([r[k] for k in ('BELOW_BASIC','BASIC','PROFICIENT','ADVANCED','REPORTABLE')], [54,49,38,34,175])

    def test_central_statuses_and_policy_exclusions(self):
        prefix = (ROOT/'analytics.js').read_text(encoding='utf-8').split('// Shared analytical views')[0]
        script = "global.window={};const data={schools:[{'DESE LEA':'048914','SLU sponsor since':2022}]};\n"+prefix
        script += "\nglobal.SponsorshipHistory=window.SponsorshipHistory; const s=window.ReportingStatus;"
        expected = {'before_sponsorship':'Before SLU sponsorship','not_published':'Not published','not_supplied':'Not available','withheld':'Suppressed','suppressed':'Suppressed','not_eligible':'Not eligible','not_applicable':'Not applicable','submission_due':'Awaiting updated submission'}
        script += '\nconst expected='+json.dumps(expected)+';for(const [k,v] of Object.entries(expected))if(s.label(k)!==v)throw Error(k);'
        script += "if(s.historical('048914',2010,{},'withheld')!=='before_sponsorship')throw Error('policy');if(s.historical('048914',2010,{history_period:'earlier'},'withheld')!=='withheld')throw Error('source suppression');"
        script += "if(s.assessment(undefined)!=='not_supplied'||s.assessment({REPORTABLE:0})!=='not_eligible'||s.assessment({statuses:{PROFICIENT:'withheld'}})!=='withheld')throw Error('assessment statuses');"
        subprocess.run(['node','-e',script],check=True,capture_output=True)


if __name__ == '__main__': unittest.main()
