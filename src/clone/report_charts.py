"""正文用图，全部按建仓日等权汇总。"""
from figures import plt, table, finish, blue, green, grid
import numpy as np

def plot(title, unit):
    fig, ax = plt.subplots(figsize=(8.5,3.45),layout='constrained')
    ax.set_title(title,loc='left',fontweight='bold',pad=16,fontsize=13)
    ax.set_ylabel(unit)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color=grid)
    return ax

def paired(ax,labels,values,names):
    x=np.arange(len(labels))
    for j,(v,label,color) in enumerate(zip(values,names,['#94ABCA',green])):
        bars=ax.bar(x+(j-.5)*.32,v,width=.31,color=color,label=label,edgecolor=blue if j==0 else green,hatch='///' if j==0 else None)
        ax.bar_label(bars,fmt='%.2f',padding=4)
    ax.set_xticks(x,labels)
    ax.set_ylim(0,np.max(values)*1.36)
    ax.legend(ncols=2,frameon=False,loc='upper right')

b=table('benchmark')
s=table('size')
ax=plot('两组配对比较中的半年平均绝对偏差','百分点')
paired(ax,['宽基对照（54,126 条）','单券对照（53,719 条）'],
       [[b.broad.mean(),s['1'].mean()],[b.mae.mean(),s['10'].mean()]],['各自基准','十只上限'])
finish('comparison')
d=table('decile')
ax=plot('按建仓前的日收益拟合误差分组','半年接近率（%）')
bars=ax.bar(range(1,11),d.close,color=['#C44C03']+[blue]*9,width=.68)
ax.bar_label(bars,fmt='%.1f',padding=4)
ax.set_xticks(range(1,11))
ax.set_xlabel('历史误差从低到高（组）')
ax.set_ylim(0,80)
finish('precision')
a=table('asset')
a=a[a.kind.str.startswith('标准灵活配置型基金')].groupby('kind')[['mae','cashmae']].mean().sort_values('cashmae')
assert len(a)==3
ax=plot('灵活配置基金按权益比例分类后的半年平均绝对偏差','百分点')
paired(ax,['0–30%','30–60%','60%以上'],[a.mae,a.cashmae],['全仓 ETF','ETF 加现金'])
finish('allocation')
f=table('fees').groupby('m').mean(numeric_only=True)
ax=plot('基础费差覆盖交易成本且收益接近目标的比例','占比（%）')
ax.plot(f.index,f.both,color=green,marker='o',lw=2.4)
ax.set_xticks(f.index)
ax.set_xlabel('持有月数')
ax.set_ylim(0,70)
ax.text(3,f.both[3]+4,'57.23%',ha='center',color=green)
finish('coverage')
