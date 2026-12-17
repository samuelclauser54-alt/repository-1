"""Daily follow funnel: views -> profile visits -> follows, plus what posted that day.
   python3 scripts/funnel.py [days=21]
The account's bottleneck is conversion, not reach. Track these two ratios per day:
  visit rate  = profile visits per 1k views   (does the reel make people curious about the account?)
  follow rate = follows per 100 profile visits (does the profile convince them?)
Reels expose no per-reel follows in the API, so read days with a single dominant reel."""
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = open(os.path.expanduser("~/.config/reel-autopilot/token")).read().strip()
IG = "https://graph.instagram.com/v25.0"
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 21


def g(p):
    return json.load(urllib.request.urlopen(f"{IG}/{p}&access_token={T}", timeout=60))


# Use complete Pacific reporting days. Do not treat an unavailable follow count as zero.
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
zone = ZoneInfo("America/Los_Angeles")
end = datetime.now(zone).replace(hour=0,minute=0,second=0,microsecond=0)
now = int(end.timestamp())
if not 1 <= DAYS <= 28: raise SystemExit("Choose 1–28 days")
follows = {v["end_time"][:10]: v["value"] for v in g(
    f"me/insights?metric=follower_count&period=day&since={now - 29 * 86400}&until={now}")["data"][0]["values"]}
posted = {}
for q in json.load(open(os.path.join(ROOT, "queue.json"))):
    p = q.get("posted_at") or ""
    if isinstance(p, str) and p:
        posted.setdefault(datetime.fromisoformat(p.replace('Z','+00:00')).astimezone(zone).date().isoformat(), []).append(q["id"])

print(f"{'day':10} {'views':>8} {'visits':>6} {'vis/1k':>6} {'follows':>7} {'fol/100vis':>10} {'fol/1k':>6}  posted")
tv = tp = tf = 0
for k in range(DAYS, 0, -1):
    s = int((end - timedelta(days=k)).timestamp())
    stop = int((end - timedelta(days=k-1)).timestamp())
    day = time.strftime("%Y-%m-%d", time.gmtime(stop))  # follower_count end_time convention
    r = g(f"me/insights?metric=views,profile_views&period=day&metric_type=total_value&since={s}&until={stop}")
    v = {x["name"]: x["total_value"]["value"] for x in r["data"]}
    if day not in follows or not {'views','profile_views'} <= v.keys():
        print(day, 'incomplete metrics, excluded')
        continue
    views, visits, f = v.get("views", 0), v.get("profile_views", 0), follows.get(day, 0)
    tv, tp, tf = tv + views, tp + visits, tf + f
    pday = time.strftime("%Y-%m-%d", time.gmtime(s))
    print(f"{pday:10} {views:8d} {visits:6d} {1000 * visits / max(views, 1):6.2f} {f:7d} "
          f"{100 * f / max(visits, 1):10.1f} {1000 * f / max(views, 1):6.2f}  {' '.join(posted.get(pday, []))}")
print(f"{'TOTAL':10} {tv:8d} {tp:6d} {1000 * tp / max(tv, 1):6.2f} {tf:7d} {100 * tf / max(tp, 1):10.1f} {1000 * tf / max(tv, 1):6.3f}")
print("Account ratios only. Gross follows are not net follower growth or attributed profile conversions. Goals 50k followers and 1M views per Reel.")
