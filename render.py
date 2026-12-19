"""Generate an offline, standalone Leaflet result map."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def render(fc,base,coverage,out):
    def safe(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    template=(ROOT/'assets/map.template.html').read_text()
    for key,value in {'__LEAFLET_CSS__':(ROOT/'assets/leaflet.css').read_text(),'__LEAFLET_JS__':(ROOT/'assets/leaflet.js').read_text(),'__LEAFLET_LICENSE__':(ROOT/'assets/LEAFLET-LICENSE.txt').read_text(),'__RESULTS__':safe(fc),'__LAND__':safe(base),'__COVERAGE__':safe(coverage)}.items():template=template.replace(key,value)
    Path(out).write_text(template)
