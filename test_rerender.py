"""Map regeneration preserves all actual embedded results and coverage."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from rerender import read_map
from render import render

class RerenderTests(unittest.TestCase):
    def test_preserve_archived_maps(self):
        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / 'map.html'
            maps = list((root / 'examples').glob('*/*.html'))
            self.assertEqual(len(maps), 6)
            for original in maps:
                with self.subTest(original=original):
                    embedded = read_map(original)
                    render(*embedded, out)
                    self.assertEqual(read_map(out), embedded)
                    self.assertIn('const MAP_VERSION="0.5.1";', out.read_text())
if __name__ == '__main__':
    unittest.main()
