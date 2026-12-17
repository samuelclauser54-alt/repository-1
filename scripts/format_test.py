"""Compare the first two releases per format, using samples closest to 24 hours."""
from statistics import median

GROUPS={'Pip':('pip-lag','pip-speed'),'Play the Odds':('odds-solo','odds-pool')}

def compare(matched,ids):
    by_id={ids[mid]:row for mid,(_,row) in matched.items() if mid in ids}
    scores={}
    for name,keys in GROUPS.items():
        rows=[]
        for key in keys:
            r=by_id.get(key)
            if not r or not all(r.get(k) not in (None,'') for k in ('reach','views','shares','likes','avg_watch_ms','skip')) or int(r['reach'])<=0:
                print(key,'awaiting complete 20–28h sample')
                continue
            unit=1000/int(r['reach'])
            vals=[int(r['views']),int(r['shares'])*unit,int(r['likes'])*unit,int(r['avg_watch_ms'])/1000,float(r['skip'])]
            rows.append(vals)
            print(key, 'views %d | shares/1k %.3f | likes/1k %.2f | watch %.1fs | skip %.1f%%'%tuple(vals))
        if len(rows)==len(keys):
            scores[name]=[median(x) for x in zip(*rows)]
            print(name,'median views %.0f | shares/1k %.3f | likes/1k %.2f | watch %.1fs | skip %.1f%%'%tuple(scores[name]))
    if len(scores)==2:
        a,b=scores.values()
        print('Odds minus Pip (exploratory): views %+.1f, shares/1k %+.3f. Replicate before scaling. Follows are account-wide.'%(b[0]-a[0],b[1]-a[1]))
    return scores


def compare_remotion(samples, ids, keys, window):
    """For the latest three matched releases, use earlier matched main posts only."""
    ordered = sorted(((ids[mid], r) for mid, (_, r) in samples.items() if mid in ids),
                     key=lambda pair: pair[1]['posted'])
    reports = {}
    for i in [i for i,(key,_) in enumerate(ordered) if key in keys][-3:]:
        key, current = ordered[i]
        prior = [r for _,r in ordered[:i] if r['posted'] < current['posted']][-10:]
        print(f'{window} {key} vs up to 10 previous main posts with samples')
        metrics = {}
        for name in ('views','skip','avg_watch_ms','shares','saved','likes'):
            def value(r):
                if r.get(name) in (None, ''):
                    return None
                val=float(r[name])
                if name in ('shares','saved','likes'):
                    reach=float(r.get('reach') or 0)
                    return 1000*val/reach if reach>0 else None
                return val/1000 if name=='avg_watch_ms' else val
            score=value(current)
            previous=[v for v in map(value,prior) if v is not None]
            if score is None or not previous:
                continue
            baseline=median(previous)
            unit={'views':'views','skip':'skip %','avg_watch_ms':'watch s'}.get(name,name+' per 1k reached')
            print(f'  {unit} {score:.3f} vs median {baseline:.3f} (n={len(previous)})')
            metrics[name]=(score,baseline,len(previous))
        reports[key]=metrics
    return reports
