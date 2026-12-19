#!/usr/bin/env python3
"""Continental Road Islands - physical motor-road connectivity from OSM PBF."""
import argparse, array, collections, hashlib, json, math, sys, time, zipfile, unicodedata
from anyascii import anyascii
from ferries import FerryRelations, is_ferry, relation_tags, merge_ferries
from pathlib import Path
import numpy as np
import osmium
import shapely as sh
from shapely.geometry import Polygon, Point, shape, mapping, LineString
import shapefile
from scipy.spatial import cKDTree

ROAD_TYPES=set('motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service track road'.split())
VERSION='0.5.1'
MOTOR_OK={'yes','designated','permissive','private','destination','customers','delivery','forestry','agricultural','permit','official'}
# Only streets plausible for a settlement centre participate in name matching.
SETTLEMENT_STREETS={'residential','living_street','unclassified','tertiary','secondary','primary','pedestrian'}
MOTOR_KEYS=('motorcar','motor_vehicle','vehicle','access')

def car_access(t):
    # Most specific explicit restriction wins. Electric-car permission makes a
    # connection usable by at least one class of ordinary motor vehicles.
    if t.get('electric_car') in MOTOR_OK:return 'allowed'
    for key in MOTOR_KEYS:
        val=t.get(key)
        if val in MOTOR_OK:return 'allowed'
        if val in ('no','use_sidepath'):return 'denied'
    return 'unknown'

ANCHORS=[('North America',-99.1332,19.4326),('South America',-47.8825,-15.7942),('Eurasia',13.405,52.52),('Africa',28.0473,-26.2041),('Australia',151.2093,-33.8688),('East Asia',116.4074,39.9042),('India',77.209,28.6139),('Middle East',46.6753,24.7136)]
LAND_ANCHORS=[(-99.1332,19.4326),(-47.8825,-15.7942),(13.405,52.52),(28.0473,-26.2041),(151.2093,-33.8688),(0,-85),(-176,66)]  # Chukotka is split from Eurasia by the antimeridian in Natural Earth

def road_reason(t,policy='road'):
    if t.get('route')=='ferry' or t.get('ferry') not in (None,'','no') or t.get('highway')=='ferry': return 'ferry'
    if (t.get('winter_road') in ('yes','designated','only') or t.get('ice_road') in ('yes','designated','only') or t.get('ice')=='yes' or t.get('surface') in ('ice','snow') or t.get('seasonal') in ('winter','winter_only') or t.get('highway')=='ice_road'): return 'winter_or_ice'
    for key in ('access:conditional','vehicle:conditional','motor_vehicle:conditional','motorcar:conditional'):
        v=t.get(key,'').lower()
        if policy!='road' and ('no @ (summer' in v or ('winter' in v and t.get(key.split(':')[0])=='no')): return 'winter_or_ice'
    h=t.get('highway')
    if t.get('area')=='yes': return 'area'
    if policy=='road':
        # The physical quality heuristic is independent of legal access.
        # Bad tracks are conservatively not treated as normal road links.
        motor_evidence=any(t.get(k) in MOTOR_OK for k in ('electric_car','motorcar','motor_vehicle'))
        if h not in ROAD_TYPES and not (h in ('pedestrian','path','footway','cycleway','bridleway') and motor_evidence):
            return 'other'
        smooth=t.get('smoothness')
        if smooth in ('very_bad','horrible','very_horrible','impassable'):
            return 'rough_road'
        if h=='track':
            grade=t.get('tracktype')
            if smooth=='bad' or grade in ('grade3','grade4','grade5'):
                return 'rough_track'
            # A track is not necessarily a normal road. Accept reliable
            # positive construction evidence, not access permission.
            if not (grade=='grade1' or smooth in ('excellent','good','intermediate') or t.get('surface') in ('asphalt','concrete','concrete:plates','paved','paving_stones')):
                return 'track_quality_unknown'
        return None
    access=car_access(t)
    if h in ROAD_TYPES:
        if policy=='motor' and access=='denied':return 'motor_access_no'
        return None
    # Pedestrian streets in Zermatt are real paved streets for electric cars.
    # Do not admit ordinary footways/paths unless motor access is explicit.
    if h in ('pedestrian','path','footway','cycleway','bridleway') and access=='allowed' and any(t.get(k) in MOTOR_OK for k in ('electric_car','motorcar','motor_vehicle')):return None
    return 'other'

def distance(a,b,c,d):
    x,y=math.radians(c-a),math.radians(d-b)
    q=math.sin(y/2)**2+math.cos(math.radians(b))*math.cos(math.radians(d))*math.sin(x/2)**2
    return 12742017.6*math.asin(math.sqrt(min(1,q)))

class Graph:
    def __init__(self):
        self.ids={}; self.p=array.array('q'); self.x=array.array('i'); self.y=array.array('i'); self.length=array.array('d'); self.edges=array.array('I'); self.street=array.array('B'); self.missing=set()
    def node(self, ident, lon, lat):
        i=self.ids.get(ident)
        if i is not None: return i
        i=len(self.p); self.ids[ident]=i; self.p.append(-1); self.x.append(round(lon*1e7)); self.y.append(round(lat*1e7)); self.length.append(0); self.edges.append(0); self.street.append(0); return i
    def find(self,i):
        r=i
        while self.p[r]>=0: r=self.p[r]
        while i!=r: j=self.p[i]; self.p[i]=r; i=j
        return r
    def union(self,a,b):
        a,b=self.find(a),self.find(b)
        if a==b:return
        if self.p[a]>self.p[b]:a,b=b,a
        self.p[a]+=self.p[b]; self.p[b]=a
    def edge(self,a,b):
        if a==b:return
        self.union(a,b); self.length[a]+=distance(self.x[a]/1e7,self.y[a]/1e7,self.x[b]/1e7,self.y[b]/1e7); self.edges[a]+=1

def localized_name(t):
    original=t.get('name') or t.get('name:de') or t.get('name:en') or t.get('int_name')
    if not original:return None
    for key in ('name:de','name:en','int_name'):
        if t.get(key):
            preferred=t[key];source=key;break
    else:
        nonlatin=any(c.isalpha() and 'LATIN' not in unicodedata.name(c,'') for c in original)
        preferred=anyascii(original) if nonlatin else original
        preferred=preferred or original;source='transliteration' if preferred!=original else 'name'
    return {'original':original,'preferred':preferred,'display':f'{preferred} ({original})' if preferred!=original else original,'source':source}

class Read(osmium.SimpleHandler):
    def __init__(self,policy='road',ferry_relations=None):
        super().__init__(); self.g=Graph(); self.counts=collections.Counter(); self.places=[]; self.policy=policy
        self.ferry_relations=ferry_relations;self.ferry_ways=[];self.relation_only_ferry_ids=set()
    def node(self,n):
        if n.tags.get('place') in ('city','town','village','hamlet','isolated_dwelling') and n.location.valid():
            name=localized_name(n.tags)
            if name:self.places.append((n.location.lon,n.location.lat,name['original'],n.tags['place'],name))
    def way(self,w):
        rels=self.ferry_relations.get(w.id,[]) if self.ferry_relations is not None else []
        if is_ferry(w.tags) or (rels and not w.tags.get('highway')):
            self.counts['excluded_ferry']+=1
            if self.ferry_relations is not None:
                self.ferry_ways.append((w.id,relation_tags(rels,dict(w.tags)),[(n.ref,(n.lon,n.lat) if n.location.valid() else None) for n in w.nodes]))
                if not is_ferry(w.tags):self.relation_only_ferry_ids.add(w.id)
            return
        reason=road_reason(w.tags,self.policy)
        if reason: self.counts['excluded_'+reason]+=1; return
        self.counts['road_ways']+=1
        prev=None; gap=False; street=w.tags.get('highway') in SETTLEMENT_STREETS
        for n in w.nodes:
            if not n.location.valid():
                self.counts['missing_refs']+=1
                if prev is not None:self.g.missing.add(prev)
                prev=None; gap=True; continue
            i=self.g.node(n.ref,n.lon,n.lat)
            if gap:self.g.missing.add(i); gap=False
            if prev is not None:
                self.g.edge(prev,i)
                if street and prev!=i:self.g.street[prev]=self.g.street[i]=1
            prev=i

def polygons(g):
    if g.geom_type=='Polygon': yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polygons(p)

def land_data(path):
    if str(path).lower().endswith('.zip'):
        reader=shapefile.Reader(str(path)); parts=[shape(s.__geo_interface__) for s in reader.iterShapes()]
    else:
        j=json.loads(Path(path).read_text()); parts=[shape(f['geometry']) for f in j['features']] if j['type']=='FeatureCollection' else [shape(j.get('geometry',j))]
    # Natural Earth splits even connected continental polygons; dissolve before selecting by anchors.
    all_land=sh.union_all([p for g in parts for p in polygons(sh.make_valid(g))]); ps=list(polygons(all_land)); mainland=[]
    for p in ps:
        if any(p.covers(Point(*a)) for a in LAND_ANCHORS): mainland.append(p)
    if not mainland: raise ValueError('No continental land anchor matched the supplied global land polygons')
    main=sh.union_all(mainland); sh.prepare(main); sh.prepare(all_land)
    return main,all_land

def coverage(path):
    if not path:return None
    if str(path).endswith('.poly'):
        outer=[]; holes=[]; ring=[]; hole=False; active=False
        for line in Path(path).read_text().splitlines()[1:]:
            a=line.split()
            if not a:continue
            if line.strip()=='END':
                if active:
                    (holes if hole else outer).append(Polygon(ring)); ring=[]; active=False
                else:break
            elif not active:hole=line.strip().startswith('!');active=True
            else:ring.append(tuple(map(float,a)))
        return sh.union_all(outer).difference(sh.union_all(holes))
    j=json.loads(Path(path).read_text()); return sh.union_all([shape(f['geometry']) for f in j['features']]) if j['type']=='FeatureCollection' else shape(j.get('geometry',j))

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def roots_for(g):
    return np.fromiter((g.find(i) for i in range(len(g.p))),dtype=np.int64,count=len(g.p))

def unit_xyz(lon,lat):
    lon=np.radians(lon);lat=np.radians(lat);c=np.cos(lat)
    return np.column_stack((c*np.cos(lon),c*np.sin(lon),np.sin(lat)))

def assign_places(places,g,roots,max_m=250,ambiguity_m=25):
    """Choose nearest eligible settlement-street nodes across ALL components.

    Compare alternatives within the ambiguity margin; leave ambiguous/unmatched
    place nodes unassigned. This is a conservative nearest-node approximation,
    not a settlement boundary / population analysis.
    """
    result=collections.defaultdict(list); audit=collections.Counter()
    street_ids=np.flatnonzero(np.asarray(g.street))
    if not places or not street_ids.size:return result,dict(audit)
    sx=np.asarray(g.x)[street_ids]/1e7; sy=np.asarray(g.y)[street_ids]/1e7
    tree=cKDTree(unit_xyz(sx,sy)); del sx,sy
    radius=2*math.sin(max_m/(2*6371008.8))
    rank={'city':0,'town':1,'village':2,'hamlet':3,'isolated_dwelling':4}
    for place in places:
        lon,lat,name,kind=place[:4];details=place[4] if len(place)>4 else localized_name({'name':name})
        center=unit_xyz([lon],[lat])[0]
        # query_ball_point checks every nearby eligible node, so closely
        # spaced competing components cannot be hidden behind dense samples.
        local=tree.query_ball_point(center,radius)
        if not local:audit['no_street_within_radius']+=1;continue
        idx=np.asarray(local,dtype=np.int64); chord=np.linalg.norm(tree.data[idx]-center,axis=1)
        metres=2*6371008.8*np.arcsin(np.minimum(1,chord/2)); order=np.argsort(metres,kind='stable')
        best=int(order[0]); r=int(roots[street_ids[idx[best]]]); d=float(metres[best]); alternatives=roots[street_ids[idx]]!=r
        if np.any(alternatives & (metres<=d+ambiguity_m)):
            audit['ambiguous']+=1;continue
        result[r].append({'name':name,'display_name':details['display'],'name_preferred':details['preferred'],'name_source':details['source'],'kind':kind,'distance_m':round(d,1)})
        audit['assigned']+=1
    for associations in result.values():associations.sort(key=lambda v:(rank[v['kind']],v['distance_m'],v['name']))
    return result,dict(audit)

def boundary_relation(geometry,cov,boundary=None):
    """Classify original geometry against the exact extract polygon (no buffer).

    'touches' includes a crossing, a tangency or a line on the boundary.
    'outside' is out of the region entirely, e.g. a complete-way carryover.
    """
    if cov is None or sh.contains_properly(cov,geometry):return None
    if boundary is None:boundary=cov.boundary
    if sh.intersects(boundary,geometry):return 'touches'
    if not sh.intersects(cov,geometry):return 'outside'
    # Conservative fallback for malformed/degenerate geometry: not strictly inside.
    return 'touches'

class GeometryRead(osmium.SimpleHandler):
    def __init__(self,g,roots,features,simplify,policy='road',cov=None):
        super().__init__(); self.g=g; self.roots=roots; self.features=features; self.simplify=simplify; self.policy=policy
        self.cov=cov; self.boundary=cov.boundary if cov is not None else None; self.boundary_contacts={}; self.quality_contacts=collections.defaultdict(collections.Counter)
        if cov is not None:sh.prepare(cov);sh.prepare(self.boundary)
    def way(self,w):
        reason=road_reason(w.tags,self.policy)
        if reason:
            if reason in ('rough_road','rough_track','track_quality_unknown'):
                connected_roots=set()
                for n in w.nodes:
                    i=self.g.ids.get(n.ref)
                    if i is not None and int(self.roots[i]) in self.features:
                        connected_roots.add(int(self.roots[i]))
                for r in connected_roots:self.quality_contacts[r][reason]+=1
            return
        run=[]; last=None
        def flush():
            if last in self.features and len(run)>1:
                line=LineString(run)
                # Check raw road geometry BEFORE display simplification. A road
                # may cross a concave boundary or hole between two inside nodes.
                if self.cov is not None and self.boundary_contacts.get(last)!='touches':
                    relation=boundary_relation(line,self.cov,self.boundary)
                    if relation:self.boundary_contacts[last]=relation
                simplified=line.simplify(self.simplify); self.features[last]['geometry']['coordinates'].append([[round(a,6),round(b,6)] for a,b in simplified.coords])
        for n in w.nodes:
            i=self.g.ids.get(n.ref); r=int(self.roots[i]) if i is not None else None
            if r!=last:flush();run=[];last=r
            if r in self.features:run.append((self.g.x[i]/1e7,self.g.y[i]/1e7))
        flush()

def build_features(a,h,g,roots,main_roots,anchor_results,main_land,all_land,cov,unknown,ferry_boundary):
    n=len(g.p);lengths=np.bincount(roots,weights=np.asarray(g.length),minlength=n);counts=np.bincount(roots,minlength=n);edges=np.bincount(roots,weights=np.asarray(g.edges),minlength=n)
    x=np.asarray(g.x,dtype=np.float64)/1e7;y=np.asarray(g.y,dtype=np.float64)/1e7
    inner=cov.buffer(-a.boundary_buffer_deg) if cov is not None else None
    if inner is not None:sh.prepare(inner)
    candidates=np.flatnonzero((lengths>=a.min_km*1000)&(edges>0)); candidates=np.array([i for i in candidates if i not in main_roots],dtype=np.int64)
    print(f'{n:,} road nodes; {np.count_nonzero(edges):,} components with edges; {len(candidates)} candidates before land filter',file=sys.stderr,flush=True)
    # Group all candidate nodes (not only centroids) to identify land and edge-of-extract cases.
    sel=np.flatnonzero(np.isin(roots,candidates)); order=np.argsort(roots[sel],kind='stable'); sel=sel[order]; split=np.flatnonzero(np.diff(roots[sel]))+1 if len(sel) else []
    groups=np.split(sel,split) if len(sel) else []
    print('Matching settlement centres against all eligible street components...',file=sys.stderr,flush=True)
    place_matches,place_audit=assign_places(h.places,g,roots,a.place_radius_m,a.place_ambiguity_m)
    missing_roots={int(roots[i]) for i in g.missing}; excluded=collections.Counter(); features={}; audit=[]
    for ids in groups:
        r=int(roots[ids[0]]); xx=x[ids]; yy=y[ids]; pts=sh.points(xx,yy); onmain=sh.intersects_xy(main_land,xx,yy); onland=sh.intersects_xy(all_land,xx,yy)
        nm=int(onmain.sum()); ni=int((onland&~onmain).sum()); nu=len(ids)-nm-ni
        landclass='mainland' if nm else 'island' if ni else 'uncertain'
        if landclass=='island':
            excluded['island']+=1
            if nu:excluded['island_with_unresolved_coast']+=1
            continue
        # Any off-model points or mixed land are explicit coastal/model uncertainty.
        land_uncertain=bool(nu or landclass=='uncertain' or (nm and nm/len(ids)<.01))
        edge=False
        if cov is not None:
            edge=not bool(np.all(sh.intersects_xy(inner,xx,yy)))
        b=[float(xx.min()),float(yy.min()),float(xx.max()),float(yy.max())]; center=(np.mean(xx),np.mean(yy)); ix=int(np.argmin((xx-center[0])**2+(yy-center[1])**2)); rep=[float(xx[ix]),float(yy[ix])]
        associations=place_matches.get(r,[]); labels=list(dict.fromkeys(v for p in associations for v in (p['display_name'],p['name'],p['name_preferred'])))
        street_count=int(np.count_nonzero(np.asarray(g.street)[ids]))
        flags=[]
        if r in unknown:flags.append('ferry_uncertain')
        if not street_count:flags.append('no_settlement_streets')
        if landclass=='uncertain':flags.append('land_unresolved')
        if a.scope=='regional':flags.append('regional_extract')
        if a.scope=='regional' and cov is None:flags.append('coverage_unknown')
        if edge:flags.append('near_extract_boundary')
        if r in missing_roots:flags.append('missing_node_refs')
        if land_uncertain:flags.append('coastline_uncertain')
        if a.scope=='planet' and any(v['network'] is None for v in anchor_results):flags.append('missing_main_anchor')
        if a.scope=='planet' and h.counts['missing_refs']:flags.append('input_has_missing_refs')
        status='review' if any(f not in ('regional_extract',) for f in flags) else 'regional_candidate' if a.scope=='regional' else 'planet_candidate'
        prop={'id':r,'name':labels[0] if labels else f'Netz {r}','name_original':associations[0]['name'] if associations else None,'nearby_places':labels,'assigned_places':associations,'settlement_street_nodes':street_count,'km':round(float(lengths[r]/1000),3),'nodes':int(counts[r]),'segments':int(edges[r]),'position':rep,'bbox':b,'land_class':landclass,'land_nodes':{'mainland':nm,'island':ni,'unknown':nu},'status':status,'flags':flags}
        if landclass=='uncertain':excluded['uncertain_land_visible_for_review']+=1
        features[r]={'type':'Feature','properties':prop,'geometry':{'type':'MultiLineString','coordinates':[]}}
    print(f'{len(features)} candidates before exact-boundary check; {excluded}; extracting road geometry...',file=sys.stderr,flush=True)
    boundary_excluded=[]; boundary_counts=collections.Counter()
    if features:
        geom=GeometryRead(g,roots,features,a.simplify_deg,a.road_policy,cov); geom.apply_file(a.pbf)
        for r,contacts in geom.quality_contacts.items():
            props=features[r]['properties']
            props['quality_contact_counts']=dict(contacts)
            if 'track_quality_unknown' in contacts:props['flags'].append('track_quality_unknown')
            if 'rough_road' in contacts or 'rough_track' in contacts:props['flags'].append('rough_road_connection')
            props['status']='review'
        for r,relation in ferry_boundary.items():
            if r in features:geom.boundary_contacts.setdefault(r,relation)
        for r,relation in geom.boundary_contacts.items():
            feature=features[r]; props=feature['properties']; props['boundary_contact']=relation
            flag='touches_extract_boundary' if relation=='touches' else 'outside_extract_boundary'
            if flag not in props['flags']:props['flags'].append(flag)
            boundary_counts[relation]+=1
            if a.boundary_policy=='exclude':
                props['status']='excluded_boundary'; props['exclusion_reason']='assumed_connected_or_outside_extract'
                boundary_excluded.append(features.pop(r))
                excluded['boundary_contacts' if relation=='touches' else 'outside_extract']+=1
            else:props['status']='review'
    for feature in features.values():
        feature['properties'].setdefault('boundary_contact',None)
        feature['properties'].setdefault('quality_contact_counts',{})
    print(f'{len(features)} retained; {len(boundary_excluded)} excluded by exact boundary; contacts {dict(boundary_counts)}',file=sys.stderr,flush=True)
    return features,boundary_excluded,boundary_counts,excluded,place_audit,lengths,counts,edges

def analyze(a):
    t=time.time(); print('Reading OSM and joining roads...',file=sys.stderr,flush=True)
    print('Reading ferry relations...',file=sys.stderr,flush=True)
    fr=FerryRelations();fr.apply_file(a.pbf);ferry_relations=fr.members
    h=Read(a.road_policy,ferry_relations); h.apply_file(a.pbf,locations=True,idx=a.location_index); g=h.g
    n=len(g.p)
    if not n:raise ValueError('No road nodes in input')
    roots=roots_for(g); lengths=np.bincount(roots,weights=np.asarray(g.length),minlength=n); counts=np.bincount(roots,minlength=n); edges=np.bincount(roots,weights=np.asarray(g.edges),minlength=n)
    x=np.asarray(g.x,dtype=np.float64)/1e7; y=np.asarray(g.y,dtype=np.float64)/1e7
    main_roots=set(); anchor_results=[]
    if a.scope=='regional':main_roots.add(int(np.argmax(lengths)))
    else:
        for label,lon,lat in ANCHORS:
            mask=(np.abs(y-lat)<.2)&(np.abs(x-lon)<.2/max(.1,math.cos(math.radians(lat))))
            rr=np.unique(roots[mask]); chosen=int(rr[np.argmax(lengths[rr])]) if rr.size else None
            if chosen is not None:main_roots.add(chosen)
            anchor_results.append({'anchor':label,'network':chosen})
    main_land,all_land=land_data(a.land); cov=coverage(a.coverage)
    road_roots=roots
    base_main=set(main_roots)
    ferry_stats,unknown_base,ferry_paths,ferry_boundary,ferry_audit=merge_ferries(g,road_roots,h.ferry_ways,all_land,cov,a.ferries)
    merged_roots=roots_for(g) if a.ferries!='none' else road_roots
    merged_main={int(merged_roots[r]) for r in base_main}
    unknown_final={int(merged_roots[r]) for r in unknown_base}
    print('Building road-only comparison...',file=sys.stderr,flush=True)
    road_features,road_excluded,road_boundary_counts,road_exclusions,road_place_audit,road_lengths,road_counts,road_edges=build_features(a,h,g,road_roots,base_main,anchor_results,main_land,all_land,cov,unknown_base,{})
    if np.array_equal(merged_roots,road_roots) and not ferry_boundary:
        features,boundary_excluded,boundary_counts,excluded,place_audit,lengths,counts,edges=road_features,road_excluded,road_boundary_counts,road_exclusions,road_place_audit,road_lengths,road_counts,road_edges
    else:
        print('Building ferry-connected graph results...',file=sys.stderr,flush=True)
        features,boundary_excluded,boundary_counts,excluded,place_audit,lengths,counts,edges=build_features(a,h,g,merged_roots,merged_main,anchor_results,main_land,all_land,cov,unknown_final,ferry_boundary)
    for r,f in road_features.items():f['properties']['ferry_class']='uncertain' if r in unknown_base else 'isolated'
    dependent=[]
    excluded_ids={q['properties']['id'] for q in boundary_excluded}
    if a.ferries!='none':
        for r,f in road_features.items():
            if int(merged_roots[r]) in merged_main:
                p=f['properties'];p['ferry_class']='ferry_dependent';dependent.append(f)
            elif int(merged_roots[r]) not in features and int(merged_roots[r]) in excluded_ids:
                f['properties']['ferry_class']='boundary_via_ferry'
    # Road-only candidates remain individually inspectable; final candidates are
    # the merged road components, not a sum of ferry-route distances.
    for r,f in features.items():
        p=f['properties'];p['ferry_class']='uncertain' if r in unknown_final else 'isolated'
    # Count constituent road components without scanning all nodes per candidate.
    distinct=np.unique(road_roots)
    component_counts=collections.Counter(int(merged_roots[r]) for r in distinct)
    for r,f in features.items():f['properties']['road_components']=component_counts[r]
    # Attach accepted ferry geometries separately for display and auditing.
    ferry_by_final=collections.defaultdict(list)
    for contacts,wid,coords,water in ferry_paths:
        r=int(merged_roots[next(iter(contacts))]);ferry_by_final[r].append({'way_id':wid,'coordinates':coords,'water':water})
    for r,f in features.items():f['properties']['ferry_links']=ferry_by_final.get(r,[])
    for f in dependent:
        r=int(merged_roots[f['properties']['id']])
        # Include only ferry paths touching the original component, rather than
        # duplicating every ferry in the principal regional network.
        contacts={f['properties']['id']}
        f['properties']['ferry_links']=[{'way_id':wid,'coordinates':coords,'water':water} for group,wid,coords,water in ferry_paths if group & contacts]
    reader=osmium.io.Reader(a.pbf); header=reader.header(); timestamp=header.get('osmosis_replication_timestamp'); reader.close()
    metadata={'version':VERSION,'road_policy':a.road_policy,'ferries':a.ferries,'ferry_stats':ferry_stats,'ferry_dependent':len(dependent),'road_only_candidates':len(road_features),'ferry_uncertain_candidates':sum(f['properties']['ferry_class']=='uncertain' for f in features.values()),'place_radius_m':a.place_radius_m,'place_ambiguity_m':a.place_ambiguity_m,'place_audit':place_audit,'scope':a.scope,'source':a.source or Path(a.pbf).name,'timestamp':timestamp or None,'pbf_sha256':sha256(a.pbf),'land_source':Path(a.land).name,'land_sha256':sha256(a.land),'coverage':Path(a.coverage).name if a.coverage else None,'min_km':a.min_km,'boundary_buffer_deg':a.boundary_buffer_deg,'boundary_policy':a.boundary_policy,'boundary_contact_counts':dict(boundary_counts),'boundary_excluded':len(boundary_excluded),'quality_review_candidates':sum(bool(f['properties'].get('quality_contact_counts')) for f in features.values()),'road_nodes':n,'components':int(np.count_nonzero(edges)),'road_ways':h.counts['road_ways'],'filter_counts':dict(h.counts),'excluded':dict(excluded),'main_networks':[{'id':i,'km':round(float(lengths[i]/1000),3),'nodes':int(counts[i])} for i in sorted(merged_main)],'anchors':[{**v,'network':int(merged_roots[v['network']]) if v['network'] is not None else None} for v in anchor_results],'analysis_seconds':round(time.time()-t,2),'candidates':len(features),'caveat':'OSM topology, approximate coastline, heuristic road quality and ferry tags; candidates are not proof of actual isolation. Regional extracts cannot establish worldwide isolation. Unsurveyed roads and unmapped tags may change results.'}
    def fc(fs,meta):return {'type':'FeatureCollection','metadata':meta,'features':sorted(fs,key=lambda f:-f['properties']['km'])}
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    def save(name,obj):(out/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
    primary=fc(features.values(),metadata)
    save('networks.geojson',primary);(out/'summary.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    save('excluded_boundary.geojson',fc(boundary_excluded,{**metadata,'candidates':len(boundary_excluded),'dataset_role':'excluded_boundary'}))
    comparison=fc(road_features.values(),{**metadata,'ferries':'none','comparison_ferry_profile':a.ferries,'components':int(np.count_nonzero(road_edges)),'place_audit':road_place_audit,'excluded':dict(road_exclusions),'candidates':len(road_features),'dataset_role':'road_only','boundary_excluded':len(road_excluded),'boundary_contact_counts':dict(road_boundary_counts),'main_networks':[{'id':i,'km':round(float(road_lengths[i]/1000),3),'nodes':int(road_counts[i])} for i in sorted(base_main)]})
    save('road_only_networks.geojson',comparison)
    save('ferry_dependent.geojson',fc(dependent,{**metadata,'candidates':len(dependent),'dataset_role':'ferry_dependent'}))
    save('ferry_audit.json',{'counts':ferry_stats,'groups':ferry_audit})
    base={'type':'FeatureCollection','features':[{'type':'Feature','properties':{},'geometry':mapping(p.simplify(.12,preserve_topology=True))} for p in polygons(all_land) if p.area>.02]}
    from render import render
    combined=fc(list(features.values())+dependent,metadata)
    render(combined,base,mapping(cov) if cov is not None else None,out/'map.html')
    render(comparison,base,mapping(cov) if cov is not None else None,out/'road_only_map.html')
    print(json.dumps(metadata,ensure_ascii=False,indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pbf');p.add_argument('--land',required=True,help='Global Natural Earth 10m land ZIP or global land GeoJSON');p.add_argument('--coverage',help='Geofabrik .poly or coverage GeoJSON');p.add_argument('--scope',choices=['regional','planet'],default='regional');p.add_argument('--source');p.add_argument('--road-policy',choices=['road','motor','physical'],default='road',help='road (default) ignores vehicle access bans and filters rough roads/tracks; motor and physical preserve legacy profiles');p.add_argument('--ferries',choices=['none','river','all'],default='river',help='river: verified car ferries inland; none: roads only; all: also sea ferries');p.add_argument('--place-radius-m',type=float,default=250);p.add_argument('--place-ambiguity-m',type=float,default=25);p.add_argument('--min-km',type=float,default=2);p.add_argument('--boundary-buffer-deg',type=float,default=.05,help='Warning only; never used to exclude a network');p.add_argument('--boundary-policy',choices=['exclude','flag'],default='exclude',help='Exclude exact extract-boundary contacts by default; flag retains them for review');p.add_argument('--simplify-deg',type=float,default=.0001);p.add_argument('--location-index',default='flex_mem',help='pyosmium location storage index');p.add_argument('--out',default='output');a=p.parse_args()
    if a.min_km<0 or a.boundary_buffer_deg<0 or a.simplify_deg<0 or a.place_radius_m<0 or a.place_ambiguity_m<0:p.error('thresholds must be nonnegative')
    if a.scope=='planet' and a.coverage:p.error('planet scope must not be used with a regional coverage polygon')
    analyze(a)
if __name__=='__main__':main()
