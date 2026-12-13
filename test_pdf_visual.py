"""Negative geometry regressions complement real Chrome/PDF pixel checks."""
import copy
import unittest
from pdf_visual_checks import validate_geometry

class PdfGeometryTests(unittest.TestCase):
    def probe(self):
        return {'width':640,'height':280,'area':{'left':200},'labels':['Hope Leadership Academy','The Biome School'],
          'rows':[{'label':['Hope Leadership Academy'],'y':60,'barY':60},{'label':['The Biome School'],'y':100,'barY':100}],
          'glyphs':[{'text':'Hope Leadership Academy','left':10,'right':190,'top':52,'bottom':68},
                    {'text':'The Biome School','left':60,'right':190,'top':92,'bottom':108}]}
    def test_negative_left_edge_is_rejected(self):
        p=self.probe();p['glyphs'][0]['left']=-1
        with self.assertRaisesRegex(AssertionError,'Clipped label'):validate_geometry(p)
    def test_right_edge_bar_overlap_is_rejected(self):
        p=self.probe();p['glyphs'][0]['right']=210
        with self.assertRaisesRegex(AssertionError,'overlaps bar'):validate_geometry(p)
    def test_displaced_bars_are_rejected(self):
        p=self.probe();p['rows'][0]['barY']=66
        with self.assertRaisesRegex(AssertionError,'misalignment'):validate_geometry(p)
    def test_overlapping_rows_are_rejected(self):
        p=self.probe();p['glyphs'][0]['bottom']=96
        with self.assertRaisesRegex(AssertionError,'overlap'):validate_geometry(p)

if __name__=='__main__':unittest.main()
