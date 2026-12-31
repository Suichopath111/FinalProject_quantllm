"""构造决策截面，历史与持有期数据分开。"""
from common import CACHE, save, panel, fee, np, pd
from scipy.optimize import nnls
from concurrent.futures import ProcessPoolExecutor

def load(k):return pd.read_pickle(CACHE/k)

def panels():
    f,e=load('fund'),load('etf')
    n=load('adj_nav')
    ann=load('ann_date')
    z=load('versions')
    p=load('close')*load('adj_factor')
    v=load('vol')
    dates=p.index.values
    ends=np.where(np.r_[np.diff(dates//100)!=0,True])[0]
    for l,i in enumerate(ends):
        t=dates[i]
        if not 20200101<=t<=20260430 or t//100%100 not in [1,4,7,10]:continue
        s=slice(i-484,i+1)
        live=f[f.found_date.le(t)&f.due_date.fillna(99999999).gt(t)].copy()
        a=n.iloc[s].where(ann.iloc[s]<=t)
        if not z.empty:
            zz=z[(z.ann_date<=t)&z.nav_date.between(dates[i-484],t)]
            if len(zz):a.update(panel(zz,'nav_date','adj_nav',a.index))
        live=live.loc[live.index.intersection(a.columns)]
        live['A']=live.证券名称.str.contains('A(?:类)?$',na=False)
        eligible=live.loc[(a[live.index]>0).mean().ge(.90)]
        g=eligible.rename_axis('证券代码').reset_index().sort_values(['A','found_date','证券代码'],ascending=[False,True,True]).drop_duplicates('main').set_index('证券代码')
        good=e.list_date.le(t)&e.delist_date.fillna(99999999).gt(t)&e.due_date.fillna(99999999).gt(t)
        c=e.index[good].intersection(p.columns)
        c=c[(p.iloc[s][c]>0).all()&(v.reindex(columns=c).iloc[s]>0).mean().ge(.9)&v.reindex(columns=c).iloc[i].gt(0)]
        if len(c)<20:continue
        X=p.iloc[s][c].pct_change(fill_method=None).values[1:]
        Y=a[g.index].pct_change(fill_method=None).values[1:]
        def norm(x):
            y=x-np.nanmean(x,axis=0)
            return np.nan_to_num(y)/np.maximum(1e-12,np.sqrt(np.nansum(y*y,axis=0)))
        corr=norm(X).T@norm(Y)
        top=np.argsort(-corr,axis=0)[:20].T
        if '510300.SH' in c:top=np.column_stack([top,np.full(len(g),c.get_loc('510300.SH'))])
        last=ends[min(l+12,len(ends)-1)]
        offsets={m:ends[l+m]-i-1 for m in range(1,13) if l+m<len(ends)}
        dt=str(pd.Timestamp(str(t)).date())
        ef=fee(e,dt).reindex(c).values if '管理费率(支持历史)-'+dt in e else np.full(len(c),np.nan)
        ff=fee(g,dt).values if '管理费率(支持历史)-'+dt in g else np.full(len(g),np.nan)
        exitday=e.loc[c,['due_date','delist_date']].min(axis=1).fillna(99999999).values
        print(dt,len(g),len(c),flush=True)
        yield (dt,g.main.values,g.index.values,c.values,X,Y,top,p.iloc[i+1:last+1][c].values,n.iloc[i+1:last+1][g.index].values,v.reindex(columns=c).iloc[i+1].values,offsets,dates[i+1:last+1],ef,ff,exitday,live.main.nunique())

def fit(x,y):
    # 大惩罚近似满仓，再归一消除浮点误差
    w=nnls(np.vstack([x*100,np.full(x.shape[1],1000.)]),np.r_[y*100,1000.],maxiter=300)[0]
    w[w<1e-6]=0
    return w/w.sum()

def run(pack):
    dt,main,codes,c,X,Y,top,P,N,V,offsets,days,ef,ff,exitday,live=pack
    rows=[];weights=[];drops=[];windows=[]
    dates=pd.to_datetime(days.astype(str))
    for j,code in enumerate(codes):
        mask=np.isfinite(Y[:,j])
        y=Y[mask,j]
        if len(y)<252 or y.std()<1e-9:continue
        ix=np.unique(top[j])
        x=X[mask][:,ix]
        rank=ix[np.argsort(-fit(x,y))]
        y=y[-252:]
        x=X[mask][-252:]
        one=((x*x).sum(0)-2*y@x).argmin()
        fund=N[:,j]
        if not fund[0]>0:continue
        f=fund/fund[0]
        for k in [1,3,5,10,15]:
            h=np.array([one]) if k==1 else rank[:k]
            w=np.ones(1) if k==1 else fit(x[:,h],y)
            h=h[w>0];w=w[w>0]
            if not ((V[h]>0)&(P[0,h]>0)).all():continue
            key=(dt,main[j],code,k)
            weights.extend((*key,c[a],b) for a,b in zip(h,w))
            z=x[:,h]
            r=z@w
            risk=y.std()*np.sqrt(252)
            features=[len(w),w.max(),w@w,risk,np.sqrt(np.mean((r-y)**2)),np.corrcoef(r,y)[0,1],np.prod(1+y)-1,np.std(np.sqrt(((r-y)**2).reshape(4,-1).mean(1)))]
            path=P[:,h]/P[0,h]
            a=path@w
            diff=ff[j]-ef[h]@w
            limit=exitday[h].min()
            for m,end in offsets.items():
                if not (f[end]>0 and (path[end]>0).all() and days[end]<limit):continue
                gap=(a[end]-f[end])*100
                if k==10:windows.append((*key,m,gap,diff*10000*(dates[end]-dates[0]).days/365))
                if m not in (1,3,6,12):continue
                te=vol=fvol=dd=fdd=np.nan
                u=a[:end+1];b=f[:end+1]
                full=(u>0).all() and (b>0).all()
                if full:
                    dr=np.diff(u)/u[:-1];df=np.diff(b)/b[:-1]
                    te,vol,fvol=np.std([dr-df,dr,df],axis=1,ddof=1)*1587.45078664
                    dd,fdd=[100*(1-q/np.maximum.accumulate(q)).max() for q in [u,b]]
                rows.append((*key,m,gap,100*(f[end]-1),te,vol,fvol,dd,fdd,*features))
                if k!=10 or m!=6 or not full or len(w)<2:continue
                # 枚举删除每只成分，按比例分配其余权重
                W=w[:,None]*(1-np.eye(len(w)))
                W/=W.sum(0)
                Q=path[:end+1]@W
                R=np.diff(Q,axis=0)/Q[:-1]
                metrics=np.array([100*(Q[-1]-u[-1]),100*(1-Q/np.maximum.accumulate(Q,axis=0)).max(0)-dd,R.std(0,ddof=1)*1587.45078664-vol,(R-df[:,None]).std(0,ddof=1)*1587.45078664-te]).T
                past=np.prod(1+z,axis=0)-1
                sd=z.std(0)
                low=past.argmin()
                near=np.argmin(np.where(np.arange(len(w))==low,np.inf,abs(w-w[low])))
                for rule,idx in [('random',None),('low',low),('high',past.argmax()),('quiet',sd.argmin()),('loud',sd.argmax()),('near',near),('large',w.argmax()),('small',w.argmin())]:
                    drops.append((*key,rule,low==sd.argmin(),abs(w[low]-w[near]),*(metrics.mean(0) if idx is None else metrics[idx])))
    keys='date main code k '
    for name,data,cols in [('scores',rows,'m gap fund te vol fvol dd fdd count maxw hhi risk rmse corr past stability'),('weights',weights,'etf w'),('drops',drops,'rule same dist ret dd vol te'),('windows',windows,'m gap saving')]:
        pd.DataFrame(data,columns=(keys+cols).split()).to_pickle(CACHE/(name+dt))
    return [dt,live,len(main),len(c),len(rows)]

if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        jobs=[pool.submit(run,p) for p in panels()]
        save(pd.DataFrame([j.result() for j in jobs],columns=['date','live','eligible','etfs','records']),'universe')

