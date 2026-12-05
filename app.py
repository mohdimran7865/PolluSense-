import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from typing import Optional

# --------------------------- Page setup ---------------------------
st.set_page_config(
    page_title="City Pollution Intelligence",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stApp {background: linear-gradient(135deg, #071b2b 0%, #102c3b 48%, #0c202c 100%); color: #f3f7fa;}
    [data-testid="stSidebar"] {background: #0a1c29;}
    .hero {padding: 1.35rem 1.5rem; border: 1px solid #315264; border-radius: 18px;
           background: linear-gradient(110deg, rgba(22,83,91,.72), rgba(19,45,65,.78)); margin-bottom: 1rem;}
    .hero h1 {margin: 0; color: #f5fbff; font-size: 2.25rem;}
    .hero p {color: #c5d8e2; margin: .45rem 0 0 0;}
    .metric-card {background: rgba(18,49,65,.88); border: 1px solid #315264;
                  border-radius: 15px; padding: 1rem 1.1rem; min-height: 120px;}
    .metric-label {color: #b8ced9; font-size: .9rem;}
    .metric-value {font-size: 2rem; font-weight: 750; color: #ffffff; line-height: 1.25;}
    .metric-note {color: #9bb6c5; font-size: .8rem; margin-top: .25rem;}
    .section-title {color: #eaf5fb; margin-top: .4rem;}
    .small-muted {color: #a9c0cc; font-size: .85rem;}
    .stAlert {border-radius: 12px;}
    div[data-testid="stExpander"] {border: 1px solid #315264; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

POLLUTANTS = {
    "pm2_5": ("PM2.5", "µg/m³", "Fine particulate matter"),
    "pm10": ("PM10", "µg/m³", "Coarse particulate matter"),
    "nitrogen_dioxide": ("Nitrogen dioxide (NO₂)", "µg/m³", "Traffic and combustion-related gas"),
    "ozone": ("Ozone (O₃)", "µg/m³", "Ground-level ozone"),
    "sulphur_dioxide": ("Sulphur dioxide (SO₂)", "µg/m³", "Often associated with fuel combustion"),
    "carbon_monoxide": ("Carbon monoxide (CO)", "µg/m³", "Combustion-related gas"),
}

@st.cache_data(ttl=1800, show_spinner=False)
def find_city(city: str):
    response = requests.get(
        GEO_URL,
        params={"name": city, "count": 8, "language": "en", "format": "json"},
        timeout=20,
    )
    response.raise_for_status()
    return response.json().get("results", [])

@st.cache_data(ttl=900, show_spinner=False)
def get_air_quality(latitude: float, longitude: float):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": ",".join([
            "european_aqi", "us_aqi", "pm10", "pm2_5",
            "carbon_monoxide", "nitrogen_dioxide",
            "sulphur_dioxide", "ozone",
        ]),
        "hourly": ",".join([
            "european_aqi", "us_aqi", "pm10", "pm2_5",
            "carbon_monoxide", "nitrogen_dioxide",
            "sulphur_dioxide", "ozone",
        ]),
        "timezone": "auto",
        "forecast_days": 2,
    }
    response = requests.get(AIR_URL, params=params, timeout=25)
    response.raise_for_status()
    return response.json()

def number(value, digits=1):
    try:
        if value is None:
            return "—"
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "—"

def aqi_category(aqi: Optional[float], standard="US"):
    if aqi is None:
        return ("Unavailable", "No AQI value returned")
    aqi = float(aqi)
    if standard == "US":
        bands = [
            (50, "Good", "Air quality is considered satisfactory."),
            (100, "Moderate", "Some unusually sensitive people may be affected."),
            (150, "Unhealthy for sensitive groups", "Sensitive groups may experience effects."),
            (200, "Unhealthy", "Some members of the general public may experience effects."),
            (300, "Very unhealthy", "Health alert: risk of health effects is increased."),
            (float("inf"), "Hazardous", "Health warning: everyone may be affected."),
        ]
    else:
        bands = [
            (50, "Good", "Minimal impact expected."),
            (100, "Satisfactory", "Minor breathing discomfort for sensitive people."),
            (200, "Moderate", "Breathing discomfort for people with lung, asthma or heart conditions."),
            (300, "Poor", "Breathing discomfort for many people on prolonged exposure."),
            (400, "Very poor", "Respiratory illness risk on prolonged exposure."),
            (float("inf"), "Severe", "Health effects may occur even among healthy people."),
        ]
    for upper, label, description in bands:
        if aqi <= upper:
            return label, description

def automated_advice(us_aqi, eu_aqi, current):
    """Transparent rule-based automated interpretation; not a medical diagnosis."""
    advice = []
    if us_aqi is not None:
        category, _ = aqi_category(us_aqi, "US")
        if us_aqi <= 50:
            advice.append(("🟢", "Air quality is good. Normal outdoor activities are generally fine."))
        elif us_aqi <= 100:
            advice.append(("🟡", "Air quality is moderate. People unusually sensitive to pollution should consider reducing prolonged, heavy outdoor exertion if they notice symptoms."))
        elif us_aqi <= 150:
            advice.append(("🟠", "Air is unhealthy for sensitive groups. Children and people with asthma or heart/lung conditions should limit prolonged outdoor exertion."))
        elif us_aqi <= 200:
            advice.append(("🔴", "Air is unhealthy. Consider moving strenuous activity indoors and reducing time near busy roads."))
        elif us_aqi <= 300:
            advice.append(("🟣", "Air is very unhealthy. Avoid strenuous outdoor activity and follow local public-health guidance."))
        else:
            advice.append(("⚫", "Air is hazardous. Stay indoors where possible, keep windows closed if outdoor air is polluted, and follow local official alerts."))

    pm25 = current.get("pm2_5")
    if pm25 is not None and pm25 > 35:
        advice.append(("🔎", f"PM2.5 is elevated ({number(pm25)} µg/m³). Fine particles can travel deep into the respiratory system."))
    pm10 = current.get("pm10")
    if pm10 is not None and pm10 > 100:
        advice.append(("🌫️", f"PM10 is elevated ({number(pm10)} µg/m³); dust and road activity may contribute."))
    if not advice:
        advice.append(("ℹ️", "The available readings do not trigger the dashboard's advisory thresholds. Continue checking official local updates."))
    advice.append(("⚠️", "This is automated educational guidance based on reported readings, not a medical diagnosis or emergency alert."))
    return advice

def show_metric(label, value, unit, note=""):
    st.markdown(
        f"""<div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-note">{unit}{(" · " + note) if note else ""}</div>
        </div>""",
        unsafe_allow_html=True,
    )

# --------------------------- Header ---------------------------
st.markdown("""
<div class="hero">
  <h1>🌍 City Pollution Intelligence</h1>
  <p>Explore live air-quality readings, pollutant levels, forecasts and automated environmental insights.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("🔎 Search a city")
    city_input = st.text_input("City name", value="Lucknow", placeholder="e.g. Delhi, Mumbai, London")
    st.caption("Search works for cities around the world.")
    st.divider()
    aqi_standard = st.radio("AQI scale for the main category", ["US", "European"], horizontal=True)
    st.caption("The dashboard displays both US AQI and European AQI when supplied by the data source.")
    st.divider()
    st.markdown("**Data source**")
    st.markdown("[Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api)")
    st.caption("Readings are model-based estimates and may differ from official monitoring stations.")

if not city_input.strip():
    st.info("Enter a city name in the sidebar to begin.")
    st.stop()

try:
    with st.spinner("Finding the city..."):
        places = find_city(city_input.strip())
    if not places:
        st.error("No matching city found. Check the spelling or try adding the state/country.")
        st.stop()

    # Select the first exact-ish result by default; allow user to choose among matches.
    def place_label(place):
        parts = [place.get("name", "Unknown")]
        for key in ("admin1", "country"):
            if place.get(key) and place[key] not in parts:
                parts.append(place[key])
        return ", ".join(parts)

    labels = [place_label(p) for p in places]
    selected_label = st.selectbox("Choose the correct location", labels, index=0)
    place = places[labels.index(selected_label)]
    lat, lon = place["latitude"], place["longitude"]

    with st.spinner("Loading air-quality data..."):
        data = get_air_quality(lat, lon)

    current = data.get("current", {})
    hourly = data.get("hourly", {})
    current_time = current.get("time", "Time unavailable")
    local_tz = data.get("timezone", "local time")
    us_aqi = current.get("us_aqi")
    eu_aqi = current.get("european_aqi")
    selected_aqi = us_aqi if aqi_standard == "US" else eu_aqi
    category, category_desc = aqi_category(selected_aqi, aqi_standard)

    st.markdown(f"### 📍 {selected_label}")
    st.caption(f"Coordinates: {lat:.3f}, {lon:.3f} · Local time zone: {local_tz} · Updated: {current_time}")

    # AQI overview
    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Air quality overview")
        show_metric(f"{aqi_standard} AQI", number(selected_aqi, 0), category, category_desc)
        if selected_aqi is not None:
            fig = px.bar(
                x=["AQI"], y=[selected_aqi], text=[number(selected_aqi, 0)],
                labels={"x": "", "y": "AQI value"},
                title=f"{aqi_standard} Air Quality Index",
            )
            fig.update_traces(marker_color="#42c7ad", textposition="outside")
            fig.update_layout(
                height=250, margin=dict(l=10, r=10, t=45, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#eaf5fb", yaxis=dict(gridcolor="#294858", rangemode="tozero"),
            )
            st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("AQI comparison")
        show_metric("US AQI", number(us_aqi, 0), aqi_category(us_aqi, "US")[0], "US EPA-style scale")
        st.write("")
        show_metric("European AQI", number(eu_aqi, 0), aqi_category(eu_aqi, "EU")[0], "European scale")

    st.divider()
    st.subheader("🧪 Current pollutant concentrations")
    st.caption("Concentrations are shown in micrograms per cubic metre (µg/m³), as returned by the API.")
    pollutant_keys = list(POLLUTANTS.keys())
    cols = st.columns(3)
    for i, key in enumerate(pollutant_keys):
        title, unit, description = POLLUTANTS[key]
        with cols[i % 3]:
            show_metric(title, number(current.get(key)), unit, description)

    st.divider()
    st.subheader("🤖 Automated pollution assistant")
    st.write("The assistant checks the latest AQI and pollutant values against transparent thresholds and generates a short, automatic interpretation.")
    for icon, message in automated_advice(us_aqi, eu_aqi, current):
        st.markdown(f"{icon} {message}")

    st.divider()
    st.subheader("📈 24-hour pollution trend")
    if hourly and hourly.get("time"):
        trend_metric = st.selectbox(
            "Choose a value to chart",
            ["US AQI", "European AQI", "PM2.5", "PM10", "Ozone", "Nitrogen dioxide"],
        )
        trend_map = {
            "US AQI": "us_aqi", "European AQI": "european_aqi",
            "PM2.5": "pm2_5", "PM10": "pm10",
            "Ozone": "ozone", "Nitrogen dioxide": "nitrogen_dioxide",
        }
        trend_key = trend_map[trend_metric]
        times = hourly.get("time", [])[:24]
        values = hourly.get(trend_key, [])[:24]
        frame = pd.DataFrame({"Time": times, trend_metric: values}).dropna()
        if not frame.empty:
            frame["Time"] = pd.to_datetime(frame["Time"])
            fig = px.line(frame, x="Time", y=trend_metric, markers=True, title=f"{trend_metric} — next 24 hours")
            fig.update_traces(line_width=3, line_color="#42c7ad")
            fig.update_layout(
                height=350, margin=dict(l=10, r=10, t=50, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#eaf5fb", xaxis=dict(gridcolor="#294858"),
                yaxis=dict(gridcolor="#294858"),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hourly values are available for this selection.")
    else:
        st.info("Hourly trend data is not available for this location.")

    with st.expander("ℹ️ How to understand the data"):
        st.markdown("""
        - **AQI:** An index that summarizes air pollution levels. Higher values generally indicate greater health concern.
        - **PM2.5:** Tiny airborne particles with a diameter of 2.5 micrometres or less.
        - **PM10:** Particles with a diameter of 10 micrometres or less.
        - **NO₂:** Nitrogen dioxide, commonly linked with road traffic and fuel combustion.
        - **O₃:** Ground-level ozone, which can form when pollutants react in sunlight.
        - **SO₂:** Sulphur dioxide, often produced by burning sulphur-containing fuels.
        - **CO:** Carbon monoxide, a gas produced by incomplete combustion.

        AQI scales and pollutant averaging periods differ by country. Do not compare values from different AQI systems as if they were identical.
        """)

    with st.expander("📚 Project methodology and limitations"):
        st.markdown("""
        **Workflow:** City name → geocoding service → latitude/longitude → air-quality API → metric display → automated rule checks → charts.

        **AI automation component:** This version uses an explainable, rule-based automated assistant. It does not pretend to be a generative AI model. Its rules are visible in `automated_advice()` in `app.py`. This is a reliable no-key option for a school project. You can later connect a generative AI API if your teacher requires an LLM.

        **Limitations:** Open-Meteo data is model-based and may not represent a sensor at the exact search location. Network access is required. Values can be delayed, revised or unavailable. For official public-health decisions, consult your local pollution-control authority.
        """)

    st.caption("Educational capstone project · Data provided by Open-Meteo · Please verify important information with official local sources.")

except requests.exceptions.Timeout:
    st.error("The data service took too long to respond. Please try again in a moment.")
except requests.exceptions.RequestException as exc:
    st.error("Could not retrieve data from the air-quality service. Check your internet connection and try again.")
    st.caption(f"Technical detail: {exc}")
except (KeyError, ValueError, TypeError) as exc:
    st.error("The service returned data in an unexpected format. Please try another city.")
    st.caption(f"Technical detail: {exc}")
