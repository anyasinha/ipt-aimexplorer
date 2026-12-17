import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(
    page_title="AIM Explorer | Instagram Prime Time",
    page_icon="📊",
    layout="wide",
)

PINK = "#E85D9E"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

st.markdown("""
<style>
    .stApp { background: #FFF9FC; }
    [data-testid="stMetric"] {
        background: white; padding: 16px; border-radius: 14px;
        border: 1px solid #F4D6E5;
    }
    h1, h2, h3 { color: #632747; }
    div[data-testid="stAlert"] { border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

st.title("AIM Explorer IPT Analytics")
st.caption("Instagram Prime Time · Find when AIM Explorer reaches the most people.")

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload an Instagram Insights CSV", type=["csv"])
    st.divider()
    st.subheader("Analysis settings")
    min_posts = st.number_input(
        "Minimum posts per time slot",
        min_value=1, max_value=20, value=2,
        help="Slots with fewer posts are marked as low confidence."
    )
    st.caption("All content types are included in this first version.")

@st.cache_data
def load_csv(file):
    return pd.read_csv(file)

def find_column(columns, terms):
    for col in columns:
        normalized = str(col).strip().lower().replace("_", " ")
        if any(term in normalized for term in terms):
            return col
    return columns[0] if len(columns) else None

if uploaded is None:
    st.info("Upload an Instagram Insights CSV to begin. Your file stays in this app session.")
    st.markdown("### What your CSV needs")
    st.write("At minimum, include a post publication date/time and the reach for each post.")
    st.markdown("""
    - **Publish date/time:** when the post was published.
    - **Reach:** unique accounts reached by that post.
    - **Impressions (optional):** total times the post was shown.
    - **Content type (optional):** Reel, carousel, photo, etc.
    """)
    st.markdown("### Important")
    st.write("Use post-level data, not daily account-level reach. Daily account reach can include people who saw more than one post, so it cannot be fairly assigned to a single post's publishing time.")
    st.stop()

try:
    raw = load_csv(uploaded)
except Exception as exc:
    st.error(f"Could not read this CSV: {exc}")
    st.stop()

if raw.empty:
    st.error("This CSV has no rows.")
    st.stop()

columns = list(raw.columns)
st.subheader("1. Match your Instagram Insights columns")
c1, c2, c3 = st.columns(3)

with c1:
    date_guess = find_column(columns, ["publish time", "published", "post date", "date"])
    date_col = st.selectbox("Publication date/time", columns, index=columns.index(date_guess))
with c2:
    reach_guess = find_column(columns, ["reach"])
    reach_col = st.selectbox("Reach", columns, index=columns.index(reach_guess))
with c3:
    impression_guess = next((c for c in columns if "impression" in str(c).lower()), None)
    impression_options = ["Not available"] + columns
    impression_default = impression_options.index(impression_guess) if impression_guess in columns else 0
    impression_col = st.selectbox("Impressions (optional)", impression_options, index=impression_default)

content_guess = next((c for c in columns if any(x in str(c).lower() for x in ["type", "format", "media"])), None)
content_options = ["Not available"] + columns
content_default = content_options.index(content_guess) if content_guess in columns else 0
content_col = st.selectbox("Content type (optional)", content_options, index=content_default)

st.caption("Check the preview below before running the analysis.")
st.dataframe(raw.head(8), use_container_width=True)

if st.button("Run IPT analysis", type="primary", use_container_width=True):
    data = pd.DataFrame()
    data["published_at"] = pd.to_datetime(raw[date_col], errors="coerce", dayfirst=False)
    data["reach"] = pd.to_numeric(
        raw[reach_col].astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    )
    if impression_col != "Not available":
        data["impressions"] = pd.to_numeric(
            raw[impression_col].astype(str).str.replace(",", "", regex=False),
            errors="coerce"
        )
    else:
        data["impressions"] = pd.NA

    if content_col != "Not available":
        data["content_type"] = raw[content_col].astype(str)
    else:
        data["content_type"] = "All content"

    data = data.dropna(subset=["published_at", "reach"])
    data = data[data["reach"] >= 0].copy()

    if data.empty:
        st.error("No usable rows found. Check that the date/time and reach columns are mapped correctly.")
        st.stop()

    # The export's timestamp is treated as the account's local publishing time.
    data["day"] = data["published_at"].dt.day_name()
    data["hour"] = data["published_at"].dt.hour
    data["time_slot"] = data["hour"].map(lambda h: f"{h:02d}:00–{(h+1)%24:02d}:00")

    summary = (
        data.groupby(["day", "hour"], as_index=False)
        .agg(
            posts=("reach", "count"),
            avg_reach=("reach", "mean"),
            median_reach=("reach", "median"),
            total_reach=("reach", "sum"),
            avg_impressions=("impressions", "mean"),
        )
    )
    summary["day_order"] = summary["day"].map({d: i for i, d in enumerate(DAYS)})
    summary["ipt_score"] = (summary["avg_reach"] / summary["avg_reach"].max() * 100).round(1)
    summary["confidence"] = summary["posts"].apply(
        lambda n: "Good sample" if n >= min_posts else "Low sample"
    )

    eligible = summary[summary["posts"] >= min_posts].copy()
    st.session_state["ipt_data"] = data
    st.session_state["ipt_summary"] = summary
    st.session_state["ipt_eligible"] = eligible
    st.session_state["ipt_min_posts"] = min_posts

if "ipt_summary" not in st.session_state:
    st.stop()

data = st.session_state["ipt_data"]
summary = st.session_state["ipt_summary"]
eligible = st.session_state["ipt_eligible"]

st.divider()
st.subheader("2. Instagram Prime Time results")

if eligible.empty:
    st.warning(
        f"No day-and-hour slot has {min_posts} or more posts yet. "
        "Lower the minimum sample setting or collect more post data."
    )
    ranked = summary.sort_values("avg_reach", ascending=False)
else:
    ranked = eligible.sort_values(["avg_reach", "posts"], ascending=[False, False])

best = ranked.iloc[0]
total_posts = len(data)
avg_reach = data["reach"].mean()
total_reach = data["reach"].sum()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Posts analyzed", f"{total_posts:,}")
m2.metric("Average reach per post", f"{avg_reach:,.0f}")
m3.metric("Total post reach", f"{total_reach:,.0f}")
m4.metric("Top time slot", f"{best['day'][:3]} · {int(best['hour']):02d}:00")

st.markdown("### Weekly reach heatmap")
st.caption("Each cell shows average reach per post for that day and publishing hour. Blank cells mean there is no data.")
pivot = summary.pivot(index="hour", columns="day", values="avg_reach")
pivot = pivot.reindex(index=range(24), columns=DAYS)
fig = px.imshow(
    pivot,
    labels=dict(x="Day of week", y="Publishing hour", color="Average reach"),
    x=DAYS,
    y=[f"{h:02d}:00" for h in range(24)],
    color_continuous_scale=["#FCE7F3", "#F9A8D4", "#E85D9E", "#831843"],
    aspect="auto",
)
fig.update_layout(
    plot_bgcolor="white", paper_bgcolor="white",
    margin=dict(l=10, r=10, t=20, b=10),
    coloraxis_colorbar_title="Avg. reach",
)
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.markdown("### Best-performing time slots")
    display = ranked.head(10).copy()
    display["Time"] = display["hour"].map(lambda h: f"{int(h):02d}:00")
    display["Average reach"] = display["avg_reach"].round(0).astype(int)
    display["Posts"] = display["posts"].astype(int)
    display["IPT score"] = display["ipt_score"].map(lambda x: f"{x:.1f}/100")
    st.dataframe(
        display[["day", "Time", "Average reach", "Posts", "IPT score", "confidence"]]
        .rename(columns={"day": "Day", "confidence": "Sample quality"}),
        hide_index=True, use_container_width=True
    )
with right:
    st.markdown("### Average reach by day")
    day_summary = data.groupby("day", as_index=False).agg(
        avg_reach=("reach", "mean"), posts=("reach", "count")
    )
    day_summary["day_order"] = day_summary["day"].map({d: i for i, d in enumerate(DAYS)})
    day_summary = day_summary.sort_values("day_order")
    day_fig = px.bar(
        day_summary, x="day", y="avg_reach",
        labels={"day": "Day", "avg_reach": "Average reach per post"},
        color_discrete_sequence=[PINK],
    )
    day_fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(day_fig, use_container_width=True)

st.markdown("### Recommended posting window")
if len(eligible):
    st.success(
        f"Based on the current data, start by testing **{best['day']} at "
        f"{int(best['hour']):02d}:00**. This slot averaged "
        f"**{best['avg_reach']:,.0f} accounts reached per post** across "
        f"**{int(best['posts'])} posts**."
    )
else:
    st.info(
        f"The highest observed slot is {best['day']} at {int(best['hour']):02d}:00, "
        "but it does not meet your minimum sample threshold. Treat it as an early signal, not a firm recommendation."
    )

st.warning(
    "IPT is based on historical post performance, not proof that posting time caused higher reach. "
    "Post topic, format, audience, season and promotion can also affect reach. Test recommended slots and review results over time."
)

st.markdown("### Download your analysis")
csv = summary.sort_values(["day_order", "hour"]).to_csv(index=False).encode("utf-8")
st.download_button(
    "Download IPT results (CSV)",
    data=csv,
    file_name="aim_explorer_ipt_results.csv",
    mime="text/csv",
)
