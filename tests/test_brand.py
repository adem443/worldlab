import json, unittest
from pathlib import Path
from brand.src import youtube_setup as Y

ROOT = Path(__file__).resolve().parents[1]; C = json.loads((ROOT / "brand/channel.json").read_text())


class Brand(unittest.TestCase):
    def test_limits(self):
        self.assertLessEqual(len(C["description"]), 1000); self.assertLessEqual(len(Y.branding(C, {})["channel"]["keywords"]), 500)
        for w in ("AI ", "GPT", "Claude", "Automated", "Faceless"): self.assertNotIn(w.lower(), (C["name"] + " ").lower())
    def test_plan_covered(self):
        got = {n for p in C["playlists"] if isinstance(p["episodes"], list) for n in p["episodes"]}; self.assertEqual(got, set(range(1, 31)))
    def test_branding_keeps_other_fields(self):
        b = Y.branding(C, {"channel": {"title": "x", "unsubscribedTrailer": "v"}, "watch": 1}); self.assertEqual((b["channel"]["unsubscribedTrailer"], b["watch"], b["channel"]["title"]), ("v", 1, "x")); self.assertNotIn("country", b["channel"])
    def test_playlists_not_repeated(self): self.assertEqual(len(Y.missing_playlists(C, {"Simulation Shorts"})), len(C["playlists"]) - 1)
    def test_uploads_start_private(self): self.assertEqual(C["upload_defaults"]["privacy"], "private")


if __name__ == "__main__": unittest.main()
