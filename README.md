# 过去跟得上，未来还跟得上吗？

[汇报 PDF](talk/report.pdf) · [独立网页](talk/report.html) · [正文源稿](talk/report.md) · [多时期设计](docs/ETF替代研究方案_多时期重设计.md)

[离线复制实验室](talk/lab.html) · [本机服务入口](src/clone/lab.py) · [演示步骤](#一分钟演示)

按目标基金选券后，半年平均绝对偏差从宽基对照的 10.09 点降到 7.29 点。历史拟合最好一成的半年接近率为 67.17%。低权益灵活配置基金匹配仓位后，平均绝对偏差从 7.23 点降到 3.11 点。收益接近按上下 5 个百分点计算，和能否跑赢是两个问题。

![仓位实验截图](talk/demo.png)

## 一分钟演示

1. 下载并双击 talk/lab.html，打开「仓位实验」。离线包只需这个文件。默认案例为 000215，决策日为 2026 年 4 月 30 日。
2. 保持十只上限，关闭再开启现金选项。两只 ETF 的内部权重相同，建仓现金比例从 0 变为 81.24%。观察费后绝对差从约 5.72 点缩至 2.18 点。图中路径未扣外部费用，数值栏扣 15 bp。
3. 在「基金复制」切换数量上限，查看持仓和历史拟合。历史曲线只说明窗口内拟合，持有期从次一交易日收盘单独起算。
4. 在「历史筛选」改变容忍度，再到「费用与风险」改变交易成本。这两页是全样本分组和四个费率截面的结果，独立于单只基金。

## 两种运行方式

- 离线版含 24 条案例。每年四月末和 2026 年一月末，在低权益灵活配置、标准股票、标准偏股混合中，取五档均有完整路径且十只上限历史 RMSE 居中的记录。选例不用未来收益排名。
- 完整版在项目根目录运行 python src/clone/lab.py --serve，浏览器打开 http://127.0.0.1:8726/ 。按 Ctrl+C 停止。需本地 data/clone/lab 和项目 Python 依赖。服务仅监听本机。索引含至少一个档位有完整路径的 54,335 条基金日期记录，主报告十只上限完整路径有 48,457 条。只显示当前可用档位，搜索使用代表份额代码或名称。
- 数据不随 Git 分发。从完整回测缓存重建执行 `python run.py --from-stage analyze`。仅重打离线包执行 `python src/clone/lab.py`。`python tests/verify_lab.py` 使用本机临时端口对照两版输出，另加 --screenshot 可更新截图。

## 复现

独立重算使用 Windows、Python 3.11.13。建议在独立环境运行 `python -m pip install -r requirements-tested.txt` 安装本次验证使用的直接依赖版本。requirements.txt 列出兼容范围。排版和浏览器测试需要 Microsoft Edge。数据来自本地 iFinD 与 Tushare 归档，未随 Git 分发。可用 ETF_SOURCE_ROOT 指向含 data/raw/tushare、data/processed/ifind 的原始项目根目录，输出仍留在当前项目内。

| 命令 | 执行范围 |
|---|---|
| python run.py all | 从原始归档开始，依次完成下列阶段及核验 |
| python run.py prepare | 生成行情与基金主表缓存 |
| python run.py backtest | 生成 26 期权重、收益、成分删除和费用记录 |
| python run.py analyze | 从回测缓存汇总基准、股票仓位、风险和分组结果 |
| python run.py lab | 重建分日查询缓存、全样本统计及离线包 |
| python run.py figures | 仅从结果表和实验室缓存重绘 14 张图 |
| python run.py report | 仅从 talk/report.md 和现有图表生成 HTML、PDF |
| python run.py test | 核验冻结样本、报告、成本曲线与 24 个演示案例 |
| python run.py serve | 启动本地完整版 |

单阶段命令要求前序产物已存在。连续执行请用 `python run.py --from-stage 阶段名`。例如改动图形后用 `python run.py --from-stage figures`。报告正文为人工编写，变更样本或参数后应重新核对并更新数字，不应绕过断言。

## 目录

正式代码位于 src/clone。results 保存计算结果，data/clone 保存本项目生成的缓存，只应加载可信缓存。talk 保存报告、实验室与图表，矢量版在 talk/vector。历史材料保存在 archive，正式项目不引用。旧版依赖清单独立保留。

收益和风险用百分点，费用用基点。先在建仓日内按基金等权，再跨建仓日等权。半年十只上限主样本和五档共同样本单独统计。