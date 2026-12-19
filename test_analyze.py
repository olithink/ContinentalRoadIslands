import unittest
import tempfile
import osmium
from analyze import Graph,Read,road_reason,distance,land_data,coverage,roots_for,assign_places,GeometryRead,boundary_relation
import numpy as np
from pathlib import Path
from shapely.geometry import Point, Polygon, LineString, box

class TestConnectivity(unittest.TestCase):
    def test_components_and_lengths(self):
        g=Graph(); a,b,c,d,e=[g.node(i,0,i/100) for i in range(5)]
        g.edge(a,b);g.edge(b,c);g.edge(d,e)
        self.assertEqual(g.find(a),g.find(c));self.assertNotEqual(g.find(a),g.find(d))
        self.assertAlmostEqual(sum(g.length),3*distance(0,0,0,.01),places=4)
        self.assertEqual(g.node(0,0,0),a)
    def test_crossing_without_shared_node(self):
        g=Graph(); a=g.node(1,0,0);b=g.node(2,2,2);c=g.node(3,0,2);d=g.node(4,2,0)
        g.edge(a,b);g.edge(c,d);self.assertNotEqual(g.find(a),g.find(c))
    def test_filter(self):
        for tags in [{'highway':'primary','route':'ferry'},{'highway':'track','winter_road':'yes'},{'highway':'service','ice_road':'yes'},{'highway':'track','seasonal':'winter'},{'highway':'path'},{'highway':'construction'},{'highway':'service','area':'yes'}]:self.assertIsNotNone(road_reason(tags,'motor'),tags)
        for tags in [{'highway':'secondary','bridge':'yes'},{'highway':'service','access':'private'},{'highway':'track','seasonal':'summer'},{'highway':'path','motor_vehicle':'yes'},{'highway':'residential','oneway':'yes'}]:self.assertIsNone(road_reason(tags,'motor'),tags)
    def test_access_profiles(self):
        forbidden={'highway':'track','motor_vehicle':'no'}
        electric={'highway':'pedestrian','motor_vehicle':'no','electric_car':'yes'}
        self.assertEqual(road_reason(forbidden,'motor'),'motor_access_no')
        self.assertIsNone(road_reason(forbidden,'physical'))
        for profile in ('motor','physical'):
            self.assertIsNone(road_reason(electric,profile))
            self.assertIsNotNone(road_reason({'highway':'pedestrian','access':'yes'},profile))
            self.assertIsNotNone(road_reason({'highway':'pedestrian'},profile))
            self.assertIsNone(road_reason({'highway':'service','motor_vehicle':'permit'},profile))
            self.assertIsNone(road_reason({'highway':'track','access':'no','motorcar':'private'},profile))
            self.assertIsNotNone(road_reason({'highway':'track','ice_road':'yes','electric_car':'yes'},profile))
        self.assertIsNotNone(road_reason({'highway':'residential','motor_vehicle':'yes','motorcar':'no'},'motor'))
        self.assertIsNone(road_reason({'highway':'service','motor_vehicle':'no','motorcar':'permit'},'motor'))

    def test_road_quality_ignores_access_bans(self):
        for h in ('residential','unclassified','service','primary'):
            for access in ('no','private','yes'):
                self.assertIsNone(road_reason({'highway':h,'surface':'gravel','access':access},'road'))
        self.assertIsNone(road_reason({'highway':'unclassified','motor_vehicle':'no','motor_vehicle:conditional':'no @ (summer)'},'road'))
        self.assertIsNone(road_reason({'highway':'track','tracktype':'grade1','motor_vehicle':'no'},'road'))
        self.assertIsNone(road_reason({'highway':'track','tracktype':'grade2','smoothness':'intermediate','surface':'gravel'},'road'))
        self.assertEqual(road_reason({'highway':'track','tracktype':'grade2','surface':'gravel'},'road'),'track_quality_unknown')
        self.assertEqual(road_reason({'highway':'track','smoothness':'bad'},'road'),'rough_track')
        self.assertEqual(road_reason({'highway':'track','smoothness':'very_bad'},'road'),'rough_road')
        self.assertEqual(road_reason({'highway':'track','tracktype':'grade3'},'road'),'rough_track')
        self.assertIsNone(road_reason({'highway':'pedestrian','motor_vehicle':'no','electric_car':'yes'},'road'))
        self.assertEqual(road_reason({'highway':'footway','access':'yes'},'road'),'other')
        for t in ({'highway':'service','ice_road':'yes'},{'highway':'track','tracktype':'grade1','winter_road':'yes'},{'highway':'primary','route':'ferry'}):
            self.assertIsNotNone(road_reason(t,'road'))

    def component_names(self,h):
        g=h.g;rr=roots_for(g);mp,_=assign_places(h.places,g,rr)
        return {a['name']:r for r,v in mp.items() for a in v},np.bincount(rr,weights=np.asarray(g.length),minlength=len(rr))/1000

    def test_expanded_wengen_and_murren(self):
        h=self.fixture('bernese-oberland','road');names,km=self.component_names(h)
        self.assertEqual(names['Lauterbrunnen'],names['Grindelwald'])
        self.assertNotEqual(names['Wengen'],names['Lauterbrunnen'])
        self.assertNotEqual(names['Mürren'],names['Lauterbrunnen'])
        self.assertNotEqual(names['Wengen'],names['Mürren'])
        self.assertGreater(km[names['Wengen']],1)
        self.assertGreater(km[names['Mürren']],1)
        for profile in ('motor','physical'):
            names,_=self.component_names(self.fixture('bernese-oberland',profile))
            self.assertEqual(names['Wengen'],names['Grindelwald'])

    def test_serdena_real_osm(self):
        names,km=self.component_names(self.fixture('serdena','motor'))
        self.assertNotEqual(names['Alpe di Serdena'],names['Isone'])
        self.assertAlmostEqual(km[names['Alpe di Serdena']],12.346,places=3)
        for profile in ('road','physical'):
            names,_=self.component_names(self.fixture('serdena',profile))
            self.assertEqual(names['Alpe di Serdena'],names['Isone'])

    def test_road_zermatt_chur(self):
        names,_=self.component_names(self.fixture('zermatt','road'))
        self.assertEqual(names['Zermatt'],names['Täsch'])
        h=self.fixture('chur','road');names,km=self.component_names(h)
        self.assertGreater(km[names['Chur']],10)

    def test_quality_contacts(self):
        with tempfile.TemporaryDirectory() as d:
            f=str(Path(d)/'quality.osm.pbf')
            with osmium.SimpleWriter(f) as wr:
                for i in range(1,5):wr.add_node(osmium.osm.mutable.Node(id=i,location=(1+i*.01,2)))
                for i,ns,t in [(1,[1,2],{'highway':'residential'}),(2,[2,3],{'highway':'track','tracktype':'grade2'}),(3,[3,4],{'highway':'residential'})]:
                    wr.add_way(osmium.osm.mutable.Way(id=i,nodes=ns,tags=t))
            h=Read('road');h.apply_file(f,locations=True,idx='flex_mem');g=h.g;rr=roots_for(g)
            r=g.find(g.ids[1]);q=g.find(g.ids[4]);self.assertNotEqual(r,q)
            features={i:{'geometry':{'coordinates':[]}} for i in (r,q)}
            gr=GeometryRead(g,rr,features,0,'road');gr.apply_file(f)
            self.assertEqual(gr.quality_contacts[r]['track_quality_unknown'],1)
            self.assertEqual(gr.quality_contacts[q]['track_quality_unknown'],1)

    def test_place_matching_excludes_tracks_and_checks_all_networks(self):
        g=Graph(); a=g.node(1,7,46);b=g.node(2,7.001,46);g.edge(a,b);g.street[a]=g.street[b]=1
        c=g.node(3,7,46.00001);d=g.node(4,7.001,46.00001);g.edge(c,d)
        roots=roots_for(g); places=[(7,46.00001,'Teststadt','town')]
        matched,_=assign_places(places,g,roots)
        self.assertEqual(matched[g.find(a)][0]['name'],'Teststadt');self.assertNotIn(g.find(c),matched)
        g.street[c]=g.street[d]=1;matched,audit=assign_places(places,g,roots)
        self.assertEqual(audit['ambiguous'],1);self.assertFalse(matched)

    def fixture(self,name,profile='motor'):
        h=Read(profile);h.apply_file(str(Path(__file__).parent/'tests'/'fixtures'/f'{name}.osm.pbf'),locations=True,idx='flex_mem');return h

    def test_wengen_real_osm(self):
        for profile,want_same in [('motor',False),('physical',True)]:
            h=self.fixture('wengen',profile);g=h.g
            w,l=(g.find(g.ids[i]) for i in (272852950,260934958))
            self.assertEqual(w==l,want_same)
            matched,_=assign_places(h.places,g,roots_for(g)); self.assertIn('Wengen',[a['name'] for a in matched[w]])

    def test_zermatt_real_osm(self):
        h=self.fixture('zermatt');g=h.g;z,t=(g.find(g.ids[i]) for i in (247119165,12040541866))
        self.assertEqual(z,t)
        matched,_=assign_places(h.places,g,roots_for(g));self.assertTrue({'Zermatt','Täsch'}<={a['name'] for a in matched[z]})

    def test_chur_real_osm(self):
        h=self.fixture('chur');g=h.g;rr=roots_for(g);r=g.find(g.ids[9556816791]);matched,_=assign_places(h.places,g,rr)
        self.assertNotIn(r,matched);self.assertEqual(sum(g.street[i] for i,v in enumerate(rr) if v==r),0)
        self.assertTrue(any(a['name']=='Chur' for v in matched.values() for a in v))
        length=np.asarray(g.length)[rr==r].sum()/1000;self.assertAlmostEqual(length,1.497,places=3)

    def test_exact_boundary_and_nearby(self):
        c=box(0,0,10,10)
        self.assertIsNone(boundary_relation(LineString([(0.00001,1),(3,2)]),c))
        self.assertEqual(boundary_relation(LineString([(0,1),(3,2)]),c),'touches')
        self.assertEqual(boundary_relation(LineString([(-1,1),(3,2)]),c),'touches')
        self.assertEqual(boundary_relation(LineString([(0,1),(0,3)]),c),'touches')
        self.assertEqual(boundary_relation(LineString([(-5,1),(-3,2)]),c),'outside')

    def test_segment_crosses_hole_with_both_nodes_inside(self):
        c=Polygon([(0,0),(10,0),(10,10),(0,10)],holes=[[(4,4),(6,4),(6,6),(4,6)]])
        self.assertTrue(c.contains(Point(3,5)));self.assertTrue(c.contains(Point(7,5)))
        self.assertEqual(boundary_relation(LineString([(3,5),(7,5)]),c),'touches')
        self.assertIsNone(boundary_relation(LineString([(3,3),(7,3)]),c))

    def test_geometry_reader_exact_contact_before_simplification(self):
        # Synthetic graph: one component crosses the boundary only on a second way;
        # another is merely close, and a third is wholly outside.
        with tempfile.TemporaryDirectory() as d:
            f=str(Path(d)/'boundary.osm.pbf')
            coords={1:(.1,.1),2:(.2,.2),3:(-.1,.3),4:(.00001,.6),5:(.02,.7),6:(-.2,.8),7:(-.3,.9)}
            with osmium.SimpleWriter(f) as wr:
                for i,xy in coords.items():wr.add_node(osmium.osm.mutable.Node(id=i,location=xy))
                for i,ns in enumerate(([1,2],[2,3],[4,5],[6,7]),1):wr.add_way(osmium.osm.mutable.Way(id=i,nodes=ns,tags={'highway':'residential'}))
            h=Read('motor');h.apply_file(f,locations=True,idx='flex_mem');g=h.g;rr=roots_for(g)
            roots={g.find(g.ids[i]) for i in coords};features={r:{'geometry':{'coordinates':[]}} for r in roots}
            reader=GeometryRead(g,rr,features,1.0,'motor',box(0,0,1,1));reader.apply_file(f)
            self.assertEqual(reader.boundary_contacts[g.find(g.ids[1])],'touches')
            self.assertNotIn(g.find(g.ids[4]),reader.boundary_contacts)
            self.assertEqual(reader.boundary_contacts[g.find(g.ids[6])],'outside')

    def test_pbf_filter_and_missing_node(self):
        # Synthetic fixture validates the algorithm only; never included as a geographical result.
        with tempfile.TemporaryDirectory() as d:
            f=str(Path(d)/'fixture.osm.pbf')
            with osmium.SimpleWriter(f) as wr:
                for i in range(1,7):wr.add_node(osmium.osm.mutable.Node(id=i,location=(1+i*.01,2)))
                ways=[(1,[1,2],{'highway':'residential'}),(2,[3,4],{'highway':'residential'}),(3,[2,3],{'route':'ferry'}),(4,[4,5],{'highway':'track','winter_road':'yes'}),(5,[5,99,6],{'highway':'service'})]
                for ident,ns,t in ways:wr.add_way(osmium.osm.mutable.Way(id=ident,nodes=ns,tags=t))
            h=Read('motor');h.apply_file(f,locations=True,idx='flex_mem');g=h.g
            self.assertNotEqual(g.find(g.ids[2]),g.find(g.ids[3]))
            self.assertNotEqual(g.find(g.ids[4]),g.find(g.ids[5]))
            self.assertNotEqual(g.find(g.ids[5]),g.find(g.ids[6]))
            self.assertEqual(h.counts['missing_refs'],1)
            self.assertEqual(g.missing,{g.ids[5],g.ids[6]})
    def test_land_if_downloaded(self):
        p=Path('data/ne_10m_land.zip')
        if not p.exists():self.skipTest('Natural Earth file not downloaded')
        main,all_land=land_data(p)
        for lon,lat in [(7.9,46.6),(-73.2,-3.7),(151.2,-33.8),(28,-26)]:self.assertTrue(main.covers(Point(lon,lat)))
        self.assertTrue(all_land.covers(Point(-.12,51.5)));self.assertFalse(main.covers(Point(-.12,51.5)))
    def test_coverage_if_downloaded(self):
        p=Path('data/liechtenstein.poly')
        if not p.exists():self.skipTest('Geofabrik poly not downloaded')
        c=coverage(p);self.assertTrue(c.covers(Point(9.52,47.13)));self.assertFalse(c.covers(Point(0,0)))
if __name__=='__main__':unittest.main()
