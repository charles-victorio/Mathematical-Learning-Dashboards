import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="Course Enrollment Dashboard", layout="wide")
st.title("Course Enrollment by URM & Pell Grant History")
st.caption("Enrollment broken down by URM and Pell status across academic years. Math 1 is offered every fall. Note: the 2018-19 total includes a one-time winter section.")

# ── Load & prep ───────────────────────────────────────────────────────────────
df = pd.read_csv("math_1.csv")

# Collapse Unknown pell -> N (only 1 student, 2021-22)
df["ever_recieved_pell"] = df["ever_recieved_pell"].replace("Unknown", "N")

# Group label
df["group"] = df["urm"] + " / " + df["ever_recieved_pell"].map({"Y": "Pell", "N": "No Pell"})

# Aggregate by academic_year × group (sums Fall + Winter for 2018-19)
agg = (
    df.groupby(["academic_year", "group"], as_index=False)["course_enrollment"]
    .sum()
)

years = sorted(agg["academic_year"].unique())
groups = ["Not URM / No Pell", "Not URM / Pell", "URM / No Pell", "URM / Pell"]
colors = {
    "Not URM / No Pell": "#7EC8E3",
    "Not URM / Pell":    "#0077B6",
    "URM / No Pell":     "#F4A261",
    "URM / Pell":        "#E63946",
}

# Pivot for easy access
pivot = agg.pivot(index="academic_year", columns="group", values="course_enrollment").fillna(0)
pivot = pivot.reindex(years)
totals = pivot[groups].sum(axis=1)
pivot_pct = pivot[groups].div(totals, axis=0) * 100

# Stacked bar
st.subheader("Total Enrollment by Group")
normalize = st.checkbox("Show as % of class instead of headcounts")

fig1 = go.Figure()
for g in groups:
    if g in pivot.columns:
        fig1.add_trace(go.Bar(
            name=g,
            x=years,
            y=pivot_pct[g].round(1) if normalize else pivot[g],
            marker_color=colors[g],
            hovertemplate="%{x}<br>" + g + (": %{y}%<extra></extra>" if normalize else ": %{y} students<extra></extra>"),
        ))

fig1.update_layout(
    barmode="stack",
    xaxis_title="Academic Year",
    yaxis_title="Share of Enrollment (%)" if normalize else "Number of Students",
    yaxis=dict(range=[0, 100] if normalize else None),
    legend_title="Group",
    plot_bgcolor="white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(t=60),
)
fig1.update_xaxes(showgrid=False)
fig1.update_yaxes(gridcolor="#eeeeee")
st.plotly_chart(fig1, use_container_width=True)

# Line chart of proportions
st.subheader("How the Class Composition Has Changed Over Time?")

fig2 = go.Figure()
for g in groups:
    if g in pivot_pct.columns:
        fig2.add_trace(go.Scatter(
            name=g,
            x=years,
            y=pivot_pct[g].round(1),
            mode="lines+markers",
            marker=dict(size=8),
            line=dict(color=colors[g], width=2.5),
            hovertemplate="%{x}<br>" + g + ": %{y}%<extra></extra>",
        ))

fig2.update_layout(
    xaxis_title="Academic Year",
    yaxis_title="Share of Enrollment (%)",
    legend_title="Group",
    plot_bgcolor="white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(t=60),
    hovermode="x unified",
)
fig2.update_xaxes(showgrid=False)
fig2.update_yaxes(gridcolor="#eeeeee")
st.plotly_chart(fig2, use_container_width=True)

# ── Raw data expander ─────────────────────────────────────────────────────────
with st.expander("View raw data"):
    st.write("Scroll down for more.")
    st.dataframe(df, use_container_width=True)