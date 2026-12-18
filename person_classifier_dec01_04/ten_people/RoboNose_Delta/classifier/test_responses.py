import unittest
from collections import Counter
import numpy as np
from dataset import load
from responses import CONFIGS,features,response,FLOOR

class Responses(unittest.TestCase):
    def test_constant_offset(self):
        rng=np.random.default_rng(822)
        b=rng.normal(1,.01,(60,6))
        e=rng.normal(1,.03,(120,6))
        shift=np.arange(6)*.2
        for key in CONFIGS:
            if key.removeprefix("K_") not in ("LOG","FUSE"):
                np.testing.assert_allclose(features(key,(b,e,None)),features(key,(b+shift,e+shift,None)),atol=1e-10)
        factor=np.array([2,1,3,4,1,1])
        np.testing.assert_allclose(features("LOG",(b*factor,e*factor,None)),features("LOG",(b,e,None)),atol=1e-10)

    def test_signed_block_mean(self):
        b=np.ones((60,6))
        b[:30]+=2
        e=np.ones((120,6))
        e[:15,0]-=.2
        expected=np.zeros((8,6))
        expected[0,0]=-.2
        np.testing.assert_allclose(features("D30",(b,e,None)),expected.ravel())
        np.testing.assert_allclose(features("D60",(b,e,None)),expected.ravel()-1)
        np.testing.assert_allclose(features("D30",(b,e,None)),features("K_D30",(b,e,None)))

    def test_near_anchor_and_noise_floor(self):
        b=np.ones((60,6))
        e=np.ones((120,6))*2
        np.testing.assert_allclose(response("PSTD",(b,e,e[:30])),0,atol=1e-10)
        for key in ("MSTD","PMAD","PSTD"):
            np.testing.assert_allclose(response(key,(b,e,None))[0],1/FLOOR)
        x=response("L3F36",(b,e,None))
        np.testing.assert_allclose(x,1)
        e[40,0]+=8
        np.testing.assert_allclose(response("L3F36",(b,e,None))[39:42,0],[2,7,2])

    def test_real_outcomes(self):
        rows=load("results/external.json")["rows"]
        for k in CONFIGS:
            unknown=[r for r in rows if r["group"]=="outside"]
            n=sum(r["outputs"][k]["decision"]=="UNKNOWN" for r in unknown)
            self.assertEqual(n,5 if k in ("K_D30","ROB","V1M") else 6)
        stats=Counter((r["truth"],r["outputs"]["K_L3F36"]["decision"])
                      for r in rows if r["group"]=="known")
        self.assertEqual(stats,{("Tài","Tài"):2,("Dương","UNKNOWN"):2,("Phúc","Tài"):1,("Phúc","UNKNOWN"):2})
