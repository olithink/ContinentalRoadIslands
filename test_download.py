"""Network-free smoke test for the Canada download target."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent

class DownloadTests(unittest.TestCase):
    def test_canada(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copy2(ROOT / 'download_data.sh', work)
            (work / 'data').mkdir()
            (work / 'bin').mkdir()
            (work / 'data/ne_10m_land.zip').write_text('existing land')
            fake_curl = work / 'bin/curl'
            fake_curl.write_text("""#!/bin/bash
set -eu
while [[ $# -gt 0 ]]; do
  case "$1" in
    https://*) url=$1; shift ;;
    -o) output=$2; shift 2 ;;
    *) shift ;;
  esac
done
printf '%s\n' "$url" > "$output"
""")
            fake_curl.chmod(0o755)
            env = dict(os.environ, PATH=str(work / 'bin') + os.pathsep + os.environ['PATH'])
            subprocess.run(['bash', str(work / 'download_data.sh'), 'canada'], env=env, check=True)
            data = work / 'data'
            self.assertEqual((data / 'canada.osm.pbf').read_text().strip(),
                             'https://download.geofabrik.de/north-america/canada-latest.osm.pbf')
            self.assertEqual((data / 'canada.poly').read_text().strip(),
                             'https://download.geofabrik.de/north-america/canada.poly')
            self.assertEqual((data / 'ne_10m_land.zip').read_text(), 'existing land')
            self.assertEqual(list(data.glob('*.part')), [])
if __name__ == '__main__':
    unittest.main()
