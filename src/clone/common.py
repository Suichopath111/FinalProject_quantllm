"""数据工具。"""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(os.environ.get("ETF_SOURCE_ROOT", ROOT))
RAW = SOURCE / "data/raw/tushare"
DATA = SOURCE / "data/processed"
OUT=ROOT/"results"
CACHE=ROOT/"data/clone"
def read(path, **kwargs):
    return pd.read_csv(path, encoding="utf-8-sig", **kwargs)


def save(frame, name):
    frame.to_csv(OUT / (name + ".csv"), index=False, encoding="utf-8-sig")


def batches(prefix, codes, cols, date, minimum, maximum=20251231):
    def match(path):
        names = path.name.removeprefix(prefix + "_").removesuffix(".csv.gz")
        if re.fullmatch(r"[\d.,A-Z]+", names) and "." in names:
            return bool(codes.intersection(names.split(",")))
        return True

    def load(path):
        part = read(path, usecols=lambda c: c in cols)
        part = part[part.ts_code.isin(codes) & part[date].between(minimum, maximum)]
        if len(part):
            if prefix in {"fund_nav", "fund_portfolio"}:
                part["source"] = path.name
            return part
        return None

    paths = [p for p in sorted(RAW.glob(prefix + "_*.csv.gz")) if match(p)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        return pd.concat(pool.map(load, paths), ignore_index=True)


def bucket(code):
    return int(hashlib.sha256(code.encode("utf-8")).hexdigest(), 16) % 100


def panel(frame, date, value, days):
    return frame.drop_duplicates([date, "ts_code"], keep="last").pivot(
        index=date, columns="ts_code", values=value
    ).reindex(days)


def fee_schedule(frame, t):
    cols = [f"{name}费率(支持历史)-{t}" for name in ("管理", "托管", "销售服务")]
    rates = frame[cols].apply(lambda s: pd.to_numeric(s.str.strip().str.rstrip("%"), errors="coerce") / 100)
    rates.columns = ["management", "custody", "sales"]
    rates["floating"] = frame["是否收取浮动管理费"].str.strip().isin(["是", "有"])
    rates["base"] = rates[["management", "custody"]].sum(axis=1, min_count=2).mask(rates.floating)
    rates["full"] = rates.base + rates.sales
    return rates


def fee(frame, t):
    return fee_schedule(frame, t).base


