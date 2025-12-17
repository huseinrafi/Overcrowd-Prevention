
import streamlit as st
from streamlit_autorefresh import st_autorefresh
import requests
import pandas as pd

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="Overcrowd Prevention Dashboard",
    layout="wide"
)

st_autorefresh(interval=3000, key="auto_refresh")

API_BASE = "http://127.0.0.1:8000"

st.title("Overcrowd Prevention Dashboard (Conceptual Demo)")

# =========================
# LOAD ALL VENUES
# =========================
def fetch_all_venues():
    try:
        r = requests.get(f"{API_BASE}/venues", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []

venues_data = fetch_all_venues()

if not venues_data:
    st.error("❌ FastAPI tidak mengirim data venue.")
    st.stop()

venue_ids = sorted(v["venue_id"] for v in venues_data)

selected = st.sidebar.selectbox("Pilih Venue", venue_ids)

# =========================
# GET SELECTED VENUE
# =========================
def get_venue(venue_id):
    r = requests.get(f"{API_BASE}/venues/{venue_id}")
    return r.json() if r.status_code == 200 else None

payload = get_venue(selected)

if not payload:
    st.error("Data venue tidak ditemukan.")
    st.stop()

# =========================
# DECISION LOGIC (SIMULATION)
# =========================
status = payload["status"]

is_critical = status == "CRITICAL"

safe_venues = [
    v["venue_id"]
    for v in venues_data
    if v["status"] == "SAFE" and v["venue_id"] != selected
]

# =========================
# WARNING / DECISION PANEL
# =========================
if is_critical:
    st.error("🚨 OVERCROWDING KRITIS TERDETEKSI", icon="⚠️")

    st.markdown(f"""
    ### Keputusan Operasional (Simulasi)
    - ❌ **Gate {selected} DITUTUP**
    - Status: **CRITICAL**
    """)

    if safe_venues:
        st.markdown("### Pengalihan Pengunjung ke Gate Aman")
        for v in safe_venues:
            st.success(f"➡️ Gate {v}")
    else:
        st.warning("⚠️ Tidak ada gate alternatif yang aman saat ini.")
else:
    st.success("✅ Venue dalam kondisi terkendali (SAFE / WARNING)")

st.divider()

# =========================
# LAYOUT
# =========================
col1, col2 = st.columns([1, 2])

# =========================
# LEFT PANEL — REAL-TIME
# =========================
with col1:
    st.subheader("Real-Time Status")

    st.metric("Venue ID", payload["venue_id"])
    st.metric("Current Count", payload["count"])
    st.metric("Status", payload["status"])
    st.metric("Max Capacity", payload["max_capacity"])
    st.metric("Detection Method", payload["method"])

    st.write("Confidence:", payload["confidence"])
    st.write("Last Update (UTC):", payload["event_time"])

# =========================
# RIGHT PANEL — HISTORICAL
# =========================
with col2:
    st.subheader("Historical Occupancy")

    resp = requests.get(
        f"{API_BASE}/venues/{selected}/history",
        params={"limit": 200}
    )

    if resp.status_code == 200:
        df = pd.DataFrame(resp.json())

        if df.empty:
            st.info("Belum ada data historis.")
        else:
            df["event_time"] = pd.to_datetime(df["event_time"])
            df = df.sort_values("event_time")

            st.line_chart(df.set_index("event_time")["count"])
            st.dataframe(df.tail(50))
    else:
        st.error("Gagal mengambil data historical dari API.")
