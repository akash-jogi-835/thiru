import streamlit as st
import pandas as pd
import os
import shutil
from datetime import datetime
import plotly.express as px

# =============================
# CONFIG
# =============================
DATA_PATH = "data/Complete_Site_CDM_Master_Toolkit.xlsx"
BACKUP_PATH = "data/backup/"
LOG_PATH = "logs/activity_log.csv"

os.makedirs(BACKUP_PATH, exist_ok=True)
os.makedirs("logs", exist_ok=True)

# =============================
# SIMPLE LOGIN SYSTEM
# =============================
users = {
    "crc1": "site123",
    "crc2": "site123",
    "senior_crc": "admin123"
}

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("CRC System Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username in users and users[username] == password:
            st.session_state.authenticated = True
            st.session_state.user = username
            st.success("Login Successful")
        else:
            st.error("Invalid credentials")
    st.stop()

# =============================
# AUTO BACKUP (Daily)
# =============================
today_str = datetime.today().strftime("%Y-%m-%d")
backup_file = f"{BACKUP_PATH}backup_{today_str}.xlsx"

if not os.path.exists(backup_file):
    shutil.copy(DATA_PATH, backup_file)

# =============================
# LOAD DATA
# =============================
@st.cache_data
def load_sheet(sheet):
    return pd.read_excel(DATA_PATH, sheet_name=sheet)

subject_df = load_sheet("Subject Master")
visit_df = load_sheet("Visit Tracking Log")
query_df = load_sheet("Query Log")
safety_df = load_sheet("Safety Tracker")
deviation_df = load_sheet("Deviation Log")

today = pd.to_datetime(datetime.today())

# =============================
# QUERY AGING
# =============================
if "Query Date" in query_df.columns:
    query_df["Query Date"] = pd.to_datetime(query_df["Query Date"])
    query_df["Age"] = (today - query_df["Query Date"]).dt.days
    aging_30 = len(query_df[query_df["Age"] > 30])
else:
    aging_30 = 0

# =============================
# VISIT MONITOR
# =============================
if "Visit Date" in visit_df.columns:
    visit_df["Visit Date"] = pd.to_datetime(visit_df["Visit Date"])
    visit_df["Days_To_Visit"] = (visit_df["Visit Date"] - today).dt.days
    overdue_visits = visit_df[visit_df["Days_To_Visit"] < 0]
else:
    overdue_visits = pd.DataFrame()

# =============================
# AUDIT SCORE
# =============================
open_queries = len(query_df[query_df["Status"] != "Closed"]) if "Status" in query_df.columns else len(query_df)
total_deviations = len(deviation_df)

score = 100
score -= min(open_queries * 2, 20)
score -= min(total_deviations * 3, 20)
score -= min(len(overdue_visits) * 5, 30)
score = max(score, 0)

# =============================
# ACTIVITY LOG
# =============================
def log_action(action):
    log_entry = pd.DataFrame([{
        "User": st.session_state.user,
        "Action": action,
        "Timestamp": datetime.now()
    }])

    if os.path.exists(LOG_PATH):
        existing = pd.read_csv(LOG_PATH)
        updated = pd.concat([existing, log_entry], ignore_index=True)
        updated.to_csv(LOG_PATH, index=False)
    else:
        log_entry.to_csv(LOG_PATH, index=False)

# =============================
# DASHBOARD UI
# =============================
st.title("Clinical Research Site Operations Dashboard")
st.write(f"Logged in as: {st.session_state.user}")

col1, col2, col3 = st.columns(3)
col1.metric("Subjects", len(subject_df))
col2.metric("Open Queries", open_queries)
col3.metric("Audit Score", f"{score}%")

if aging_30 > 0:
    st.error("Queries older than 30 days detected")

if len(overdue_visits) > 0:
    st.warning("Overdue visits present")

st.subheader("Query Aging Distribution")
if "Age" in query_df.columns:
    fig = px.histogram(query_df, x="Age", nbins=10)
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Overdue Visits")
st.dataframe(overdue_visits, use_container_width=True)

if st.button("Refresh Data"):
    log_action("Refreshed Dashboard")
    st.success("Dashboard Refreshed")

if st.button("Logout"):
    log_action("Logged Out")
    st.session_state.authenticated = False
    st.experimental_rerun()