"""
Multi-Source E-Commerce Product Analytics - Streamlit Dashboard
Run with:  streamlit run app.py
"""

import glob
import os
import sqlite3
import subprocess
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    from streamlit_option_menu import option_menu
    HAS_OPTION_MENU = True
except ImportError:
    HAS_OPTION_MENU = False

# ----------------------------------------------------------------------------
# PAGE CONFIG + THEME
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Product Analytics Hub",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = ["#7C3AED", "#06B6D4", "#F59E0B", "#EF4444", "#10B981",
           "#EC4899", "#3B82F6", "#84CC16"]
BRAND_A_COLOR = "#7C3AED"
BRAND_B_COLOR = "#06B6D4"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }

.stApp {
    background: radial-gradient(circle at 10% 0%, #1e1b4b 0%, #0f172a 45%, #020617 100%);
    color: #e2e8f0;
}
#MainMenu, footer { visibility: hidden; }

/* Hero banner */
.hero {
    padding: 28px 34px;
    border-radius: 22px;
    background: linear-gradient(120deg, #7C3AED 0%, #06B6D4 100%);
    box-shadow: 0 12px 40px rgba(124, 58, 237, .35);
    margin-bottom: 26px;
}
.hero h1 { margin: 0; font-size: 2.1rem; font-weight: 700; color: #fff; }
.hero p  { margin: 6px 0 0; color: #f1f5f9; font-size: 1rem; opacity: .92; }

/* KPI cards */
.kpi {
    background: rgba(255,255,255,.06);
    border: 1px solid rgba(255,255,255,.12);
    backdrop-filter: blur(8px);
    border-radius: 18px;
    padding: 18px 20px;
    transition: transform .2s ease, box-shadow .2s ease;
}
.kpi:hover { transform: translateY(-4px); box-shadow: 0 10px 28px rgba(6,182,212,.25); }
.kpi .icon  { font-size: 1.6rem; }
.kpi .label { font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; color: #94a3b8; margin-top: 4px; }
.kpi .value { font-size: 1.8rem; font-weight: 700; color: #fff; line-height: 1.2; }
.kpi .sub   { font-size: .8rem; color: #67e8f9; }

/* Section headers */
.section-title {
    font-size: 1.25rem; font-weight: 600; margin: 26px 0 10px;
    padding-left: 12px; border-left: 5px solid #06B6D4; color: #f8fafc;
}

/* Brand comparison headers */
.brand-card {
    border-radius: 18px; padding: 18px 22px; color: #fff;
    font-weight: 600; font-size: 1.2rem; text-align: center;
    box-shadow: 0 8px 24px rgba(0,0,0,.35);
}
.vs-badge {
    display: flex; align-items: center; justify-content: center;
    height: 100%; font-size: 1.8rem; font-weight: 700; color: #F59E0B;
}
.winner { color: #34d399; font-weight: 600; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111827 0%, #1e1b4b 100%);
    border-right: 1px solid rgba(255,255,255,.08);
}
section[data-testid="stSidebar"] * { color: #e2e8f0; }
.sidebar-logo {
    text-align: center; font-size: 1.3rem; font-weight: 700; padding: 6px 0 14px;
    background: linear-gradient(90deg, #a78bfa, #22d3ee);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}

/* Tabs & buttons */
.stTabs [data-baseweb="tab-list"] { gap: 8px; }
.stTabs [data-baseweb="tab"] {
    background: rgba(255,255,255,.06); border-radius: 12px; padding: 8px 18px;
}
.stTabs [aria-selected="true"] { background: linear-gradient(90deg,#7C3AED,#06B6D4); }
.stButton > button {
    background: linear-gradient(90deg, #7C3AED, #06B6D4); color: #fff; border: 0;
    border-radius: 12px; padding: 10px 22px; font-weight: 600;
}
.stButton > button:hover { filter: brightness(1.12); transform: translateY(-1px); }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
CANDIDATES = {
    "name":     ["title", "product_name", "name", "product", "product_title"],
    "brand":    ["brand", "brands", "manufacturer"],
    "category": ["category", "categories", "product_category", "main_category"],
    "price":    ["price", "unit_price", "cost"],
    "rating":   ["rating", "avg_rating", "score", "review_score"],
    "stock":    ["stock", "quantity", "inventory"],
    "discount": ["discountpercentage", "discount_percentage", "discount"],
    "source":   ["source", "data_source", "origin"],
}


def find_databases():
    found = []
    for pattern in ["*.db", "*.sqlite", "*.sqlite3", "**/*.db", "**/*.sqlite", "**/*.sqlite3"]:
        found.extend(glob.glob(pattern, recursive=True))
    return sorted(set(found))


@st.cache_data(show_spinner=False)
def list_tables(db_path):
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view') "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    return [r[0] for r in rows]


@st.cache_data(show_spinner="Loading data...")
def load_table(db_path, table):
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(f'SELECT * FROM "{table}"', conn)


def auto_map(columns):
    lower = {c.lower(): c for c in columns}
    mapping = {}
    for key, options in CANDIDATES.items():
        mapping[key] = next((lower[o] for o in options if o in lower), None)
    return mapping


def kpi(icon, label, value, sub=""):
    st.markdown(
        f"""<div class="kpi"><div class="icon">{icon}</div>
        <div class="label">{label}</div><div class="value">{value}</div>
        <div class="sub">{sub}</div></div>""",
        unsafe_allow_html=True,
    )


def section(title):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def style_fig(fig, height=420):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.03)",
        font=dict(family="Poppins", color="#e2e8f0"),
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def fmt_money(x):
    return "N/A" if pd.isna(x) else f"${x:,.2f}"


def fmt_num(x, d=2):
    return "N/A" if pd.isna(x) else f"{x:,.{d}f}"


# ----------------------------------------------------------------------------
# SIDEBAR : NAVIGATION + DATA SOURCE
# ----------------------------------------------------------------------------
PAGES = ["Overview", "Explore Charts", "Compare Brands", "Data Explorer", "Pipeline"]
ICONS = ["speedometer2", "bar-chart-line", "arrow-left-right", "table", "gear-wide-connected"]
EMOJI = {"Overview": "🏠", "Explore Charts": "📊", "Compare Brands": "⚔️",
         "Data Explorer": "🗂️", "Pipeline": "⚙️"}

with st.sidebar:
    st.markdown('<div class="sidebar-logo">🛍️ Product Analytics Hub</div>', unsafe_allow_html=True)

    if HAS_OPTION_MENU:
        page = option_menu(
            None, PAGES, icons=ICONS, default_index=0,
            styles={
                "container": {"background-color": "transparent", "padding": "0"},
                "icon": {"color": "#22d3ee", "font-size": "18px"},
                "nav-link": {"font-size": "15px", "border-radius": "10px", "margin": "3px 0"},
                "nav-link-selected": {"background": "linear-gradient(90deg,#7C3AED,#06B6D4)"},
            },
        )
    else:
        page = st.radio("Navigation", PAGES, format_func=lambda p: f"{EMOJI[p]}  {p}",
                        label_visibility="collapsed")

    st.divider()
    st.markdown("### 🗄️ Data Source")
    dbs = find_databases()
    default_db = dbs[0] if dbs else ""
    db_path = st.text_input("📁 SQLite database path", value=default_db,
                            help="Path to the database created by your load_data step.")

if not db_path or not os.path.exists(db_path):
    st.markdown('<div class="hero"><h1>🛍️ Product Analytics Hub</h1>'
                '<p>Run your pipeline first, then point this dashboard to the SQLite file.</p></div>',
                unsafe_allow_html=True)
    st.warning("⚠️ No SQLite database found. Run `python main.py` (or use the **Pipeline** page), "
               "then enter the database path in the sidebar.")
    if page != "Pipeline":
        st.stop()

# ----------------------------------------------------------------------------
# LOAD + COLUMN MAPPING
# ----------------------------------------------------------------------------
df_raw = pd.DataFrame()
cols = {}

if db_path and os.path.exists(db_path):
    tables = list_tables(db_path)
    if not tables:
        st.error("The database has no tables.")
        st.stop()
    with st.sidebar:
        table = st.selectbox("📋 Table", tables)
    df_raw = load_table(db_path, table)
    cols = auto_map(df_raw.columns)

    with st.sidebar:
        with st.expander("🧩 Column mapping (auto-detected)"):
            options = ["(none)"] + list(df_raw.columns)
            for key in CANDIDATES:
                current = cols[key] if cols[key] in df_raw.columns else "(none)"
                choice = st.selectbox(key.title(), options, index=options.index(current), key=f"map_{key}")
                cols[key] = None if choice == "(none)" else choice

    # clean numeric columns
    for k in ("price", "rating", "stock", "discount"):
        if cols.get(k):
            df_raw[cols[k]] = pd.to_numeric(df_raw[cols[k]], errors="coerce")

# ----------------------------------------------------------------------------
# GLOBAL FILTERS (SIDEBAR)
# ----------------------------------------------------------------------------
df = df_raw.copy()
if not df.empty:
    with st.sidebar:
        st.markdown("### 🎛️ Global Filters")

        if cols["source"]:
            srcs = sorted(df[cols["source"]].dropna().astype(str).unique())
            chosen = st.multiselect("🌐 Source", srcs, default=srcs)
            df = df[df[cols["source"]].astype(str).isin(chosen)]

        if cols["category"]:
            cats = sorted(df[cols["category"]].dropna().astype(str).unique())
            chosen = st.multiselect("🏷️ Category", cats, placeholder="All categories")
            if chosen:
                df = df[df[cols["category"]].astype(str).isin(chosen)]

        if cols["brand"]:
            brands = sorted(df[cols["brand"]].dropna().astype(str).unique())
            chosen = st.multiselect("🏢 Brand", brands, placeholder="All brands")
            if chosen:
                df = df[df[cols["brand"]].astype(str).isin(chosen)]

        if cols["price"] and df[cols["price"]].notna().any():
            lo, hi = float(df[cols["price"]].min()), float(df[cols["price"]].max())
            if lo < hi:
                r = st.slider("💲 Price range", lo, hi, (lo, hi))
                df = df[df[cols["price"]].between(r[0], r[1]) | df[cols["price"]].isna()]

        if cols["rating"] and df[cols["rating"]].notna().any():
            lo, hi = float(df[cols["rating"]].min()), float(df[cols["rating"]].max())
            if lo < hi:
                r = st.slider("⭐ Rating range", lo, hi, (lo, hi))
                df = df[df[cols["rating"]].between(r[0], r[1]) | df[cols["rating"]].isna()]

        st.caption(f"Showing **{len(df):,}** of {len(df_raw):,} products")

# ----------------------------------------------------------------------------
# HERO
# ----------------------------------------------------------------------------
hero_text = {
    "Overview": "A quick, colourful snapshot of your whole product catalogue.",
    "Explore Charts": "Build your own charts with flexible filters and chart types.",
    "Compare Brands": "Put two brands head-to-head and see who wins.",
    "Data Explorer": "Search, sort and download the cleaned data.",
    "Pipeline": "Run the full ETL + analytics pipeline from here.",
}
st.markdown(
    f'<div class="hero"><h1>{EMOJI[page]} {page}</h1><p>{hero_text[page]}</p></div>',
    unsafe_allow_html=True,
)

# ============================================================================
# PAGE: OVERVIEW
# ============================================================================
if page == "Overview":
    if df.empty:
        st.info("No data matches the current filters.")
        st.stop()

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi("📦", "Products", f"{len(df):,}", "after filters")
    with c2:
        kpi("🏢", "Brands", f"{df[cols['brand']].nunique():,}" if cols["brand"] else "N/A", "unique")
    with c3:
        kpi("💲", "Avg Price", fmt_money(df[cols["price"]].mean()) if cols["price"] else "N/A", "mean")
    with c4:
        kpi("⭐", "Avg Rating", fmt_num(df[cols["rating"]].mean()) if cols["rating"] else "N/A", "out of 5")
    with c5:
        kpi("🏷️", "Categories", f"{df[cols['category']].nunique():,}" if cols["category"] else "N/A", "unique")

    left, right = st.columns(2)

    with left:
        section("🏷️ Products per Category")
        if cols["category"]:
            top = df[cols["category"]].astype(str).value_counts().head(12).reset_index()
            top.columns = ["Category", "Products"]
            fig = px.bar(top, x="Products", y="Category", orientation="h",
                         color="Products", color_continuous_scale="Purples")
            fig.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
            st.plotly_chart(style_fig(fig), width="stretch")
        else:
            st.info("Map a category column in the sidebar.")

    with right:
        section("💲 Price Distribution")
        if cols["price"]:
            fig = px.histogram(df, x=cols["price"], nbins=40, color_discrete_sequence=[PALETTE[1]])
            st.plotly_chart(style_fig(fig), width="stretch")
        else:
            st.info("Map a price column in the sidebar.")

    left, right = st.columns(2)
    with left:
        section("🌐 Source Share")
        if cols["source"]:
            s = df[cols["source"]].astype(str).value_counts().reset_index()
            s.columns = ["Source", "Products"]
            fig = px.pie(s, names="Source", values="Products", hole=.55,
                         color_discrete_sequence=PALETTE)
            st.plotly_chart(style_fig(fig), width="stretch")
        elif cols["rating"]:
            fig = px.histogram(df, x=cols["rating"], nbins=20, color_discrete_sequence=[PALETTE[2]])
            st.plotly_chart(style_fig(fig), width="stretch")
    with right:
        section("🏆 Top 10 Brands by Product Count")
        if cols["brand"]:
            b = df[cols["brand"]].astype(str).value_counts().head(10).reset_index()
            b.columns = ["Brand", "Products"]
            fig = px.bar(b, x="Brand", y="Products", color="Products",
                         color_continuous_scale="Tealgrn")
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_fig(fig), width="stretch")

# ============================================================================
# PAGE: EXPLORE CHARTS
# ============================================================================
elif page == "Explore Charts":
    if df.empty:
        st.info("No data matches the current filters.")
        st.stop()

    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])
                and df[c].nunique() <= 500]

    section("🎨 Chart Builder")
    f1, f2, f3, f4 = st.columns(4)
    chart_type = f1.selectbox("📈 Chart type",
                              ["Bar", "Scatter", "Box", "Violin", "Histogram", "Pie", "Treemap", "Heatmap"])
    x_col = f2.selectbox("X axis", cat_cols + num_cols if chart_type != "Scatter" else num_cols)
    y_col = f3.selectbox("Y axis", num_cols) if num_cols else None
    color_col = f4.selectbox("🎨 Colour by", ["(none)"] + cat_cols)
    color_arg = None if color_col == "(none)" else color_col

    g1, g2, g3 = st.columns(3)
    agg = g1.selectbox("🧮 Aggregation", ["mean", "median", "sum", "count", "max", "min"])
    top_n = g2.slider("🔢 Top N groups", 3, 50, 15)
    sort_desc = g3.toggle("⬇️ Sort descending", value=True)

    try:
        if chart_type in ("Bar", "Pie", "Treemap"):
            if y_col is None:
                st.warning("Need a numeric column for Y axis.")
                st.stop()
            grp = df.groupby(x_col, dropna=True)[y_col].agg(agg).reset_index()
            grp = grp.sort_values(y_col, ascending=not sort_desc).head(top_n)
            if chart_type == "Bar":
                fig = px.bar(grp, x=x_col, y=y_col, color=y_col, color_continuous_scale="Viridis")
            elif chart_type == "Pie":
                fig = px.pie(grp, names=x_col, values=y_col, hole=.4, color_discrete_sequence=PALETTE)
            else:
                fig = px.treemap(grp, path=[x_col], values=y_col, color=y_col,
                                 color_continuous_scale="Purples")
        elif chart_type == "Scatter":
            fig = px.scatter(df, x=x_col, y=y_col, color=color_arg, opacity=.75,
                             hover_data=[cols["name"]] if cols["name"] else None,
                             color_discrete_sequence=PALETTE)
        elif chart_type in ("Box", "Violin"):
            keep = df[x_col].value_counts().head(top_n).index
            sub = df[df[x_col].isin(keep)]
            fn = px.box if chart_type == "Box" else px.violin
            fig = fn(sub, x=x_col, y=y_col, color=color_arg or x_col, color_discrete_sequence=PALETTE)
        elif chart_type == "Histogram":
            fig = px.histogram(df, x=x_col, color=color_arg, nbins=40, color_discrete_sequence=PALETTE)
        else:  # Heatmap
            if len(num_cols) < 2:
                st.warning("Need at least 2 numeric columns.")
                st.stop()
            corr = df[num_cols].corr(numeric_only=True)
            fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="Tealrose", aspect="auto")
        st.plotly_chart(style_fig(fig, 520), width="stretch")
    except Exception as e:
        st.error(f"Could not draw this chart combination: {e}")

    section("🔗 Correlation Heatmap")
    if len(num_cols) >= 2:
        corr = df[num_cols].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", aspect="auto")
        st.plotly_chart(style_fig(fig, 460), width="stretch")

# ============================================================================
# PAGE: COMPARE BRANDS
# ============================================================================
elif page == "Compare Brands":
    if not cols["brand"]:
        st.warning("Map a **Brand** column in the sidebar (Column mapping) to use this page.")
        st.stop()

    all_brands = sorted(df_raw[cols["brand"]].dropna().astype(str).unique())
    if len(all_brands) < 2:
        st.warning("Need at least two brands in the data.")
        st.stop()

    counts = df_raw[cols["brand"]].astype(str).value_counts()
    all_brands = sorted(all_brands, key=lambda b: -counts.get(b, 0))

    s1, s2 = st.columns(2)
    brand_a = s1.selectbox("🟣 Brand A", all_brands, index=0)
    brand_b = s2.selectbox("🔵 Brand B", all_brands, index=1)

    if brand_a == brand_b:
        st.info("Pick two different brands to compare.")
        st.stop()

    # comparison uses the filtered data so global filters apply too
    base = df_raw if st.toggle("Ignore sidebar filters for this comparison", value=False) else df
    A = base[base[cols["brand"]].astype(str) == brand_a]
    B = base[base[cols["brand"]].astype(str) == brand_b]
    if A.empty or B.empty:
        st.warning("One of the brands has no products with the current filters.")
        st.stop()

    h1, h2, h3 = st.columns([5, 1, 5])
    h1.markdown(f'<div class="brand-card" style="background:{BRAND_A_COLOR}">🟣 {brand_a}</div>',
                unsafe_allow_html=True)
    h2.markdown('<div class="vs-badge">VS</div>', unsafe_allow_html=True)
    h3.markdown(f'<div class="brand-card" style="background:{BRAND_B_COLOR}">🔵 {brand_b}</div>',
                unsafe_allow_html=True)
    st.write("")

    def stats(d):
        return {
            "Products": len(d),
            "Avg Price": d[cols["price"]].mean() if cols["price"] else float("nan"),
            "Median Price": d[cols["price"]].median() if cols["price"] else float("nan"),
            "Avg Rating": d[cols["rating"]].mean() if cols["rating"] else float("nan"),
            "Avg Discount %": d[cols["discount"]].mean() if cols["discount"] else float("nan"),
            "Avg Stock": d[cols["stock"]].mean() if cols["stock"] else float("nan"),
            "Categories": d[cols["category"]].nunique() if cols["category"] else float("nan"),
        }

    sa, sb = stats(A), stats(B)

    # metric cards side by side
    section("📌 Head-to-Head Metrics")
    lower_is_better = {"Avg Price", "Median Price"}
    for metric in sa:
        a, b = sa[metric], sb[metric]
        c1, c2, c3 = st.columns([5, 1, 5])
        if pd.isna(a) and pd.isna(b):
            continue
        a_win = (a < b) if metric in lower_is_better else (a > b)
        b_win = (b < a) if metric in lower_is_better else (b > a)
        with c1:
            kpi("🟣", metric, fmt_num(a, 0 if metric in ("Products", "Categories") else 2),
                "🏆 better" if a_win else "")
        with c2:
            st.markdown('<div class="vs-badge" style="font-size:1rem">vs</div>', unsafe_allow_html=True)
        with c3:
            kpi("🔵", metric, fmt_num(b, 0 if metric in ("Products", "Categories") else 2),
                "🏆 better" if b_win else "")
        st.write("")

    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "💲 Price", "🏷️ Categories", "🥇 Top Products"])

    with tab1:
        metrics = [m for m in ["Avg Price", "Avg Rating", "Avg Discount %", "Avg Stock"]
                   if not (pd.isna(sa[m]) or pd.isna(sb[m]))]
        if metrics:
            # normalise each metric to 0-100 so the radar is readable
            ra, rb = [], []
            for m in metrics:
                mx = max(sa[m], sb[m]) or 1
                ra.append(sa[m] / mx * 100)
                rb.append(sb[m] / mx * 100)
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(r=ra + ra[:1], theta=metrics + metrics[:1], fill="toself",
                                          name=brand_a, line_color=BRAND_A_COLOR))
            fig.add_trace(go.Scatterpolar(r=rb + rb[:1], theta=metrics + metrics[:1], fill="toself",
                                          name=brand_b, line_color=BRAND_B_COLOR))
            fig.update_layout(title="Radar (each metric scaled to the higher brand = 100)",
                              polar=dict(bgcolor="rgba(255,255,255,0.03)"))
            st.plotly_chart(style_fig(fig, 480), width="stretch")

        comp = pd.DataFrame({"Metric": list(sa.keys()), brand_a: list(sa.values()),
                             brand_b: list(sb.values())}).dropna(how="all", subset=[brand_a, brand_b])
        st.dataframe(comp.style.format({brand_a: "{:,.2f}", brand_b: "{:,.2f}"}),
                     width="stretch", hide_index=True)

    with tab2:
        if cols["price"]:
            both = pd.concat([A.assign(_Brand=brand_a), B.assign(_Brand=brand_b)])
            c1, c2 = st.columns(2)
            fig = px.box(both, x="_Brand", y=cols["price"], color="_Brand", points="all",
                         color_discrete_map={brand_a: BRAND_A_COLOR, brand_b: BRAND_B_COLOR})
            fig.update_layout(title="Price spread", showlegend=False)
            c1.plotly_chart(style_fig(fig), width="stretch")
            fig = px.histogram(both, x=cols["price"], color="_Brand", barmode="overlay", opacity=.65,
                               nbins=30, color_discrete_map={brand_a: BRAND_A_COLOR, brand_b: BRAND_B_COLOR})
            fig.update_layout(title="Price distribution")
            c2.plotly_chart(style_fig(fig), width="stretch")
            if cols["rating"]:
                fig = px.scatter(both, x=cols["price"], y=cols["rating"], color="_Brand",
                                 hover_data=[cols["name"]] if cols["name"] else None,
                                 color_discrete_map={brand_a: BRAND_A_COLOR, brand_b: BRAND_B_COLOR})
                fig.update_layout(title="Price vs Rating")
                st.plotly_chart(style_fig(fig), width="stretch")
        else:
            st.info("Map a price column to see price charts.")

    with tab3:
        if cols["category"]:
            both = pd.concat([A.assign(_Brand=brand_a), B.assign(_Brand=brand_b)])
            cc = both.groupby([cols["category"], "_Brand"]).size().reset_index(name="Products")
            fig = px.bar(cc, x=cols["category"], y="Products", color="_Brand", barmode="group",
                         color_discrete_map={brand_a: BRAND_A_COLOR, brand_b: BRAND_B_COLOR})
            fig.update_layout(title="Products per category")
            st.plotly_chart(style_fig(fig, 480), width="stretch")
        else:
            st.info("Map a category column to see category charts.")

    with tab4:
        show = [c for c in [cols["name"], cols["category"], cols["price"], cols["rating"]] if c]
        sort_by = cols["rating"] or cols["price"]
        c1, c2 = st.columns(2)
        for col_ui, data, label, color in ((c1, A, brand_a, "🟣"), (c2, B, brand_b, "🔵")):
            with col_ui:
                st.markdown(f"**{color} {label} - top 10**")
                top = data.sort_values(sort_by, ascending=False).head(10) if sort_by else data.head(10)
                st.dataframe(top[show] if show else top, width="stretch", hide_index=True)

# ============================================================================
# PAGE: DATA EXPLORER
# ============================================================================
elif page == "Data Explorer":
    q = st.text_input("🔎 Search any text in the table", placeholder="e.g. lipstick, Nivea, laptop...")
    view = df
    if q:
        mask = view.astype(str).apply(lambda col: col.str.contains(q, case=False, na=False)).any(axis=1)
        view = view[mask]

    shown_cols = st.multiselect("🧱 Columns to show", list(view.columns), default=list(view.columns))
    st.dataframe(view[shown_cols], width="stretch", height=520)
    st.download_button("⬇️ Download as CSV", view[shown_cols].to_csv(index=False).encode("utf-8"),
                       file_name="products_filtered.csv", mime="text/csv")

    section("🧪 Data Quality Snapshot")
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi("🕳️", "Missing cells", f"{int(view.isna().sum().sum()):,}", "in current view")
    with c2:
        kpi("♻️", "Duplicate rows", f"{int(view.duplicated().sum()):,}", "exact duplicates")
    with c3:
        kpi("📐", "Shape", f"{view.shape[0]:,} × {view.shape[1]}", "rows × columns")
    miss = view.isna().mean().mul(100).round(1).reset_index()
    miss.columns = ["Column", "Missing %"]
    fig = px.bar(miss.sort_values("Missing %", ascending=False), x="Column", y="Missing %",
                 color="Missing %", color_continuous_scale="Reds")
    st.plotly_chart(style_fig(fig, 360), width="stretch")

# ============================================================================
# PAGE: PIPELINE
# ============================================================================
elif page == "Pipeline":
    st.markdown("Run the complete ETL + analytics pipeline (`main.py`) without leaving the dashboard.")
    script = st.text_input("📜 Pipeline script", value="main.py")
    if st.button("🚀 Run Pipeline"):
        if not os.path.exists(script):
            st.error(f"`{script}` not found. Place app.py in the same folder as main.py.")
        else:
            with st.spinner("Running pipeline... this can take a few minutes."):
                result = subprocess.run([sys.executable, script], capture_output=True,
                                        text=True, encoding="utf-8", errors="replace")
            if result.returncode == 0:
                st.success("✅ Pipeline finished successfully!")
                st.cache_data.clear()
            else:
                st.error("❌ Pipeline failed. See the output below and pipeline.log.")
            st.code(result.stdout[-6000:] or "(no output)")
            if result.stderr:
                st.code(result.stderr[-4000:])

    if os.path.exists("pipeline.log"):
        with st.expander("📄 View pipeline.log"):
            with open("pipeline.log", encoding="utf-8", errors="replace") as f:
                st.code("".join(f.readlines()[-60:]))
