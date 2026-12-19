"""Conservative vehicle-ferry connectivity; no coordinate snapping or water-road length."""
import collections
import osmium
import shapely as sh
from shapely.geometry import LineString,Polygon

ROAD_CLASSES=set('motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service track road'.split())
ALLOW={'yes','designated','permissive','private','destination','customers','delivery','forestry','agricultural','permit','official'}
DENY={'no','use_sidepath'}
def is_ferry(t):
    return t.get('route')=='ferry' or t.get('highway')=='ferry' or t.get('ferry') not in (None,'','no')

class FerryRelations(osmium.SimpleHandler):
    def __init__(self):
        super().__init__();self.members=collections.defaultdict(list)
    def relation(self,r):
        if r.tags.get('route')!='ferry':return
        tags=dict(r.tags)
        for member in r.members:
            if member.type=='w' and member.role not in ('platform','stop'):
                self.members[member.ref].append(tags)

def relation_tags(relations,waytags):
    # Inherit only on agreement; the more specific way tags override.
    common={}
    if relations:
        for k,v in relations[0].items():
            if all(t.get(k)==v for t in relations):common[k]=v
    return {**common,**waytags}

def ferry_vehicle(t):
    if (t.get('winter_road') in ('yes','designated','only') or t.get('ice_road') in ('yes','designated','only') or t.get('ice')=='yes' or t.get('surface') in ('ice','snow') or t.get('seasonal') in ('winter','winter_only')):
        return 'winter_only'
    if t.get('proposed')=='yes' or t.get('disused')=='yes' or t.get('abandoned')=='yes' or t.get('construction')=='yes':
        return 'not_operational'
    # On a ferry, negative motor access is evidence of no car carriage.
    for key in ('motorcar','motor_vehicle','vehicle','access'):
        v=t.get(key)
        if v in DENY:return 'not_car'
        if v in ALLOW and key!='access':return 'car'
    if t.get('electric_car') in ALLOW:return 'car'
    if t.get('ferry') in ROAD_CLASSES:return 'car'
    if t.get('ferry') in ('footway','path','cycleway','pedestrian') or t.get('ferry:type') in ('passenger','foot'):
        return 'not_car'
    return 'vehicle_unknown'

def filled_land(land):
    # Remove interior holes (inland lakes); retain the external marine coastline.
    def ps(g):
        if g.geom_type=='Polygon':yield g
        elif hasattr(g,'geoms'):
            for q in g.geoms:yield from ps(q)
    result=sh.union_all([Polygon(p.exterior) for p in ps(land)]);sh.prepare(result)
    return result

def water_class(coords,land,t):
    if t.get('ferry:type') in ('sea','ocean') or t.get('ferry') in ('sea','ocean'):return 'marine_or_unclear'
    if len(coords)<2 or any(abs(a[0]-b[0])>180 for a,b in zip(coords,coords[1:])):return 'marine_or_unclear'
    # Conservative geographic heuristic: every point on the whole route
    # must fall on a filled coastal land polygon. No coastal buffer.
    return 'inland' if sh.covers(land,LineString(coords)) else 'marine_or_unclear'

class Forest:
    def __init__(self):self.p={}
    def find(self,i):
        p=self.p
        if i not in p:p[i]=i
        r=i
        while p[r]!=r:r=p[r]
        while p[i]!=i:j=p[i];p[i]=r;i=j
        return r
    def union(self,a,b):
        a,b=self.find(a),self.find(b)
        if a!=b:self.p[b]=a

def merge_ferries(g,road_roots,ways,land,cov,mode):
    """Second graph pass; road graph lengths never include ferry geometry.

    ways: (way id, tags, [(node ref, (lon,lat) or None), ...]).
    Exact shared node IDs only; accepted split ferry ways connect transitively.
    """
    if mode=='none' or not ways:return {},set(),[],{},[]
    coastal=filled_land(land);forest=Forest();accepted=[];uncertain_nodes=set();counts=collections.Counter();audit=[]
    for wid,t,refs in ways:
        ids=[i for i,xy in refs];coords=[xy for i,xy in refs]
        car=ferry_vehicle(t)
        if car in ('not_car','winter_only','not_operational'):
            counts[car]+=1;continue
        if car!='car' or len(coords)<2 or any(xy is None for xy in coords):
            counts['vehicle_or_geometry_unknown']+=1;uncertain_nodes.update(ids);continue
        water=water_class(coords,coastal,t)
        if mode=='river' and water!='inland':
            counts['marine_or_unclear']+=1;uncertain_nodes.update(ids);continue
        for a,b in zip(ids,ids[1:]):forest.union(a,b)
        accepted.append((wid,ids,coords,water));counts['accepted_ways']+=1
    clusters=collections.defaultdict(list)
    for way in accepted:clusters[forest.find(way[1][0])].append(way)
    boundary_nodes=set();ferry_paths=[]
    for cluster in clusters.values():
        refs={i for _,ids,_,_ in cluster for i in ids}
        contacts={g.ids[i] for i in refs if i in g.ids}
        base_roots={int(road_roots[i]) for i in contacts}
        if len(contacts)<2:
            counts['unmatched_ferry_groups']+=1;uncertain_nodes.update(refs)
        if len(base_roots)>1:
            counts['connecting_groups']+=1
            it=iter(contacts);first=next(it)
            for i in it:g.union(first,i)
        if contacts:
            for wid,ids,coords,water in cluster:
                if cov is not None and not sh.contains_properly(cov,LineString(coords)):
                    boundary_nodes.update(contacts)
                ferry_paths.append((base_roots,wid,coords,water))
        audit.append({'way_ids':[w[0] for w in cluster],'road_components':sorted(base_roots),'road_contact_nodes':len(contacts),'water':sorted({w[3] for w in cluster})})
    for cluster in clusters.values():
        refs={i for _,ids,_,_ in cluster for i in ids}
        if refs & uncertain_nodes:uncertain_nodes.update(refs)
    unknown_base={int(road_roots[g.ids[i]]) for i in uncertain_nodes if i in g.ids}
    boundary_final={g.find(i):'touches' for i in boundary_nodes}
    counts['ferry_groups']=len(clusters)
    return dict(counts),unknown_base,ferry_paths,boundary_final,audit
