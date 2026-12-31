from concurrent.futures import ThreadPoolExecutor
from common import DATA, RAW, CACHE, read, save, panel, batches, bucket, np, pd

def build():
    funds, etfs = [read(DATA / f"ifind/{name}合并.csv", dtype=str).set_index("证券代码")
                  for name in ("基金", "ETF")]
    active = funds[funds["投资类型(三级分类)"].str.contains(
        "偏股混合型基金|灵活配置型基金|^(?:标准|行业主题)股票型基金$", na=False
    ) & funds.index.str.endswith(".OF")].copy()
    active["main"] = active["基金主代码(官方)"].where(
        active["基金主代码(官方)"].str.fullmatch(r"\d{6}", na=False))
    save(active[active.main.isna()].reset_index(), "主代码未确认")
    active = active.dropna(subset=["main"])
    active["bucket"] = active.main.map(bucket)
    etf_info = read(RAW / "etf_basic_.csv.gz").drop_duplicates("ts_code").set_index("ts_code")
    etfs = etfs.join(etf_info[["index_code", "index_name", "list_date", "etf_type"]], how="inner")
    etfs = etfs[etfs["投资类型(二级分类)"].eq("被动指数型股票基金")
                & etfs.etf_type.eq("纯境内") & ~etfs["证券名称"].str.contains("联接", na=False)]
    basic_cols = ["ts_code", "found_date", "due_date", "delist_date"]
    basic = pd.concat([read(RAW / f"fund_basic_{market}.csv.gz", usecols=basic_cols)
                       for market in ("E", "O")]).drop_duplicates("ts_code").set_index("ts_code")
    individual = [RAW / f"fund_basic_{c}.csv.gz"
                  for c in active.index.union(etfs.index).difference(basic.index)]
    def load_basic(path):
        return read(path, usecols=basic_cols) if path.is_file() else None
    with ThreadPoolExecutor(max_workers=12) as pool:
        parts = [v for v in pool.map(load_basic, individual) if v is not None]
        additional = pd.concat(parts, ignore_index=True) if parts else basic.reset_index().iloc[:0]
    basic = pd.concat([basic, additional.drop_duplicates("ts_code").set_index("ts_code")])
    active = active.join(basic[["found_date", "due_date"]])
    etfs = etfs.join(basic[["due_date", "delist_date"]])
    active.to_pickle(CACHE/'fund')
    etfs.to_pickle(CACHE/'etf')
    cal=read(RAW/'trade_cal_SSE_19900101_20261214.csv.gz')
    days=np.sort(cal.loc[cal.is_open.eq(1)&cal.cal_date.between(20180101,20261130),'cal_date'].unique())
    for typ,fields in [('nav',['adj_nav','ann_date']),('daily',['close','vol']),('adj',['adj_factor'])]:
        date='nav_date' if typ=='nav' else 'trade_date'
        z=batches('fund_'+typ,set(active.index if typ=='nav' else etfs.index),set(fields+[date,'ts_code']),date,20180101,20261130)
        if typ=='nav':
            z=z.dropna(subset=['ann_date','adj_nav']).sort_values(['ann_date','source'],kind='stable')
            z[z.duplicated(['ts_code',date],keep=False)].to_pickle(CACHE/'versions')
        print(typ,len(z),flush=True)
        for k in fields:panel(z,date,k,days).to_pickle(CACHE/k)
        del z

if __name__=='__main__':build()
