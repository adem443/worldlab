import json, unittest
from datetime import datetime, timedelta, timezone
import catalog_db as db, ci_gate


class Gate(unittest.TestCase):
    def test_a_refused_video_waits_for_new_code(self):
        cat = db.load(); cat.pop("hold", None); e, c = db.next_cut(cat); now = datetime(2030, 1, 1, 21, 0, tzinfo=timezone.utc); rej = {f"{e['slug']}-{c['id']}": now - timedelta(hours=1)}; go = lambda code, **k: ci_gate.decide(cat, [], now, rejected=rej, code=code, **k)[0]
        self.assertIsNone(go(now - timedelta(hours=2)))
        self.assertEqual(go(now - timedelta(minutes=5)), (e["slug"], c["id"]))
        self.assertEqual(go(now - timedelta(hours=2), manual=True), (e["slug"], c["id"]))


if __name__ == "__main__": unittest.main()
