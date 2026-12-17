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
