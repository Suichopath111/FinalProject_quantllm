from backtest import panels, load
from common import CACHE, OUT, read, save, np, pd
from analyze import hac
def supplement():
    fund=load('fund')
    a=read(OUT/'main.csv',dtype={'main':str})
    a=a[a.m==6].copy()
    a['kind']=a.code.map(fund['投资类型(三级分类)'])
    groups=[]
    for pack in panels():
        dt,main,codes,c,X,Y,top,P,N,V,offsets,days,ef,ff,exitday,live=pack
        g=a[a.date==dt].copy()
        w=pd.read_pickle(CACHE/('weights'+dt))
        w=w[w.k==10].pivot(index='etf',columns='code',values='w').reindex(index=c,columns=g.code).fillna(0).values
        jj=pd.Index(codes).get_indexer(g.code)
        assert min(jj)>=0
        from scipy.sparse import csr_matrix
        R=csr_matrix(w.T)@X.T
        y=Y[:,jj].T
        mask=np.isfinite(y)&(np.cumsum(np.isfinite(y[:,::-1]),axis=1)[:,::-1]<=252)
        g['scale']=np.clip(np.nansum(R*y*mask,axis=1)/np.sum(R*R*mask,axis=1),0,1)
        g['cashmae']=(g.scale*(g.fund+g.gap)-g.fund-.15).abs()
        end=offsets[6]
        b=np.where(c=='510300.SH')[0][0]
        assert V[b]>0
        g['market']=100*(P[end,b]/P[0,b]-1)
        g['cashrmse']=np.sqrt(np.nanmean(np.where(mask,(R*g.scale.values[:,None]-y)**2,np.nan),axis=1))
        g['broad']=(100*(P[end,b]/P[0,b]-1)-g.fund-.15).abs()
        col='申购赎回状态-'+dt
        if col in fund:g['status']=g.code.map(fund[col]).str.split('|').str[0]
        groups.append(g)
    d=pd.concat(groups)
    save(d[['date','code','kind','market','scale','cashrmse','rmse','risk','past','net','gap','fund']],'mechanism_panel')
    save(d.groupby(['date','kind']).agg(n=('code','size'),mae=('mae','mean'),broad=('broad','mean'),cashmae=('cashmae','mean'),scale=('scale','mean')).reset_index(),'asset')
    print(d.groupby(['date','kind'])[['mae','broad','cashmae','scale']].mean().groupby('kind').mean().round(3))
    print(d.status.value_counts())
    print(d.groupby(['date','status'])[['close','win','mae']].mean().groupby('status').mean())
    z=d.groupby('date')[['mae','broad','cashmae']].mean()
    print(z.mean(),hac(z.mae-z.broad,1),hac(z.cashmae-z.mae,1))
    save(d.groupby(['date','status']).agg(n=('code','size'),close=('close','mean'),win=('win','mean'),mae=('mae','mean')).reset_index(),'restricted')
    save(z.reset_index(),'benchmark')
if __name__=='__main__':supplement()
