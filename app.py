from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from model import DATA, badge, carry, fit, parity

st.set_page_config(page_title="GBP/CHF · International Finance", layout="wide", page_icon="£")
st.markdown("""<style>
.block-container{max-width:1450px;padding-top:2.4rem}
[data-testid="stMetric"]{background:#112237;border:1px solid #28405a;border-radius:8px;padding:12px 16px}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;color:#e5f5f5}
.stTabs [role=tab]{font-weight:650}.stTabs [role=tablist]{gap:1.6rem}
</style>""",unsafe_allow_html=True)

@st.cache_data
def load():
    return pd.read_csv(DATA/"monthly.csv",index_col="month_end",parse_dates=["month_end"])

def line(frame, series, title, unit, zero=False):
    fig = go.Figure()
    for (key,label),color in zip(series,["#55D9C1","#F4B56B","#91AEFF"]):
        fig.add_scatter(x=frame.index,y=frame[key],name=label,mode="lines",
                        line=dict(color=color,width=2.3),connectgaps=False,
                        hovertemplate="%{y:.3f}<extra>%{fullData.name}</extra>")
    if zero:
        fig.add_hline(y=0,line_dash="dot",line_color="#8092A7")
    show(fig,title,unit)

def show(fig,title,unit,xlabel="Month end"):
    fig.update_layout(title=dict(text=title,font_size=18),height=345,
        paper_bgcolor="#101f31",plot_bgcolor="#101f31",font_color="#d8e4f2",
        margin=dict(t=55,b=10,l=15,r=18),xaxis_title=xlabel,yaxis_title=unit,
        hovermode="x unified" if xlabel=="Month end" else "closest",
        legend=dict(orientation="h",y=-0.28),hoverlabel_bgcolor="#182c43")
    fig.update_xaxes(gridcolor="#21344a")
    fig.update_yaxes(gridcolor="#21344a")
    st.plotly_chart(fig,use_container_width=True,theme=None,config={"displaylogo":False})

def cards(items):
    for col,(name,value) in zip(st.columns(len(items)),items):
        col.metric(name,value)

def month(t):
    return t.strftime("%b %Y")

all_data = load()
sources = pd.read_csv(DATA/"sources.csv")
st.sidebar.header("Research controls")
dates = all_data.index.strftime("%Y-%m").tolist()
first,last = st.sidebar.select_slider("Observation window",options=dates,
    value=(dates[0],dates[-1]))
start,end = [pd.Period(x, freq="M").to_timestamp("M") for x in (first,last)]
bases = all_data.dropna(subset=["spot","GBRCPIALLMINMEI","CHECPIALLMINMEI"]).index
base_month = st.sidebar.selectbox("PPP base month",bases[bases<=end].strftime("%Y-%m").tolist())
base = pd.Period(base_month, freq="M").to_timestamp("M")
d = parity(all_data,base).loc[start:end]
st.sidebar.caption("Dates refer to completed calendar months. Each diagnostic uses its available observations.")
st.sidebar.divider()
st.sidebar.markdown("**Data downloads**")
st.sidebar.download_button("Selected monthly data · CSV",d.drop(columns=["carry_index_gbp","carry_index_chf"]).to_csv(),"selected_months.csv","text/csv")
if (DATA/"dataset.xlsx").exists():
    st.sidebar.download_button("Full dataset · Excel",(DATA/"dataset.xlsx").read_bytes(),"GBPCHF.xlsx")
else:
    st.sidebar.link_button("Full dataset · Excel", "https://sterling-franc-finance-lab.persistentnashi4.chatgpt.site/dataset.xlsx")
st.sidebar.download_button("Source mapping · CSV",(DATA/"sources.csv").read_bytes(),"sources.csv")
st.caption("INTERNATIONAL FINANCE   /   STERLING & SWISS FRANC")
st.title("GBP/CHF research dashboard")
st.write("Swiss francs per British pound · Monthly observations")
spot = d.spot.dropna()
if not spot.empty:
    st.caption(f"Latest selected fix   {d.loc[spot.index[-1],'fix_date']}   ·   CHF {spot.iloc[-1]:.4f} per £1")
t1,t2,t3 = st.tabs(["PPP & currency misalignment","Interest parity & carry","International Fisher effect"])
with t1:
    p = d.dropna(subset=["misalignment_pct"])
    if p.empty:
        st.info("Choose a window that includes a month with both CPI indexes and a spot fix, on or after the base month.")
    else:
        v = p.iloc[-1]
        status = badge(v.misalignment_pct)
        color = {"GBP Overvalued":"orange","GBP Undervalued":"blue","Near Fair Value":"green"}[status]
        st.markdown(f":{color}-badge[{status}]   **{month(p.index[-1])}**")
        cards([("Actual · CHF/GBP",f"{v.spot:.4f}"),("PPP implied · CHF/GBP",f"{v.ppp:.4f}"),
               ("Misalignment",f"{v.misalignment_pct:+.2f}%")])
        st.write(f"With {month(base)} as the anchor, sterling traded {abs(v.misalignment_pct):.1f}% "
                 f"{'above' if v.misalignment_pct>=0 else 'below'} its relative-PPP benchmark in {month(p.index[-1])}.")
    line(d,[("spot","Actual fix"),("ppp","PPP implied")],"Spot and purchasing-power benchmark","CHF per GBP")
    line(d,[("misalignment_pct","Misalignment")],"Deviation from relative PPP","Percent",True)
    st.caption("The ±2% fair-value band is a display convention. Changing the anchor changes the estimated valuation.")
with t2:
    side = st.radio("Trade direction",["Borrow CHF · invest GBP","Borrow GBP · invest CHF"],horizontal=True)
    col = "long_gbp_pct" if side.startswith("Borrow CHF") else "long_chf_pct"
    idx = carry(d,col)
    if len(idx)>1:
        trades = d.loc[idx.index[1:],col].dropna()
        cards([("Ending index",f"{idx.iloc[-1]:.2f}"),("Cumulative P&L",f"{idx.iloc[-1]-100:+.2f}%"),
               ("Profitable trades",f"{(trades>0).mean():.1%}"),("Completed trades",str(len(trades)))])
        st.write(f"From {month(idx.index[0])} to {month(idx.index[-1])}, the strategy "
                 f"{'gained' if idx.iloc[-1]>=100 else 'lost'} {abs(idx.iloc[-1]-100):.2f}% in its funding currency. "
                 f"The weakest quarter returned {trades.min():+.2f}%.")
        line(idx.to_frame("index"),[("index","Carry index")],"Uncovered carry performance","Index · start = 100")
        ledger = d.loc[idx.index[1:],[col]].dropna().join(idx.rename("index"))
        st.download_button("Download selected trades",ledger.to_csv(),"carry_trades.csv")
    else:
        st.info("The selected window contains no complete three-month trade with both funding rates.")
    line(d,[("yield_gap_pp","UK − Swiss yield (pp)"),("spot_yoy_pct","GBP appreciation (%)")],
         "Yield spread and trailing annual spot change","Percentage points / percent",True)
    line(d,[("spot","Spot at origin"),("cip_forward","Model 3-month forward")],
         "Theoretical covered-parity forward","CHF per GBP")
    st.caption("The forward uses lagged three-month financing proxies. Testing covered parity requires observed market forwards.")
    line(d,[("uip_due_pct","UIP forecast made 3 months earlier"),("actual_3m_pct","Realized spot change")],
         "Uncovered parity at forecast maturity","Three-month change (%)",True)
    errors = (d.actual_3m_pct-d.uip_due_pct).dropna()
    if len(errors):
        st.write(f"Across {len(errors)} monthly maturities, the average absolute UIP forecast error was "
                 f"{errors.abs().mean():.2f} percentage points. Adjacent forecasts overlap. The carry index rolls quarterly.")
with t3:
    st.caption("Expected inflation proxy · trailing 12-month CPI inflation observed two reference months earlier")
    pair,stats = fit(d)
    if stats:
        slope,intercept,r,r2 = stats
        last = pair.index[-1]
        cards([("Correlation",f"{r:.3f}"),("OLS slope",f"{slope:.3f}"),("R²",f"{r2:.3f}"),
               (f"Gap · {month(last)}",f"{d.loc[last,'fisher_gap_pp']:+.2f} pp")])
        st.write(f"Across {len(pair)} months, a one-point wider inflation differential accompanied a "
                 f"{slope:+.2f}-point change in the fitted nominal spread. The one-for-one benchmark predicts +1.00. "
                 f"The fitted line explains {r2:.1%} of variation in the spread.")
        if slope <= 0:
            st.write("The fitted relationship runs opposite to the Fisher benchmark in this window.")
        else:
            st.write(f"The fitted relationship has the predicted sign. Its slope differs from one by "
                     f"{abs(1-slope):.2f}, and its intercept is {intercept:+.2f} percentage points.")
        f = go.Figure()
        x,y = pair.iloc[:,0],pair.iloc[:,1]
        edge = np.array([min(x.min(),y.min()),max(x.max(),y.max())])
        f.add_scatter(x=x,y=y,mode="markers",marker=dict(color="#55D9C1",opacity=.55,size=7),name="Monthly pairs",
                      text=pair.index.strftime("%b %Y"),hovertemplate="%{text}<br>Inflation %{x:.2f} pp<br>Yield %{y:.2f} pp<extra></extra>")
        f.add_scatter(x=edge,y=edge,mode="lines",name="Equilibrium",line=dict(dash="dot",color="#adbfd2"))
        domain=np.array([x.min(),x.max()])
        f.add_scatter(x=domain,y=intercept+slope*domain,name="OLS fit",mode="lines",line_color="#F4B56B")
        f.update_yaxes(scaleanchor="x",scaleratio=1)
        show(f,"Nominal spread against inflation expectations proxy","UK − Swiss nominal yield (pp)","UK − Swiss inflation proxy (pp)")
    else:
        st.info("Regression requires at least three complete months and variation in both differentials.")
    line(d,[("yield_gap_pp","Nominal yield differential"),("inflation_proxy_pp","Inflation expectations proxy")],
         "Nominal yields and inflation differentials","UK minus Switzerland (pp)",True)
    st.caption("The 45° benchmark assumes equal expected real rates. Historical CPI, maturity differences and serial correlation limit inference.")
with st.expander("FRED sources and observation coverage"):
    st.dataframe(sources,hide_index=True,use_container_width=True,column_config={"Source":st.column_config.LinkColumn("FRED series")})
    st.write("Federal Reserve Board H.10 and OECD Main Economic Indicators, retrieved via the Federal Reserve Bank of St. Louis.")
