import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime, timedelta

# --- Page Config ---
st.set_page_config(
    page_title="SkyCast Analytics",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Constants ---
GEOCODING_API_URL = "https://geocoding-api.open-meteo.com/v1/search"
ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"

# --- Functions ---

@st.cache_data
def get_location(city_name):
    """
    Fetches latitude and longitude for a given city name using Open-Meteo Geocoding API.
    """
    if not city_name:
        return None
    
    try:
        response = requests.get(
            GEOCODING_API_URL, 
            params={"name": city_name, "count": 1, "language": "en", "format": "json"}
        )
        response.raise_for_status()
        data = response.json()
        
        if "results" in data and data["results"]:
            return data["results"][0]  # Return the first match
        else:
            return None
    except Exception as e:
        st.error(f"Error fetching location for {city_name}: {e}")
        return None

@st.cache_data
def get_weather_data(lat, lon, start_date, end_date):
    """
    Fetches daily max temperature data between start_date and end_date.
    """
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "daily": "temperature_2m_max",
            "timezone": "auto"
        }
        response = requests.get(ARCHIVE_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        if "daily" in data:
            df = pd.DataFrame(data["daily"])
            df['time'] = pd.to_datetime(df['time'])
            return df
        else:
            return pd.DataFrame()
            
    except Exception as e:
        st.error(f"Error fetching weather data: {e}")
        return pd.DataFrame()

# --- Main UI ---

st.title("🌤️ SkyCast Analytics")
st.markdown("Compare historical temperature data between two cities.")

# Sidebar for Inputs
with st.sidebar:
    st.header("Configuration")
    
    city_a_name = st.text_input("City A", value="New York")
    city_b_name = st.text_input("City B", value="London")
    
    # Date Range (Default last 30 days)
    today = datetime.now().date()
    start_date_default = today - timedelta(days=30)
    
    date_range = st.date_input(
        "Date Range",
        value=(start_date_default, today),
        max_value=today
    )

# --- Logic & Visualization ---

if len(date_range) == 2:
    start_date, end_date = date_range
    
    if st.button("Compare Cities", type="primary"):
        with st.spinner("Fetching data..."):
            # 1. Geocode Cities
            loc_a = get_location(city_a_name)
            loc_b = get_location(city_b_name)
            
            if not loc_a:
                st.error(f"Could not find location for City A: {city_a_name}")
            if not loc_b:
                st.error(f"Could not find location for City B: {city_b_name}")
                
            if loc_a and loc_b:
                # 2. Fetch Weather Data
                df_a = get_weather_data(loc_a["latitude"], loc_a["longitude"], start_date, end_date)
                df_b = get_weather_data(loc_b["latitude"], loc_b["longitude"], start_date, end_date)
                
                if not df_a.empty and not df_b.empty:
                    # Rename columns for clarity before merging/concatenating
                    df_a = df_a.rename(columns={"temperature_2m_max": f"{loc_a['name']} Max Temp (°C)"})
                    df_b = df_b.rename(columns={"temperature_2m_max": f"{loc_b['name']} Max Temp (°C)"})
                    
                    # Merge dataframes on time
                    df_merged = pd.merge(df_a[['time', f"{loc_a['name']} Max Temp (°C)"]], 
                                         df_b[['time', f"{loc_b['name']} Max Temp (°C)"]], 
                                         on='time', how='outer')
                    
                    # 3. Line Chart
                    st.subheader("Temperature Comparison")
                    
                    # Melt for Plotly
                    df_melted = df_merged.melt(id_vars=['time'], var_name='City', value_name='Max Temperature (°C)')
                    
                    fig = px.line(
                        df_melted, 
                        x='time', 
                        y='Max Temperature (°C)', 
                        color='City',
                        title=f"Max Daily Temperature: {loc_a['name']} vs {loc_b['name']}",
                        markers=True,
                        template="plotly_white" # Light mode friendly
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # 4. Data Table
                    st.subheader("Raw Data")
                    with st.expander("Show Data Table"):
                        st.dataframe(df_merged.sort_values(by='time', ascending=False), use_container_width=True)
                        
                else:
                    st.warning("No data found for the selected range.")
else:
    st.info("Please select a valid start and end date.")
