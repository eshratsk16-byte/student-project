import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# ---------------- Page setup ----------------
st.set_page_config(
    page_title="Payment Preferences | University Students",
    page_icon="📊",
    layout="wide"
)

DATA_FILE = Path(__file__).with_name("cleaned_student_payment_data.csv")

st.title("📊 Payment Method Preferences Among University Students")
st.caption("Interactive analysis of university students' payment preferences")

# ---------------- Load bundled dataset automatically ----------------
@st.cache_data
def load_data(file_path):
    data = pd.read_csv(file_path)
    data.columns = (
        data.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
    )
    data = data.dropna(how="all").drop_duplicates()

    for col in data.select_dtypes(include=["object"]).columns:
        data[col] = data[col].str.strip().replace("", np.nan)

    for col in data.select_dtypes(include=np.number).columns:
        if data[col].notna().any():
            data[col] = data[col].fillna(data[col].median())

    for col in data.select_dtypes(include=["object", "category"]).columns:
        mode = data[col].mode(dropna=True)
        data[col] = data[col].fillna(
            mode.iloc[0] if not mode.empty else "Unknown"
        )

    return data

if not DATA_FILE.exists():
    st.error(
        "Dataset file not found. Please add "
        "'cleaned_student_payment_data.csv' to the same GitHub repository "
        "as app.py, then reboot the Streamlit app."
    )
    st.stop()

try:
    df = load_data(DATA_FILE)
except Exception as exc:
    st.error(f"Could not load the dataset: {exc}")
    st.stop()

if df.empty:
    st.error("The dataset is empty. Please check the CSV file.")
    st.stop()

# ---------------- Sidebar filters ----------------
st.sidebar.title("Dashboard Filters")
st.sidebar.caption("Choose values to explore the dataset.")

filtered_df = df.copy()

filter_candidates = [
    "gender",
    "department",
    "year_level",
    "primary_payment_method",
    "preferred_payment_platform",
    "payment_frequency"
]

for col in filter_candidates:
    if col in filtered_df.columns:
        options = sorted(filtered_df[col].dropna().unique().tolist(), key=str)
        selected = st.sidebar.multiselect(
            col.replace("_", " ").title(),
            options=options,
            default=options,
            key=f"filter_{col}"
        )
        filtered_df = filtered_df[filtered_df[col].isin(selected)]

if st.sidebar.button("Reset all filters"):
    st.rerun()

if filtered_df.empty:
    st.warning("No records match the selected filters. Please change the filters.")
    st.stop()

# ---------------- Dataset note ----------------
st.info(
    "Dataset loaded automatically from the project repository. "
    "The current project dataset contains simulated records; it should not "
    "be described as real survey responses."
)

# ---------------- KPI cards ----------------
st.subheader("Key Performance Indicators")
c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Respondents", f"{len(filtered_df):,}")
c2.metric("Departments", filtered_df["department"].nunique()
          if "department" in filtered_df.columns else "N/A")
c3.metric("Payment Methods", filtered_df["primary_payment_method"].nunique()
          if "primary_payment_method" in filtered_df.columns else "N/A")
c4.metric("Digital Payment Users",
          f"{(filtered_df['uses_digital_payment'].astype(str).str.lower().isin(['yes', 'true', '1'])).sum():,}"
          if "uses_digital_payment" in filtered_df.columns else "N/A")

st.divider()

# ---------------- Dataset preview ----------------
with st.expander("Preview dataset"):
    st.dataframe(filtered_df, use_container_width=True)

# ---------------- Payment method preference ----------------
payment_col = "primary_payment_method"

if payment_col in filtered_df.columns:
    st.subheader("Payment Method Preferences")
    left, right = st.columns(2)

    payment_counts = (
        filtered_df[payment_col]
        .value_counts()
        .rename_axis("Payment Method")
        .reset_index(name="Students")
    )

    with left:
        fig = px.bar(
            payment_counts,
            x="Payment Method",
            y="Students",
            color="Payment Method",
            text="Students",
            title="Number of Students by Payment Method",
            template="plotly_white"
        )
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Number of Students")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.pie(
            payment_counts,
            names="Payment Method",
            values="Students",
            hole=0.45,
            title="Share of Preferred Payment Methods"
        )
        st.plotly_chart(fig, use_container_width=True)

# ---------------- Gender comparison ----------------
if {"gender", payment_col}.issubset(filtered_df.columns):
    st.subheader("Gender-wise Payment Preferences")
    gender_data = (
        filtered_df.groupby(["gender", payment_col])
        .size()
        .reset_index(name="Students")
    )
    fig = px.bar(
        gender_data,
        x="gender",
        y="Students",
        color=payment_col,
        barmode="group",
        text="Students",
        title="Payment Method Preference by Gender",
        template="plotly_white"
    )
    fig.update_layout(xaxis_title="Gender", yaxis_title="Number of Students")
    st.plotly_chart(fig, use_container_width=True)

# ---------------- Department comparison ----------------
if {"department", payment_col}.issubset(filtered_df.columns):
    st.subheader("Department-wise Payment Preferences")
    dept_data = (
        filtered_df.groupby(["department", payment_col])
        .size()
        .reset_index(name="Students")
    )
    fig = px.bar(
        dept_data,
        x="department",
        y="Students",
        color=payment_col,
        barmode="group",
        title="Payment Methods Across Departments",
        template="plotly_white"
    )
    fig.update_layout(xaxis_tickangle=-25, xaxis_title="Department",
                      yaxis_title="Number of Students")
    st.plotly_chart(fig, use_container_width=True)

# ---------------- Other survey insights ----------------
st.subheader("Other Survey Insights")

insight_columns = [
    ("payment_frequency", "Payment Frequency"),
    ("satisfaction_level", "Satisfaction Level"),
    ("security_concern", "Security Concerns"),
    ("ease_of_use", "Ease of Use"),
    ("most_common_transaction", "Most Common Transaction"),
    ("monthly_spending_range_bdt", "Monthly Spending Range"),
    ("transaction_issue_frequency", "Transaction Issue Frequency"),
    ("recommend_digital_payment", "Recommendation of Digital Payment")
]

available_insights = [(col, label) for col, label in insight_columns
                      if col in filtered_df.columns]

if available_insights:
    selected_col, selected_label = st.selectbox(
        "Select a survey topic",
        available_insights,
        format_func=lambda item: item[1]
    )

    insight_counts = (
        filtered_df[selected_col]
        .value_counts()
        .rename_axis("Response")
        .reset_index(name="Students")
    )

    chart_type = st.radio(
        "Select chart style",
        ["Bar Chart", "Pie Chart"],
        horizontal=True
    )

    if chart_type == "Bar Chart":
        fig = px.bar(
            insight_counts,
            x="Response",
            y="Students",
            color="Response",
            text="Students",
            title=f"{selected_label} Distribution",
            template="plotly_white"
        )
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Number of Students")
    else:
        fig = px.pie(
            insight_counts,
            names="Response",
            values="Students",
            hole=0.4,
            title=f"{selected_label} Distribution"
        )

    st.plotly_chart(fig, use_container_width=True)

# ---------------- Numeric analysis ----------------
numeric_cols = [
    col for col in filtered_df.select_dtypes(include=np.number).columns
    if col != "respondent_id"
]

if numeric_cols:
    st.subheader("Numerical Data Analysis")
    selected_numeric = st.selectbox("Choose a numerical variable", numeric_cols)
    fig = px.histogram(
        filtered_df,
        x=selected_numeric,
        marginal="box",
        title=f"Distribution of {selected_numeric.replace('_', ' ').title()}",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------- Correlation heatmap ----------------
if len(numeric_cols) >= 2:
    st.subheader("Correlation Analysis")
    correlation = filtered_df[numeric_cols].corr(numeric_only=True)
    fig = px.imshow(
        correlation,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlation Heatmap"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------- Download filtered data ----------------
st.divider()
st.subheader("Download Data")
csv_data = filtered_df.to_csv(index=False).encode("utf-8-sig")

st.download_button(
    "⬇️ Download Filtered Dataset",
    data=csv_data,
    file_name="filtered_student_payment_data.csv",
    mime="text/csv"
)

st.caption("Built with Streamlit, Pandas, NumPy and Plotly.")
