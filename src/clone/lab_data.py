"""按日期缓存公告时点数据，离线包只含代表记录。"""
from backtest import panels, load
from common import CACHE, ROOT, np, pd
import json,functools
D=CACHE/'lab'
T=ROOT/'talk'
def dump(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
@functools.lru_cache(2)
def panel(dt):
    return pd.read_pickle(D/dt)
def case(key):
    dt,code=key.split('/')
    X,Y,P,N,dates,codes,c,w,s,names=panel(dt)
    j=codes.get_loc(code)
    ix=np.flatnonzero(np.isfinite(Y[:,j]))[-252:]
    y=Y[ix,j]
    f=N[:,j]/N[0,j]
    def arr(x):return x.round(8).tolist()
    out=dict(hist=arr(y),fund=arr(f),dates=dates,plans={})
    for k,row in s.loc[code].iterrows():
        a=w.loc[(code,k)]
        h=c.get_indexer(a.etf)
        v=a.w.values
        r=X[np.ix_(ix,h)]@v
        b=(P[:,h]/P[0,h])@v
        scale=float(np.clip(r@y/(r@r),0,1))
        assert abs((b[-1]-f[-1])*100-row.gap)<1e-6 and abs(v.sum()-1)<1e-6
        out['plans'][int(k)]=dict(scale=scale,r=arr(r),b=arr(b),w=[[i,names.get(i,i),float(q)] for i,q in zip(a.etf,v)])
    return out
def build():
    D.mkdir(exist_ok=True)
    fund=load('fund')
    e=load('etf')
    names=e['证券名称'].dropna().to_dict() if '证券名称' in e else {}
    index={}
    samples={}
    for dt,_,codes,c,X,Y,_,P,N,_,offsets,days,*rest in panels():
        s=load('scores'+dt).query('m==6').dropna(subset=['te']).set_index(['code','k']).sort_index()
        w=load('weights'+dt).set_index(['code','k']).sort_index()
        end=offsets[6]+1
        pd.to_pickle((X,Y,P[:end],N[:end],[str(i) for i in days[:end]],pd.Index(codes),pd.Index(c),w,s,names),D/dt)
        a=s.reset_index()
        for code,g in a.groupby('code'):
            index[dt+'/'+code]=[str(fund.loc[code,'证券名称']),str(fund.loc[code,'投资类型(三级分类)']),g.k.tolist()]
        if dt.endswith(('04-30','04-28','04-29')) or dt=='2026-01-30':
            q=a[(a.k==10)&(a.groupby('code').k.transform('size')==5)].copy()
            q['kind']=q.code.map(fund['投资类型(三级分类)'])
            for kind in ['标准灵活配置型基金（权益资产0-30%）','标准股票型基金','标准偏股混合型基金']:
                g=q[q.kind==kind].sort_values(['rmse','code'])
                if len(g):
                    key=dt+'/'+g.iloc[(len(g)-1)//2].code
                    samples[key]=case(key)
    assert samples
    (D/'index.json').write_text(dump(index),encoding='utf8')
    (D/'samples.json').write_text(dump(samples),encoding='utf8')
if __name__=='__main__':build()
