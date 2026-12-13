from types import SimpleNamespace
import unittest

import numpy as np
import torch

from scripts.benchmark_learned_ensemble import Evidence, METHODS, folds, listwise_loss, predict, train_model


class TestLearnedEnsemble(unittest.TestCase):
    def test_listwise_loss_counts_all_matching_uuids_and_ignores_padding(self):
        scores = torch.tensor([[2., 3., 5., 999.]])
        positive = torch.tensor([[True, True, False, False]])
        valid = torch.tensor([[True, True, True, False]])
        expected = scores[0, :3].logsumexp(0) - scores[0, :2].logsumexp(0)
        torch.testing.assert_close(listwise_loss(scores, positive, valid), expected)


    def test_folds_keep_the_whole_held_day_and_session_out_of_gallery(self):
        data = SimpleNamespace(
            train=[0, 1, 2, 3, 4],
            trials=[SimpleNamespace(day=day, session=session, label=label)
                    for day, session, label in (
                        ("01", "a", "target"), ("01", "b", "other"),
                        ("02", "a", "target"), ("03", "c", "target"), ("03", "c", "other"),
                    )],
        )
        first_day, indices, cases = next(folds(data))
        self.assertEqual(first_day, "01")
        self.assertEqual(indices, [3, 4])
        self.assertEqual({case.query for case in cases}, {0, 1})
        self.assertTrue(all(case.gallery == (3, 4) for case in cases))


    def test_fit_and_predict_with_different_gallery_sizes(self):
        threads = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(1)
        rows = []
        for n in (2, 3):
            core = np.repeat(np.linspace(-1., 1., n)[:, None], 6, axis=1)
            rows.append(Evidence(core[:, :3], np.zeros(7), core, core, core, np.arange(n) == n - 1))
        for method in METHODS:
            with self.subTest(method=method):
                state = train_model(method, rows)
                scores, trace = predict(method, state, rows[-1])
                self.assertTrue(np.isfinite(scores).all())
                self.assertEqual(np.argmax(scores), 2)
                if method == "moe":
                    self.assertAlmostEqual(sum(trace["weights"]), 1.)
