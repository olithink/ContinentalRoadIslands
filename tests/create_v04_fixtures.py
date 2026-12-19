#!/usr/bin/env python3
"""Build new regional fixtures from original OSM API extracts, with tags and node IDs unchanged."""
import sys, xml.etree.ElementTree as ET
from pathlib import Path
import osmium
src=Path(sys.argv[1]); dest=Path(__file__).parent/'fixtures'
for label,files in [('bernese-oberland',sorted(src.glob('clip*.osm'))),('serdena',[Path(sys.argv[2])])]:
    nd,ways={},{}
    for f in files:
        r=ET.parse(f).getroot()
        for n in r.findall('node'):
            t={a.get('k'):a.get('v') for a in n.findall('tag')}
            nd[int(n.get('id'))]=(float(n.get('lon')),float(n.get('lat')),t if 'place' in t else {})
        for w in r.findall('way'):
            t={a.get('k'):a.get('v') for a in w.findall('tag')}
            if 'highway' in t:ways[int(w.get('id'))]=([int(a.get('ref')) for a in w.findall('nd')],t)
    used={i for ns,t in ways.values() for i in ns}|{i for i,n in nd.items() if n[2].get('place')}
    target=dest/f'{label}.osm.pbf';target.unlink(missing_ok=True)
    with osmium.SimpleWriter(str(target)) as wr:
        for i in sorted(used&nd.keys()):
            x,y,t=nd[i];wr.add_node(osmium.osm.mutable.Node(id=i,location=(x,y),tags=t))
        for i,(ns,t) in sorted(ways.items()):wr.add_way(osmium.osm.mutable.Way(id=i,nodes=ns,tags=t))
    print(label,len(used&nd.keys()),len(ways),target.stat().st_size,flush=True)
