"""Monthly historical diagnostics. Percent units unless explicitly marked."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
SERIES = {
    "DEXSZUS": ("CHF per USD", "Daily", "Federal Reserve Board, H.10"),
    "DEXUSUK": ("USD per GBP", "Daily", "Federal Reserve Board, H.10"),
    "GBRCPIALLMINMEI": ("UK all-items CPI, 2015=100", "Monthly", "OECD, Main Economic Indicators"),
    "CHECPIALLMINMEI": ("Swiss all-items CPI, 2015=100", "Monthly", "OECD, Main Economic Indicators"),
    "IR3TIB01GBM156N": ("UK 3-month interbank, % p.a.", "Monthly", "OECD, Main Economic Indicators"),
    "IR3TIB01CHM156N": ("Swiss 3-month interbank, % p.a.", "Monthly", "OECD, Main Economic Indicators"),
}

def raw(series):
    table = pd.read_csv(DATA / "raw" / f"{series}.csv", index_col="observation_date",
                        parse_dates=True, na_values=["."])
    assert table.columns.tolist() == [series] and table.index.is_unique
    return table[series].sort_index()

def compile_panel(cutoff):
    a,b,uk,ch,iu,ic = [raw(k) for k in SERIES]
    fx = pd.concat([a,b], axis=1).dropna()
    fx["spot"] = fx.iloc[:,0] * fx.iloc[:,1]
    fx["fix_date"] = fx.index
    end = pd.Timestamp(cutoff).to_period("M").start_time - pd.Timedelta(days=1)
    panel = fx.loc["1998":end].resample("ME").last()
    for s in [uk,ch,iu,ic]:
        panel[s.name] = s.resample("ME").last()
    panel["yield_gap_pp"] = panel[iu.name] - panel[ic.name]
    for s, name in [(uk,"uk"), (ch,"ch")]:
        panel[name+"_inflation_pct"] = 100 * panel[s.name].pct_change(12, fill_method=None)
    panel["inflation_proxy_pp"] = (panel.uk_inflation_pct - panel.ch_inflation_pct).shift(2)
    panel["fisher_gap_pp"] = panel.yield_gap_pp - panel.inflation_proxy_pp
    panel["spot_yoy_pct"] = 100 * panel.spot.pct_change(12, fill_method=None)
    # Two full reference months of separation; historical financing proxies.
    for s, name in [(iu,"uk"),(ic,"ch")]:
        panel[name+"_gross_3m"] = 1 + panel[s.name].shift(2)/400
    panel["cip_forward"] = panel.spot * panel.ch_gross_3m / panel.uk_gross_3m
    panel["uip_origin_pct"] = 100 * (panel.ch_gross_3m / panel.uk_gross_3m - 1)
    panel["uip_due_pct"] = panel.uip_origin_pct.shift(3)
    move = panel.spot / panel.spot.shift(3)
    panel["actual_3m_pct"] = 100 * (move - 1)
    panel["long_gbp_pct"] = 100 * (panel.uk_gross_3m.shift(3)*move - panel.ch_gross_3m.shift(3))
    panel["long_chf_pct"] = 100 * (panel.ch_gross_3m.shift(3)/move - panel.uk_gross_3m.shift(3))
    panel.index.name = "month_end"
    return panel.loc["2000":].copy()

def parity(frame, base):
    b = frame.loc[base]
    ch, uk = "CHECPIALLMINMEI", "GBRCPIALLMINMEI"
    implied = b.spot * (frame[ch]/b[ch]) / (frame[uk]/b[uk])
    implied = implied.where(frame.index >= base)
    return frame.assign(ppp=implied, misalignment_pct=100*(frame.spot/implied-1))

def carry(frame, column):
    # Positions open at Jan/Apr/Jul/Oct fixes; only hold complete trades inside window.
    q = frame.loc[frame.index.month.isin([1,4,7,10]),column].copy()
    if q.empty:
        return q
    q.iloc[0] = np.nan
    valid = q.dropna()
    if valid.empty:
        return valid
    start = q.index[q.index.get_loc(valid.index[0])-1]
    q = q.loc[start:valid.index[-1]]
    # A missing quarter means cash at zero return. Show executed trades separately.
    return 100 * (1 + q.fillna(0)/100).cumprod()

def fit(frame):
    pair = frame[["inflation_proxy_pp","yield_gap_pp"]].dropna()
    if len(pair)<3 or pair.nunique().min()<2:
        return pair,None
    slope, intercept = np.polyfit(pair.iloc[:,0],pair.iloc[:,1],1)
    r = pair.corr().iloc[0,1]
    return pair,(slope,intercept,r,r*r)

def badge(value):
    if value > 2:
        return "GBP Overvalued"
    if value < -2:
        return "GBP Undervalued"
    return "Near Fair Value"

def export(cutoff):
    panel = compile_panel(cutoff)
    panel = parity(panel,panel.dropna(subset=["spot","CHECPIALLMINMEI","GBRCPIALLMINMEI"]).index[0])
    for side in ["gbp","chf"]:
        panel["carry_index_"+side] = carry(panel,"long_"+side+"_pct")
    panel.to_csv(DATA/"monthly.csv",float_format="%.12g")
    sources = []
    for key,(units,freq,provider) in SERIES.items():
        s = raw(key).dropna()
        sources.append([key,units,freq,provider,s.index.min().date(),s.index.max().date(),cutoff,
                        "https://fred.stlouisfed.org/series/"+key])
    pd.DataFrame(sources,columns=["ID","Measure","Frequency","Provider","First raw date",
                 "Last raw date","Retrieved","Source"]).to_csv(DATA/"sources.csv",index=False)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", required=True, help="FRED retrieval date, YYYY-MM-DD")
    export(parser.parse_args().as_of)
