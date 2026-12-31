from common import OUT, read, save, np
def table(name):return read(OUT/(name+".csv"))
from analyze import hac
a=table('main')
a['basket']=a.fund+a.net
a['left']=100*(a.net< -5)
a['small']=100*a.net.between(-5,0,inclusive='left')
a['right']=100*(a.net>5)
a['tail']=100*(a.net< -10)
a['wide']=100*a.net.between(0,10)
a['near']=100*(a.mae<=10)
a['profit']=100*(a.basket>0)
a['rank']=a.groupby(['date','m']).rmse.rank(pct=True)
x=a[a.m==6].copy()
b=x.dropna(subset=['te']).copy()
b['safer']=100*(b.dd<=b.fdd)
b['all3']=b.safer*b.joint/100
b['both']=b.safer*b.win/100
b['volgap']=b.vol-b.fvol
b['ddgap']=b.dd-b.fdd
z=x.groupby('date').mean(numeric_only=True)
r=b.groupby('date').mean(numeric_only=True)
q=a.groupby(['date','m']).mean(numeric_only=True).groupby('m').mean()
save(q.reset_index(),'verdict')
save(r.reset_index(),'risk_direct')
print(q[['close','win','joint','wide','net','fund','basket','near']].round(2))
print(z[['left','small','right','tail','profit']].mean().round(2),z.joint.max(),(z.net>0).sum())
print(r[['vol','fvol','dd','fdd','safer','all3','both','te']].mean().round(2))
for k in ['net','joint','ddgap','volgap']:
 print(k,np.round(hac((z if k in ['net','joint'] else r)[k],1),3))
g=x.groupby(['date',np.ceil(x['rank']*10).rename('bin')])[['close','joint','win']].mean().groupby('bin').mean()
save(g.reset_index(),'decile')
print(g.iloc[[0,-1]].round(2))
