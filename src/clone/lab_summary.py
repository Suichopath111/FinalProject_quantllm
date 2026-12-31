"""汇总两版工作台共用的全样本数据。"""
from lab_data import D, dump
from common import ROOT, pd, np
from analyze import fee_windows
a=pd.read_csv(ROOT/'results/main.csv',encoding='utf8')
a=a[a.m==6].copy()
a['bin']=np.ceil(a.groupby('date').rmse.rank(pct=True)*10)
def metrics(delta):
    return (100*a.net.abs().le(delta)).groupby([a.date,a.bin]).mean().groupby(level=1).mean().round(3).tolist()
w=fee_windows()
assert len(w)==8803*12
def curve(bp):
    both=(w.saving>=bp)&((w.gap-bp/100).abs()<=5)
    return (100*both.groupby([w.date,w.m]).mean().groupby(level=1).mean()).round(3).tolist()
data=dict(bands={i:metrics(i) for i in range(1,16)},fees={i:curve(i) for i in range(0,51,5)},risk=pd.read_csv(ROOT/'results/ablation.csv',encoding='utf8').query("rule=='loud'").te.round(4).tolist())
D.mkdir(exist_ok=True)
(D/'summary.json').write_text(dump(data),encoding='utf8')
print(data['fees'][15])
