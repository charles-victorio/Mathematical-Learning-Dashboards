import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px


# Load & prep
df_all_classes = pd.read_csv("math_1_31a_31al.csv")
df_all_classes["ever_recieved_pell"] = df_all_classes["ever_recieved_pell"].replace("Unknown", "N")

st.set_page_config(page_title="Course Enrollment Dashboard", layout="wide")
st.title("Course Enrollment by URM & Pell Grant History")

tab_breakdown, tab_assoc = st.tabs(["Enrollment Breakdown", "URM–Pell Correlation"])

with tab_breakdown:

    # ---- Helpers for term ordering ----
    TERM_ORDER = {"F": 0, "W": 1, "S": 2}  # Fall, Winter, Spring within an academic year
    TERM_LABEL = {"F": "Fall", "W": "Winter", "S": "Spring"}

    def term_sort_key(term_label: str) -> tuple[str, int]:
        """Sort key like ('2018-19', 0) for 'Fall 2018-19'."""
        name, ay = term_label.split(" ", 1)
        inv = {v: k for k, v in TERM_LABEL.items()}
        return (ay, TERM_ORDER[inv[name]])

    selected_class = st.selectbox("Select course", df_all_classes["class"].unique())

    captions = {
        "Math 1":  "Enrollment broken down by URM and Pell status across quarters. Math 1 is offered every fall (with one extra winter section in 2018-19).",
        "Math 31A": "Enrollment broken down by URM and Pell status across quarters.",
        "Math 31AL": "Enrollment broken down by URM and Pell status across quarters.",
    }
    st.caption(captions[selected_class])

    # Toggles
    col_a, col_b = st.columns(2)
    with col_a:
        normalize = st.checkbox("Show as % of class instead of headcounts")
    with col_b:
        show_gaps = st.checkbox("Show empty quarters", value=False)

    df = df_all_classes[df_all_classes["class"] == selected_class].copy()

    # Build a quarter label, e.g. "Fall 2018-19" from term_cd like "18F"
    df["term_letter"] = df["term_cd"].str[-1]
    df["quarter"] = df["term_letter"].map(TERM_LABEL) + " " + df["academic_year"]

    # Group label
    df["group"] = df["urm"] + " / " + df["ever_recieved_pell"].map({"Y": "Pell", "N": "No Pell"})

    # Aggregate by quarter × group
    agg = (
        df.groupby(["quarter", "group"], as_index=False)["course_enrollment"]
        .sum()
    )

    if show_gaps:
        all_years = sorted(df_all_classes["academic_year"].unique())
        quarters = [
            f"{TERM_LABEL[t]} {ay}"
            for ay in all_years
            for t in ["F", "W", "S"]
        ]
    else:
        quarters = sorted(agg["quarter"].unique(), key=term_sort_key)

    groups = ["Not URM / No Pell", "Not URM / Pell", "URM / No Pell", "URM / Pell"]
    colors = {
        "Not URM / No Pell": "#7EC8E3",
        "Not URM / Pell":    "#0077B6",
        "URM / No Pell":     "#F4A261",
        "URM / Pell":        "#E63946",
    }

    # Pivot for easy access
    pivot = agg.pivot(index="quarter", columns="group", values="course_enrollment").fillna(0)
    pivot = pivot.reindex(quarters).fillna(0)
    for g in groups:
        if g not in pivot.columns:
            pivot[g] = 0
    totals = pivot[groups].sum(axis=1)
    pivot_pct = pivot[groups].div(totals.replace(0, np.nan), axis=0) * 100
    pivot_pct = pivot_pct.fillna(0)

    # Stacked bar
    st.subheader("Enrollment by Group")

    fig1 = go.Figure()
    for g in groups:
        fig1.add_trace(go.Bar(
            name=g,
            x=quarters,
            y=pivot_pct[g].round(1) if normalize else pivot[g],
            marker_color=colors[g],
            hovertemplate="%{x}<br>" + g + (": %{y}%<extra></extra>" if normalize else ": %{y} students<extra></extra>"),
        ))

    fig1.update_layout(
        barmode="stack",
        xaxis_title="Quarter",
        yaxis_title="Share of Enrollment (%)" if normalize else "Number of Students",
        yaxis=dict(range=[0, 100] if normalize else None),
        legend_title="Group",
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=60),
    )
    fig1.update_xaxes(showgrid=False, categoryorder="array", categoryarray=quarters)
    fig1.update_yaxes(gridcolor="#eeeeee")
    st.plotly_chart(fig1, use_container_width=True)

    # # Line chart — also respects the normalize toggle
    # st.subheader("How the Class Composition Has Changed Over Time?")

    # fig2 = go.Figure()
    # for g in groups:
    #     fig2.add_trace(go.Scatter(
    #         name=g,
    #         x=quarters,
    #         y=pivot_pct[g].round(1) if normalize else pivot[g],
    #         mode="lines+markers",
    #         marker=dict(size=8),
    #         line=dict(color=colors[g], width=2.5),
    #         hovertemplate="%{x}<br>" + g + (": %{y}%<extra></extra>" if normalize else ": %{y} students<extra></extra>"),
    #     ))

    # fig2.update_layout(
    #     xaxis_title="Quarter",
    #     yaxis_title="Share of Enrollment (%)" if normalize else "Number of Students",
    #     yaxis=dict(range=[0, 100] if normalize else None),
    #     legend_title="Group",
    #     plot_bgcolor="white",
    #     legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    #     margin=dict(t=60),
    #     hovermode="x unified",
    # )
    # fig2.update_xaxes(showgrid=False, categoryorder="array", categoryarray=quarters)
    # fig2.update_yaxes(gridcolor="#eeeeee")
    # st.plotly_chart(fig2, use_container_width=True)

    # Raw data expander
    with st.expander("View raw data"):
        st.write("Scroll down for more.")
        st.dataframe(df, use_container_width=True)


with tab_assoc:
    st.subheader("Phi Coefficient: URM ↔ Pell")
    st.markdown("I noticed `URM/No Pell` and `Not URM/Pell` were consistently low, so I wanted to see how the two variables were correlated.")
    st.caption(
        "Phi (φ) is the Pearson correlation between two binary variables. "
        "Ranges from −1 to +1. Positive values mean URM students are more likely "
        "to have received Pell; negative means less likely; 0 means independent."
    )

    scope = st.radio(
        "Scope",
        ["All classes pooled", "By class", "By class × academic year"],
        horizontal=True,
    )

    def phi_from_counts(sub: pd.DataFrame) -> tuple[float, int]:
        """Return signed phi and total n from a subset with course_enrollment counts."""
        ct = sub.pivot_table(
            index="urm",
            columns="ever_recieved_pell",
            values="course_enrollment",
            aggfunc="sum",
            fill_value=0,
        )
        for r in ["URM", "Not URM"]:
            if r not in ct.index:
                ct.loc[r] = 0
        for c in ["Y", "N"]:
            if c not in ct.columns:
                ct[c] = 0
        a = ct.loc["URM", "Y"]
        b = ct.loc["URM", "N"]
        c = ct.loc["Not URM", "Y"]
        d = ct.loc["Not URM", "N"]
        denom = np.sqrt((a + b) * (c + d) * (a + c) * (b + d))
        phi = (a * d - b * c) / denom if denom else np.nan
        return phi, int(a + b + c + d)

    if scope == "All classes pooled":
        phi, n = phi_from_counts(df_all_classes)
        col1, col2 = st.columns(2)
        col1.metric("Phi (φ)", f"{phi:+.3f}")
        col2.metric("Student-years (n)", f"{n:,}")

    elif scope == "By class":
        rows = []
        for cls, sub in df_all_classes.groupby("class"):
            phi, n = phi_from_counts(sub)
            rows.append({"class": cls, "phi": round(phi, 3), "n": n})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    else:
        rows = []
        for (cls, yr), sub in df_all_classes.groupby(["class", "academic_year"]):
            phi, n = phi_from_counts(sub)
            rows.append({"class": cls, "academic_year": yr, "phi": round(phi, 3), "n": n})
        result = pd.DataFrame(rows).sort_values(["class", "academic_year"])
        st.dataframe(result, use_container_width=True, hide_index=True)

    st.caption(
        "Note: students who appear in multiple years/classes are counted multiple times "
        "(student-years, not unique students). This technically violates the independence assumption, so use Phi as a descriptive effect size, not for inference."
    )