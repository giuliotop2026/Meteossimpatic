# ==========================================
# SIMPATIC METEO - PIAZZATO BLINDATO
# TEMA LIGHT + INTERFACCIA CLASSICA ULTRA-CHIARA
# FIX ASSOLUTO ANTI-NAN + MODULO OCEANOGRAFICO
# ==========================================

import streamlit as st
import pandas as pd
import requests
import folium
from streamlit_folium import st_folium
from datetime import datetime
import time

# 1. CONFIGURAZIONE PAGINA
st.set_page_config(
    page_title="SIMPATIC METEO",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. STILE CSS LIGHT PROFESSIONAL
st.markdown("""
    <style>
    .main { background-color: #f8fafc; color: #1e293b; }
    h1, h2, h3 { color: #1e293b !important; font-family: 'Helvetica', sans-serif; font-weight: 700; }
    [data-testid="stMetric"] {
        background-color: #ffffff; border: 1px solid #e2e8f0; padding: 15px;
        border-radius: 12px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); border-left: 6px solid #10b981;
    }
    [data-testid="stMetricValue"] { color: #1e293b !important; font-weight: 800; font-size: 28px;}
    [data-testid="stMetricLabel"] { color: #64748b !important; font-size: 14px; font-weight: 600; }
    section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #e2e8f0; }
    </style>
""", unsafe_allow_html=True)

API_URL = "https://api.open-meteo.com/v1/forecast"
API_MARE = "https://marine-api.open-meteo.com/v1/marine"
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"

# SESSION STATE PER IL LUOGO
if "LATITUDE" not in st.session_state:
    st.session_state.LATITUDE = 40.828
if "LONGITUDE" not in st.session_state:
    st.session_state.LONGITUDE = 14.333
if "NOME_CITTA" not in st.session_state:
    st.session_state.NOME_CITTA = "SAN GIORGIO A CREMANO"

def OTTIENI_COORDINATE(CITTA):
    PARAMS_GEO = {
        "name": CITTA,
        "count": 1,
        "language": "it",
        "format": "json"
    }
    try:
        RES = requests.get(GEO_URL, params=PARAMS_GEO)
        RES.raise_for_status()
        DATA = RES.json()
        if "results" in DATA and len(DATA["results"]) > 0:
            return DATA["results"][0]["latitude"], DATA["results"][0]["longitude"], DATA["results"][0]["name"].upper()
        else:
            return None, None, None
    except:
        return None, None, None

@st.cache_data(ttl=60)
def SCANSIONA_ABISSO(LAT, LON):
    PARAMS = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "minutely_15": "precipitation",
        "models": "ecmwf_ifs04,gfs_seamless,icon_seamless",
        "timezone": "Europe/Rome",
        "forecast_days": 3
    }
    try:
        RESPONSE = requests.get(API_URL, params=PARAMS)
        RESPONSE.raise_for_status()
        return RESPONSE.json()
    except:
        return None

@st.cache_data(ttl=60)
def SCANSIONA_MARE(LAT, LON):
    PARAMS_MARE = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "wave_height",
        "timezone": "Europe/Rome",
        "forecast_days": 3
    }
    try:
        RESPONSE = requests.get(API_MARE, params=PARAMS_MARE)
        RESPONSE.raise_for_status()
        return RESPONSE.json()
    except:
        return None

def CALCOLA_CEMENTO(DF, TIPO):
    if TIPO == "TEMP":
        C1, C2, C3 = "temperature_2m_ecmwf_ifs04", "temperature_2m_gfs_seamless", "temperature_2m_icon_seamless"
    elif TIPO == "RAIN":
        C1, C2, C3 = "precipitation_ecmwf_ifs04", "precipitation_gfs_seamless", "precipitation_icon_seamless"
    elif TIPO == "WIND":
        C1, C2, C3 = "wind_speed_10m_ecmwf_ifs04", "wind_speed_10m_gfs_seamless", "wind_speed_10m_icon_seamless"

    for C in [C1, C2, C3]:
        if C not in DF.columns:
            DF[C] = 0.0
        DF[C] = pd.to_numeric(DF[C], errors='coerce').ffill().bfill()
    
    for C in [C1, C2, C3]:
        if DF[C].isna().any():
            ALTRE = [X for X in [C1, C2, C3] if X != C]
            DF[C] = DF[C].fillna(DF[ALTRE].mean(axis=1)).fillna(0.0)
            
    return (DF[C1] * 0.50) + (DF[C2] * 0.30) + (DF[C3] * 0.20)

def CALCOLA_CEMENTO_15MIN(DF):
    COLS = [c for c in DF.columns if 'precipitation' in c.lower()]
    if not COLS:
        return pd.Series(0.0, index=DF.index)
    for C in COLS:
        DF[C] = pd.to_numeric(DF[C], errors='coerce').ffill().bfill().fillna(0.0)
    return DF[COLS].mean(axis=1)

# SIDEBAR
st.sidebar.markdown("### 📍 CAMBIA COORDINATE")
CITTA_INPUT = st.sidebar.text_input("INSERISCI CITTÀ", value=st.session_state.NOME_CITTA)
if st.sidebar.button("SCANSIONA LUOGO", type="primary"):
    NUOVA_LAT, NUOVA_LON, NOME_REALE = OTTIENI_COORDINATE(CITTA_INPUT)
    if NUOVA_LAT and NUOVA_LON:
        st.session_state.LATITUDE = NUOVA_LAT
        st.session_state.LONGITUDE = NUOVA_LON
        st.session_state.NOME_CITTA = NOME_REALE
        st.cache_data.clear()
        st.sidebar.success(f"CANTIERE ALLINEATO: {NOME_REALE}")
    else:
        st.sidebar.error("ERRORE SULLA MAPPA.")

# INTERFACCIA PRINCIPALE
st.title("⚡ SIMPATIC METEO")
st.markdown(f"### 📍 **{st.session_state.NOME_CITTA}**")

DATI_GREGGI = SCANSIONA_ABISSO(st.session_state.LATITUDE, st.session_state.LONGITUDE)
DATI_MARE = SCANSIONA_MARE(st.session_state.LATITUDE, st.session_state.LONGITUDE)

if DATI_GREGGI:
    # ELABORAZIONE ORARIA BASE
    DF_ORARIO = pd.DataFrame(DATI_GREGGI["hourly"])
    DF_ORARIO["DATA_ORA"] = pd.to_datetime(DF_ORARIO["time"])
    DF_ORARIO["TEMP_CEMENTO"] = CALCOLA_CEMENTO(DF_ORARIO, "TEMP")
    DF_ORARIO["RAIN_CEMENTO"] = CALCOLA_CEMENTO(DF_ORARIO, "RAIN")
    DF_ORARIO["WIND_CEMENTO"] = CALCOLA_CEMENTO(DF_ORARIO, "WIND")
    
    # ELABORAZIONE ONDE MARINE
    DF_ORARIO["ONDE_MARE"] = 0.0 # SCUDO BASE SE ENTROTERRA
    if DATI_MARE and "hourly" in DATI_MARE and "wave_height" in DATI_MARE["hourly"]:
        DF_M = pd.DataFrame(DATI_MARE["hourly"])
        DF_M["DATA_ORA"] = pd.to_datetime(DF_M["time"])
        DF_M = DF_M.rename(columns={"wave_height": "ONDE_MARE_RAW"})
        DF_ORARIO = pd.merge(DF_ORARIO, DF_M[["DATA_ORA", "ONDE_MARE_RAW"]], on="DATA_ORA", how="left")
        DF_ORARIO["ONDE_MARE"] = pd.to_numeric(DF_ORARIO["ONDE_MARE_RAW"], errors='coerce').ffill().bfill().fillna(0.0)
    
    # ELABORAZIONE 15 MINUTI
    DF_15MIN = pd.DataFrame(DATI_GREGGI["minutely_15"])
    DF_15MIN["DATA_ORA"] = pd.to_datetime(DF_15MIN["time"])
    DF_15MIN["RAIN_CEMENTO"] = CALCOLA_CEMENTO_15MIN(DF_15MIN)
    
    ORA_ATTUALE = pd.Timestamp.now(tz="Europe/Rome").tz_localize(None)
    
    # TAGLIO SUL FUTURO
    DF_ORARIO_FUTURO = DF_ORARIO[DF_ORARIO["DATA_ORA"] >= ORA_ATTUALE.floor('h')].copy()
    
    if not DF_ORARIO_FUTURO.empty:
        RIGA_LIVE = DF_ORARIO_FUTURO.iloc[0]
        
        # 1. CRUSCOTTO IMMEDIATO A 4 COLONNE
        C1, C2, C3, C4 = st.columns(4)
        C1.metric("🌡️ TEMP.", f"{RIGA_LIVE['TEMP_CEMENTO']:.1f} °C", "DATO REALE")
        C2.metric("🌧️ PIOGGIA", f"{RIGA_LIVE['RAIN_CEMENTO']:.2f} mm", "ASSOLUTA")
        C3.metric("💨 VENTO", f"{RIGA_LIVE['WIND_CEMENTO']:.1f} km/h", "STABILE")
        C4.metric("🌊 ONDE", f"{RIGA_LIVE['ONDE_MARE']:.2f} m", "MARE BLINDATO")
        
        st.markdown("---")
        
        # 2. VERDETTO CHIARO SULLA PIOGGIA
        st.markdown("### 🎯 VERDETTO DEL CANTIERE (PROSSIME 12 ORE)")
        DF_12_ORE = DF_ORARIO_FUTURO.head(12).copy()
        PIOGGIA_VERA = DF_12_ORE[DF_12_ORE['RAIN_CEMENTO'] > 0.2]
        
        if not PIOGGIA_VERA.empty:
            ORARI_PIOGGIA = ", ".join(PIOGGIA_VERA['DATA_ORA'].dt.strftime('%H:%M').tolist())
            st.error(f"🌧️ ATTENZIONE: IL MURO HA RILEVATO PIOGGIA VERA ALLE ORE: **{ORARI_PIOGGIA}**")
        else:
            st.success("☀️ CANTIERE BLINDATO: NESSUNA PIOGGIA NELLE PROSSIME 12 ORE.")
            
        st.markdown("---")
        
        # 3. TABELLA ORARIA (STILE APP CLASSICA) CON LE ONDE
        st.markdown("### 🕒 PREVISIONE ORARIA SEMPLIFICATA")
        DF_12_ORE['ORA'] = DF_12_ORE['DATA_ORA'].dt.strftime('%H:%M')
        DF_12_ORE['STATO'] = DF_12_ORE['RAIN_CEMENTO'].apply(lambda x: '🌧️ PIOVE' if x > 0.2 else '☁️/☀️ ASCIUTTO')
        
        DF_MOSTRA = DF_12_ORE[['ORA', 'STATO', 'TEMP_CEMENTO', 'RAIN_CEMENTO', 'ONDE_MARE']].copy()
        DF_MOSTRA['TEMP_CEMENTO'] = DF_MOSTRA['TEMP_CEMENTO'].map('{:.1f}'.format)
        DF_MOSTRA['RAIN_CEMENTO'] = DF_MOSTRA['RAIN_CEMENTO'].map('{:.2f}'.format)
        DF_MOSTRA['ONDE_MARE'] = DF_MOSTRA['ONDE_MARE'].map('{:.2f}'.format)
        DF_MOSTRA.columns = ['ORARIO', 'CONDIZIONE', 'TEMP (°C)', 'PIOGGIA (mm)', 'ONDE (m)']
        
        st.dataframe(DF_MOSTRA, use_container_width=True, hide_index=True)

        st.markdown("---")
        
        # 4. RADAR
        st.markdown("### 🗺️ RADAR ZONA")
        MAP = folium.Map(location=[st.session_state.LATITUDE, st.session_state.LONGITUDE], zoom_start=13, tiles="cartodbpositron")
        folium.Marker([st.session_state.LATITUDE, st.session_state.LONGITUDE], popup=f"<b>SIMPATIC METEO</b><br>{st.session_state.NOME_CITTA}", icon=folium.Icon(color="green", icon="info-sign")).add_to(MAP)
        st_folium(MAP, width=1200, height=300)

    time.sleep(60)
    st.rerun()
else:
    st.error("⚠️ SORGENTE INSTABILE. RIPRISTINO IN CORSO...")
    time.sleep(10)
    st.rerun()
    
