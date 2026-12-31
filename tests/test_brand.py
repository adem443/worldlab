import json, unittest
from pathlib import Path
from brand.src import upload as U, youtube_setup as Y
import catalog_db as D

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

    def test_other_channel_is_never_touched(self):
        for items in ([], [{"id": "UCother", "snippet": {"title": "Spark"}}]):
            with self.assertRaises(SystemExit): Y.own_channel(lambda *a, **k: {"items": items}, C)
        self.assertEqual(Y.own_channel(lambda *a, **k: {"items": [{"id": C["channel_id"], "snippet": {"title": "Othercosm"}}]}, C)["id"], C["channel_id"])
    def test_upload_refusals(self):
        d = D.load(); _, c = D.find(d, "pilot_island", "full"); c.update(status="ready", youtube_id=None); self.assertIn("quality gate", U.refuse(d, "pilot_island", "full", set(), "t"))
        c["status"] = "produced"; self.assertIsNone(U.refuse(d, "pilot_island", "full", set(), "t")); self.assertIn("title", U.refuse(d, "pilot_island", "full", {"t"}, "t")); c["youtube_id"] = "x"; self.assertIn("already", U.refuse(d, "pilot_island", "full", set(), "t"))
    def test_resumable_upload_continues(self):
        """A local server drops the first transfer half way; the client must send only the rest."""
        import http.server, tempfile, threading, types; got = bytearray(); data = bytes(range(256)) * 4096; st = {"n": 0}
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def out(self, code, h={}, b=b""): self.send_response(code); [self.send_header(*x) for x in h.items()]; self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_POST(self): self.rfile.read(int(self.headers["Content-Length"])); self.out(200, {"Location": f"http://127.0.0.1:{srv.server_port}/up"})
            def do_PUT(self):
                n = int(self.headers["Content-Length"] or 0); r = self.headers["Content-Range"]
                if r.startswith("bytes */"): return self.out(308, {"Range": f"bytes=0-{len(got) - 1}"})
                st["n"] += 1; assert int(r.split()[1].split("-")[0]) == len(got)
                if st["n"] == 1: got.extend(self.rfile.read(n // 2)); self.close_connection = True; self.connection.close(); return
                got.extend(self.rfile.read(n)); self.out(200, b=b'{"id": "abc"}')
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); p = Path(tempfile.mkdtemp()) / "v.mp4"; p.write_bytes(data); old, U.UP = U.UP, f"http://127.0.0.1:{srv.server_port}/"
        try: self.assertEqual(U.send_file(types.SimpleNamespace(t="x"), {}, p)["id"], "abc")
        finally: U.UP = old; srv.shutdown(); srv.server_close()
        self.assertEqual(bytes(got), data)


if __name__ == "__main__": unittest.main()
