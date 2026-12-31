from concurrent.futures import ProcessPoolExecutor
from common import CACHE, bucket, np, pd, save
from backtest import panels
from scipy import sparse
import clarabel as cb
def solve(B,f,obj,limit=None):
    n=B.shape[1]
    I=np.eye(n)
    A=[np.ones((1,n)),-I]
    b=[np.ones(1),np.zeros(n)]
    cones=[cb.ZeroConeT(1),cb.NonnegativeConeT(n)]
    def bound(cap,offset):
        A.append(np.vstack([np.zeros(n),-B]))
        b.append(np.r_[cap,-offset])
        cones.append(cb.SecondOrderConeT(len(offset)+1))
    if limit is not None:
        bound(limit,f)
    P=2*B.T@B
    if obj=="跟踪":
        q=-2*B.T@f
    else:q=np.zeros(n)
    settings=cb.DefaultSettings()
    settings.verbose=False
    settings.max_iter=150
    ans=cb.DefaultSolver(sparse.csc_matrix(np.triu(P)),q,sparse.csc_matrix(np.vstack(A)),np.concatenate(b),cones,settings).solve()
    if str(ans.status) in ("PrimalInfeasible","AlmostPrimalInfeasible"):return None
    v=np.asarray(ans.x)
    assert str(ans.status) in ("Solved","AlmostSolved") and min(v)>-2e-6 and abs(sum(v)-1)<2e-6,ans.status
    v=np.maximum(v,0)
    v[v<1e-7]=0
    v/=v.sum()
    if limit is not None: assert np.linalg.norm(B@v-f)<=limit+2e-6
    return v
def compare(pack):
    dt,main,codes,c,X,Y,top,P,N,V,offsets,days,ef,ff,exitday,live=pack
    a=pd.read_pickle(CACHE/('scores'+dt))
    a=a[(a.k==10)&(a.m==6)&a.te.notna()&a.main.map(bucket).ge(80)]
    w=pd.read_pickle(CACHE/('weights'+dt))
    parts={code:g for code,g in w[w.k==10].groupby('code')}
    E={v:i for i,v in enumerate(c)}
    J={v:i for i,v in enumerate(codes)}
    out=[]
    end=offsets[6]
    for code in a.code:
        j=J[code]
        h=[E[k] for k in parts[code].etf]
        z=np.column_stack([X[:,h],Y[:,j]])
        z=z[np.isfinite(z).all(1)][-252:]
        H=np.linalg.qr((z-z.mean(0))*np.sqrt(252/251),mode='r')
        B,f=H[:,:-1],H[:,-1]
        v=solve(B,f,'跟踪')
        cap=np.linalg.norm(B@v-f)*1.1
        u=solve(B,f,'防御',cap)
        assert u is not None
        scale=min(1,np.linalg.norm(B@u)/np.linalg.norm(B@v))
        p=P[:end+1,h]/P[0,h];b=N[:end+1,j]/N[0,j]
        df=np.diff(b)/b[:-1]
        for tag,wealth in [('track',p@v),('defense',p@u),('cash',1+scale*(p@v-1))]:
            dr=np.diff(wealth)/wealth[:-1]
            out.append([dt,code,tag,100*(wealth[-1]-b[-1])-.15,100*max(1-wealth/np.maximum.accumulate(wealth)),*np.std([dr,dr-df],axis=1,ddof=1)*100*np.sqrt(252)])
    pd.DataFrame(out,columns='date code method net dd vol te'.split()).to_pickle(CACHE/('risk'+dt))
    return len(out)

if __name__=='__main__':
    from analyze import stack
    with ProcessPoolExecutor(4) as pool:
        jobs=[pool.submit(compare,p) for p in panels()]
        print(sum(j.result() for j in jobs))
    save(stack('risk').groupby(['date','method']).agg(n=('code','size'),net=('net','mean'),dd=('dd','mean'),vol=('vol','mean'),te=('te','mean')).reset_index(),'risk')

