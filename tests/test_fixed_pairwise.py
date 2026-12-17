import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from scripts import compare_ensemble_trials as comparison


class FixedPairwiseTest(unittest.TestCase):
    def test_each_pair_runs_alone_and_duplicate_raw_is_skipped(self):
        reference, first, second, duplicate = [f"00000000-0000-0000-0000-{i:012d}" for i in range(4)]
        encoder = SimpleNamespace(model_dir=comparison.MODEL_DIR.resolve(),
                                  resolver=SimpleNamespace(resolve=Path))
        calibration = {"preset": {"normalization": "fixed_zscore", "weights": (.08, .66, .26)},
                       "fixed": ([0., 0., 0.], [1., 1., 1.]), "fronts": []}

        def read_trial(_, folder):
            uid = folder.name
            raw_hash = reference if uid == duplicate else uid
            return comparison.Trial(uid), None, {"raw_sha256": raw_hash, "warnings": []}

        def inputs(_, trials, traces):
            self.assertEqual(len(trials), 2)
            self.assertEqual(trials[0].id, reference)
            matrix = np.zeros((2, 2, 3))
            matrix[0, 1] = [.4, .8, -float(trials[1].id[-1])]
            return SimpleNamespace(matrices=lambda **kwargs: (matrix,))

        with (patch.object(comparison.torch, "load", return_value=calibration),
              patch.object(comparison, "read_comparison_trial", side_effect=read_trial),
              patch.object(comparison, "FusionInputs", side_effect=inputs),
              patch.object(comparison, "check_bundle")):
            alone = comparison.compare_fixed_pairs(Path("model.pt"), reference, [first], encoder)
            group = comparison.compare_fixed_pairs(Path("model.pt"), reference, [second, duplicate, first], encoder)

        self.assertEqual([p["candidate_id"] for p in group["pairs"]], [second, first])
        self.assertEqual(group["pairs"][1]["score"], alone["pairs"][0]["score"])
        self.assertEqual(group["pairs"][1]["components"], alone["pairs"][0]["components"])
        self.assertEqual(group["skipped_candidates"][0]["candidate_id"], duplicate)


if __name__ == "__main__":
    unittest.main()
