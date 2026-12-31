from analyze import hac
from common import OUT, read, save, pd, np
a=read(OUT/'main.csv')
a=a[a.m==6].copy()
rows=[]
for k in ['risk','rmse','hhi','past']:
    z=a.groupby('date')[k].rank(pct=True)
    lo=a[z<=.25].groupby('date')[['close','joint','win','mae']].mean()
    hi=a[z>.75].groupby('date')[['close','joint','win','mae']].mean()
    for key in lo:
        rows.append([k,key,lo[key].mean(),hi[key].mean(),*hac(lo[key]-hi[key],1)])
q=pd.DataFrame(rows,columns='feature metric low high diff lo hi p'.split())
p=q.p.sort_values()
q['q']=(p*len(p)/np.arange(1,len(p)+1)).iloc[::-1].cummin().clip(upper=1)
save(q,'features')
print(q[q.metric.isin(['close','joint'])].round(3).to_string(index=False))
