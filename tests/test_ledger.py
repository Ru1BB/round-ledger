"""Offline regression tests, including a separate interval-based oracle."""

import copy
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from ledger import loads, reconcile


SEAL = {"kind": "seal"}


def play(name, winner=0, flip=False, kills=()):
    sides = ["blue", "amber"] if flip else ["amber", "blue"]
    return {"kind": "play", "attempt": name, "sides": sides,
            "kills": [list(kill) for kill in kills], "winner": winner}


def rewind(name):
    return {"kind": "rewind", "to": name}


def oracle(events):
    """A rewind erases every play in a range of the original event timeline."""
    plays = [(i, e) for i, e in enumerate(events) if e["kind"] == "play"]
    position = {e["attempt"]: i for i, e in plays}
    intervals = [(position[e["to"]], i) for i, e in enumerate(events) if e["kind"] == "rewind"]
    removed = [i for i, _ in plays if any(start <= i < end for start, end in intervals)]
    keep = [e for i, e in plays if i not in removed]
    winners = [e["sides"][e["winner"]] for e in keep]
    return {
        "score": {team: winners.count(team) for team in ("amber", "blue")},
        "rounds": [{"round": n, "attempt": e["attempt"], "winner": winners[n - 1]}
                   for n, e in enumerate(keep, 1)],
        "clips": [{"round": n, "attempt": e["attempt"], "kill": k, "team": e["sides"][s]}
                  for n, e in enumerate(keep, 1) for k, s in e["kills"]],
        "voided": [e["attempt"] for i, e in plays if i in removed],
    }


class LedgerTests(unittest.TestCase):
    def test_repeated_rollbacks_order_and_side_changes(self):
        events = [
            play("p9", 1, True, [("k2", 0), ("k1", 1)]),
            play("p4", kills=[("k1", 0)]), play("p7"), rewind("p7"),
            play("p8", kills=[("gone", 0)]), play("p6"), rewind("p8"), rewind("p4"),
            play("p1", 1, False, [("k1", 0)]), SEAL,
        ]
        original = copy.deepcopy(events)
        self.assertEqual(reconcile(events), {
            "score": {"amber": 1, "blue": 1},
            "rounds": [
                {"round": 1, "attempt": "p9", "winner": "amber"},
                {"round": 2, "attempt": "p1", "winner": "blue"},
            ],
            "clips": [
                {"round": 1, "attempt": "p9", "kill": "k2", "team": "blue"},
                {"round": 1, "attempt": "p9", "kill": "k1", "team": "amber"},
                {"round": 2, "attempt": "p1", "kill": "k1", "team": "amber"},
            ],
            "voided": ["p4", "p7", "p8", "p6"],
        })
        self.assertEqual(events, original)

    def test_rebuild_from_empty_and_no_score_limit(self):
        events = [play("initial"), rewind("initial")]
        events.extend(play(f"r{i}", 1, True) for i in range(40))
        result = reconcile(events + [SEAL])
        self.assertEqual(result["score"], {"amber": 40, "blue": 0})
        self.assertEqual(result["rounds"][-1]["round"], 40)
        self.assertEqual(result["voided"], ["initial"])
        self.assertEqual(result["clips"], [])

    def test_deterministic_histories_against_interval_oracle(self):
        rng = random.Random(761)
        for case in range(150):
            events, eligible = [], []
            for i in range(30):
                if eligible and rng.randrange(3) == 0:
                    j = rng.randrange(len(eligible))
                    events.append(rewind(eligible[j]))
                    del eligible[j:]
                else:
                    name = f"a{case}_{i}"
                    kills = [(f"k{k}", rng.randrange(2)) for k in range(rng.randrange(5))]
                    events.append(play(name, rng.randrange(2), rng.choice([False, True]), kills))
                    eligible.append(name)
            events.extend([play("last"), SEAL])
            self.assertEqual(reconcile(events), oracle(events), f"case {case}")

    def test_invalid_history_and_terminal_state(self):
        p, q = play("p"), play("q")
        for events in (
            None, {}, "[]", [1], [], [SEAL], [p], [p, SEAL, SEAL], [p, SEAL, q],
            [rewind("p"), p, SEAL], [p, rewind("p"), SEAL],
            [p, q, rewind("p"), rewind("q"), SEAL],
            [p, rewind("p"), q, rewind("p"), SEAL],
            [p, p, SEAL], [p, rewind("p"), p, SEAL],
            [p, rewind("p"), dict(q, sides=["blue", "red"]), SEAL],
            [p, dict(q, sides=["blue", "red"]), rewind("q"), SEAL],
            [p, play("q", kills=[("a", 0), ("a", 1)]), rewind("q"), SEAL],
        ):
            with self.subTest(events=events), self.assertRaises(ValueError):
                reconcile(events)

    def test_event_shapes(self):
        valid = [play("p"), rewind("p"), play("q"), SEAL]
        for i, event in enumerate(valid):
            for key in [*event, "extra"]:
                bad = dict(event, extra=True) if key == "extra" else {k: v for k, v in event.items() if k != key}
                with self.subTest(index=i, field=key), self.assertRaises(ValueError):
                    reconcile(valid[:i] + [bad] + valid[i + 1:])
        for bad in ({"kind": []}, {"kind": "seal "}, {"kind": "pause"}, None, []):
            with self.assertRaises(ValueError):
                reconcile([play("p"), bad, SEAL])

    def test_exact_indices_and_ascii_identifiers(self):
        for side in (-1, 2, True, False, 0.0, 1.0, "0", None, [], {}):
            for event in (play("a", side), play("a", kills=[("k", side)])):
                with self.assertRaises(ValueError):
                    reconcile([event, SEAL])
        for name in ("", "A", "_bad", "0", "x y", "x\n", "aé", "a" * 33, None, 0, [], {}):
            for event in (play(name), play("a", kills=[(name, 0)]), dict(play("a"), sides=[name, "b"])):
                with self.assertRaises(ValueError):
                    reconcile([event, SEAL])
        valid = "a-" + "_0" * 15
        self.assertEqual(reconcile([play(valid), SEAL])["rounds"][0]["attempt"], valid)

    def test_invalid_nested_lists(self):
        for sides in ([], ["a"], ["a", "a"], ["a", "b", "c"], "ab", None, {}):
            with self.assertRaises(ValueError):
                reconcile([dict(play("a"), sides=sides), SEAL])
        for kills in (None, {}, "k", [1], ["k0"], [[]], [["k"]], [["k", 0, 0]]):
            with self.assertRaises(ValueError):
                reconcile([dict(play("a"), kills=kills), SEAL])

    def test_wire_format(self):
        for raw in (r'[{"kind":"seal","k\u0069nd":"seal"}]', '{"a":{"x":1,"x":2}}',
                    "[NaN]", "[Infinity]", "[-Infinity]", "[] {}"):
            with self.assertRaises(ValueError):
                loads(raw)

    def test_cli_is_all_or_nothing(self):
        def invoke(data):
            return subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "ledger.py"), "-"],
                                  input=data, capture_output=True, timeout=10)

        events = [play("example"), SEAL]
        result = invoke(json.dumps(events).encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), oracle(events))
        self.assertEqual(result.stderr, b"")
        partial = json.dumps([play("sensitive")])[:-1]
        for data in (b"\xff", b"invalid", (partial + "]").encode(),
                     (partial + ',{"kind":"sensitive","kind":"seal"}]').encode(),
                     (partial + ',{"kind":"seal"},{}]').encode()):
            failed = invoke(data)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(failed.stdout, b"")
            self.assertTrue(failed.stderr)
            self.assertNotIn(b"sensitive", failed.stderr)
            self.assertNotIn(b"Traceback", failed.stderr)


if __name__ == "__main__":
    unittest.main()
