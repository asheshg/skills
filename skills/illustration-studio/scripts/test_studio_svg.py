from pathlib import Path
import unittest
from studio_svg import inspect
NS='http://www.w3.org/2000/svg'
ROOT=Path(__file__).resolve().parents[1]
def wrap(body, vb="0 0 100 100"):
    return f'<svg xmlns="{NS}" viewBox="{vb}">{body}</svg>'
class VectorContract(unittest.TestCase):
    def reject(self, xml):
        with self.assertRaises(ValueError):
            inspect(xml)
    def test_editable(self):
        self.assertEqual(inspect(wrap('<g id="p"><rect width="20" height="30"/></g><g id="q"><circle r="6"/></g>'))['named_parts'], ['p','q'])
    def test_raster_wrapper(self):
        self.reject(wrap('<image href="data:image/png;base64,AAA"/>'))
    def test_active_and_external_content(self):
        for snippet in ('<script/>','<use href="https://example.com/a.svg"/>','<rect fill="url(https://example.com/a)" width="10" height="10"/>','<rect onload="go()" width="10" height="10"/>'):
            with self.subTest(snippet=snippet): self.reject(wrap(snippet))
    def test_declarations(self):
        self.reject('<!DOCTYPE svg [<!ENTITY x "a">]>'+wrap('<title>&x;</title>'))
    def test_bad_viewport(self):
        for vb in ['0 0 0 100','0 0 NaN 100','0 0 50']:
            with self.subTest(vb=vb): self.reject(wrap('',vb))
    def test_empty_part(self):
        self.reject(wrap('<g id="p"><rect width="20" height="30"/></g><g id="q"><title>empty</title></g>'))
    def test_duplicate_id(self):
        self.reject(wrap('<g id="p"><rect width="20" height="30"/></g><g id="p"><circle r="6"/></g>'))
    def test_nonvisible_shapes(self):
        self.reject(wrap('<g id="a"><rect width="10" height="10" opacity="0"/></g><g id="b"><circle r="6"/></g>'))
    def test_flattened(self):
        self.reject(wrap('<g id="a"><path d="M 0 0 L 8 9"/></g>'))
    def test_pilot_fixture(self):
        p=ROOT/'examples'/'field-notes.svg'
        report=inspect(p.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(report['named_parts']),4)

