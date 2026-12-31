"""Applies brand/channel.json to the real channel.  python -m brand.src.youtube_setup          -> shows the plan, changes nothing
                                                  python -m brand.src.youtube_setup --check  -> only proves the login reaches the right channel
                                                  python -m brand.src.youtube_setup --apply  -> does it (safe to run twice)
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scopes: youtube, youtube.force-ssl, yt-analytics.readonly)."""
import json, os, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; API = "https://www.googleapis.com/youtube/v3/"; UP = "https://www.googleapis.com/upload/youtube/v3/"


def branding(c, old):
    """Keep every existing field; replace only ours."""
    ch = {**old.get("channel", {}), "description": c["description"], "keywords": " ".join(f'"{k}"' if " " in k else k for k in c["keywords"]), "defaultLanguage": c["language"]["channel_default"]}
    if c["country"]: ch["country"] = c["country"]
    return {**old, "channel": ch}


def missing_playlists(c, have): return [p for p in c["playlists"] if p["title"] not in have]


class YT:
    def __init__(self):
        q = {"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"], "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}
        self.t = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", urllib.parse.urlencode(q).encode()))["access_token"]
    def __call__(self, method, path, body=None, raw=None, base=API, ctype="image/png", **q):
        r = urllib.request.Request(base + path + "?" + urllib.parse.urlencode(q), method=method, data=raw if raw is not None else json.dumps(body).encode() if body is not None else None, headers={"Authorization": "Bearer " + self.t, "Content-Type": ctype if raw is not None else "application/json"})
        d = urllib.request.urlopen(r).read(); return json.loads(d) if d else {}


def own_channel(y, c):
    """The login must be the channel named in channel.json. Anything else stops here, before any change."""
    items = y("GET", "channels", part="brandingSettings,snippet,contentDetails", mine="true").get("items", [])
    if len(items) != 1 or items[0]["id"] != c["channel_id"]: sys.exit(f"WRONG CHANNEL: this login reaches {[i['snippet']['title'] for i in items]}, not {c['name']}. Nothing changed. Repeat the consent step and pick {c['name']}.")
    print("Connected to", items[0]["snippet"]["title"]); return items[0]


def main():
    c = json.loads((ROOT / "brand/channel.json").read_text())
    if not {"--apply", "--check"} & set(sys.argv):
        print("Would set description, keywords, language" + (", country " + c["country"] if c["country"] else " (country left alone: not filled in)")); print("Would upload brand/assets/banner.png and watermark.png"); [print("Would make sure this playlist exists:", p["title"]) for p in c["playlists"]]; return
    y = YT(); me = own_channel(y, c)
    if "--check" in sys.argv: return
    b = branding(c, me["brandingSettings"]); url = y("POST", "channelBanners/insert", raw=(ROOT / "brand/assets/banner.png").read_bytes(), base=UP, uploadType="media")["url"]; b["image"] = {"bannerExternalUrl": url}
    y("PUT", "channels", {"id": me["id"], "brandingSettings": b}, part="brandingSettings"); print("branding set")
    y("POST", "watermarks/set", raw=(ROOT / "brand/assets/watermark.png").read_bytes(), base=UP, uploadType="media", channelId=me["id"]); print("watermark set")
    have = {p["snippet"]["title"] for p in y("GET", "playlists", part="snippet", mine="true", maxResults=50).get("items", [])}
    for p in missing_playlists(c, have): y("POST", "playlists", {"snippet": {"title": p["title"], "description": p["description"], "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}}, part="snippet,status"); print("playlist", p["title"])


if __name__ == "__main__":
    main()
