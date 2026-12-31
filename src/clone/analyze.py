"""配对检验及分期统计。收益和风险统一为百分点。"""
from common import CACHE, np, pd, save
from scipy.stats import t as student

def stack(key):
    paths=sorted(CACHE.glob(key+'20??-??-??'))
    assert len(paths)==26,(key,len(paths))
    return pd.concat([pd.read_pickle(p) for p in paths],ignore_index=True)

def hac(u,lag):
    x=np.asarray(u);n=len(x);e=x-x.mean()
    v=e@e+2*sum((1-j/(lag+1))*(e[j:]@e[:-j]) for j in range(1,lag+1))
    se=np.sqrt(max(0,v)/(n*(n-1)))
    d=student.ppf(.975,n-1)*se
    return [x.mean(),x.mean()-d,x.mean()+d,2*student.sf(abs(x.mean())/max(1e-12,se),n-1)]

def metrics(a,bp=15):
    d=a.gap-bp/100
    return a.assign(net=d,mae=d.abs(),close=100*(d.abs()<=5),win=100*(d>=0),joint=100*d.between(0,5),scaled=100*(d.abs()<=5*np.sqrt(a.m/6)))

def pair(a):
    return a.groupby(['date','m']).mean(numeric_only=True).groupby('m').mean()

def fee_windows():
    # 两版实验室和报告均要求十二个月完整且费率有效
    w=stack('windows').dropna(subset=['saving'])
    keys=['date','main']
    assert not w.duplicated(keys+['m']).any()
    return w[w.groupby(keys).m.transform('size')==12].copy()

def main():
    a=metrics(stack('scores'))
    assert not a.duplicated(['date','main','k','m']).any()
    g=a[a.k==10].copy()
    print('基金',g.main.nunique(),'半年',len(g[g.m==6]),flush=True)
    save(g,'main')
    idx=['date','main']
    p=g[g.groupby(idx).m.transform('size')==4]
    save(pair(p).reset_index(),'horizon')
    stats=[]
    def test(name,series,lag=1):
        u=series.groupby(level='date').mean()
        stats.append([name,len(series),len(u),*hac(u,lag),hac(u,3)[3],(u>0).sum(),u.iloc[::2].mean(),u.iloc[1::2].mean()])
    s=p.pivot(index=idx,columns='m',values='scaled')
    test('scaled',s[12]-s[1],3)
    x=a[a.m==6]
    h=x.pivot(index=idx,columns='k',values='mae').dropna()
    test('basket',h[10]-h[1])
    save(h.groupby(level=0).mean().reset_index(),'size')
    c=fee_windows()
    c['close']=100*((c.gap-.15).abs()<=5)
    c['cover']=100*(c.saving>=15)
    c['both']=c.close*c.cover/100
    c['strict']=c.both*(c.gap>=.15)
    save(c.groupby(['date','m'])[['close','cover','both','strict']].mean().assign(n=c.groupby(['date','m']).size()).reset_index(),'fees')
    d=stack('drops')
    save(d.groupby(['date','rule'])[['ret','dd','vol','te']].mean().reset_index(),'ablation')
    r=d.set_index(idx)
    for name in ['loud','quiet','low']:
        u=r[r.rule==name]
        for k in ['vol','te','ret','dd']:test(name+k,u[k])
    for name in ['low','quiet']:
        u=r[(r.rule==name)&~r.same]
        for k in ['dd','vol']:test(name+'Unique'+k,u[k]-r.loc[r.rule=='random',k].reindex(u.index))
    q=pd.DataFrame(stats,columns='test n periods effect lo hi p p3 positive odd even'.split())
    t=q.iloc[:4].sort_values('p')
    q['holm']=(t.p*np.arange(4,0,-1)).cummax().clip(upper=1)
    save(q,'tests')
    print(q.iloc[:4].round(4),flush=True)
    print('费用',len(c)//12,'共同',len(p)//4,'消融',len(d)//8)
    save(g.groupby(['date','m']).agg(n=('main','size'),paths=('te','count'),te=('te','mean'),net=('net','mean'),mae=('mae','mean'),close=('close','mean'),win=('win','mean'),joint=('joint','mean')).reset_index(),'periods')
if __name__=='__main__':main()

