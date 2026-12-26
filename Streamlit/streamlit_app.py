"""Public Zippto Night Owl dashboard. It loads aggregate data only."""
from pathlib import Path
import json
import altair as alt
import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
REPO = "https://github.com/gsuhas2005-hub/zippto-night-owl-analytics"
PREFIX = "₹"
BLUE, PURPLE, GOLD, RED = "#277BD8", "#7651D0", "#E7B63B", "#D04451"
BAND_COLORS = alt.Scale(domain=["Day", "Night"], range=[BLUE, PURPLE])
EXP_COLORS = alt.Scale(domain=["Control","Free delivery"], range=[BLUE, PURPLE])

st.set_page_config(page_title="Zippto Night Owl | CFO Dashboard", page_icon="🌙", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 1.25rem; padding-bottom: 2rem; max-width: 1450px;}
.zippto-hero {border: 1px solid #5845a7; background: linear-gradient(115deg,#101633 0%,#21194f 60%,#39216a 100%); 
  border-radius: 15px; padding: 22px 28px; color: #ffffff; margin-bottom: 1.1rem;}
.zippto-hero .brand {color: #ffcf42; font-size: .8rem; font-weight: 700; letter-spacing: .12em;}
.zippto-hero .headline {font-size: clamp(1.6rem,3.2vw,2.45rem); font-weight: 750; line-height: 1.18; margin: 6px 0 7px;}
.zippto-hero .sub {font-size: .94rem; color: #ddd8f8;}
[data-testid="stMetric"] {border: 1px solid rgba(132,115,195,.38); border-radius: 10px;
 padding: .8rem 1rem; min-height: 90px;}
[data-testid="stMetricValue"] {font-weight: 735; font-variant-numeric: tabular-nums;}
[data-testid="stMetricLabel"] {font-weight: 600;}
div[data-testid="stTabs"] button {font-weight: 600;}
</style>
<div class="zippto-hero">
  <div class="brand">ZIP PTO &nbsp; / &nbsp; NIGHT OWL</div>
  <div class="headline">CFO decision dashboard</div>
  <div class="sub">Late-night delivery performance &nbsp;·&nbsp; Four cities &nbsp;·&nbsp; Suhas Gaikwad</div>
</div>
""".replace("ZIP PTO","ZIPPTO"), unsafe_allow_html=True)

@st.cache_data
def load():
    return json.loads((HERE/"aggregates.json").read_text(encoding="utf-8"))

D = load()
meta = D["meta"]
segments = pd.DataFrame(D["segments"])
weekly = pd.DataFrame(D["weekly_orders"])
weekly["week_start"] = pd.to_datetime(weekly.week_start)
experiment = pd.DataFrame(D["experiment"])
exp_week = pd.DataFrame(D["experiment_weekly"])
exp_week["week_start"] = pd.to_datetime(exp_week.week_start)
forecast = pd.DataFrame(D["forecast"])
forecast["week_start"] = pd.to_datetime(forecast.week_start)
a = D["audit"]
r = D["repeat"]
exp_names = {"control":"Control","free_delivery":"Free delivery"}
experiment["Group"] = experiment.experiment_group.map(exp_names)
exp_week["Group"] = exp_week.experiment_group.map(exp_names)
cities = sorted(segments.city.unique())

def rupees(value, digits=2):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.{digits}f}"

def crore(value):
    return f"{'−' if value < 0 else ''}₹{abs(value)/1e7:,.2f} Cr"

def ratio(num, den):
    return num / den if den else 0

def totals(frame):
    s = frame.select_dtypes("number").sum()
    o = float(s.delivered_orders)
    return {
        "orders": int(o), "gross": float(s.delivered_gmv), "refunds":float(s.refunded_gmv),
        "net":float(s.delivered_gmv - s.refunded_gmv), "aov":ratio(s.delivered_gmv,o),
        "sla":ratio(s.on_time_orders,s.sla_eligible), "refund_rate":ratio(s.refunded_gmv,s.delivered_gmv),
        "contribution":float(s.contribution), "contribution_per_order":ratio(s.contribution,o),
        "fixed":float(s.fixed_store_cost), "rider":float(s.rider_cost),
        "packaging":float(s.packaging_cost), "revenue":float(s.modeled_revenue)
    }

def grouped(frame, field):
    rows = []
    for name, sub in frame.groupby(field, sort=True):
        rows.append({field:name, **totals(sub)})
    return pd.DataFrame(rows)

def bar_pair(table, key, xlabel, value_format, suffix="", prefix=""):
    chart_data = table[["band",key]].copy()
    chart_data["Label"] = chart_data[key].map(lambda x:f"{'−' if x < 0 else ''}{prefix}{abs(x):{value_format}}{suffix}")
    bars = alt.Chart(chart_data).mark_bar(size=46, cornerRadiusEnd=4).encode(
        x=alt.X("band:N", title=None, sort=["Day","Night"], axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{key}:Q", title=xlabel, scale=alt.Scale(zero=True)),
        color=alt.Color("band:N", scale=BAND_COLORS, legend=None),
        tooltip=[alt.Tooltip("band:N",title="Period"),alt.Tooltip("Label:N",title=xlabel)])
    return bars.properties(height=210)

def show_chart(chart):
    st.altair_chart(chart, width="stretch")

st.caption("Post-launch window: 28 Sep – 23 Nov 2026 (IST). Weekly charts show complete weeks only. All public visualizations use pre-aggregated, non-row-level results.")
all_t = totals(segments)
night_t = totals(segments.loc[segments.band.eq("Night")])
control = experiment.loc[experiment.Group.eq("Control")].iloc[0]
free = experiment.loc[experiment.Group.eq("Free delivery")].iloc[0]
lift = free.orders_per_user / control.orders_per_user - 1

overview, exptab, outtab = st.tabs(["Operating performance", "Free-delivery experiment", "Forecast & data quality"])

with overview:
    st.subheader("Explore operating performance")
    c1,c2,c3=st.columns([1.15,1.15,2])
    city=c1.selectbox("City",["All cities",*cities],key="city")
    band=c2.selectbox("Order period",["All hours","Day","Night"],key="band")
    c3.caption("City and period filter the KPI cards and weekly order chart. Day/night comparisons always show both periods for the chosen city; city rankings compare all cities for the chosen period.")
    by_city=segments if city=="All cities" else segments.loc[segments.city.eq(city)]
    filtered=by_city if band=="All hours" else by_city.loc[by_city.band.eq(band)]
    t=totals(filtered)
    m1,m2,m3,m4=st.columns(4)
    m1.metric("Delivered orders", f"{t['orders']:,}")
    m2.metric("Refund-adjusted GMV",crore(t["net"]))
    m3.metric("Average order value",rupees(t["aov"]))
    m4.metric("Modeled contribution/order",rupees(t["contribution_per_order"]))
    m5,m6,m7,m8=st.columns(4)
    m5.metric("On-time delivery",f"{t['sla']:.2%}")
    m6.metric("Refund-GMV rate",f"{t['refund_rate']:.2%}")
    m7.metric("Total contribution",rupees(t["contribution"]/1e5)+" L")
    m8.metric("Fixed night-store cost",f"₹{t['fixed']/1e5:,.2f} L")
    st.caption("Contribution = 22% × (delivered GMV − discounts) + delivery fees − hourly rider cost − packaging − modeled fixed night-store expense. Refund GMV is reported separately; contribution is not full corporate profit.")

    rank = segments if band=="All hours" else segments.loc[segments.band.eq(band)]
    rank_df=grouped(rank,"city")
    rank_df["GMV crore"] = rank_df.net / 1e7
    rank_df["Net GMV"] = rank_df.net.map(crore)
    rank_df["Selected"] = rank_df.city.eq(city)
    wk = weekly
    if city!="All cities": wk=wk.loc[wk.city.eq(city)]
    if band!="All hours": wk=wk.loc[wk.band.eq(band)]
    wk=wk.groupby(["week_start","band"],as_index=False).delivered_orders.sum()
    left,right=st.columns(2,gap="large")
    with left:
        st.markdown("#### Net GMV by city")
        st.caption(f"{band} · all four cities; net of negative refund rows")
        chart=alt.Chart(rank_df).mark_bar(cornerRadiusEnd=5,size=28).encode(
            y=alt.Y("city:N",sort="-x",title=None),
            x=alt.X("GMV crore:Q",title="Net GMV (₹ crore)",scale=alt.Scale(zero=True)),
            color=alt.condition(alt.datum.Selected,alt.value(GOLD),alt.value(PURPLE)),
            tooltip=[alt.Tooltip("city:N",title="City"),alt.Tooltip("Net GMV:N"),alt.Tooltip("orders:Q",title="Delivered orders",format=",")])
        show_chart(chart.properties(height=245))
    with right:
        st.markdown("#### Weekly delivered orders")
        st.caption(f"{city} · {band} · complete weeks")
        chart=alt.Chart(wk).mark_line(point=True,strokeWidth=3).encode(
            x=alt.X("week_start:T",title="Week of",axis=alt.Axis(format="%d %b",labelAngle=-30)),
            y=alt.Y("delivered_orders:Q",title="Delivered orders",scale=alt.Scale(zero=True)),
            color=alt.Color("band:N",title="Period",scale=BAND_COLORS),
            tooltip=[alt.Tooltip("week_start:T",title="Week",format="%d %b %Y"),alt.Tooltip("band:N",title="Period"),alt.Tooltip("delivered_orders:Q",title="Orders",format=",")])
        show_chart(chart.properties(height=245))

    st.markdown("### Day vs night · "+city)
    cmp=grouped(by_city,"band")
    cmp["sla_pct"]=100*cmp.sla
    cmp["refund_pct"]=100*cmp.refund_rate
    panels=st.columns(4,gap="medium")
    for widget,title,key,ylabel,fmt,suffix,prefix in [
        (panels[0],"Order value","aov","AOV (₹)",",.2f","","₹"),
        (panels[1],"On-time delivery","sla_pct","On time (%)",".2f","%",""),
        (panels[2],"Refund rate","refund_pct","Refund GMV (%)",".2f","%",""),
        (panels[3],"Contribution","contribution_per_order","Per order (₹)",",.2f","","₹")]:
        with widget:
            st.markdown("**"+title+"**")
            show_chart(bar_pair(cmp,key,ylabel,fmt,suffix,prefix))
            v=cmp.set_index("band")[key]
            def f(x): return f"{'−' if x<0 else ''}{prefix}{abs(x):{fmt}}{suffix}"
            st.caption(f"Day {f(v['Day'])} · Night {f(v['Night'])}")

    st.markdown("### Retention and night economics · all cities")
    city_n=grouped(segments.loc[segments.band.eq("Night")],"city").sort_values("contribution_per_order")
    city_n["Contribution"]=city_n.contribution_per_order.map(rupees)
    lcol,rcol=st.columns([1,2],gap="large")
    with lcol:
        st.metric("Night order share",f"{ratio(night_t['orders'],all_t['orders']):.2%}")
        st.metric("Night repeat rate",f"{r['repeat_rate']:.2%}")
        st.caption(f"{r['repeat_night_customers']:,} of {r['night_customers']:,} unique night customers placed ≥2 delivered night orders. Global unique-customer metric, unaffected by city/period filters.")
    with rcol:
        st.markdown("**Night contribution by city (₹ per delivered order)**")
        chart=alt.Chart(city_n).mark_bar(cornerRadiusEnd=4,size=27).encode(
            y=alt.Y("city:N",sort=alt.SortField("contribution_per_order",order="ascending"),title=None),
            x=alt.X("contribution_per_order:Q",title="Contribution per order (₹)",scale=alt.Scale(zero=True)),
            color=alt.condition(alt.datum.contribution_per_order<0,alt.value(RED),alt.value(BLUE)),
            tooltip=[alt.Tooltip("city:N",title="City"),alt.Tooltip("Contribution:N"),alt.Tooltip("orders:Q",title="Night orders",format=",")])
        show_chart(chart.properties(height=205))
    st.info("CFO recommendation: strong repeat demand and on-time performance do not offset loss-making night contribution. Prioritize store utilization and rider economics in Hyderabad and Gurugram before expansion.")
    with st.expander("View exact filtered aggregate figures"):
        st.dataframe(filtered[["city","band","delivered_orders","delivered_gmv","refunded_gmv","on_time_orders","sla_eligible","fixed_store_cost","contribution"]],hide_index=True,width="stretch")

with exptab:
    st.subheader("Free-delivery experiment")
    st.caption("All assigned users, including users with zero delivered night orders. Metrics are global and independent of the operating filters.")
    e1,e2,e3,e4=st.columns(4)
    e1.metric("Control orders/user",f"{control.orders_per_user:.4f}")
    e2.metric("Free delivery orders/user",f"{free.orders_per_user:.4f}")
    e3.metric("Relative frequency lift",f"+{lift:.2%}")
    e4.metric("Assigned users",f"{int(experiment.assigned_users.sum()):,}")
    a1,a2=st.columns([1,1.7],gap="large")
    with a1:
        st.markdown("#### Orders per assigned user")
        chart=alt.Chart(experiment).mark_bar(size=65,cornerRadiusEnd=5).encode(
            x=alt.X("Group:N",title=None,sort=["Control","Free delivery"],axis=alt.Axis(labelAngle=0)),
            y=alt.Y("orders_per_user:Q",title="Orders per assigned user",scale=alt.Scale(zero=True)),
            color=alt.Color("Group:N",scale=EXP_COLORS,legend=None),
            tooltip=[alt.Tooltip("Group:N"),alt.Tooltip("assigned_users:Q",title="Assigned users",format=","),
                     alt.Tooltip("night_orders:Q",title="Night orders",format=","),alt.Tooltip("orders_per_user:Q",title="Orders/user",format=".4f")])
        show_chart(chart.properties(height=280))
    with a2:
        st.markdown("#### Weekly order frequency")
        chart=alt.Chart(exp_week).mark_line(point=True,strokeWidth=3).encode(
            x=alt.X("week_start:T",title="Week of",axis=alt.Axis(format="%d %b",labelAngle=-25)),
            y=alt.Y("orders_per_user:Q",title="Night orders / assigned user",scale=alt.Scale(zero=True)),
            color=alt.Color("Group:N",scale=EXP_COLORS,title=None),
            tooltip=[alt.Tooltip("week_start:T",title="Week",format="%d %b"),alt.Tooltip("Group:N"),alt.Tooltip("orders_per_user:Q",title="Orders/user",format=".4f")])
        show_chart(chart.properties(height=280))
    wp=exp_week.pivot(index="week_start",columns="Group",values="orders_per_user").reset_index()
    wp["lift_pct"]=(wp["Free delivery"]/wp["Control"]-1)*100
    st.markdown("#### Weekly relative lift (%)")
    # Use formatted week labels for an ordinal axis, avoiding day/time clutter.
    wp["Week"]=wp.week_start.dt.strftime("%d %b")
    chart=alt.Chart(wp).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Week:N",title="Week of",sort=wp.Week.tolist(),axis=alt.Axis(labelAngle=0)),
        y=alt.Y("lift_pct:Q",title="Relative lift (%)",scale=alt.Scale(zero=True)),
        color=alt.condition(alt.datum.lift_pct<0,alt.value(RED),alt.value(PURPLE)),
        tooltip=[alt.Tooltip("Week:N"),alt.Tooltip("lift_pct:Q",title="Lift (%)",format=".2f")])
    show_chart(chart.properties(height=220))
    stats=D["experiment_stats"]
    st.markdown(f"**Statistical evidence:** Welch's t-test p ≈ {stats['p_value']:.2e}; 95% confidence interval for the absolute difference: {stats['ci_low']:.4f} to {stats['ci_high']:.4f} orders per assigned user.")
    st.info(f"Observed weekly lift fell from {wp.lift_pct.iloc[0]:.2f}% to {wp.lift_pct.iloc[-1]:.2f}%. More orders do not establish promotional profitability; measure incremental contribution before continuing free delivery.")
    st.dataframe(experiment[["Group","assigned_users","night_orders","orders_per_user"]].rename(columns={"assigned_users":"Assigned users","night_orders":"Night orders","orders_per_user":"Orders per assigned user"}),hide_index=True,width="stretch")

with outtab:
    st.subheader("Night-order demand forecast")
    st.caption("Historical three-week-average baseline; forecast is not observed demand. No validated prediction interval.")
    h=weekly.loc[weekly.band.eq("Night")].groupby("week_start",as_index=False).delivered_orders.sum().rename(columns={"delivered_orders":"Orders"})
    h["Series"]="Actual"
    f=forecast.rename(columns={"forecast_night_orders":"Orders"}).copy(); f["Series"]="Forecast"
    both=pd.concat([h[["week_start","Orders","Series"]],f[["week_start","Orders","Series"]]],ignore_index=True)
    fa,fb=st.columns(2)
    fa.metric("Forecast per week",f"{int(f.Orders.iloc[0]):,}")
    fb.metric("Four-week forecast",f"{int(f.Orders.sum()):,}")
    chart=alt.Chart(both).mark_line(point=True,strokeWidth=3).encode(
        x=alt.X("week_start:T",title="Week of",axis=alt.Axis(format="%d %b",labelAngle=-25)),
        y=alt.Y("Orders:Q",title="Night orders",scale=alt.Scale(zero=True)),
        color=alt.Color("Series:N",scale=alt.Scale(domain=["Actual","Forecast"],range=[PURPLE,GOLD]),title=None),
        strokeDash=alt.StrokeDash("Series:N",scale=alt.Scale(domain=["Actual","Forecast"],range=[[1,0],[5,4]]),legend=None),
        tooltip=[alt.Tooltip("week_start:T",title="Week",format="%d %b"),alt.Tooltip("Orders:Q",format=","),alt.Tooltip("Series:N")])
    show_chart(chart.properties(height=300))
    st.markdown("### Data quality")
    q1,q2,q3,q4=st.columns(4)
    q1.metric("Raw order rows",f"{a['raw_rows']:,}")
    q2.metric("Test rows excluded",f"{a['test_rows_excluded']:,}")
    q3.metric("Duplicates removed",f"{a['duplicates_removed']:,}")
    q4.metric("Final cleaned rows",f"{a['cleaned_rows']:,}")
    st.write(f"Full-period delivered orders: **{a['delivered_full_period']:,}** · UTC-stamped raw rows: **{a['utc_z_rows']:,}** · Final duplicate IDs: **{a['final_duplicate_ids']}**")
    st.markdown("### Method and limitations")
    st.markdown("""
- Night: **00:00–03:59 IST**, with day defined as all other hours. Post-launch begins 28 September 2026.
- Delivered KPIs exclude canceled and refund rows; net GMV subtracts refunds. Refunded GMV / delivered GMV uses the refund row's recorded hour, not necessarily the original order hour.
- Contribution follows the supplied cost sheet: 22% goods margin on GMV after discounts, delivery fee, hourly rider expense, ₹7 packaging and ₹2,300 per enabled store-night. Fixed costs cover all 57 modeled calendar nights, including zero-order nights. Refunds are reported separately from contribution. Corporate overhead is excluded.
- Experiment compares assigned users (including zero-order users). Statistical evidence is conditional on experiment/test assumptions; no incremental profit uplift is claimed.
- This app is an aggregate-only presentation of the original project analysis. City and period summaries include the last recorded date; weekly charts omit the partial final week.
""")
    st.markdown(f"[Project repository]({REPO}) · [CFO report]({REPO}/blob/main/Reports/Zippto_Night_Owl_CFO_Report.pdf)")

st.divider()
st.caption("Zippto Night Owl • Source: project SQL outputs and cleaned-data aggregate calculations. No customer IDs, private transactions, passwords, PBIX or database connections served by this app.")
