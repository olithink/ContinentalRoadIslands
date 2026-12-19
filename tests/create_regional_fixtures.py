#!/usr/bin/env python3
"""Build small road-only PBF fixtures from local OSM API XML extracts.
No fabricated geographic features; contributor metadata is intentionally omitted.
Usage: python tests/create_regional_fixtures.py /path/to/OSM_XML_downloads
"""
import sys,xml.etree.ElementTree as ET
from pathlib import Path
import osmium
ROOT=Path(__file__).parent
sources={'wengen':['wengen.osm'],'zermatt':['zermatt.osm'],'chur':['chur.osm','chur-center.osm']}
for label,files in sources.items():
    nd,ways={},{}
    for fname in files:
        root=ET.parse(Path(sys.argv[1])/fname).getroot()
        for n in root.findall('node'):
            tags={t.attrib['k']:t.attrib['v'] for t in n.findall('tag')}
            nd[int(n.attrib['id'])]=(float(n.attrib['lon']),float(n.attrib['lat']),tags if 'place' in tags else {})
        for w in root.findall('way'):
            tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')}
            if 'highway' in tags:ways[int(w.attrib['id'])]=([int(n.attrib['ref']) for n in w.findall('nd')],tags)
    used={ref for refs,_ in ways.values() for ref in refs}|{i for i,n in nd.items() if n[2].get('place')}
    target=ROOT/'fixtures'/f'{label}.osm.pbf';target.parent.mkdir(exist_ok=True);target.unlink(missing_ok=True)
    with osmium.SimpleWriter(str(target)) as writer:
        for i in sorted(used&nd.keys()):
            x,y,t=nd[i];writer.add_node(osmium.osm.mutable.Node(id=i,location=(x,y),tags=t))
        for i,(refs,tags) in sorted(ways.items()):writer.add_way(osmium.osm.mutable.Way(id=i,nodes=refs,tags=tags))
    print(target.name,len(used&nd.keys()),len(ways),target.stat().st_size)
