#!/usr/bin/env python3
"""Regenerate a standalone map from existing HTML or GeoJSON, without graph analysis."""
import argparse,json
from pathlib import Path
from render import render

def read_map(path):
    """Reuse the exact embedded results (including ferry-dependent features) and basemap."""
    source=Path(path).read_text(encoding='utf-8')
    marker='<script>\nconst data='
    offset=source.rfind(marker)
    if offset<0:
        raise ValueError('Not a supported Continental Road Islands HTML map')
    decoder=json.JSONDecoder()
    offset+=len(marker)
    data,offset=decoder.raw_decode(source,offset)
    for name in ('land','coverage'):
        sep=', '+name+'='
        if not source.startswith(sep,offset):
            raise ValueError('Unexpected embedded map format: '+name)
        value,offset=decoder.raw_decode(source,offset+len(sep))
        if name=='land':land=value
        else:coverage=value
    if not source.startswith(', m=data.metadata;',offset):
        raise ValueError('Unexpected end of embedded map data')
    return data,land,coverage

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',help='Existing map.html or a result GeoJSON')
    p.add_argument('--land',help='Land mask (required for GeoJSON only)')
    p.add_argument('--coverage')
    p.add_argument('--out')
    a=p.parse_args()
    f=Path(a.input)
    if f.suffix.lower()=='.html':
        if a.land or a.coverage:p.error('HTML already embeds the land mask and coverage; omit --land and --coverage')
        data,base,c=read_map(f)
        out=Path(a.out) if a.out else f.with_name(f.stem+'_v0.5.1.html')
    else:
        if not a.land:p.error('--land is required for GeoJSON input')
        from shapely.geometry import mapping
        from analyze import land_data, polygons, coverage
        _,all_land=land_data(a.land)
        base={'type':'FeatureCollection','features':[{'type':'Feature','properties':{},'geometry':mapping(g.simplify(.12,preserve_topology=True))} for g in polygons(all_land) if g.area>.02]}
        c=coverage(a.coverage)
        data=json.loads(f.read_text())
        out=Path(a.out) if a.out else f.with_name('map.html')
    render(data,base,c,out)
if __name__=='__main__':main()
