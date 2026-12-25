import unittest
import numpy as np
from model import Matcher, Signature, leave_block, check
from projection import K2, Subspace
from ranker import fit


def signature(i):
    rng=np.random.default_rng(i)
    return Signature(str(i),tuple(rng.normal(size=(7,n)) for n in (64,192,36)),{})


class TestK(unittest.TestCase):
    def test_protocol(self):
        with self.assertRaises(ValueError):
            check(np.full((6,60),np.nan),(6,60))
        with self.assertRaises(ValueError):
            check(np.zeros((6,120)),(6,120))
        for n in (60,30):
            a=np.arange(n)[None]
            x=np.stack([leave_block(a,i) for i in range(6)])
            self.assertTrue((np.bincount(x.ravel())==5).all())

    def test_independent(self):
        refs=[signature(i) for i in range(3)]
        q=signature(9)
        for cls in [Matcher,K2]:
            m=cls(refs)
            one=m.match(q)
            m.match(signature(4))
            self.assertEqual(one,m.match(q))
            reverse=cls(refs[::-1]).match(q)
            for k,v in one['pred'].items():
                self.assertEqual(v,2-reverse['pred'][k])
                np.testing.assert_allclose(one['scores'][k],reverse['scores'][k][::-1],atol=1e-10)
            with self.assertRaises(ValueError):
                cls([refs[0],refs[0],refs[2]])
            with self.assertRaises(ValueError):
                m.match(refs[0])
            if cls==Matcher:
                self.assertAlmostEqual(sum(one['weights']),1.)
                self.assertEqual(sum(one['votes']),37)

    def test_zero_perturbation(self):
        x=np.ones((7,36))
        np.testing.assert_allclose(Subspace([x,x,x]).project(x),x)

    def test_fold(self):
        with self.assertRaises(ValueError):
            fit([dict(role='test',day=19)],{})
