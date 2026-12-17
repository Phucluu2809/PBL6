import unittest
from types import SimpleNamespace

import numpy as np

from scripts.benchmark_cross_session_learned_verifier import fit_pca, route, shrink_axes


class TestLearnedVerifier(unittest.TestCase):
    def test_pca_uses_within_identity_archive_changes(self):
        trials = [SimpleNamespace(label=p, day=d, session=str(i))
                  for i, (p, d) in enumerate((('a', '1'), ('a', '2'), ('b', '1'), ('b', '2'), ('a', '3')))]
        samples = np.array([[0., 0.], [2., 0.], [0., 100.], [4., 100.], [0., 10000.]])
        axes, metadata = fit_pca(samples, trials, [0, 1, 2, 3])
        self.assertEqual(metadata['archive_session_pairs'], 2)
        np.testing.assert_allclose(shrink_axes(samples[:4], axes), samples[:4] * [0.5, 1.])

    def test_absolute_guards_and_no_candidate_change(self):
        row = {'scores': [.4, .8], 'low_guard': True, 'high_guard': True, 'candidate': 'a',
               'baseline_name': None, 'baseline_state': 'UNKNOWN'}
        self.assertEqual(route(row, 0, (.5, .8)), ('LOW', 'PREDICTED_UNKNOWN', None))
        self.assertEqual(route(row, 1, (.5, .8)), ('HIGH', 'KNOWN', 'a'))
        self.assertEqual(route({**row, 'high_guard': False}, 1, (.5, .8)), ('MIDDLE', 'UNCERTAIN', None))
        self.assertEqual(route({**row, 'low_guard': False}, 0, (.5, .8)), ('MIDDLE', 'UNCERTAIN', None))
        self.assertEqual(route(row, 0, None), ('CONTROL', 'UNKNOWN', None))

    def test_middle_veto_does_not_call_weak_absolute_evidence_unknown(self):
        row = {'scores': [.4, .8], 'low_guard': False, 'high_guard': True, 'candidate': 'a',
               'baseline_name': 'a', 'baseline_state': 'KNOWN'}
        self.assertEqual(route(row, 0, (.5, .8)), ('MIDDLE', 'KNOWN', 'a'))
        self.assertEqual(route(row, 0, (.5, .8), middle_veto=True), ('MIDDLE', 'UNCERTAIN', None))
