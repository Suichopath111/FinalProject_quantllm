"""报告增补图统一从冻结样本和演示案例重建。"""
from common import ROOT, np
from figures import plt, table, finish, blue, green, red, gray, grid
from matplotlib import patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
import json
base=ROOT/'data/clone/lab'
def get(k):return json.loads((base/(k+'.json')).read_text(encoding='utf8'))
s=get('summary')
samples=get('samples')
a=samples['2026-04-30/000215.OF']
p=a['plans']['10']
def axes(title,n=1,h=3):
    fig,ax=plt.subplots(1,n,figsize=(8.6,h),layout='constrained',squeeze=False)
    fig.suptitle(title,fontsize=13,weight='bold')
    for v in ax[0]:
        v.grid(axis='y',color=grid)
        v.set_axisbelow(True)
    return ax[0] if n>1 else ax[0,0]
def line(ax,y,c,l):
    style={'全仓 ETF':(red,'--'),'ETF 加现金':(green,'-.')}.get(l,(c,'-'))
    ax.plot(y,color=style[0],ls=style[1],label=l,lw=2 if style[1]=='-' else 1.85)
    ax.legend(fontsize=9,frameon=False)
def grow(r):return np.cumprod(np.r_[1,1+np.array(r)])
def dates(ax):
    ax.set_xticks([0,8,16,25],['2020.01','2022.01','2024.01','2026.04'])
u=table('universe')
fig,ax=plt.subplots(figsize=(8.6,1.35),layout='constrained')
ax.axis('off')
for i,(l,t) in enumerate(zip(['对齐公告','筛选候选','估计权重','收盘建仓','半年检验'],['485 日窗口','相关性前 20 + 宽基','最近 252 日','次一交易日','固定份额'])):
    x=.1+i*.2
    ax.text(x,.63,l,ha='center',color=green,weight='bold',fontsize=13)
    ax.text(x,.28,t,ha='center',color=gray,fontsize=9)
    if i<4:ax.annotate('',xy=(x+.143,.68),xytext=(x+.06,.68),arrowprops=dict(arrowstyle='->',color=gray))
finish('workflow')
x,y=axes('26 期可用资产范围',2)
for ax,col,l,c in [(x,'eligible','候选基金（只）',blue),(y,'etfs','可用 ETF（只）',green)]:
    line(ax,u[col],c,l);dates(ax);ax.set_ylim(bottom=0)
finish('pool')
x,y=axes('广发趋势优选灵活配置混合 A　 /　以建仓为界分别归一',2,3.3)
for ax,f,b,l in [(x,grow(a['hist']),grow(p['r']),'样本内拟合 · 有效日'),(y,a['fund'],p['b'],'样本外持有 · 交易日')]:
    line(ax,f,blue,'目标基金');line(ax,b,green,'全仓 ETF');ax.set_xlabel(l)
finish('path')
ax=axes('建仓时各只 ETF 占股票组合的比例',h=2.6)
w=sorted(p['w'],key=lambda v:v[2])
bars=ax.barh([i[1]+'  '+i[0] for i in w],[100*i[2] for i in w],color=green)
ax.bar_label(bars,fmt='%.2f%%',padding=4);ax.set_xlim(0,85)
finish('holdings')
ax=axes('固定 ETF 内部权重，改变股票投入比例')
for b,c,l in [(a['fund'],blue,'目标基金'),(p['b'],gray,'全仓 ETF'),(1+(np.array(p['b'])-1)*p['scale'],green,'ETF 加现金')]:line(ax,b,c,l)
ax.set_xlabel('建仓后的交易日');ax.set_ylabel('财富指数')
finish('adjusted')
print(a['dates'][0],a['dates'][-1],p['scale'],p['w'],a['fund'][-1],p['b'][-1],flush=True)
m=table('main').query('m==6')
x,y=axes('从建仓前误差到持有期偏差',2,3.7)
hb=x.hexbin(m.rmse*100,m.mae,gridsize=36,bins='log',mincnt=1,cmap='inferno_r')
x.figure.colorbar(hb,ax=x,label='记录数')
x.set_xlabel('历史日误差（百分点）');x.set_ylabel('半年绝对差（百分点）')
m['bin']=np.ceil(m.groupby('date').rmse.rank(pct=True)*10)
q=m.groupby(['date','bin']).mae.quantile([.25,.5,.75]).unstack().groupby(level=1).mean()
y.fill_between(q.index,q[.25],q[.75],color='#c6e7e3',label='25% 至 75% 分位')
y.plot(q.index,q[.5],color=green,label='中位数')
y.legend(frameon=False);y.set_xlabel('历史误差组（低 → 高）');y.set_ylabel('半年绝对差（百分点）')
finish('density')
ax=axes('交易成本和持有期共同影响费用覆盖与收益接近的交集',h=3.75)
f=np.array([s['fees'][str(i)] for i in range(0,51,5)])
im=ax.imshow(f,aspect='auto',cmap=LinearSegmentedColormap.from_list('rate',['#f0f6fa','#9bd5df','#348db3','#164c82','#101f44']),vmin=0,vmax=100)
ax.grid(False);ax.set_xticks(range(12),range(1,13));ax.set_yticks(range(11),range(0,51,5))
for i,row in enumerate(f):
    j=row.argmax()
    ax.add_patch(plt.Rectangle((j-.49,i-.48),.98,.96,facecolor='#ffcf66',edgecolor='#723400',lw=1))
    ax.text(j,i,f'{row[j]:.1f}',ha='center',va='center',fontsize=9,color='#182537',weight='bold')
ax.set_xlabel('持有月数');ax.set_ylabel('相对成本（bp）');ax.figure.colorbar(im,ax=ax,label='占比（%）')
finish('costmap')
ax=axes('保留历史波动最高成分后，年化跟踪误差的降幅')
ax.bar(range(26),s['risk'],color=green);dates(ax);ax.axhline(np.mean(s['risk']),ls='--',color='#882953',lw=2,label='26 期均值',path_effects=[pe.withStroke(linewidth=4,foreground='white')]);ax.legend(frameon=False);ax.set_ylabel('百分点')
finish('contribution')
ax=axes('各年四月末建仓的费用覆盖与接近比例',h=2.8)
for (date,g),c,ls,mk in zip(table('fees').groupby('date'),[blue,red,green,'#883E97'],['-','--','-.',':'],'os^D'):
    ax.plot(g.m,g.both,label=date[:4],color=c,ls=ls,marker=mk,ms=5,mec='white',mew=.6,lw=1.9)
ax.legend(frameon=False,ncols=4,loc='upper right');ax.set_ylim(0,89);ax.set_xlabel('持有月数');ax.set_ylabel('占比（%）')
finish('yearly')
axes3=axes('同一建仓日的三类基金　 /　2026 年 5 月至 10 月',3,2.95)
paths=[x for key,d in samples.items() if key.startswith('2026-04') for x in d['fund']+d['plans']['10']['b']]
for ax,code,label in zip(axes3,['000215','014589','011273'],['低权益灵活配置','标准股票','偏股混合']):
    item=samples['2026-04-30/'+code+'.OF']
    line(ax,item['fund'],blue,'原基金')
    line(ax,item['plans']['10']['b'],green,'全仓 ETF')
    ax.set_title(label+' · '+code,fontsize=10)
    ax.set_xlabel('交易日')
    ax.legend(fontsize=8,frameon=False,loc='upper left',ncols=2)
    ax.set_ylim(min(paths)-.02,max(paths)+.1*(max(paths)-min(paths))+.04)
finish('three')
