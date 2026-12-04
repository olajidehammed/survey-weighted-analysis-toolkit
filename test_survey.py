import unittest
import math
from pathlib import Path
from survey import estimate, read_rows
ROOT=Path(__file__).resolve().parents[1]

def row(i,h,j,y,w=1,g='A'):
    return dict(id=str(i),stratum=str(h),psu=str(j),weight=w,group=g,outcome=y)

class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(1,1,1,0),row(2,1,2,1),row(3,2,1,0),row(4,2,2,1)]
    def test_hand_variance(self):
        r=estimate(self.rows);self.assertEqual(r['estimate'],.5);self.assertAlmostEqual(r['se'],math.sqrt(.125));self.assertEqual(r['df'],2)
    def test_weighted(self):
        r=estimate([row(1,1,1,0,1),row(2,1,2,1,3)]);self.assertEqual(r['estimate'],.75);self.assertAlmostEqual(r['se'],.375)
    def test_weight_scaling(self):
        a=estimate(self.rows);b=estimate([dict(r,weight=r['weight']*10000) for r in self.rows]);self.assertEqual(a,b)
    def test_nested_psu(self):self.assertEqual(estimate(self.rows)['design_psus'],4)
    def test_domain_zero_psu(self):
        rows=[row(1,1,1,0),row(2,1,2,1,g='B'),row(3,2,1,1),row(4,2,2,0)]
        r=estimate(rows,'A');self.assertAlmostEqual(r['estimate'],1/3);self.assertAlmostEqual(r['se'],math.sqrt(10)/9);self.assertEqual(r['design_psus'],4);self.assertEqual(r['df'],1)
    def test_missing(self):
        r=estimate([dict(self.rows[0],outcome=None)]+self.rows[1:]);self.assertEqual(r['n_missing'],1);self.assertEqual(r['n_valid'],3);self.assertEqual(r['design_psus'],4)
    def test_singleton(self):
        with self.assertRaises(ValueError):estimate(self.rows[:3])
    def test_invalid_weight(self):
        for w in [0,-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):estimate([dict(self.rows[0],weight=w)]+self.rows[1:])
    def test_invalid_binary(self):
        with self.assertRaises(ValueError):estimate([dict(self.rows[0],outcome=2)]+self.rows[1:])
    def test_duplicate(self):
        with self.assertRaises(ValueError):estimate(self.rows+[self.rows[0]])
    def test_empty_domain(self):
        with self.assertRaises(ValueError):estimate(self.rows,'Z')
    def test_continuous(self):
        r=estimate([dict(x,outcome=x['outcome']*10+20) for x in self.rows],binary=False);self.assertAlmostEqual(r['estimate'],25);self.assertAlmostEqual(r['se'],10*math.sqrt(.125))
    def test_zero_df(self):
        rows=[row(1,1,1,1),row(2,1,2,0,g='B')];r=estimate(rows,'A');self.assertIsNone(r['ci_low']);self.assertEqual(r['df'],0)
    def test_demo(self):
        rows=read_rows(ROOT/'data/demo.csv');r=estimate(rows);self.assertEqual(len(rows),960);self.assertEqual(r['design_psus'],24);self.assertEqual(r['design_df'],18);self.assertEqual(sum(estimate(rows,d)['n_valid'] for d in ['Urban','Rural']),r['n_valid'])
