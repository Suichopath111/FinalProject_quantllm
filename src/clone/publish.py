"""排版独立网页与 A4 文档。"""
from pathlib import Path
T=Path(__file__).resolve().parents[2]/'talk'
from playwright.sync_api import sync_playwright
import markdown,base64,re
from latex2mathml.converter import convert
pages=(T/'report.md').read_text(encoding='utf-8-sig').split('\n---\n')
html="""<!doctype html><html lang=zh-CN><meta charset=utf-8><title>过去跟得上，未来还跟得上吗？</title><style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{background:#e2ebed;margin:0;color:#1b374c;font:15px/1.78 'Microsoft YaHei',sans-serif}section{width:210mm;min-height:295mm;margin:18px auto;background:white;padding:14mm 16mm 17mm;position:relative;break-after:page}section:last-child{break-after:auto;font-size:14px;line-height:1.62}section:nth-of-type(15) ol{font-size:12px;line-height:1.45}header,footer{font-size:12px;color:#08796d;letter-spacing:1px;font-weight:bold}header{border-bottom:2px solid #168c80;padding-bottom:10px;margin-bottom:18px}footer{position:absolute;bottom:9mm;right:16mm}h1{font-size:36px;line-height:1.3;margin:30px 0}h2{font-size:24px;margin:16px 0 8px}h3{color:#08796d;font-size:19px;margin:16px 0 4px}p{margin:9px 0}table{border-collapse:collapse;width:100%;font-size:13px;margin:13px 0;line-height:1.55}th,td{padding:7px;text-align:right;border-bottom:1px solid #cfe0e2}th{background:#173a50;color:white}td:first-child,th:first-child{text-align:left}tbody tr:nth-child(even){background:#f2f7f7}a{color:#066f68}blockquote{margin:18px 0;padding:10px 19px;background:#eaf6f3;border-left:4px solid #138879}img{width:100%;display:block}ol{font-size:13px;padding-left:20px}li{margin:5px 0}@media print{section{margin:0}body{background:white}}section:nth-of-type(16) td,section:nth-of-type(16) th{padding:2px 8px;font-size:12px;line-height:1.5} .math{display:flex;align-items:center;justify-content:center;margin:13px auto;padding:9px 0;background:#f5f8fa;font-size:19px}math{font-family:"Cambria Math",math}p{text-align:justify}section:nth-of-type(16){font-size:14px}section:nth-of-type(9) p{margin:6px 0}section:nth-of-type(8) {font-size:13px;line-height:1.5} section:nth-of-type(8) p{margin:6px 0} section:nth-of-type(8) td{padding:4px} section:nth-of-type(14) img{width:82%;margin:auto}section:first-child blockquote strong{font-size:26px;color:#006658}section:nth-of-type(8) p:last-child{padding:10px;background:#eaf6f3;font-size:15px}section:nth-of-type(9){font-size:14px;line-height:1.6}</style>"""
for i,page in enumerate(pages,1):
    formulas=[]
    def equation(match):
        formulas.append(convert(match.group(1).strip(),display='block'))
        return f'EQUATION{len(formulas)}'
    page=re.sub(r'\$\$(.*?)\$\$',equation,page,flags=re.S)
    body=markdown.markdown(page,extensions=['tables'])
    for j,m in enumerate(formulas,1):
        body=body.replace(f'<p>EQUATION{j}</p>',f'<div class="math">{m}</div>')
    for path in T.glob('*.png'):
        if path.name in body:body=body.replace(path.name,'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode())
    html+=f'<section><header>ETF　 /　基金复制实验　　 ·　　 2020 — 2026</header><article>{body}</article><footer>ETF REPLICATION　　 {i:02d} / {len(pages):02d}</footer></section>'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    tab=browser.new_page()
    tab.set_content(html)
    assert tab.evaluate('Array.from(document.images).filter(x=>x.naturalWidth).length')==14
    assert tab.locator('math').count()==6
    for j in range(12):
        gaps=tab.evaluate('Array.from(document.querySelectorAll("section"),s=>Math.floor(1020-s.querySelector("article").getBoundingClientRect().bottom+s.getBoundingClientRect().top))')
        if min(gaps)>=0:break
        for i,g in enumerate(gaps,1):
            if g<0:tab.add_style_tag(content=f'section:nth-of-type({i}) {{font-size:{14.8-j*.2}px;line-height:{1.74-j*.025}}}')
    print('页尾余量',gaps,flush=True)
    assert min(gaps)>=0
    (T/'report.html').write_text(tab.content(),encoding='utf-8')
    tab.pdf(path=str(T/'report.pdf'),print_background=True,prefer_css_page_size=True)
    browser.close()





