import copy, sys, unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import catalog_db as db, review
from ci_gate import decide

D = db.load(); D.pop("hold", None); U = lambda d, h, m=0: datetime(2026, 12, d, h, m, tzinfo=timezone.utc)
def fresh():
    d = copy.deepcopy(D)
    for e in d["episodes"]:
        e["history"] = []; e["order"] = e["no"]
        for c in e["cuts"]: c["status"] = "planned"
    return d
def mark(d, i, st, t=None):
    e = d["episodes"][i]
    for c in e["cuts"]: c["status"] = st
    if t: e["history"].append([t.strftime("%Y-%m-%dT%H:%M:%SZ"), "full", st])


class Catalog(unittest.TestCase):
    def test_plan(s):
        db.validate(D); s.assertEqual(len(D["episodes"]), 30); s.assertEqual([[e["category"] for e in D["episodes"]].count(c) for c in ("civilization", "evolution", "worlds")], [10, 10, 10])
        s.assertEqual({e["category"] for e in D["episodes"] if e["no"] <= 10}, {"civilization"})
    def test_duplicate_topic_is_rejected(s): d = fresh(); d["episodes"][5]["rule_change"] = d["episodes"][4]["rule_change"]; s.assertRaises(ValueError, db.validate, d)
    def test_done_is_never_made_again(s): d = fresh(); mark(d, 0, "produced"); mark(d, 1, "ready"); s.assertEqual(db.next_cut(d)[0]["slug"], "two_civilizations"); s.assertRaises(ValueError, db.set_status, d, "pilot_island", "full", "ready")
    def test_unprepared_episode_is_not_skipped(s): d = fresh(); mark(d, 1, "ready"); s.assertIsNone(db.next_cut(d)[0])
    def test_no_shorts(s): d = fresh(); s.assertTrue(all([c["id"] for c in e["cuts"]] == ["full"] for e in d["episodes"])); d["episodes"][3]["cuts"].append(dict(id="short1", kind="short", status="planned")); s.assertRaises(ValueError, db.validate, d)
    def test_ready_needs_files(s): d = fresh(); d["episodes"][29]["cuts"][0]["status"] = "visuals"; s.assertRaises(ValueError, db.set_status, d, "million_years", "full", "ready")

    def test_no_stage_is_skipped(s): d = fresh(); s.assertRaises(ValueError, db.set_status, d, "two_civilizations", "full", "scripting"); [db.set_status(d, "two_civilizations", "full", x) for x in ("researching", "simulating", "scripting", "visuals")]; s.assertRaises(ValueError, db.set_status, d, "two_civilizations", "full", "producing")
    def test_production_stages_resume(s):
        d = fresh(); mark(d, 0, "ready")
        for x in ("producing", "editing", "qc"): db.set_status(d, "pilot_island", "full", x); s.assertEqual(db.next_cut(d)[1]["id"], "full")
        db.set_status(d, "pilot_island", "full", "produced"); s.assertIsNone(db.next_cut(d)[0]); s.assertRaises(ValueError, db.set_status, d, "pilot_island", "full", "published"); db.set_status(d, "pilot_island", "full", "published", "abc"); s.assertEqual(d["episodes"][0]["youtube_id"], "abc")


class Gate(unittest.TestCase):
    def setUp(s): s.d = fresh(); mark(s.d, 0, "ready"); mark(s.d, 1, "ready")
    def test_hold_stops_everything(s): s.d["hold"] = "waiting for approval"; s.assertIsNone(gate.decide(s.d, [], U(30, 20))[0]); s.assertIsNone(gate.decide(s.d, [], U(30, 20), True)[0])
    def go(s, f, now, **k): return decide(s.d, f, now, **k)[0]
    def test_window(s): s.assertIsNone(s.go([], U(30, 19, 59))); s.assertEqual(s.go([], U(30, 20)), ("pilot_island", "full")); s.assertEqual(s.go([], U(31, 1)), ("pilot_island", "full")); s.assertIsNone(s.go([], U(31, 4)))
    def test_one_episode_per_night(s): mark(s.d, 0, "produced", U(30, 21)); s.assertIsNone(s.go([], U(31, 1))); s.assertEqual(s.go([], U(31, 20)), ("two_civilizations", "full"))
    def test_two_failures_stop(s): s.assertIsNone(s.go([U(30, 20), U(30, 22)], U(30, 23)))
    def test_manual(s): s.assertEqual(s.go([], U(30, 9), manual=True), ("pilot_island", "full"))


class Review(unittest.TestCase):
    row = staticmethod(lambda q, v=5000: dict(views=v, hook=70 * q, ctr=5 * q, watched=45 * q, subs=4 * q))
    def test_strong_themes_move_up_but_not_far(s):
        d = fresh()
        for i in range(5): mark(d, i, "published")
        sc = review.score({"pilot_island": s.row(1), "two_civilizations": s.row(1.0), "million_each": s.row(1), "nobody_ages": s.row(3), "no_sleep": s.row(.4)}); moved, _ = review.reorder(d, sc); s.assertTrue(moved)
        for e in d["episodes"]: s.assertLessEqual(abs(e["order"] - e["no"]), review.MAX_SHIFT)
        s.assertEqual([e["order"] for e in d["episodes"][:5]], [1, 2, 3, 4, 5]); db.validate(d)
    def test_no_change_without_evidence(s):
        d = fresh(); s.assertEqual(review.score({"two_civilizations": s.row(1, 50)}), {}); s.assertEqual(review.reorder(d, {k: 1.0 for k in ("pilot_island", "two_civilizations", "million_each")})[0], [])

    def test_missing_numbers_are_reported(s): d = fresh(); mark(d, 0, "published"); s.assertEqual(review.numbers(d, {"pilot_island": {"views": 900}})[0], {}); s.assertIn("ctr", review.numbers(d, {})[1][0])


if __name__ == "__main__": unittest.main()
