import unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from analyze import Graph, localized_name, roots_for, Read, land_data
from ferries import ferry_vehicle, merge_ferries, relation_tags, FerryRelations

class Ferries(unittest.TestCase):
    def setUp(self):
        self.g=Graph()
        for i,x in [(1,1),(2,2),(3,4),(4,5)]:
            self.g.node(i,x,2)
        self.g.edge(0,1);self.g.edge(2,3)
        self.base=roots_for(self.g)
        self.land=Polygon([(0,0),(6,0),(6,6),(0,6)], holes=[[(2.5,1),(3.5,1),(3.5,3),(2.5,3)]])
        self.ways=[(1,{'route':'ferry','motor_vehicle':'yes'},[(2,(2,2)),(10,(3,2))]),(2,{'route':'ferry','ferry':'trunk'},[(10,(3,2)),(3,(4,2))])]
    def test_inland_split_and_length(self):
        old=sum(self.g.length)
        stats,unknown,paths,boundary,audit=merge_ferries(self.g,self.base,self.ways,self.land,None,'river')
        self.assertEqual(self.g.find(0),self.g.find(3));self.assertEqual(sum(self.g.length),old)
        self.assertEqual(stats['connecting_groups'],1);self.assertEqual(len(paths),2)
        self.assertEqual(paths[0][0],set(map(int,np.unique(self.base))))
    def test_none(self):
        merge_ferries(self.g,self.base,self.ways,self.land,None,'none')
        self.assertNotEqual(self.g.find(0),self.g.find(3))
    def test_sea(self):
        ways=[(1,{'ferry':'primary'},[(2,(2,2)),(10,(3,8)),(3,(4,2))])]
        stats,*_=merge_ferries(self.g,self.base,ways,self.land,None,'river')
        self.assertNotEqual(self.g.find(0),self.g.find(3));self.assertEqual(stats['marine_or_unclear'],1)
        merge_ferries(self.g,self.base,ways,self.land,None,'all')
        self.assertEqual(self.g.find(0),self.g.find(3))
    def test_unknown_and_missing(self):
        for tags,coords in [({'route':'ferry'},[(2,(2,2)),(3,(4,2))]),({'ferry':'trunk'},[(2,(2,2)),(10,None),(3,(4,2))])]:
            stats,unknown,*_=merge_ferries(self.g,self.base,[(1,tags,coords)],self.land,None,'river')
            self.assertEqual(len(unknown),2);self.assertNotEqual(self.g.find(0),self.g.find(3))
    def test_access_and_season(self):
        self.assertEqual(ferry_vehicle({'ferry':'trunk','motor_vehicle':'no'}),'not_car')
        self.assertEqual(ferry_vehicle({'ferry':'trunk','seasonal':'winter'}),'winter_only')
        self.assertEqual(ferry_vehicle({'ferry':'trunk','seasonal':'summer'}),'car')
        self.assertEqual(ferry_vehicle({'route':'ferry','foot':'yes'}),'vehicle_unknown')
        self.assertEqual(ferry_vehicle({'ferry':'footway'}),'not_car')
    def test_relation(self):
        self.assertEqual(relation_tags([{'route':'ferry','motor_vehicle':'yes'}],{'motor_vehicle':'no'})['motor_vehicle'],'no')
        self.assertNotIn('motor_vehicle',relation_tags([{'motor_vehicle':'yes'},{'motor_vehicle':'no'}],{}))
    def test_names(self):
        for original,display in [('Якутск','Yakutsk (Якутск)'),('Magadán','Magadán')]:
            self.assertEqual(localized_name({'name':original})['display'],display)
        self.assertEqual(localized_name({'name':'Якутск','name:de':'Jakutsk','name:en':'Yakutsk'})['display'],'Jakutsk (Якутск)')
    def test_real_aldan(self):
        p=Path(__file__).parent/'tests/fixtures/aldan.osm.pbf'
        rel=FerryRelations();rel.apply_file(str(p))
        r=Read('road',rel.members);r.apply_file(str(p),locations=True)
        roots=roots_for(r.g)
        _,land=land_data(Path(__file__).parent/'data/ne_10m_land.zip')
        counts,unknown,paths,boundary,audit=merge_ferries(r.g,roots,r.ferry_ways,land,None,'river')
        kolyma=[a for a in audit if 50584999 in a['way_ids']]
        self.assertTrue(kolyma, audit)
        self.assertGreater(len(kolyma[0]['road_components']),1)
        self.assertEqual(len({r.g.find(i) for i in kolyma[0]['road_components']}),1)
if __name__=='__main__':unittest.main()
