"""Generate compact real OSM fixture from API XML (not synthetic).
Source: https://api.openstreetmap.org/api/0.6/map?bbox=134.75,62.56,135.06,62.76
Usage: python tests/create_aldan_fixture.py /path/to/aldan.osm
"""
import sys
from pathlib import Path
import osmium
p=Path(__file__).parent/'fixtures/aldan.osm.pbf'
if p.exists():p.unlink()
with osmium.SimpleWriter(str(p)) as w:
    class Filter(osmium.SimpleHandler):
        def node(self,n):w.add_node(n)
        def way(self,n):
            if n.tags.get('highway') or n.tags.get('route')=='ferry' or n.tags.get('ferry'):w.add_way(n)
        def relation(self,n):
            if n.tags.get('route')=='ferry':w.add_relation(n)
    Filter().apply_file(sys.argv[1])
