"""Private local IG checkpoint. One expanded request per page, no per-post requests."""
from scoreboard import get, ts, SNAP, COLS, dt, os, csv, json, ROOT
from statistics import median
from pathlib import Path
from format_test import compare, compare_remotion, GROUPS

def report_goals(samples, ids, label):
    cohort=sorted((r for mid,(_,r) in samples.items() if mid in ids),
                  key=lambda r:r["posted"],reverse=True)[:10]
    if not cohort:
        print(label, "waiting for matched main-grid samples")
        return
    views=[int(r["views"]) for r in cohort]
    print(f"{label} latest {len(views)} main | mean {sum(views)/len(views):,.0f} / 50,000 goal | median {median(views):,.0f} | 50k+ {sum(v>=50_000 for v in views)}/{len(views)}")
    for key,scale in (("skip",1),("avg_watch_ms",.001),("likes",1000),("shares",1000)):
        vals=[]
        for r in cohort:
            if not r.get(key): continue
            if scale==1000 and not int(r.get("reach") or 0): continue
            vals.append(float(r[key])*scale/(int(r["reach"]) if scale==1000 else 1))
        if vals:
            unit={"skip":"%","avg_watch_ms":" seconds"}.get(key," per 1k reached")
            print(f"  {key} median {median(vals):.3f}{unit} (n={len(vals)})")

def checkpoint():
    now = dt.datetime.now(dt.timezone.utc)
    account = get("me", fields="followers_count,media_count")
    followers = account["followers_count"]
    queue = json.loads(Path(ROOT,"queue.json").read_text())
    ids = {q["media_id"]:q["id"] for q in queue if q.get("media_id") and not q.get("trial")}
    narrated = {q["id"]:q["format"] for q in queue if not q.get("trial") and (q.get("format","").endswith("-narrated") or q.get("format")=="flight-lab")}
    remotion={q["id"] for q in queue if q.get("renderer")=="remotion" and not q.get("trial")}
    # The Mac may have a pre-publication queue. Resolve only exact caption matches.
    files=[Path(ROOT,"captions",key+".txt") for pair in GROUPS.values() for key in pair]
    files.extend(Path(ROOT,"captions",key+".txt") for key in narrated)
    files.extend(Path(ROOT,"captions",key+".txt") for key in remotion)
    captions={p.read_text().strip():p.stem for p in files if p.exists()}
    rows, seen, cursors = [], set(), set()
    params = dict(limit=50,fields="id,caption,timestamp,like_count,comments_count,media_product_type,insights.metric(views,reach,shares,saved,ig_reels_avg_watch_time,reels_skip_rate)")
    while True:
        page = get("me/media",**params)
        for m in page["data"]:
            if m["id"] in seen: continue
            seen.add(m["id"])
            title=(m.get("caption") or "").strip()
            if title in captions:
                ids.setdefault(m["id"],captions[title])
            if m.get("media_product_type") != "REELS": continue
            ins = {i["name"]:i["values"][0]["value"] for i in m.get("insights",{}).get("data",[]) if i.get("values")}
            if "views" not in ins: continue
            rows.append([now.isoformat(timespec="seconds"),m["id"],m["timestamp"],ins["views"],ins.get("reach"),
                         m.get("like_count"),m.get("comments_count"),ins.get("shares"),ins.get("saved"),
                         ins.get("ig_reels_avg_watch_time"),followers,ins.get("reels_skip_rate")])
        if not page.get("paging",{}).get("next"): break
        cursor=page["paging"]["cursors"]["after"]
        if cursor in cursors: raise RuntimeError("Repeated page")
        cursors.add(cursor)
        params["after"]=cursor
    print(f"{followers:,}/50,000 followers | {max(0,50000-followers):,} remaining | target 1M views per Reel")
    print(f"{len(rows)} measured, {len(seen)}/{account['media_count']} media returned")
    if not rows: raise RuntimeError("Missing Reel insights")
    os.makedirs(os.path.dirname(SNAP),exist_ok=True)
    path=os.path.join(os.path.dirname(SNAP),"growth.csv")
    new=not os.path.exists(path)
    with open(path,"a",newline="") as f:
        writer=csv.writer(f)
        if new: writer.writerow(COLS+["skip"])
        writer.writerows(rows)
    print("Latest lifetime results | views | watch sec | skip % | likes/1k | shares/1k reach")
    for r in rows[:12]:
        if r[4] and None not in r[5:10]:
            print(f"{ids.get(r[1],r[1][-6:]):16} {r[3]:8} {r[9]/1000:6.1f} {str(r[11])[:5]:>6} {1000*r[5]/r[4]:7.2f} {1000*r[7]/r[4]:7.3f}")
    matched={}
    week_old={}
    weekly={}
    with open(path) as f:
        for row in csv.DictReader(f):
            offset=abs((now-ts(row["at"])).total_seconds()/3600-168)
            if offset<=4: weekly[offset]=int(row["followers"])
            age=(ts(row["at"])-ts(row["posted"])).total_seconds()/3600
            key=row["media_id"]
            if abs(age-168)<=8 and abs(age-168)<week_old.get(key,(9,))[0]:
                week_old[key]=(abs(age-168),row)
            if abs(age-24)<=4 and abs(age-24)<matched.get(key,(5,))[0]:
                matched[key]=(abs(age-24),row)
    if weekly:
        print(f"Net follower change over ~7 days: {followers-weekly[min(weekly)]:+d}")
    else:
        print("Waiting for a week of follower snapshots.")
    report_goals(matched,ids,"24h ±4h")
    report_goals(week_old,ids,"7d ±8h")
    compare(matched,ids)
    compare_remotion(matched,ids,remotion,"24h")
    compare_remotion(week_old,ids,remotion,"7d")
    for group in sorted(set(narrated.values())):
        rows=[row for mid,(_,row) in matched.items() if narrated.get(ids.get(mid))==group and row['shares'] and row['reach'] and int(row['reach'])>0]
        if rows:
            views=median(int(row['views']) for row in rows)
            rate=median(1000*int(row['shares'])/int(row['reach']) for row in rows)
            print(f"{group} at ~24h, n={len(rows)}, median views {views:,.0f}, median shares/1k reached {rate:.3f}")
    sample=sorted((v[1] for v in matched.values()),key=lambda r:r["posted"],reverse=True)[:10]
    if sample:
        print("Closest samples to 24h (+/-4h), latest",len(sample),"median views",median(int(r["views"]) for r in sample))
        for r in sample: print(ids.get(r["media_id"],"-"),r["views"],"views",r["shares"],"shares",r["reach"],"reach")
    else: print("No 20–28h samples yet.")
if __name__=="__main__": checkpoint()
