"""用回测记录与建仓权重独立核对报告主结论和演示案例。"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
cache = root / "data/clone"
report = (root / "talk/report.md").read_text(encoding="utf-8-sig")


def table(name):
    return pd.read_csv(root / f"results/{name}.csv", encoding="utf-8-sig")


def check(value, expected, places=2):
    assert round(float(value), places) == expected, (value, expected)


def lab(name):
    return json.loads((cache / f"lab/{name}.json").read_text(encoding="utf-8"))


universe = table("universe")
assert len(universe) == universe.date.nunique() == 26
frames = []
for date in universe.date:
    w = pd.read_pickle(cache / ("weights" + date))
    assert w.date.eq(date).all() and w.w.ge(0).all()
    sums = w.groupby(["code", "k"]).w.agg(["size", "sum"]).reset_index()
    assert (sums["size"] <= sums.k).all()
    np.testing.assert_allclose(sums["sum"], 1, atol=1e-9, rtol=0)
    a = pd.read_pickle(cache / ("scores" + date))
    frames.append(a.loc[a.m == 6, ["date", "code", "main", "k", "gap", "rmse", "te"]])

scores = pd.concat(frames, ignore_index=True)
scores["error"] = (scores.gap - .15).abs()
common = scores.pivot(index=["date", "main"], columns="k", values="error").dropna()
assert len(common) == 53719
size = common.groupby(level=0).mean().mean()
np.testing.assert_allclose(size, [7.957, 7.464, 7.360, 7.333, 7.327], atol=.0005)
main = scores[scores.k == 10].copy()
assert len(main) == 54126 and main.te.count() == 48457
daily = main.groupby("date").error.mean()
bench = table("benchmark").set_index("date")
np.testing.assert_allclose(daily, bench.mae.loc[daily.index])
check(daily.mean(), 7.29)
check(bench.broad.mean(), 10.09)
check(100*(1-daily.mean()/bench.broad.mean()), 28, 0)
rank = main.groupby("date").rmse.rank(pct=True)
for mask, target in [(rank <= .1, 67.17), (rank > .9, 32.73)]:
    check(100*main.error[mask].le(5).groupby(main.date[mask]).mean().mean(), target)

panel = table("mechanism_panel")
low = panel[panel.kind.str.contains("权益资产0-30%", regex=False)]
assert len(low) == 3331
full = (low.gap-.15).abs().groupby(low.date).mean().mean()
cash = (low.scale*(low.fund+low.gap)-low.fund-.15).abs().groupby(low.date).mean().mean()
check(full, 7.23)
check(cash, 3.11)
check(100*(1-cash/full), 57, 0)
for value in [28,57]:
    assert f"{value}%" in report.split("## 01")[0]

summary = lab("summary")
np.testing.assert_allclose(summary["fees"]["15"], table("fees").groupby("m").both.mean(), atol=.00051)
assert [np.argmax(summary["fees"][str(b)])+1 for b in [5,15,30,50]] == [1,3,5,8]
np.testing.assert_allclose(summary["bands"]["5"], table("decile").close, atol=.00051)
assert len(summary["risk"]) == 26 and min(summary["risk"]) > 0
samples = lab("samples")
assert len(samples) == 24
lookup = scores.set_index(["date","code","k"])
for key, data in samples.items():
    date, code = key.split("/")
    assert data["dates"][0] > date.replace("-", "")
    assert len(data["hist"]) == 252 and len(data["dates"]) == len(data["fund"])
    assert set(data["plans"]) == {"1","3","5","10","15"}
    for k, plan in data["plans"].items():
        r = np.array(plan["r"])
        scale = np.clip(r @ data["hist"] / (r @ r), 0, 1)
        np.testing.assert_allclose(plan["scale"], scale, atol=1e-5)
        np.testing.assert_allclose(100*(plan["b"][-1]-data["fund"][-1]),
                                   lookup.loc[(date,code,int(k)),"gap"], atol=1.1e-6)
demo = samples["2026-04-30/000215.OF"]
p = demo["plans"]["10"]
check(p["scale"]*100, 18.76)
for scale, expected in [(1,5.72),(p["scale"],2.18)]:
    check(abs(100*(1+scale*(p["b"][-1]-1)-demo["fund"][-1])-.15),expected)
# 交叉核对报告中其余分组、风险和期限结果
groups=table("mechanism_dates").groupby("scenario")
check(groups.get_group("stock").err.mean(),7.33)
check(groups.get_group("rerank").low.mean(),25.95)
old=panel.groupby("date").rmse.rank(pct=True)
new=panel.groupby("date").cashrmse.rank(pct=True)
assert ((old<=.1)&(new<=.1)).sum()==1303
for mask, expected in [(rank<=.1,[4.52,7.56]),(rank>.9,[10.15,18.19])]:
    values=main.loc[mask].groupby("date")[["error","te"]].mean().mean()
    np.testing.assert_allclose(values,expected,atol=.005)
risk=table("risk").groupby("method")[["vol","dd","te"]].mean()
np.testing.assert_allclose(risk.loc[["track","cash"]],[[21.23,15.27,12.49],[19.57,14.13,12.42]],atol=.005)
for method, label in [("track","纯跟踪"),("cash","等风险降仓")]:
    row=' | '.join(f'{value:.2f}%' for value in risk.loc[method])
    assert f'| {label} | {row} |' in report
check(risk.loc["defense","te"]-risk.loc["cash","te"],.58)
f=table("features").query("feature=='rmse' and metric=='close'").iloc[0]
np.testing.assert_allclose([f["diff"],f.lo,f.hi],[23.72,18.66,28.77],atol=.005)
assert f.q<.001
assert len(lab("index"))==54335
assert main.main.nunique()==2888
check(bench.mae.mean()-bench.cashmae.mean(),.30)
check(table("verdict").query("m==6").net.iloc[0],-1)
for year,g in table("fees").groupby("date"):
    peak=g.loc[g.both.idxmax()]
    assert f"| {year[:4]} | {int(peak.n):,} | {int(peak.m)} | {peak.both:.2f}% |" in report
print("26 期权重、两项误差降幅、分组、费用、风险和 120 个案例配置均通过")
