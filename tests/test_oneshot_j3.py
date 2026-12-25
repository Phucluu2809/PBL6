import tempfile
from pathlib import Path
import unittest
import numpy as np
from scripts.oneshot_j3.config import PAIRS, CONFIG, sha, clean
from scripts.oneshot_j3.features import columns, response, extract
from scripts.oneshot_j3.calibration import fit_development, scale_column, reliability
from scripts.oneshot_j3.pairwise_model import PairwiseAdaptiveMatcher, weights, distances, decide
from scripts.oneshot_j3.dataset import grid, unique


def signals(i):
    rng=np.random.default_rng(i)
    b=rng.normal(50,1,(6,60))
    e=rng.normal(50,2,(6,120))
    return b,e


def trial(i):
    return dict(id=str(i),sha=str(i),sid='S',person=str(i%3),day=1,role='dev',
                signals=signals(i),start=f'2026-12-01T00:{i:02}:00+07:00')


class TestJ3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cal=fit_development([trial(i) for i in range(10)])

    def test_example(self):
        refs=np.array([[0.,0.],[1.,0.],[0.,1.]])
        groups=[np.array([True,True]),np.array([False,False])]
        expected=[[11/13,2/13,.184615,.692308,.578947],
                  [.290323,.709677,.129032,.696774,.6875],[.6,.4,.52,.48,-.04]]
        margins=[]
        for (a,b),target in zip(PAIRS,expected):
            w=weights(abs(refs[a]-refs[b]),np.array([.75,.5]),groups)['w']
            q=np.array([.2,.1])
            v=distances(q,refs[a],refs[b],w,groups)
            np.testing.assert_allclose([*w,*v['d'],v['margin']],target,atol=1e-6)
            rev=distances(q,refs[b],refs[a],w,groups)
            self.assertAlmostEqual(v['margin'],-rev['margin'])
            np.testing.assert_allclose(v['d'],rev['d'][::-1])
            self.assertAlmostEqual(v['c'].sum(),v['d'][1]-v['d'][0])
            margins.append(v['margin'])
        self.assertEqual(decide(margins,None,['x','y','z'])[0],0)

    def test_features(self):
        b=np.ones((6,60))*10
        e=np.ones((6,120))*12
        e[1]=10+np.arange(120)*.5
        e[4]=5
        t=response((b,e))
        f=extract(t,np.ones(5))
        self.assertEqual(len(f),120)
        self.assertEqual(len(columns(6)),150)
        self.assertEqual(columns(5)[100]['name'],'A0-A1.rho')
        self.assertEqual(f[6],238)
        self.assertEqual(f[7],0)
        self.assertAlmostEqual(f[32],100*np.log(.5))
        self.assertAlmostEqual(f[76],.5)
        self.assertEqual(f[81],117)
        self.assertTrue(np.isnan(f[75]) and np.isnan(f[100]))
        self.assertTrue(np.isnan(scale_column(np.ones(8))[1]))

    def test_bad_signal(self):
        b,e=signals(3)
        e[4,3]=0
        b[0,1]=np.nan
        f=extract(response((b,e)),np.ones(5))
        self.assertTrue(np.isnan(f[32:40]).all() and np.isnan(f[:8]).all())
        with self.assertRaises(ValueError):
            grid([{'mono_s':'1'}]*60,60)
        with self.assertRaises(ValueError):
            response((b,e[:,:99]))

    def test_mask(self):
        v=distances(np.array([np.nan,1.]),np.zeros(2),np.ones(2),np.ones(2)/2,[np.array([True,True])])
        self.assertEqual(v['d'],[1,0])
        self.assertEqual(v['mass'],.5)
        with self.assertRaises(ValueError):
            distances(np.array([np.nan]),np.zeros(1),np.ones(1),np.ones(1),[np.array([True])])

    def test_euclidean(self):
        a=np.array([.3,.8])
        v=distances(a,np.zeros(2),np.ones(2),np.ones(2)/2,[np.array([True,True])],True)
        self.assertAlmostEqual(v['c'].sum(),v['d'][1]**2-v['d'][0]**2)

    def test_incomplete_and_rh(self):
        m=PairwiseAdaptiveMatcher(self.cal).enroll([trial(i) for i in range(10,13)])
        b,e=signals(16)
        e[2,4]=np.nan
        p=m.predict((b,e))
        for item in p['parts']:
            for i,col in enumerate(self.cal['columns']):
                if 2 in col['ids']:
                    self.assertEqual(item['w'][i],0)
        self.assertEqual(extract(response(signals(4),6),np.ones(6)).size,150)

    def test_ties(self):
        ids=['c','a','b']
        self.assertEqual(decide([0,0,0],None,ids)[0],1)
        self.assertEqual(decide([.5,-.5,.5],[.4,.2,.1],ids)[0],2)
        self.assertEqual(decide([.9,-.1,.3],None,ids)[3],'margin')

    def test_split(self):
        for k in ['sha','id']:
            with self.assertRaises(ValueError):
                unique([trial(1),dict(trial(2),**{k:'1'})])
        with self.assertRaises(ValueError):
            fit_development([dict(trial(1),role='test')])
        m=PairwiseAdaptiveMatcher(self.cal)
        refs=[trial(i) for i in range(10,13)]
        with self.assertRaises(ValueError):
            m.enroll([refs[0],refs[1],dict(refs[2],sid='other')])
        with self.assertRaises(ValueError):
            m.enroll([refs[0],refs[1],dict(refs[2],signals=refs[1]['signals'])])

    def test_reliability(self):
        dev=[dict(trial(i),person=str(i//2)) for i in range(4)]
        r,_,_=reliability(np.array([[0],[.2],[.8],[1.]]),dev)
        self.assertAlmostEqual(r[0],.575)

    def test_frozen(self):
        refs=[trial(i) for i in range(10,13)]
        m=PairwiseAdaptiveMatcher(self.cal).enroll(refs)
        before=m.fingerprint()
        q=trial(14)
        first=m.predict(q['signals'])
        q['person']='different'
        m.predict(signals(15))
        self.assertEqual(sha(first),sha(m.predict(q['signals'])))
        self.assertEqual(before,m.fingerprint())
        for item in first['parts']:
            self.assertAlmostEqual(item['w'].sum(),1)
            self.assertTrue((item['w']>=0).all())
            self.assertAlmostEqual(item['c'].sum(),sum(item['channels']))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'state.json'
            m.save(path)
            restored=PairwiseAdaptiveMatcher.load(path,self.cal)
            self.assertEqual(sha(first),sha(restored.predict(q['signals'])))
        m.enroll([dict(t,person='Z'+t['person']) for t in refs[::-1]])
        self.assertEqual(m.predict(q['signals'])['pred'],'Z'+first['pred'])
        self.assertIsNone(m.predict((np.full((5,60),np.nan),np.ones((5,120))))['pred'])
