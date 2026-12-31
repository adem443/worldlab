"""Uploads one finished cut as PRIVATE, with thumbnail, captions and playlist.  python -m brand.src.upload <episode> <cut> <folder with mp4 + srt>
Only cuts that passed the quality gate ("produced" in the catalog) are accepted, each at most once."""
import json, os, sys, time, urllib.error, urllib.request
from pathlib import Path
import catalog_db as D
from .metadata import build
from .youtube_setup import ROOT, UP, YT, own_channel


def send_file(y, body, path):
    """Resumable upload: after a dropped connection it continues where YouTube stopped receiving."""
    n = path.stat().st_size; h = {"Authorization": "Bearer " + y.t}
    r = urllib.request.Request(UP + "videos?uploadType=resumable&part=snippet,status&notifySubscribers=false", method="POST", data=json.dumps(body).encode(), headers={**h, "Content-Type": "application/json", "X-Upload-Content-Length": str(n), "X-Upload-Content-Type": "video/mp4"}); url = urllib.request.urlopen(r).headers["Location"]; at = 0
    for attempt in range(8):
        try:
            with open(path, "rb") as f: f.seek(at); return json.loads(urllib.request.urlopen(urllib.request.Request(url, method="PUT", data=f, headers={**h, "Content-Length": str(n - at), "Content-Range": f"bytes {at}-{n - 1}/{n}"})).read())
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500: raise
            print("connection lost, resuming:", e); time.sleep(min(60, 2 ** attempt))
            try: return json.loads(urllib.request.urlopen(urllib.request.Request(url, method="PUT", data=b"", headers={**h, "Content-Range": f"bytes */{n}"})).read())
            except urllib.error.HTTPError as q:
                if q.code == 308: at = int(q.headers.get("Range", "bytes=0--1").rsplit("-", 1)[1]) + 1 if q.headers.get("Range") else 0
                elif q.code < 500: raise
            except (urllib.error.URLError, ConnectionError, TimeoutError): pass
    sys.exit("upload failed after 8 attempts")


def refuse(cat, ep, cut, titles, title):
    e, c = D.find(cat, ep, cut)
    if c["status"] != "produced": return f"{ep}/{cut} is '{c['status']}'; only a cut that passed the quality gate is uploaded"
    if c["youtube_id"]: return f"{ep}/{cut} was already uploaded: {c['youtube_id']}"
    if title in titles: return "a video with this title is already on the channel"


def main(ep, cut, folder):
    c = json.loads((ROOT / "brand/channel.json").read_text()); cat = D.load(); e, row = D.find(cat, ep, cut); body = build(ep, cut); video, srt, thumb = Path(folder) / f"{ep}_{cut}.mp4", Path(folder) / f"{ep}_{cut}.srt", ROOT / f"brand/thumbnails/{ep}.jpg"
    assert body["status"]["privacyStatus"] == "private"; missing = [str(p) for p in (video, srt, *([thumb] if row["kind"] == "long" else [])) if not p.exists()]
    if missing: sys.exit(f"missing: {missing}")
    y = YT(); me = own_channel(y, c); up = me["contentDetails"]["relatedPlaylists"]["uploads"]
    try: titles = {i["snippet"]["title"] for i in y("GET", "playlistItems", part="snippet", playlistId=up, maxResults=50).get("items", [])}
    except urllib.error.HTTPError as x:
        if x.code != 404: raise                                      # a new channel has no uploads list yet
        titles = set()
    if why := refuse(cat, ep, cut, titles, body["snippet"]["title"]): sys.exit("refused: " + why)
    vid = send_file(y, body, video)["id"]; row["youtube_id"] = vid; D.save(cat); print("uploaded as PRIVATE: https://studio.youtube.com/video/" + vid + "/edit", flush=True); bad = []
    def step(name, f):
        try: f(); print("ok", name)
        except urllib.error.HTTPError as x: bad.append(name); print("FAILED", name, x.code, x.read()[:300])
    if thumb.exists() and row["kind"] == "long": step("thumbnail", lambda: y("POST", "thumbnails/set", raw=thumb.read_bytes(), ctype="image/jpeg", base=UP, uploadType="media", videoId=vid))
    b = "othercosm-part"; meta = json.dumps({"snippet": {"videoId": vid, "language": "en", "name": "English"}}); raw = f"--{b}\r\nContent-Type: application/json\r\n\r\n{meta}\r\n--{b}\r\nContent-Type: application/octet-stream\r\n\r\n".encode() + srt.read_bytes() + f"\r\n--{b}--".encode()
    step("captions", lambda: y("POST", "captions", raw=raw, ctype=f"multipart/related; boundary={b}", base=UP, uploadType="multipart", part="snippet"))
    ids = {p["snippet"]["title"]: p["id"] for p in y("GET", "playlists", part="snippet", mine="true", maxResults=50).get("items", [])}
    for p in c["playlists"]:
        if (p["episodes"] == "shorts" if row["kind"] == "short" else isinstance(p["episodes"], list) and e["no"] in p["episodes"]) and p["title"] in ids: step("playlist " + p["title"], lambda: y("POST", "playlistItems", {"snippet": {"playlistId": ids[p["title"]], "resourceId": {"kind": "youtube#video", "videoId": vid}}}, part="snippet"))
    if bad: print("::warning::finish by hand in Studio:", bad)


if __name__ == "__main__": main(*sys.argv[1:4])
