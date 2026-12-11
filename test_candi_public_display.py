"""Candi-approved public labels without changing original source records."""
import json
import re
import subprocess
import unittest
from pathlib import Path
from public_display import grade_display, public_display, NETWORK_ORDER, OFFICE

ROOT = Path(__file__).resolve().parent


class CandiPublicDisplayTests(unittest.TestCase):
    def test_grade_display(self):
        for raw, expected in {'06-08':'6–8','09-12':'9–12','K-05':'K–5','PK-05':'PK–5','PK-08':'PK–8','01-08':'1–8','PK-K':'PK–K','06':'6','K':'K','PK':'PK','6–8':'6–8','06-08, 09-12, K-05, PK-05':'6–8, 9–12, K–5, PK–5'}.items():
            self.assertEqual(grade_display(raw), expected)
        self.assertEqual(public_display({'grades':[{'grade':'3','count':42}]}), {'grades':[{'grade':'3','count':42}]})

    def test_network_order_and_source_preservation(self):
        original = [{'lea': lea, 'count': n} for n, lea in enumerate(reversed(NETWORK_ORDER))]
        copy = json.loads(json.dumps(original))
        result = public_display(original)
        self.assertEqual([r['lea'] for r in result], list(NETWORK_ORDER))
        self.assertEqual(original, copy)
        self.assertEqual({r['lea']:r['count'] for r in result}, {r['lea']:r['count'] for r in original})

    def test_city_garden_and_network_names(self):
        for a,b in [('City Garden Montessori Eaec','City Garden Montessori EAEC'),('City Garden Montessori Ecec','City Garden Montessori ECEC'),('The Biome','The Biome School'),('Genesis School Inc.','Genesis School')]:
            self.assertEqual(public_display(a),b)

    def test_all_directory_addresses_against_original_sources(self):
        # The build's authoritative extraction remains immutable and byte-audited separately.
        original = json.loads((ROOT/'docs/internal/dashboard-data.json').read_text(encoding='utf-8'))
        public = json.loads((ROOT/'dist/summary.json').read_text(encoding='utf-8'))
        by_id = {(r['lea'],r['building']):r for r in original['directory']}
        import openpyxl
        workbook = openpyxl.load_workbook(ROOT/'data/enrollment_demographics/dese_school_building_directory_undated.xlsx', read_only=True, data_only=True)
        sheet = iter(workbook.active.values)
        for _ in range(4): headers = next(sheet)
        source_rows = [dict(zip(headers,row)) for row in sheet]
        source = {(str(r['CTYDIST']).strip().zfill(6),str(r['SCHNUM']).strip().zfill(4)):r for r in source_rows if r.get('CTYDIST')}
        workbook.close()
        self.assertEqual(len(by_id),14)
        for row in public['directory']:
            raw = by_id[row['lea'],row['building']]
            zipcode = str(raw['zip'])
            zipcode = zipcode[:5]+'-'+zipcode[5:] if len(zipcode)==9 else zipcode
            self.assertEqual(row['display_address'], f"{raw['street']}, {raw['city']}, MO {zipcode}")
            self.assertRegex(row['display_address'], r', MO \d{5}(?:-\d{4})?$')
            key = row['lea'],row['building']
            if key == ('048925','6985'):
                dated = json.loads((ROOT/'reference-data/dese-2025-independent.json').read_text())
                address = next(r['address_verbatim'] for r in dated['directory'] if (r['lea'],r['building'])==key)
                self.assertIn('MO '+zipcode,address)
            else:
                self.assertEqual(zipcode.replace('-',''),str(source[key]['SCHZIP']))
        self.assertEqual(public['directory_summary']['distinct_normalized_street_addresses'],12)

    def test_public_school_order_and_grades(self):
        packet = json.loads((ROOT/'dist/summary.json').read_text(encoding='utf-8'))
        self.assertEqual([r['DESE LEA'] for r in packet['schools']],list(NETWORK_ORDER))
        self.assertEqual([r['School'] for r in packet['schools']], ['Académie Lafayette','City Garden Montessori','Frontier Schools','Genesis School','Hope Leadership Academy','The Biome School'])
        for row in packet['directory']:
            self.assertNotRegex(row['grades'],r'\b0\d')
            self.assertNotIn('-',row['grades'])

    def test_javascript_formatter_and_order(self):
        program = "global.window={};"+(ROOT/'public-display.js').read_text(encoding='utf-8')+";console.log(JSON.stringify({grade:window.PublicDisplay.grades('06-08, PK-K'),order:window.PublicDisplay.networkOrder,comparison:window.PublicDisplay.compareSchools({lea:'115926'},{lea:'048914'})}));"
        result=json.loads(subprocess.check_output(['node','-e',program],text=True,encoding='utf-8'))
        self.assertEqual(result['grade'],'6–8, PK–K');self.assertEqual(result['order'],list(NETWORK_ORDER));self.assertGreater(result['comparison'],0)

    def test_office_identity_and_funding_card(self):
        for name in ('index.html','explorer.html','app.js','portal.js','config/dashboards.json'):
            content=(ROOT/'dist'/name).read_text(encoding='utf-8')
            self.assertNotIn('Office of Sponsored Charter Partnerships',content)
            self.assertIn(OFFICE,content)
        portal=(ROOT/'dist/portal.js').read_text(encoding='utf-8')
        self.assertIn('~$100,000',portal);self.assertIn('Annual Community Sponsorships',portal)
        self.assertIn('approximately 15 community organizations',portal)
        self.assertIn('Per fiscal year',portal)


if __name__=='__main__':unittest.main()
