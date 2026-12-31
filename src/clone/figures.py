"""研究图，共用印刷尺寸与刻度规则。"""
from common import ROOT,OUT,read
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
T=ROOT/'talk'
V=T/'vector'
V.mkdir(exist_ok=True)
ink='#142F48';blue='#123968';green='#007865';red='#CA4900';gray='#364E64';grid='#D5DFE6'
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10.5,'text.color':ink,'xtick.color':gray,'ytick.color':gray,'axes.spines.top':False,'axes.spines.bottom':False,'axes.spines.left':False,'axes.spines.right':False,'xtick.major.size':0,'ytick.major.size':0,'pdf.fonttype':42})
def table(k):return read(OUT/(k+'.csv'))

def finish(name):
    fig=plt.gcf()
    fig.savefig(T/(name+'.png'),dpi=320)
    fig.savefig(V/(name+'.pdf'))
    plt.close(fig)
