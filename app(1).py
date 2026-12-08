# -*- coding: utf-8 -*-
import io
import urllib.request
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="داشبورد تحلیل ریزش کارکنان", page_icon="📊", layout="wide")

BLUE = "#2A78D6"
ORANGE = "#EB6834"
GREEN = "#1BAF7A"
GREY = "#C9CCC8"
BG = "#F5F6F4"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Vazirmatn',sans-serif; direction:rtl;}
.block-container {padding-top:1.6rem; padding-bottom:2rem; max-width:1500px;}
h1,h2,h3,p,div {text-align:right;}
[data-testid="stMetric"] {background:#fff; border:1px solid #e1e3e0; padding:16px 18px; border-radius:12px;}
[data-testid="stMetricLabel"] {font-size:0.9rem;}
[data-testid="stMetricValue"] {font-weight:800;}
section[data-testid="stSidebar"] {direction:rtl;}
.small-note {color:#777; font-size:0.85rem;}
.insight {background:#eef4fb; padding:12px 16px; border-right:4px solid #2A78D6; border-radius:8px; margin:8px 0 16px 0;}
</style>
""", unsafe_allow_html=True)

CSV_NAME = "WA_Fn-UseC_-HR-Employee-Attrition.csv"
RAW_URL = "https://raw.githubusercontent.com/mragpavank/ibm-hr-analytics-attrition-dataset/master/WA_Fn-UseC_-HR-Employee-Attrition.csv"

@st.cache_data(show_spinner=False)
def load_from_url():
    return pd.read_csv(RAW_URL)

@st.cache_data(show_spinner=False)
def load_uploaded(file_bytes):
    return pd.read_csv(io.BytesIO(file_bytes))

def prepare(df):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    required = {"Attrition", "Department", "JobRole", "OverTime"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError("ستون‌های ضروری در فایل وجود ندارند: " + ", ".join(sorted(missing)))
    df["Attrition"] = df["Attrition"].astype(str).str.strip().str.title()
    for c in ["Age","MonthlyIncome","YearsAtCompany","YearsInCurrentRole",
              "YearsSinceLastPromotion","YearsWithCurrManager","TotalWorkingYears",
              "DistanceFromHome","JobSatisfaction","EnvironmentSatisfaction","WorkLifeBalance"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df

def rate_table(data, by):
    out = data.groupby(by, dropna=False).agg(
        کارکنان=("Attrition","size"),
        خروج=("Attrition", lambda s: (s=="Yes").sum())
    ).reset_index()
    out["نرخ خروج"] = out["خروج"] / out["کارکنان"]
    return out.sort_values("نرخ خروج", ascending=False)

def pct(x):
    return f"{x:.1%}"

def base_chart(fig, height=350):
    fig.update_layout(
        height=height, margin=dict(l=20,r=20,t=35,b=20),
        font=dict(family="Vazirmatn, Arial", size=12, color="#30343b"),
        paper_bgcolor="white", plot_bgcolor="white",
        legend_title_text="", hoverlabel=dict(font_family="Vazirmatn")
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#ECEBE6", zeroline=False)
    return fig

st.title("داشبورد هوشمند تحلیل ریزش کارکنان")
st.caption("IBM HR Analytics · نمای مدیریتی برای شناسایی گروه‌های دارای نرخ خروج بالاتر")

with st.sidebar:
    st.header("تنظیمات و فیلترها")
    uploaded = st.file_uploader("بارگذاری فایل CSV دیتاست", type=["csv"])
    st.markdown("---")
    st.caption("در صورت بارگذاری فایل، همان فایل مبنای تحلیل قرار می‌گیرد.")

try:
    if uploaded is not None:
        raw = load_uploaded(uploaded.getvalue())
        source_label = "فایل بارگذاری‌شده"
    else:
        raw = load_from_url()
        source_label = "دریافت خودکار از مخزن عمومی"
    df = prepare(raw)
except Exception as e:
    st.error("دریافت خودکار دیتاست انجام نشد. فایل CSV را از Kaggle دانلود و از بخش کناری بارگذاری کنید.")
    st.code("WA_Fn-UseC_-HR-Employee-Attrition.csv")
    st.caption(f"جزئیات خطا: {e}")
    st.stop()

# Filters
with st.sidebar:
    departments = sorted(df["Department"].dropna().unique().tolist())
    roles = sorted(df["JobRole"].dropna().unique().tolist())
    genders = sorted(df["Gender"].dropna().unique().tolist()) if "Gender" in df else []
    selected_depts = st.multiselect("واحد سازمانی", departments, default=departments)
    selected_roles = st.multiselect("عنوان شغلی", roles, default=roles)
    selected_genders = st.multiselect("جنسیت", genders, default=genders) if genders else []
    if "Age" in df:
        age_min, age_max = int(df.Age.min()), int(df.Age.max())
        age_range = st.slider("محدوده سنی", age_min, age_max, (age_min, age_max))
    else:
        age_range = None
    if "OverTime" in df:
        overtime_opts = sorted(df.OverTime.dropna().unique().tolist())
        overtime = st.multiselect("اضافه‌کاری", overtime_opts, default=overtime_opts)
    else:
        overtime = []

filtered = df[df["Department"].isin(selected_depts) & df["JobRole"].isin(selected_roles)].copy()
if "Gender" in filtered and genders:
    filtered = filtered[filtered.Gender.isin(selected_genders)]
if age_range and "Age" in filtered:
    filtered = filtered[filtered.Age.between(*age_range)]
if "OverTime" in filtered and overtime:
    filtered = filtered[filtered.OverTime.isin(overtime)]

if filtered.empty:
    st.warning("با فیلترهای انتخاب‌شده داده‌ای باقی نمانده است.")
    st.stop()

n = len(filtered)
leavers = int((filtered.Attrition == "Yes").sum())
stayers = int((filtered.Attrition == "No").sum())
attrition = leavers / n if n else 0
target = 0.12  # آستانه نمونه برای نمایش وضعیت؛ قابل تنظیم در داشبورد
over_yes = filtered[filtered.get("OverTime", pd.Series(index=filtered.index, dtype=object)) == "Yes"]
over_no = filtered[filtered.get("OverTime", pd.Series(index=filtered.index, dtype=object)) == "No"]
ot_yes_rate = (over_yes.Attrition == "Yes").mean() if len(over_yes) else 0
ot_no_rate = (over_no.Attrition == "Yes").mean() if len(over_no) else 0
ot_ratio = ot_yes_rate / ot_no_rate if ot_no_rate else None

# Header and KPI cards
left, right = st.columns([3,1])
with left:
    st.markdown("### نمای کلی نیروی انسانی")
    st.markdown(f"<div class='small-note'>منبع: {source_label} · {df.shape[0]:,} ردیف اولیه و {df.shape[1]} ستون</div>", unsafe_allow_html=True)
with right:
    target = st.number_input("هدف نمونه نرخ خروج", min_value=0.0, max_value=1.0, value=0.12, step=0.01, format="%.2f")

k1,k2,k3,k4 = st.columns(4)
k1.metric("تعداد کارکنان در فیلتر", f"{n:,}")
k2.metric("تعداد کارکنان خارج‌شده", f"{leavers:,}")
k3.metric("نرخ خروج", pct(attrition), delta=f"{(attrition-target)*100:+.1f} واحد درصد نسبت به هدف", delta_color="inverse")
k4.metric("نسبت نرخ خروج اضافه‌کار به بدون اضافه‌کار", f"{ot_ratio:.2f}×" if ot_ratio is not None else "—")

status = "نیازمند اقدام" if attrition > target else "در محدوده هدف"
status_color = "#b42323" if attrition > target else "#0a6e0a"
st.markdown(f"<div class='insight'><b>وضعیت نرخ خروج: <span style='color:{status_color}'>{status}</span></b> — نرخ خروج این جامعه {pct(attrition)} است؛ هدف نمایشی داشبورد {pct(target)} تعیین شده است. این هدف نمونه است و باید با سیاست سازمان جایگزین شود.</div>", unsafe_allow_html=True)

st.markdown("## کجا نرخ خروج بالاتر است؟")
c1,c2 = st.columns(2)
with c1:
    role_tbl = rate_table(filtered, "JobRole")
    fig = px.bar(role_tbl.sort_values("نرخ خروج"), x="نرخ خروج", y="JobRole", orientation="h",
                 text=role_tbl.sort_values("نرخ خروج")["نرخ خروج"].map(pct),
                 hover_data={"کارکنان":True,"خروج":True,"نرخ خروج":":.1%"},
                 title="نرخ خروج در نقش‌های شغلی؛ نقش‌های پرریسک در بالا")
    fig.update_traces(marker_color=BLUE, textposition="outside", cliponaxis=False)
    fig.update_xaxes(tickformat=".0%", title="نرخ خروج")
    fig.update_yaxes(title="")
    st.plotly_chart(base_chart(fig, 410), use_container_width=True)
with c2:
    dept_tbl = rate_table(filtered, "Department")
    fig = px.bar(dept_tbl.sort_values("نرخ خروج"), x="نرخ خروج", y="Department", orientation="h",
                 text=dept_tbl.sort_values("نرخ خروج")["نرخ خروج"].map(pct),
                 hover_data={"کارکنان":True,"خروج":True,"نرخ خروج":":.1%"},
                 title="کدام واحد سازمانی نرخ خروج بیشتری دارد؟")
    fig.update_traces(marker_color=ORANGE, textposition="outside", cliponaxis=False)
    fig.update_xaxes(tickformat=".0%", title="نرخ خروج")
    fig.update_yaxes(title="")
    st.plotly_chart(base_chart(fig, 410), use_container_width=True)

st.markdown("## عوامل مرتبط با خروج")
c1,c2 = st.columns(2)
with c1:
    if "OverTime" in filtered:
        ot = rate_table(filtered, "OverTime")
        fig = px.bar(ot.sort_values("OverTime"), x="OverTime", y="نرخ خروج", text=ot.sort_values("OverTime")["نرخ خروج"].map(pct),
                     hover_data={"کارکنان":True,"خروج":True,"نرخ خروج":":.1%"},
                     title="کارکنان دارای اضافه‌کاری نرخ خروج متفاوتی دارند؟")
        fig.update_traces(marker_color=[GREY if x=="No" else ORANGE for x in ot.sort_values("OverTime")["OverTime"]], textposition="outside")
        fig.update_yaxes(tickformat=".0%", title="نرخ خروج")
        st.plotly_chart(base_chart(fig), use_container_width=True)
    else:
        st.info("ستون اضافه‌کاری در فایل وجود ندارد.")
with c2:
    if "YearsAtCompany" in filtered:
        bins = [-1,1,3,5,10,100]
        labels = ["۰ تا ۱ سال","۲ تا ۳ سال","۴ تا ۵ سال","۶ تا ۱۰ سال","بیش از ۱۰ سال"]
        tenure = filtered.copy()
        tenure["سابقه در شرکت"] = pd.cut(tenure.YearsAtCompany, bins=bins, labels=labels)
        ten_tbl = rate_table(tenure.dropna(subset=["سابقه در شرکت"]), "سابقه در شرکت")
        fig = px.bar(ten_tbl.sort_values("سابقه در شرکت"), x="سابقه در شرکت", y="نرخ خروج",
                     text=ten_tbl.sort_values("سابقه در شرکت")["نرخ خروج"].map(pct),
                     hover_data={"کارکنان":True,"خروج":True,"نرخ خروج":":.1%"},
                     title="نرخ خروج بر اساس سابقه حضور در شرکت")
        fig.update_traces(marker_color=BLUE, textposition="outside")
        fig.update_yaxes(tickformat=".0%", title="نرخ خروج")
        st.plotly_chart(base_chart(fig), use_container_width=True)

c1,c2 = st.columns(2)
with c1:
    satisfaction_cols = [c for c in ["JobSatisfaction","EnvironmentSatisfaction","WorkLifeBalance"] if c in filtered]
    if satisfaction_cols:
        parts=[]
        for col in satisfaction_cols:
            t=rate_table(filtered, col)
            t["شاخص"] = {"JobSatisfaction":"رضایت شغلی","EnvironmentSatisfaction":"رضایت از محیط","WorkLifeBalance":"تعادل کار و زندگی"}[col]
            t["امتیاز"] = t[col].astype(str)
            parts.append(t[["شاخص","امتیاز","نرخ خروج","کارکنان"]])
        sat=pd.concat(parts,ignore_index=True)
        fig=px.line(sat, x="امتیاز", y="نرخ خروج", color="شاخص", markers=True,
                    title="نرخ خروج بر اساس امتیاز رضایت (۱ پایین تا ۴ بالا)")
        fig.update_yaxes(tickformat=".0%", title="نرخ خروج")
        st.plotly_chart(base_chart(fig), use_container_width=True)
    else:
        st.info("ستون‌های رضایت در فایل موجود نیستند.")
with c2:
    if "MonthlyIncome" in filtered:
        fig=px.box(filtered, x="Attrition", y="MonthlyIncome", color="Attrition",
                   color_discrete_map={"Yes":ORANGE,"No":BLUE}, points=False,
                   title="توزیع درآمد ماهانه کارکنان خارج‌شده و باقی‌مانده")
        fig.update_xaxes(title="وضعیت خروج")
        fig.update_yaxes(title="درآمد ماهانه (واحد ثبت‌شده در دیتاست)")
        st.plotly_chart(base_chart(fig), use_container_width=True)

st.markdown("## سگمنت‌های اولویت‌دار برای بررسی")
st.caption("گروه‌های دارای حداقل ۱۵ نفر، مرتب‌شده بر اساس نرخ خروج. این جدول همبستگی توصیفی را نشان می‌دهد، نه علت قطعی خروج.")
if {"JobRole","OverTime"}.issubset(filtered.columns):
    seg=filtered.groupby(["JobRole","OverTime"]).agg(
        کارکنان=("Attrition","size"),
        خروج=("Attrition",lambda s:(s=="Yes").sum())
    ).reset_index()
    seg["نرخ خروج"]=seg["خروج"]/seg["کارکنان"]
    seg=seg[seg["کارکنان"]>=15].sort_values("نرخ خروج",ascending=False).head(10)
    seg["وضعیت"]=seg["نرخ خروج"].apply(lambda x:"نیازمند اقدام" if x>target else ("پایش" if x>target*0.75 else "در محدوده هدف"))
    show=seg.rename(columns={"JobRole":"نقش شغلی","OverTime":"اضافه‌کاری","نرخ خروج":"نرخ خروج"})
    show["نرخ خروج"]=show["نرخ خروج"].map(pct)
    st.dataframe(show[["نقش شغلی","اضافه‌کاری","کارکنان","خروج","نرخ خروج","وضعیت"]], use_container_width=True, hide_index=True)
else:
    st.info("برای ساخت جدول سگمنت‌ها، ستون‌های JobRole و OverTime لازم است.")

with st.expander("تعریف شاخص‌ها و محدودیت‌های تحلیل"):
    st.markdown("""
    - **نرخ خروج:** تعداد رکوردهای `Attrition = Yes` تقسیم بر کل کارکنان در فیلتر جاری.
    - **مقایسه هدف:** مقدار ۱۲٪ صرفاً هدف نمونه برای نمایش وضعیت است؛ از خود دیتاست استخراج نشده است.
    - **نسبت اضافه‌کاری:** نرخ خروج کارکنان دارای اضافه‌کاری تقسیم بر نرخ خروج کارکنان فاقد اضافه‌کاری است.
    - این دیتاست ساختگی/آموزشی IBM است و داده واقعی کارکنان IBM نیست.
    - دیتاست فاقد تاریخ استخدام/خروج و دوره‌های زمانی است؛ بنابراین نمودار روند ماهانه یا پیش‌بینی زمانی در داشبورد ساخته نشده است.
    - تفاوت‌های مشاهده‌شده رابطه آماری‌اند و به‌تنهایی رابطه علت و معلولی را اثبات نمی‌کنند.
    - واحد پول برای ستون درآمد در منبع به‌طور قطعی مشخص نشده؛ به همین دلیل نماد ارز درج نشده است.
    """)

st.markdown("---")
st.caption("ساخته‌شده با Streamlit و Plotly · برای خروجی CSV از منوی دانلود جدول سگمنت‌ها یا گزینه Download data در جدول استفاده کنید.")
