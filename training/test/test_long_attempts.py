"""Long attempts in RL: the window and the penalties. Needs no GPU or torch.

    python3 training/test/test_long_attempts.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rl"))
import build_groups  # noqa: E402
from build_dataset import splits  # noqa: E402
from window import fit  # noqa: E402


class Window(unittest.TestCase):
    def test_short_attempt_is_untouched(self):
        seqs = [([1, 2, 3], [-100, 2, 3])]
        self.assertEqual(fit(seqs, -0.5, 10, 4), [([1, 2, 3], [-100, 2, 3], 2)])

    def test_long_failure_keeps_only_the_tail_before_the_cut(self):
        ids = list(range(20))
        (got, labels, count), = fit([(ids, ids)], -0.5, 10, 4)
        self.assertEqual(got, ids[:10])
        self.assertEqual(labels, [-100] * 6 + [6, 7, 8, 9])
        self.assertEqual(count, 4)

    def test_long_success_is_dropped(self):
        ids = list(range(20))
        self.assertIsNone(fit([(ids, ids)], 0.5, 10, 4))

    def test_tail_without_model_tokens_is_dropped(self):
        self.assertIsNone(fit([(list(range(20)), [-100] * 20)], -0.5, 10, 4))


class Penalties(unittest.TestCase):
    def test_order_is_kept(self):
        a = lambda reward, steps, looped=False: {"reward": reward, "steps": steps, "looped": looped}
        quick, typical, slow, near, loop = build_groups.shaped(
            [a(1.0, 10), a(1.0, 20), a(1.0, 400), a(0.1, 20), a(0, 400, True)])
        self.assertEqual((quick, typical), (1.0, 1.0))
        self.assertAlmostEqual(slow, 0.9)
        self.assertEqual(near, 0.1)
        self.assertAlmostEqual(loop, -0.1)

    def advantages(self, *attempts):
        """Writes (trial, reward, outcome, finish reason, steps) as run folders and builds their groups."""
        task = sorted(splits()[0])[0]
        with tempfile.TemporaryDirectory() as tmp:
            for trial, reward, outcome, finish, steps in attempts:
                folder = Path(tmp) / "runs" / "model" / trial
                folder.mkdir(parents=True)
                (folder / "result.json").write_text(json.dumps(
                    {"task": task, "trial": trial, "reward": reward, "outcome": {"name": outcome, "scored": True}}))
                (folder / "trajectory.json").write_text(json.dumps(
                    {"final_metrics": {"total_steps": steps},
                     "steps": [{"source": "user", "message": "hi"},
                               {"source": "agent", "message": "x", "extra": {"finish_reason": finish}}]}))
            out = Path(tmp) / "out.jsonl"
            build_groups.main(str(out), str(Path(tmp) / "runs"))
            return {r["trial"]: r["advantage"] for r in map(json.loads, out.read_text().splitlines())}

    def test_groups_from_run_folders(self):
        got = self.advantages(("a", 1.0, "ok", "stop", 5), ("b", 0, "ok", "length", 5),
                              ("c", 0, "step_limit_reached", "stop", 5), ("d", 0, "ok", "stop", 5))
        self.assertAlmostEqual(sum(got.values()), 0)
        self.assertAlmostEqual(got["b"], got["c"])
        self.assertAlmostEqual(got["d"] - got["b"], 0.1)

    def test_penalties_count_when_every_attempt_failed(self):
        got = self.advantages(("a", 0, "ok", "stop", 5), ("b", 0, "ok", "length", 5))
        self.assertAlmostEqual(got["a"], 0.05)
        self.assertAlmostEqual(got["b"], -0.05)

    def test_penalties_count_when_every_attempt_passed(self):
        got = self.advantages(("a", 1.0, "ok", "stop", 10), ("b", 1.0, "ok", "stop", 10), ("c", 1.0, "ok", "stop", 40))
        self.assertLess(got["c"], 0)
        self.assertGreater(got["a"], 0)

    def test_equal_attempts_are_left_out(self):
        self.assertEqual(self.advantages(("a", 0, "ok", "stop", 5), ("b", 0, "ok", "stop", 9)), {})


if __name__ == "__main__":
    unittest.main()
