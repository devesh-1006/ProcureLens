from pathlib import Path
import hashlib
import os
import time
import uuid

import pandas as pd
import plotly.express as px
import streamlit as st

from app.cleaning import clean_purchases
from app.storage import load_purchases, persist_purchases

st.set_page_config(page_title="ProcureLens | Spend Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --ink:#172421; --muted:#72807b; --paper:#f5f7f4; --line:#e2e9e4; --green:#335bdd; --lime:#d7f36b; }
html, body, [class*="css"] { font-family:'Manrope',sans-serif; }
.stApp { background:var(--paper); color:var(--ink); }
.block-container { padding-top:2.1rem; max-width:1500px; }
[data-testid="stSidebar"] { background:#12251f; }
[data-testid="stSidebar"] * { color:#ecf3ed !important; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:15px; padding:18px 20px; }
[data-testid="stMetricLabel"] { color:#72807b; font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
[data-testid="stMetricValue"] { color:#172421; font-weight:800; }
.hero { background:#142c24; color:#f2f8f1; border-radius:22px; padding:30px 34px; margin-bottom:22px; position:relative; overflow:hidden; }
.hero:after { content:'◈'; position:absolute; right:40px; top:-35px; font-size:175px; color:rgba(215,243,107,.13); }
.eyebrow { color:#d7f36b; text-transform:uppercase; letter-spacing:.17em; font-size:.7rem; font-weight:800; }
.hero h1 { margin:8px 0 5px; font-size:2.2rem; color:#fff; letter-spacing:-.06em; }
.hero p { color:#b5c7bd; margin:0; max-width:740px; }
.section-label { color:#72807b; font-size:.72rem; text-transform:uppercase; letter-spacing:.14em; font-weight:800; margin:10px 0 8px; }
.pill { display:inline-block; border-radius:99px; background:#e9f6df; color:#286742; padding:5px 10px; font-size:.73rem; font-weight:700; }
[data-testid="stPlotlyChart"] { background:white; border:1px solid var(--line); border-radius:15px; padding:8px; }

.stApp {background:#f6f8fc;color:#14213c}
[data-testid="stSidebar"] {background:#101e3b}
.hero {background:linear-gradient(110deg,#101e3b,#233e87 72%,#4269e8);border-radius:16px}
.hero:after {content:'';width:350px;height:235px;right:-44px;top:-36px;background:repeating-radial-gradient(ellipse,transparent 0 6px,#ffffff40 7px,transparent 8px);transform:rotate(-32deg);pointer-events:none}
.hero > * {position:relative;z-index:1}
.eyebrow,.hero p {color:#dce6ff}
[data-testid="stMetric"],[data-testid="stPlotlyChart"] {border-color:#e0e5ef;box-shadow:0 2px 4px #21304b06}
[data-testid="stMetricValue"] {color:#14213c;letter-spacing:-.04em}
.pill {background:#253f78;color:white}
@media(max-width:720px){.hero{padding:20px}.hero h1{font-size:1.7rem}.hero:after{opacity:.2}}
</style>
""", unsafe_allow_html=True)

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample_purchases.csv"

with st.sidebar:
    st.markdown("<div style='font-size:1.25rem;font-weight:800;letter-spacing:-.04em'>◈ ProcureLens</div><div style='color:#91a79a;font-size:.76rem;margin-top:4px'>SPEND INTELLIGENCE</div>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("**Workspace**")
    data_mode = st.radio("Data source", ["Demo dataset", "Upload purchase register"], label_visibility="collapsed")
    st.markdown("---")
    st.caption("REPORTING CURRENCY")
    st.markdown("<span class='pill'>USD · normalized</span>", unsafe_allow_html=True)
    st.markdown("---")
    st.caption("BUILT FOR BETTER BUYING")
    st.caption("Procurement analytics • v1.0")

if data_mode == "Upload purchase register":
    uploaded = st.file_uploader("Upload supplier purchase register", type=["csv"])
    if uploaded is None:
        st.info("Upload a CSV purchase register to clean and analyze it. A sample template is available in the project’s data folder.")
        st.stop()
    raw = pd.read_csv(uploaded, dtype="string", keep_default_na=False)
else:
    raw = pd.read_csv(SAMPLE, dtype="string", keep_default_na=False)

try:
    df, quality = clean_purchases(raw)
except ValueError as exc:
    st.error(str(exc))
    st.stop()
if df.empty:
    st.error("No valid purchase rows remain after cleaning. Check the date, quantity, unit price, currency and supplier fields.")
    st.stop()

source_key = (data_mode, hashlib.sha256(pd.util.hash_pandas_object(raw, index=True).values.tobytes()).hexdigest())
if st.session_state.get("purchase_source_key") != source_key:
    st.session_state.pop("purchase_saved_snapshot", None)
    st.session_state["purchase_source_key"] = source_key
saved_snapshot = st.session_state.get("purchase_saved_snapshot")
if saved_snapshot is not None:
    df = saved_snapshot

years = sorted(pd.to_datetime(df["invoice_date"]).dt.year.dropna().unique())
year_label = f"{years[0]}—{years[-1]}" if years else "All periods"
st.markdown(f"<div class='hero'><div class='eyebrow'>Procurement performance · {year_label}</div><h1>Supplier spend overview</h1><p>Compare suppliers, inspect unit prices and trace spend to individual invoices.</p></div>", unsafe_allow_html=True)

if saved_snapshot is not None:
    st.info("Reporting on the saved database snapshot. Source quality counts below still describe the selected input file.")
    if st.button("Return to selected source"):
        st.session_state.pop("purchase_saved_snapshot", None)
        st.rerun()

with st.expander("Data quality & storage", expanded=False):
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Rows received", f"{quality['input_rows']:,}")
    q2.metric("Clean rows", f"{quality['output_rows']:,}")
    q3.metric("Invalid rows removed", f"{quality['invalid_rows_removed']:,}")
    q4.metric("Duplicates removed", f"{quality['duplicates_removed']:,}")
    st.caption(f"Supplier variants consolidated: {quality['suppliers_standardized']:,}. Upload data is normalized in memory. Demo dataset is bundled; use Save to database to persist the current cleaned view.")
    if st.button("Save cleaned data to database", type="primary"):
        try:
            saved = persist_purchases(df)
            st.success(f"Saved {saved:,} clean rows to the configured database.")
        except Exception:
            st.error("Could not save to the configured database. Check the connection and retry.")
    with st.expander("Use previously saved database data"):
        try:
            saved_df = load_purchases()
        except Exception:
            st.warning("Could not read the configured database. The current report remains available.")
        else:
            if saved_df.empty:
                st.caption("No saved records found yet.")
            else:
                st.caption(f"{len(saved_df):,} rows available in the database.")
                if st.button("Load saved data"):
                    st.session_state["purchase_saved_snapshot"] = saved_df
                    st.rerun()

min_date = pd.to_datetime(df["invoice_date"]).min().date()
max_date = pd.to_datetime(df["invoice_date"]).max().date()
col_a, col_b, col_c = st.columns([1, 1, 2])
with col_a:
    date_range = st.date_input("Reporting period", value=(min_date, max_date), min_value=min_date, max_value=max_date)
with col_b:
    suppliers = st.multiselect("Supplier", sorted(df["supplier"].dropna().unique()), default=[])
with col_c:
    categories = st.multiselect("Category", sorted(df["category"].dropna().unique()), default=[])
start, end = (date_range if isinstance(date_range, tuple) and len(date_range) == 2 else (min_date, max_date))
view = df.copy()
view["invoice_date"] = pd.to_datetime(view["invoice_date"])
view = view[(view["invoice_date"].dt.date >= start) & (view["invoice_date"].dt.date <= end)]
if suppliers:
    view = view[view["supplier"].isin(suppliers)]
if categories:
    view = view[view["category"].isin(categories)]

if view.empty:
    st.info("No purchases match these filters. Widen the date range or clear the supplier and category selections.")
    st.stop()

spend = view["spend_usd"].sum()
orders = view["invoice_no"].replace("", pd.NA).nunique()
supplier_count = view["supplier"].nunique()
avg_order = spend / max(orders, 1)
prev = df.copy()
period_days = max((end - start).days + 1, 1)
prev["invoice_date"] = pd.to_datetime(prev["invoice_date"])
prev = prev[(prev["invoice_date"].dt.date >= start - pd.Timedelta(days=period_days)) & (prev["invoice_date"].dt.date < start)]
if suppliers:
    prev = prev[prev["supplier"].isin(suppliers)]
if categories:
    prev = prev[prev["category"].isin(categories)]
prev_spend = prev["spend_usd"].sum()
change = (spend - prev_spend) / prev_spend * 100 if prev_spend else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total spend · USD", f"${spend:,.0f}", f"{change:+.1f}% vs prior period")
m2.metric("Purchase orders", f"{orders:,}")
m3.metric("Active suppliers", f"{supplier_count:,}")
m4.metric("Avg. order value", f"${avg_order:,.0f}")

st.markdown("<div class='section-label'>Spend intelligence</div>", unsafe_allow_html=True)
left, right = st.columns([1.55, 1])
monthly = view.assign(month=view["invoice_date"].dt.strftime("%Y-%m")).groupby("month", as_index=False)["spend_usd"].sum()
fig = px.area(monthly, x="month", y="spend_usd", color_discrete_sequence=["#335bdd"], labels={"month":"Month", "spend_usd":"Spend (USD)"})
fig.update_traces(line_width=3, fillcolor="rgba(51,91,221,.14)")
fig.update_layout(title="Spend trajectory", height=335, margin=dict(l=20,r=20,t=50,b=20), paper_bgcolor="white", plot_bgcolor="white", font_family="Manrope", yaxis_tickprefix="$", yaxis_tickformat="~s", xaxis=dict(showgrid=False), yaxis=dict(gridcolor="#edf1ed"), showlegend=False)
left.plotly_chart(fig, use_container_width=True)

cat = view.groupby("category", as_index=False)["spend_usd"].sum().sort_values("spend_usd", ascending=True)
if cat["spend_usd"].min() >= 0 and cat["spend_usd"].sum() > 0:
    fig2 = px.pie(cat, values="spend_usd", names="category", hole=.68,
                  color_discrete_sequence=["#345bdf", "#27a6ab", "#9270e5", "#f4ad49", "#eb7687", "#588dd8", "#b9c7df"])
    fig2.update_traces(textinfo="none", marker=dict(line=dict(color="white", width=2)),
                       hovertemplate="%{label}<br>$%{value:,.2f} · %{percent}<extra></extra>")
    fig2.add_annotation(text=f"{len(cat)} categories", x=.5, y=.5, showarrow=False)
else:
    fig2 = px.bar(cat, x="spend_usd", y="category", orientation="h", color_discrete_sequence=["#345bdf"])
fig2.update_layout(title="Category mix", height=335, margin=dict(l=20,r=20,t=50,b=20), paper_bgcolor="white", plot_bgcolor="white", font_family="Manrope")
right.plotly_chart(fig2, use_container_width=True)

left, right = st.columns([1.55, 1])
supplier_spend = view.groupby("supplier", as_index=False)["spend_usd"].sum().sort_values("spend_usd", ascending=False).head(8)
supplier_spend["share"] = supplier_spend["spend_usd"] / max(spend, 1)
fig3 = px.bar(supplier_spend.sort_values("spend_usd"), x="spend_usd", y="supplier", orientation="h", color_discrete_sequence=["#335bdd"], labels={"spend_usd":"Spend (USD)", "supplier":"Supplier"})
fig3.update_layout(title="Top suppliers by spend", height=345, margin=dict(l=20,r=20,t=50,b=20), paper_bgcolor="white", plot_bgcolor="white", font_family="Manrope", xaxis_tickprefix="$", xaxis_tickformat="~s", xaxis=dict(showgrid=True,gridcolor="#edf1ed"), yaxis=dict(showgrid=False), showlegend=False)
left.plotly_chart(fig3, use_container_width=True)

price = view.groupby(["product_description", "supplier"], as_index=False).agg(avg_unit_price_usd=("unit_price_usd", "mean"), purchases=("quantity", "sum"))
price = price[price["purchases"] >= 20].sort_values("avg_unit_price_usd", ascending=False).head(8)
if not price.empty:
    fig4 = px.scatter(price, x="avg_unit_price_usd", y="product_description", color="supplier", size="purchases", hover_data={"avg_unit_price_usd":":.2f", "purchases":True}, labels={"avg_unit_price_usd":"Avg unit price (USD)", "product_description":"Product"})
    fig4.update_layout(title="Unit price watch", height=345, margin=dict(l=20,r=20,t=50,b=20), paper_bgcolor="white", plot_bgcolor="white", font_family="Manrope", xaxis_tickprefix="$", yaxis=dict(showgrid=False), xaxis=dict(showgrid=True,gridcolor="#edf1ed"), legend_title_text="Supplier")
    right.plotly_chart(fig4, use_container_width=True)

st.markdown("<div class='section-label'>Supplier scorecard</div>", unsafe_allow_html=True)
score = view.groupby("supplier", as_index=False).agg(spend_usd=("spend_usd","sum"), invoices=("invoice_no","nunique"), categories=("category","nunique"), items=("product_description","nunique"))
score["spend_share"] = score["spend_usd"] / max(spend, 1)
score = score.sort_values("spend_usd", ascending=False)
display = score.rename(columns={"supplier":"Supplier", "spend_usd":"Spend (USD)", "invoices":"Invoices", "categories":"Categories", "items":"Products", "spend_share":"Spend share"})
st.dataframe(display.style.format({"Spend (USD)":"${:,.0f}", "Spend share":"{:.1%}"}), use_container_width=True, hide_index=True)
st.subheader("Ask the purchase register")
st.caption("Search the current filters by supplier, product or invoice. Up to five lines are shown. Use the dashboard for totals.")
from app.retrieval import SUMMARY_TIMEOUT_SECONDS, retrieve, start_summary

# Keep results tied to the exact reporting slice. A user can change filters or
# inspect charts while a summary runs; old results never label a new data slice.
view_key = hashlib.sha256(pd.util.hash_pandas_object(view, index=True).values.tobytes()).hexdigest()
local_model_enabled = os.getenv("PROCURELENS_ENABLE_OLLAMA") == "1"
state = st.session_state
job = state.get("purchase_summary_job")

with st.form("purchase_search"):
    question = st.text_input("Question", placeholder="Which invoices mention pallet stretch film?", max_chars=500)
    generate = st.checkbox("Summarize with Ollama on the Streamlit host", disabled=not local_model_enabled)
    search = st.form_submit_button("Find evidence")
if not local_model_enabled:
    st.caption("Local generation is not enabled on this host. Evidence search and reporting remain available.")
if search:
    evidence = retrieve(view, question)
    result = {"view_key": view_key, "evidence": evidence, "status": "evidence"}
    state["purchase_search_result"] = result
    if evidence and generate and local_model_enabled:
        if job is not None and not job["future"].done():
            result["status"] = "busy"
        else:
            try:
                future = start_summary(question, evidence)
            except RuntimeError:
                result["status"] = "busy"
            else:
                job_id = uuid.uuid4().hex
                result.update(job_id=job_id, status="loading")
                state["purchase_summary_job"] = {
                    "id": job_id, "future": future, "deadline": time.monotonic() + SUMMARY_TIMEOUT_SECONDS,
                }

# Only the small results fragment polls; the charts, filters and forms are not
# re-executed while Ollama runs. The next full rerun disables idle polling.
@st.fragment(run_every=1 if state.get("purchase_summary_job") is not None else None)
def purchase_search_results():
    active = state.get("purchase_summary_job")
    result = state.get("purchase_search_result")
    if active is not None:
        if active["future"].done():
            if result and result.get("job_id") == active["id"] and result["status"] == "loading":
                try:
                    result["summary"] = active["future"].result()
                    result["status"] = "ready"
                except Exception:
                    result["status"] = "unavailable"
            state.pop("purchase_summary_job", None)
        elif time.monotonic() >= active["deadline"] and result and result.get("job_id") == active["id"] and result["status"] == "loading":
            result["status"] = "timeout"
    if result is None or result["view_key"] != view_key:
        return
    if not result["evidence"]:
        st.info("No match. Try an invoice number or product name.")
        return
    st.dataframe(pd.DataFrame(result["evidence"], index=range(1, len(result["evidence"]) + 1)))
    if result["status"] == "loading" and st.button("Stop waiting for summary"):
        result["status"] = "cancelled"
    status = result["status"]
    if status == "loading":
        st.info("Reading matched lines (up to 15 seconds). You can continue using the dashboard.")
    elif status == "ready":
        st.text(result["summary"])
        st.caption("Model output can be inaccurate. Check the numbered lines above.")
    elif status == "cancelled":
        st.info("Stopped waiting. Evidence is still available; the background request may finish separately.")
    elif status == "busy":
        st.warning("Local generation is busy. Evidence is still available. Try again shortly.")
    elif status in ("timeout", "unavailable"):
        st.warning("Local generation unavailable or timed out. Check Ollama and qwen2.5:1.5b. Evidence is still available.")


purchase_search_results()

with st.expander("Explore cleaned transactions"):
    st.dataframe(view[["invoice_no","po_number","invoice_date","supplier","product_description","category","quantity","unit","unit_price","currency","spend_usd"]].rename(columns={"invoice_no":"Invoice", "po_number":"PO", "invoice_date":"Date", "supplier":"Supplier", "product_description":"Product", "category":"Category", "quantity":"Qty", "unit":"Unit", "unit_price":"Unit price", "currency":"Currency", "spend_usd":"Spend (USD)"}), use_container_width=True, hide_index=True)
    st.download_button("Download cleaned CSV", view.to_csv(index=False).encode("utf-8"), file_name="procurelens_cleaned_purchases.csv", mime="text/csv")

st.markdown("<div style='border-top:1px solid #e2e9e4;margin-top:30px;padding-top:14px;color:#89958f;font-size:.75rem'>PROCURELENS · Standardize the data. Find the signal. Buy with confidence.</div>", unsafe_allow_html=True)
