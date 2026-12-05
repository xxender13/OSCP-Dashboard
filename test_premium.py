"""Brand asset integrity and the public packaging boundary."""
import hashlib
from pathlib import Path
import struct
import unittest
import zlib

ROOT = Path(__file__).resolve().parent


def png_content(path):
    raw = path.read_bytes()
    assert raw[:8] == b'\x89PNG\r\n\x1a\n'
    index = 8
    image_data, metadata = [], []
    while index < len(raw):
        length = struct.unpack('>I', raw[index:index + 4])[0]
        kind, value = raw[index + 4:index + 8], raw[index + 8:index + 8 + length]
        if kind == b'IDAT':
            image_data.append(value)
        else:
            metadata.append((kind, value))
        index += length + 12
    return metadata, hashlib.sha256(zlib.decompress(b''.join(image_data))).hexdigest()


class PremiumAssetTests(unittest.TestCase):
    def test_logo_optimization_preserves_all_scanlines_and_metadata(self):
        source = ROOT / 'branding/logos/png/slu-soe-master.png'
        optimized = ROOT / 'branding/logos/optimized/slu-soe-master.png'
        self.assertEqual(png_content(source), png_content(optimized))
        self.assertLess(optimized.stat().st_size, 100000)

    def test_only_selected_current_identity_is_published(self):
        self.assertEqual({p.name for p in (ROOT / 'dist/branding').iterdir()}, {'slu-soe-primary-blue.svg','slu-soe-primary-white.svg','social-preview.png'})
        self.assertEqual((ROOT / 'dist/branding/slu-soe-primary-blue.svg').read_bytes(),
                         (ROOT / 'branding/logos/primary/slu-soe-primary-blue.svg').read_bytes())

    def test_white_logo_is_the_exact_authorized_asset(self):
        self.assertEqual((ROOT/'dist/branding/slu-soe-primary-white.svg').read_bytes(),
                         (ROOT/'branding/logos/primary/slu-soe-primary-white.svg').read_bytes())

    def test_components_are_identical_to_public_bundle(self):
        for name in ['premium.js', 'premium.css', 'analytics.js', 'portal.js']:
            self.assertEqual((ROOT / name).read_bytes(), (ROOT / 'dist' / name).read_bytes())


if __name__ == '__main__':
    unittest.main()
