import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(
    page_title="Student Payment Preferences Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Student Payment Preferences Analytics")
st.caption("Interactive survey dashboard for university students")

# ---------- Load data ----------
st.sidebar.header("Data")
uploaded_file = st.sidebar.file_uploader(
    "Upload your survey CSV file",
    type=["csv"]
)

if uploaded_file is None:
    st.info("Upload your CSV file using the sidebar to open the dashboard.")
    st.stop()

try:
    df = pd.read_csv(uploaded_file)
except Exception as exc:
    st.error(f"Could not read this CSV file: {exc}")
    st.stop()

# ---------- Basic cleaning ----------
df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
    .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
)

df = df.dropna(how="all").drop_duplicates()

for col in df.select_dtypes(include=["object"]).columns:
    df[col] = df[col].str.strip()
    df[col] = df[col].replace("", np.nan)

# Fill missing values for display/analysis
for col in df.select_dtypes(include=np.number).columns:
    if df[col].notna().any():
        df[col] = df[col].fillna(df[col].median())

for col in df.select_dtypes(include=["object", "category"]).columns:
    modes = df[col].mode(dropna=True)
    df[col] = df[col].fillna(modes.iloc[0] if not modes.empty else "Unknown")

if df.empty:
    st.error("The uploaded CSV has no usable rows.")
    st.stop()

# ---------- Sidebar filters ----------
st.sidebar.header("Dashboard Filters")
filtered_df = df.copy()

categorical_cols = filtered_df.select_dtypes(
    include=["object", "category"]
).columns.tolist()

filter_cols = st.sidebar.multiselect(
    "Choose columns to filter",
    options=categorical_cols,
    default=[]
)

for col in filter_cols:
    values = sorted(filtered_df[col].dropna().unique().tolist(), key=str)
    selected_values = st.sidebar.multiselect(
        f"Select {col.replace('_', ' ').title()}",
        options=values,
        default=values,
        key=f"filter_{col}"
    )
    filtered_df = filtered_df[filtered_df[col].isin(selected_values)]

if filtered_df.empty:
    st.warning("No records match the selected filters. Change the filters in the sidebar.")
    st.stop()

# ---------- KPI cards ----------
st.subheader("Key Performance Indicators")
k1, k2, k3, k4 = st.columns(4)

k1.metric("Respondents", f"{len(filtered_df):,}")
k2.metric("Variables", f"{df.shape[1]:,}")
k3.metric(
    "Departments",
    filtered_df["department"].nunique()
    if "department" in filtered_df.columns else "N/A"
)
k4.metric(
    "Payment Methods",
    filtered_df["primary_payment_method"].nunique()
    if "primary_payment_method" in filtered_df.columns else "N/A"
)

st.divider()

# ---------- Dataset preview ----------
with st.expander("View dataset", expanded=False):
    st.dataframe(filtered_df, use_container_width=True)

# ---------- Payment method charts ----------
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
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.pie(
            payment_counts,
            names="Payment Method",
            values="Students",
            hole=0.42,
            title="Payment Method Share"
        )
        st.plotly_chart(fig, use_container_width=True)
else:
    st.warning(
        "The column 'primary_payment_method' was not found. "
        "The general categorical charts below can still be used."
    )

# ---------- Gender analysis ----------
if {"gender", payment_col}.issubset(filtered_df.columns):
    st.subheader("Gender-wise Payment Preferences")
    gender_table = pd.crosstab(
        filtered_df["gender"],
        filtered_df[payment_col]
    ).reset_index()

    gender_long = gender_table.melt(
        id_vars="gender",
        var_name="Payment Method",
        value_name="Students"
    )

    fig = px.bar(
        gender_long,
        x="gender",
        y="Students",
        color="Payment Method",
        barmode="group",
        title="Payment Method by Gender",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Department analysis ----------
if {"department", payment_col}.issubset(filtered_df.columns):
    st.subheader("Department-wise Payment Preferences")
    dept_table = pd.crosstab(
        filtered_df["department"],
        filtered_df[payment_col]
    ).reset_index()

    dept_long = dept_table.melt(
        id_vars="department",
        var_name="Payment Method",
        value_name="Students"
    )

    fig = px.bar(
        dept_long,
        x="department",
        y="Students",
        color="Payment Method",
        barmode="group",
        title="Payment Methods Across Departments",
        template="plotly_white"
    )
    fig.update_layout(xaxis_tickangle=-30)
    st.plotly_chart(fig, use_container_width=True)

# ---------- Other categorical charts ----------
st.subheader("Other Survey Insights")
insight_columns = [
    ("payment_frequency", "Payment Frequency"),
    ("satisfaction_level", "Satisfaction Level"),
    ("security_concern", "Security Concerns"),
    ("ease_of_use", "Ease of Use"),
    ("most_common_transaction", "Common Transaction Type"),
    ("monthly_spending_range_bdt", "Monthly Spending Range"),
    ("transaction_issue_frequency", "Transaction Issue Frequency"),
    ("recommend_digital_payment", "Recommendation of Digital Payment")
]

available_insights = [
    (col, label) for col, label in insight_columns
    if col in filtered_df.columns
]

if available_insights:
    selected_col, selected_label = st.selectbox(
        "Choose a survey variable",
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
        "Chart type",
        ["Bar chart", "Pie chart"],
        horizontal=True
    )

    if chart_type == "Bar chart":
        fig = px.bar(
            insight_counts,
            x="Response",
            y="Students",
            color="Response",
            text="Students",
            title=f"{selected_label} Distribution",
            template="plotly_white"
        )
        fig.update_layout(showlegend=False)
    else:
        fig = px.pie(
            insight_counts,
            names="Response",
            values="Students",
            hole=0.4,
            title=f"{selected_label} Distribution"
        )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No additional predefined survey columns were found.")

# ---------- Numeric distribution ----------
numeric_cols = filtered_df.select_dtypes(include=np.number).columns.tolist()

if numeric_cols:
    st.subheader("Numerical Data Distribution")
    selected_numeric = st.selectbox(
        "Choose a numerical variable",
        numeric_cols
    )

    fig = px.histogram(
        filtered_df,
        x=selected_numeric,
        marginal="box",
        title=f"Distribution of {selected_numeric.replace('_', ' ').title()}",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Correlation ----------
if len(numeric_cols) >= 2:
    st.subheader("Correlation Heatmap")
    corr = filtered_df[numeric_cols].corr()

    fig = px.imshow(
        corr,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlation Between Numerical Variables"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Download ----------
st.divider()
st.subheader("Download Filtered Data")
csv_data = filtered_df.to_csv(index=False).encode("utf-8-sig")

st.download_button(
    label="⬇️ Download filtered CSV",
    data=csv_data,
    file_name="filtered_student_payment_data.csv",
    mime="text/csv"
)

st.caption("Dashboard built with Streamlit, Pandas and Plotly.")
