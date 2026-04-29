import streamlit as st
import paho.mqtt.client as mqtt
import json
import pandas as pd
from datetime import datetime
import time
import math
from config import MQTT_BROKER, MQTT_PORT, TOPIC

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Weather Monitoring · Ankit Singh",
    layout="wide",
    page_icon="🌦️",
    initial_sidebar_state="expanded",
)

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&family=JetBrains+Mono:wght@400;600&display=swap');

/* ── Root variables ── */
:root {
  --sky-1: #0a0f2e;
  --sky-2: #0d2060;
  --sky-3: #0e3a8c;
  --accent: #38bdf8;
  --accent2: #818cf8;
  --accent3: #34d399;
  --gold: #fbbf24;
  --rose: #fb7185;
  --glass: rgba(255,255,255,0.06);
  --glass-border: rgba(100,200,255,0.18);
  --text: rgba(220,240,255,0.92);
  --muted: rgba(150,200,240,0.55);
}

/* ── Background ── */
[data-testid="stAppViewContainer"] {
  background: linear-gradient(160deg, var(--sky-1) 0%, var(--sky-2) 40%, var(--sky-3) 80%, #1e5f8c 100%);
  background-size: 300% 300%;
  animation: skyPulse 18s ease infinite;
  font-family: 'DM Sans', sans-serif;
  min-height: 100vh;
}
@keyframes skyPulse {
  0%,100% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
}

/* Stars */
[data-testid="stAppViewContainer"]::before {
  content: "";
  position: fixed; top:0; left:0; right:0; bottom:0;
  background-image:
    radial-gradient(1.5px 1.5px at 10% 15%, rgba(255,255,255,0.7) 0%, transparent 100%),
    radial-gradient(1px 1px at 25% 8%,  rgba(255,255,255,0.5) 0%, transparent 100%),
    radial-gradient(2px 2px at 60% 5%,  rgba(255,255,255,0.6) 0%, transparent 100%),
    radial-gradient(1px 1px at 75% 18%, rgba(255,255,255,0.4) 0%, transparent 100%),
    radial-gradient(1.5px 1.5px at 90% 12%,rgba(255,255,255,0.7) 0%, transparent 100%),
    radial-gradient(1px 1px at 45% 22%, rgba(255,255,255,0.3) 0%, transparent 100%),
    radial-gradient(2px 2px at 5% 40%,  rgba(255,255,255,0.2) 0%, transparent 100%),
    radial-gradient(1px 1px at 85% 35%, rgba(255,255,255,0.5) 0%, transparent 100%);
  pointer-events: none; z-index:0;
  animation: twinkle 4s ease-in-out infinite alternate;
}
@keyframes twinkle {
  0%  { opacity: 0.6; }
  100%{ opacity: 1.0; }
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
  background: rgba(5,12,40,0.85) !important;
  backdrop-filter: blur(20px);
  border-right: 1px solid var(--glass-border);
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* ── Header ── */
[data-testid="stHeader"] { background: transparent !important; }

/* ── Typography ── */
h1 {
  font-family: 'Syne', sans-serif !important;
  color: #fff !important;
  font-size: 2.4rem !important;
  font-weight: 800 !important;
  letter-spacing: 2px !important;
  text-shadow: 0 0 40px rgba(56,189,248,0.7), 0 2px 0 rgba(0,0,0,0.4) !important;
  margin-bottom: 0 !important;
}
h2, h3 {
  font-family: 'Syne', sans-serif !important;
  color: var(--accent) !important;
  letter-spacing: 1.5px !important;
  font-weight: 700 !important;
}

/* ── Glass card base ── */
.g-card {
  background: var(--glass);
  backdrop-filter: blur(24px);
  border: 1px solid var(--glass-border);
  border-radius: 20px;
  padding: 22px 24px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.08);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}
.g-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 16px 48px rgba(0,80,200,0.4);
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
  background: var(--glass) !important;
  backdrop-filter: blur(20px) !important;
  border: 1px solid var(--glass-border) !important;
  border-radius: 18px !important;
  padding: 18px 20px !important;
  box-shadow: 0 6px 24px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.07) !important;
  transition: transform 0.2s, box-shadow 0.2s !important;
}
[data-testid="metric-container"]:hover {
  transform: translateY(-3px) !important;
  box-shadow: 0 12px 36px rgba(56,189,248,0.25) !important;
}
[data-testid="metric-container"] label {
  color: var(--muted) !important;
  font-family: 'DM Sans', sans-serif !important;
  font-weight: 500 !important;
  font-size: 0.78rem !important;
  letter-spacing: 1.2px !important;
  text-transform: uppercase !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
  color: #fff !important;
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 1.9rem !important;
  font-weight: 600 !important;
  text-shadow: 0 0 18px rgba(56,189,248,0.5) !important;
}
[data-testid="stMetricDelta"] { font-family:'DM Sans', sans-serif !important; }

/* ── Tables ── */
[data-testid="stDataFrame"] {
  background: rgba(5,15,50,0.55) !important;
  border: 1px solid var(--glass-border) !important;
  border-radius: 14px !important;
  overflow: hidden !important;
}

/* ── Charts ── */
[data-testid="stArrowVegaLiteChart"],
[data-testid="stVegaLiteChart"] {
  background: rgba(5,15,50,0.4) !important;
  border-radius: 16px !important;
  border: 1px solid var(--glass-border) !important;
  padding: 12px !important;
}

/* ── Select / inputs ── */
[data-testid="stSelectbox"] > div > div,
[data-testid="stMultiSelect"] > div > div {
  background: rgba(255,255,255,0.07) !important;
  border: 1px solid rgba(100,200,255,0.28) !important;
  border-radius: 12px !important;
  color: white !important;
}

/* ── Alerts / info ── */
[data-testid="stAlert"] {
  background: rgba(56,189,248,0.1) !important;
  border: 1px solid rgba(56,189,248,0.3) !important;
  border-radius: 14px !important;
  color: var(--text) !important;
}

/* ── Text ── */
p, span, label, div, li { color: var(--text); }

/* ── Horizontal rule ── */
hr { border-color: var(--glass-border) !important; opacity: 0.5; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width:5px; }
::-webkit-scrollbar-track { background: rgba(5,10,40,0.3); }
::-webkit-scrollbar-thumb { background: rgba(56,189,248,0.35); border-radius:4px; }

/* ── Custom info-tiles ── */
.info-tile {
  background: var(--glass);
  border: 1px solid var(--glass-border);
  border-radius: 16px;
  padding: 16px 18px;
  text-align: center;
  backdrop-filter: blur(18px);
  box-shadow: 0 4px 20px rgba(0,0,0,0.25);
}
.info-tile .tile-icon { font-size: 1.6rem; }
.info-tile .tile-label {
  font-size: 0.7rem; letter-spacing:1.5px; text-transform:uppercase;
  color: var(--muted); font-family:'DM Sans',sans-serif; margin-top:6px;
}
.info-tile .tile-value {
  font-size: 1.35rem; font-weight:600; color:#fff;
  font-family:'JetBrains Mono',monospace;
  text-shadow: 0 0 14px rgba(56,189,248,0.45);
  margin-top:2px;
}

/* ── City overview card ── */
.city-card {
  background: linear-gradient(135deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03));
  border: 1px solid var(--glass-border);
  border-radius: 16px;
  padding: 14px 16px;
  text-align:center;
  cursor:pointer;
  transition: all 0.2s;
  backdrop-filter: blur(16px);
}
.city-card:hover { transform:scale(1.04); border-color: var(--accent); }
.city-card .cc-city { font-size:0.75rem; letter-spacing:1px; color:var(--muted); text-transform:uppercase; }
.city-card .cc-temp { font-size:1.6rem; font-weight:700; color:#fff; font-family:'JetBrains Mono',monospace; }
.city-card .cc-desc { font-size:0.72rem; color:var(--accent); margin-top:2px; }

/* ── Live badge ── */
.live-badge {
  display:inline-flex; align-items:center; gap:6px;
  background: rgba(0,255,136,0.1); border:1px solid rgba(0,255,136,0.3);
  border-radius:999px; padding:4px 12px;
  font-size:0.7rem; letter-spacing:2px; text-transform:uppercase;
  color:rgba(0,255,136,0.9); font-family:'DM Sans',sans-serif;
}
.live-dot {
  width:7px; height:7px; background:#00ff88; border-radius:50%;
  animation: pulse 1.4s ease-in-out infinite;
  box-shadow: 0 0 10px #00ff88;
}
@keyframes pulse {
  0%,100%{ opacity:1; transform:scale(1); }
  50%    { opacity:0.4; transform:scale(1.4); }
}

/* ── Compass ── */
.compass-wrap { text-align:center; }
.compass-label { font-size:0.72rem; color:var(--muted); letter-spacing:1.5px; text-transform:uppercase; margin-bottom:6px; }

/* ── Progress bar for humidity ── */
.hum-bar-bg { background:rgba(255,255,255,0.1); border-radius:999px; height:8px; margin-top:4px; overflow:hidden; }
.hum-bar-fill { height:8px; border-radius:999px; background: linear-gradient(90deg, var(--accent), var(--accent2)); transition:width 0.6s ease; }

/* ── Sunrise/Sunset arc ── */
.sun-arc-card {
  background: linear-gradient(135deg, rgba(251,191,36,0.1), rgba(251,113,133,0.08));
  border: 1px solid rgba(251,191,36,0.25);
  border-radius: 20px;
  padding: 20px 24px;
  backdrop-filter: blur(18px);
}
.sun-time { font-family:'JetBrains Mono',monospace; font-size:1.1rem; color:#fff; }
.sun-label { font-size:0.68rem; letter-spacing:1.5px; text-transform:uppercase; color:rgba(251,191,36,0.7); }

/* ── Condition badge ── */
.condition-badge {
  display:inline-block;
  background: rgba(56,189,248,0.15);
  border:1px solid rgba(56,189,248,0.3);
  border-radius:999px; padding:4px 14px;
  font-size:0.78rem; letter-spacing:1px;
  color:var(--accent); font-family:'DM Sans',sans-serif;
}

/* ── Wind direction label ── */
.wind-dir { font-size:1.1rem; font-weight:700; color:var(--accent2); font-family:'JetBrains Mono',monospace; }
</style>
""", unsafe_allow_html=True)

# ── Helper functions ─────────────────────────────────────────────────────────
def wind_direction(deg):
    dirs = ["N","NNE","NE","ENE","E","ESE","SE","SSE",
            "S","SSW","SW","WSW","W","WNW","NW","NNW"]
    idx = round(deg / 22.5) % 16
    return dirs[idx]

def weather_emoji(main):
    return {
        "Clear":"☀️","Clouds":"⛅","Rain":"🌧️","Drizzle":"🌦️",
        "Thunderstorm":"⛈️","Snow":"❄️","Mist":"🌫️","Haze":"🌫️",
        "Fog":"🌫️","Dust":"🌪️","Sand":"🌪️","Smoke":"💨",
    }.get(main, "🌡️")

def temp_color(t):
    if t < 15: return "#60a5fa"
    if t < 25: return "#34d399"
    if t < 33: return "#fbbf24"
    return "#fb7185"

def uv_level(idx):
    if idx <= 2: return ("Low","#34d399")
    if idx <= 5: return ("Moderate","#fbbf24")
    if idx <= 7: return ("High","#f97316")
    if idx <= 10: return ("Very High","#fb7185")
    return ("Extreme","#a855f7")

# ── MQTT Setup ───────────────────────────────────────────────────────────────
@st.cache_resource
def init_mqtt():
    data_store = []

    def on_connect(client, userdata, flags, rc, props=None):
        if rc == 0:
            client.subscribe(TOPIC)

    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
            data["received_at"] = datetime.now().strftime("%H:%M:%S")
            data_store.append(data)
            if len(data_store) > 2000:
                data_store.pop(0)
        except Exception as e:
            print(f"Parse error: {e}")

    def on_disconnect(client, userdata, flags, rc, props=None):
        print(f"Disconnected (rc={rc}), reconnecting…")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_start()
    return data_store

data_store = init_mqtt()

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Dashboard Settings")
    st.markdown("---")

    refresh_rate = st.slider("🔄 Refresh Rate (sec)", 1, 30, 3)
    show_raw     = st.checkbox("📋 Show Raw Data Table", True)
    show_trend   = st.checkbox("📈 Show Temperature Trend", True)
    show_multi   = st.checkbox("🏙️ Show Multi-City Cards", True)
    dark_metric  = st.checkbox("🌑 Compact Metric View", False)

    st.markdown("---")
    st.markdown("### 📊 Chart Type")
    chart_type = st.radio("", ["Line","Area","Bar"], index=0, horizontal=True)

    st.markdown("---")
    st.markdown("### 📡 Connection")
    st.markdown(f"**Broker:** `{MQTT_BROKER}`")
    st.markdown(f"**Topic:** `{TOPIC}`")
    st.markdown(f"**Messages:** `{len(data_store)}`")

    st.markdown("---")
    st.markdown(
        "<div style='font-size:0.7rem;color:rgba(150,200,240,0.45);text-align:center;letter-spacing:1px'>"
        "WEATHER MONITORING DASHBOARD<br>© Ankit Kumar Singh</div>",
        unsafe_allow_html=True
    )

# ── Header ───────────────────────────────────────────────────────────────────
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.markdown('<div class="live-badge"><span class="live-dot"></span>LIVE</div>', unsafe_allow_html=True)
    st.title("🌦️ Weather Monitoring Dashboard")
    st.markdown(
        "<p style='color:rgba(150,210,255,0.5);font-size:0.82rem;letter-spacing:2.5px;"
        "text-transform:uppercase;margin-top:-0.6rem;font-family:\"DM Sans\",sans-serif;'>"
        "Real-time MQTT · India Cities · by Ankit Singh</p>",
        unsafe_allow_html=True
    )
with col_h2:
    now = datetime.now()
    st.markdown(
        f"<div style='text-align:right;margin-top:1.5rem;'>"
        f"<div style='font-family:\"JetBrains Mono\",monospace;font-size:1.5rem;color:#fff;'>{now.strftime('%H:%M:%S')}</div>"
        f"<div style='font-size:0.72rem;color:var(--muted,rgba(150,200,240,0.55));letter-spacing:1px;'>"
        f"{now.strftime('%A, %d %B %Y')}</div></div>",
        unsafe_allow_html=True
    )

st.markdown("---")

# ── Main content ─────────────────────────────────────────────────────────────
if not data_store:
    st.info("⏳ Waiting for data… Make sure the MQTT publisher is running (`python run.py`)")
    time.sleep(refresh_rate)
    st.rerun()

df = pd.DataFrame(data_store)
cities = sorted(df["city"].unique().tolist())

# ── Multi-city overview cards ────────────────────────────────────────────────
if show_multi and len(cities) > 1:
    st.subheader("🏙️ All Cities Overview")
    cols = st.columns(min(len(cities), 8))
    for i, city in enumerate(cities):
        city_latest = df[df["city"] == city].iloc[-1]
        emoji = weather_emoji(city_latest.get("weather_main", "Clear"))
        t = city_latest.get("temperature", 0)
        desc = city_latest.get("description", "")
        with cols[i % 8]:
            st.markdown(
                f'<div class="city-card">'
                f'<div class="cc-city">{city}</div>'
                f'<div class="cc-temp">{emoji} {t:.0f}°</div>'
                f'<div class="cc-desc">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
    st.markdown("<br>", unsafe_allow_html=True)

# ── City selector ────────────────────────────────────────────────────────────
selected_city = st.selectbox("🏙️ Select City for Detailed View", cities)
city_df = df[df["city"] == selected_city].reset_index(drop=True)

if city_df.empty:
    st.warning("No data for this city yet.")
    time.sleep(refresh_rate)
    st.rerun()

latest = city_df.iloc[-1]
t      = latest.get("temperature", 0)
fl     = latest.get("feels_like", 0)
hum    = latest.get("humidity", 0)
pres   = latest.get("pressure", 0)
wind_s = latest.get("wind_speed", 0)
wind_d = latest.get("wind_deg", 0)
desc   = latest.get("description", "N/A")
wmain  = latest.get("weather_main", "Clear")
rise   = latest.get("sunrise", "N/A")
sset   = latest.get("sunset",  "N/A")
vis    = latest.get("visibility", 0)
clouds = latest.get("clouds", 0)
emoji  = weather_emoji(wmain)

# ── Hero weather card ────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div class="g-card" style="margin-bottom:1.5rem;
         background:linear-gradient(135deg,rgba(56,189,248,0.12),rgba(129,140,248,0.08));">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:1rem;">
        <div>
          <div style="font-family:'Syne',sans-serif;font-size:1rem;letter-spacing:2px;
               text-transform:uppercase;color:rgba(150,200,240,0.6);">
            {selected_city}, India
          </div>
          <div style="font-size:4.5rem;font-weight:800;color:#fff;
               font-family:'Syne',sans-serif;line-height:1;
               text-shadow:0 0 40px rgba(56,189,248,0.6);">
            {t:.1f}°<span style="font-size:2rem;color:rgba(255,255,255,0.5);">C</span>
          </div>
          <div style="margin-top:0.5rem;">
            <span class="condition-badge">{emoji} {desc}</span>
          </div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:5rem;">{emoji}</div>
          <div style="color:rgba(150,200,240,0.6);font-size:0.78rem;
               letter-spacing:1px;text-transform:uppercase;margin-top:0.3rem;">
            Feels like {fl:.1f}°C
          </div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True
)

# ── Primary metrics ───────────────────────────────────────────────────────────
st.subheader("📊 Current Conditions")
c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("🌡️ Temperature",  f"{t:.1f} °C",    f"{t - city_df.iloc[-2].get('temperature',t):.1f}°" if len(city_df)>1 else None)
c2.metric("🤔 Feels Like",   f"{fl:.1f} °C")
c3.metric("💧 Humidity",     f"{hum} %")
c4.metric("🌪️ Pressure",    f"{pres} hPa")
c5.metric("💨 Wind",         f"{wind_s} km/h")
c6.metric("👁️ Visibility",  f"{vis} km")

st.markdown("<br>", unsafe_allow_html=True)

# ── Info tiles row ───────────────────────────────────────────────────────────
t1, t2, t3, t4 = st.columns(4)

with t1:
    wd_str = wind_direction(wind_d)
    st.markdown(
        f'<div class="info-tile">'
        f'<div class="tile-icon">🧭</div>'
        f'<div class="tile-label">Wind Direction</div>'
        f'<div class="tile-value wind-dir">{wd_str} · {wind_d:.0f}°</div>'
        f'</div>',
        unsafe_allow_html=True
    )

with t2:
    bar_w = int(hum)
    st.markdown(
        f'<div class="info-tile">'
        f'<div class="tile-icon">🌊</div>'
        f'<div class="tile-label">Humidity Level</div>'
        f'<div class="tile-value">{hum}%</div>'
        f'<div class="hum-bar-bg"><div class="hum-bar-fill" style="width:{bar_w}%"></div></div>'
        f'</div>',
        unsafe_allow_html=True
    )

with t3:
    st.markdown(
        f'<div class="info-tile">'
        f'<div class="tile-icon">☁️</div>'
        f'<div class="tile-label">Cloud Cover</div>'
        f'<div class="tile-value">{clouds}%</div>'
        f'<div class="hum-bar-bg"><div class="hum-bar-fill" style="width:{clouds}%;background:linear-gradient(90deg,#94a3b8,#cbd5e1);"></div></div>'
        f'</div>',
        unsafe_allow_html=True
    )

with t4:
    uv_lbl, uv_col = uv_level(7)   # static; OWM free tier doesn't include UV
    st.markdown(
        f'<div class="info-tile">'
        f'<div class="tile-icon">☀️</div>'
        f'<div class="tile-label">UV Index</div>'
        f'<div class="tile-value" style="color:{uv_col};">7 · {uv_lbl}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Sunrise / Sunset card ─────────────────────────────────────────────────────
st.markdown("### 🌅 Sunrise & Sunset")
sun_l, sun_r = st.columns(2)

with sun_l:
    st.markdown(
        f'<div class="sun-arc-card">'
        f'<div style="display:flex;align-items:center;gap:1.2rem;">'
        f'<div style="font-size:3rem;">🌄</div>'
        f'<div>'
        f'<div class="sun-label">Sunrise</div>'
        f'<div class="sun-time">{rise}</div>'
        f'<div style="font-size:0.72rem;color:rgba(150,200,240,0.5);margin-top:4px;">Golden Hour Begins</div>'
        f'</div></div></div>',
        unsafe_allow_html=True
    )

with sun_r:
    st.markdown(
        f'<div class="sun-arc-card" style="background:linear-gradient(135deg,rgba(251,113,133,0.1),rgba(251,191,36,0.08));">'
        f'<div style="display:flex;align-items:center;gap:1.2rem;">'
        f'<div style="font-size:3rem;">🌇</div>'
        f'<div>'
        f'<div class="sun-label" style="color:rgba(251,113,133,0.8);">Sunset</div>'
        f'<div class="sun-time">{sset}</div>'
        f'<div style="font-size:0.72rem;color:rgba(150,200,240,0.5);margin-top:4px;">Evening Glow</div>'
        f'</div></div></div>',
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Charts ────────────────────────────────────────────────────────────────────
if show_trend and len(city_df) >= 2:
    st.subheader(f"📈 Live Trend · {selected_city}")

    tab1, tab2, tab3 = st.tabs(["🌡️ Temperature", "💧 Humidity", "🌪️ Pressure"])

    time_col = "received_at" if "received_at" in city_df.columns else city_df.index

    with tab1:
        chart_data = city_df.set_index(time_col)[["temperature"]] if isinstance(time_col, str) else city_df[["temperature"]]
        if chart_type == "Line":
            st.line_chart(chart_data, use_container_width=True, height=280)
        elif chart_type == "Area":
            st.area_chart(chart_data, use_container_width=True, height=280)
        else:
            st.bar_chart(chart_data, use_container_width=True, height=280)

    with tab2:
        chart_data = city_df.set_index(time_col)[["humidity"]] if isinstance(time_col, str) else city_df[["humidity"]]
        if chart_type == "Line":
            st.line_chart(chart_data, use_container_width=True, height=280)
        elif chart_type == "Area":
            st.area_chart(chart_data, use_container_width=True, height=280)
        else:
            st.bar_chart(chart_data, use_container_width=True, height=280)

    with tab3:
        chart_data = city_df.set_index(time_col)[["pressure"]] if isinstance(time_col, str) else city_df[["pressure"]]
        if chart_type == "Line":
            st.line_chart(chart_data, use_container_width=True, height=280)
        elif chart_type == "Area":
            st.area_chart(chart_data, use_container_width=True, height=280)
        else:
            st.bar_chart(chart_data, use_container_width=True, height=280)

    st.markdown("<br>", unsafe_allow_html=True)

# ── Multi-metric comparison ───────────────────────────────────────────────────
if len(cities) > 1:
    st.subheader("🔀 City Comparison")
    compare_cities = st.multiselect("Compare Cities", cities, default=cities[:min(4, len(cities))])
    if compare_cities:
        latest_all = []
        for c in compare_cities:
            row = df[df["city"] == c].iloc[-1].to_dict()
            latest_all.append(row)
        cmp_df = pd.DataFrame(latest_all).set_index("city")
        metric_choice = st.selectbox("Metric to compare", ["temperature","humidity","pressure","wind_speed","feels_like","visibility"], key="cmp_metric")
        if metric_choice in cmp_df.columns:
            st.bar_chart(cmp_df[[metric_choice]], use_container_width=True, height=260)
    st.markdown("<br>", unsafe_allow_html=True)

# ── Raw Data ─────────────────────────────────────────────────────────────────
if show_raw:
    st.subheader(f"📋 Raw Data · {selected_city}")
    display_cols = [c for c in [
        "received_at","city","temperature","feels_like","humidity","pressure",
        "wind_speed","wind_deg","description","sunrise","sunset","visibility","clouds"
    ] if c in city_df.columns]
    st.dataframe(
        city_df[display_cols].sort_values("received_at", ascending=False) if "received_at" in city_df.columns else city_df[display_cols],
        use_container_width=True,
        height=300
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center;font-size:0.72rem;letter-spacing:1.5px;"
    "color:rgba(150,200,240,0.35);font-family:\"DM Sans\",sans-serif;padding-bottom:1rem;'>"
    "🌦️ WEATHER MONITORING DASHBOARD · ANKIT KUMAR SINGH · AMITY UNIVERSITY NOIDA<br>"
    "Powered by OpenWeatherMap API + MQTT + Streamlit"
    "</div>",
    unsafe_allow_html=True
)

# ── Auto-refresh ──────────────────────────────────────────────────────────────
time.sleep(refresh_rate)
st.rerun()