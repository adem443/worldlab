"""Decides whether a trigger should start production, and which cut is next in the catalog.

GitHub fires cron hours late and unpredictably, so the workflow has many triggers and this gate
only opens at/after 23:00 Istanbul (UTC+3). One episode per night.
"""
import json, os, subprocess
from datetime import datetime, timedelta, timezone
import catalog_db as db

TR = timezone(timedelta(hours=3)); START, END = 23, 7; MAX_TRIES = 2
dt = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))


def night_start(now):
    n = now.astimezone(TR); s = n.replace(hour=START, minute=0, second=0, microsecond=0)
    return s if n.hour >= START else s - timedelta(days=1) if n.hour < END else None


def decide(cat, failures, now, manual=False, rejected=None, code=None):
    """rejected: {"slug-cut": time of the newest video refused by the quality gate}; code: time of the last change to scenes or engine."""
    e, c = db.next_cut(cat)
    if e is None: return None, c
    if manual: return (e["slug"], c["id"]), "started by hand"
    k = (rejected or {}).get(f"{e['slug']}-{c['id']}")
    if k and (code is None or code < k): return None, "refused by the quality gate; the same code would be refused again, so it waits for a repair"
    s = night_start(now)
    if s is None: return None, "before 23:00 Istanbul"
    if any(st == "produced" and dt(t) >= s for o in cat["episodes"] if o is not e for t, _, st in o["history"]): return None, "tonight's episode is already done"
    if sum(t >= s for t in failures) >= MAX_TRIES: return None, "two failed attempts tonight"
    return (e["slug"], c["id"]), "go"


def main():
    if os.environ.get("GITHUB_EVENT_NAME") == "push": q, why = ("pilot_island", "full" if "full" in os.environ.get("GITHUB_REF_NAME", "") else "teaser"), "smoke test"
    else:
        r = subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/worldlab.yml/runs?status=failure&per_page=30", "--jq", ".workflow_runs[].run_started_at"], check=True, capture_output=True, text=True)
        api = lambda p, q: subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{p}", "--jq", q], check=True, capture_output=True, text=True).stdout.split()
        rej = {}
        for x in api("releases?per_page=100", '.[]|select(.tag_name|test("-rejected-"))|.tag_name+"="+.created_at'): n, t = x.split("="); n = n.removeprefix("worldlab-").rsplit("-rejected-", 1)[0]; rej[n] = max(rej.get(n, dt(t)), dt(t))
        code = [dt(t) for p in ("experiments", "worldlab") for t in api(f"commits?path={p}&per_page=1", ".[].commit.committer.date")]
        q, why = decide(db.load(), [dt(x) for x in r.stdout.split()], datetime.now(timezone.utc), os.environ.get("GITHUB_EVENT_NAME") != "schedule", rej, max(code, default=None))
    print(why, q)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"go={'true' if q else 'false'}\n" + (f"episode={q[0]}\ncut={q[1]}\ntag=worldlab-{q[0]}-{q[1]}\n" if q else ""))


if __name__ == "__main__": main()
