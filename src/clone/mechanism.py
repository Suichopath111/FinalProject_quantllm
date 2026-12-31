"""报告中的仓位与名单对照，固定样本和重新分组分开计算。"""
from common import read, save, OUT, pd

d=read(OUT/'mechanism_panel.csv')
d['cash']=d.scale*(d.fund+d.gap)-d.fund-.15
rows=[]

def compare(name,g,key='rmse',y='net'):
    rank=g.groupby('date')[key].rank(pct=True)
    a=g.assign(win=100*(g[y]>=0),err=g[y].abs(),floor=100*(g[y]>=-5))
    cols=['win','err','floor','scale']
    low=a[rank<=.1].groupby('date')[cols].mean()
    high=a[rank>.9].groupby('date')[cols].mean()
    diff=(high-low).assign(low=low.win,high=high.win,market=g.groupby('date').market.first(),scenario=name)
    rows.append(diff.reset_index())

compare('base',d)
compare('cash',d,y='cash')
compare('rerank',d,'cashrmse','cash')
compare('stock',d[d.kind=='标准股票型基金'])
save(pd.concat(rows),'mechanism_dates')
