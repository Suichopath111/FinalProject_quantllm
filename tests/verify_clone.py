"""复核报告引用的冻结样本与效应量。"""
from pathlib import Path
import base64, re, csv, statistics as st
root=Path(__file__).resolve().parents[1]
def read(k):
    with (root/'results'/f'{k}.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
a=read('fees')
assert len(a)==48 and sum(int(x['n']) for x in a if x['m']=='3')==8803
assert all(float(x['strict'])<=float(x['both'])<=min(float(x['cover']),float(x['close'])) for x in a)
assert round(st.mean(float(x['both']) for x in a if x['m']=='3'),2)==57.23
t=read('tests')
assert [int(x['n']) for x in t[:4]]==[46718,53719,48075,48075]
assert all(float(x['holm'])<.05 for x in t[:4])
assert [round(float(x['effect']),3) for x in t[:4]]==[-10.876,-.623,-.514,.361]
assert sum(int(x['n']) for x in read('periods') if x['m']=='6')==54126
assert len(read('mechanism_dates'))==4*26
assert sum(int(x['n']) for x in read('risk') if x['method']=='track')==10175
h=(root/'talk/report.html').read_text(encoding='utf-8')
assert h.count('data:image/png;base64,')==14 and h.count('<section>')==16
assert h.count('<math ')==6
# 防止旧网页或同名旧图片通过仅计数的测试
md=(root/'talk/report.md').read_text(encoding='utf-8-sig')
images=re.findall(r'!\[[^\]]*\]\(([^)]+[.]png)\)',md)
assert len(set(images))==14
for image in images:
    data=base64.b64encode((root/'talk'/image).read_bytes()).decode('ascii')
    assert data in h, image
    assert (root/'talk/vector'/Path(image).with_suffix('.pdf')).is_file()
assert all(x['date'] in h for x in read('universe'))
assert len(re.findall(rb'/Type\s*/Page\b',(root/'talk/report.pdf').read_bytes()))==16
print('配对、费用、机制检验、风险、图表和页数复核通过')


for row in read('verdict'):
    for key in ['close','win','joint','wide']:
        assert f"{float(row[key]):.2f}%" in h
assert round(float(read('verdict')[2]['joint']),2)==23.94
for key,val in [('base',15.78),('cash',2.32),('rerank',24.64)]:
    assert round(st.mean(float(r['win']) for r in read('mechanism_dates') if r['scenario']==key),2)==val
assert all(x in h for x in ('67.17%', '7.29','10.09','57.23%', '3.11'))
print('各期限收益判据及分组差异通过')

assert sum(int(x['n']) for x in read('restricted'))==7539
assert sum(int(x['n']) for x in read('asset'))==54126
assert round(st.mean(float(x['broad']) for x in read('benchmark')),2)==10.09
print('申购状态和基准数据核验通过')
