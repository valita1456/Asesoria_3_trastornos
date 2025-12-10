import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Monitor de Salud Mental - Urgencias",
    page_icon="🏥", 
    layout="wide"
)

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
    <style>
    .big-font {
        font-size:30px !important;
        font-weight: bold;
        color: #1D3557;
    }
    .subtitle-font {
        font-size:20px !important;
        font-style: italic;
        color: #457B9D;
    }
    </style>
    """, unsafe_allow_html=True)

# --- PALETA DE COLORES MEJORADA ---
COLOR_HISTORIA = '#1D3557'      # Azul Petróleo
COLOR_PRONOSTICO = '#E63946'    # Rojo Coral
COLOR_SOMBREADO = 'rgba(230, 57, 70, 0.15)' 
COLOR_PANDEMIA = 'rgba(168, 218, 220, 0.3)' 

# --- 1. CARGA DE DATOS ---
@st.cache_data
def cargar_datos():
    # A. Cargar Historia
    try:
        df_hist = pd.read_csv("df_hist_urgencias_trastornos_2020_2024.csv", encoding="utf-8")
        df_hist["fecha"] = pd.to_datetime(df_hist["fecha"])
    except FileNotFoundError:
        st.error("⚠️ Error Crítico: No encuentro el archivo 'df_hist_urgencias_trastornos_2020_2024.csv'.")
        st.stop()
    
    # B. Cargar Predicciones
    try:
        df_pred = pd.read_csv("df_pred_urgencias.csv", encoding="utf-8")
        df_pred["fecha"] = pd.to_datetime(df_pred["fecha"])
    except FileNotFoundError:
        st.warning("⚠️ Advertencia: No encontré 'df_pred_urgencias.csv'. Mostrando solo historia.")
        df_pred = pd.DataFrame()
    
    return df_hist, df_pred

df_hist, df_pred = cargar_datos()

# --- 2. BARRA LATERAL ---
st.sidebar.header("⚙️ Panel de Control")

lista_regiones = sorted(df_hist["Region"].unique().tolist())
if "Total País" in lista_regiones:
    lista_regiones.remove("Total País")
lista_regiones.insert(0, "Total País")

region_sel = st.sidebar.selectbox("Seleccione Territorio:", lista_regiones)

min_anio = int(df_hist["Año"].min())
max_anio = int(df_hist["Año"].max())
default_inicio = min_anio

anios_sel = st.sidebar.slider(
    "Periodo de Análisis:",
    min_anio,
    max_anio,
    (default_inicio, max_anio)
)

st.sidebar.markdown("---")
st.sidebar.info("Dashboard enfocado en la vigilancia epidemiológica de la Causa 40.")

# --- 3. FILTRADO ---
df_hist_zoom = df_hist[(df_hist["Año"] >= anios_sel[0]) & (df_hist["Año"] <= anios_sel[1])]

if region_sel == "Total País":
    df_hist_plot = df_hist_zoom[df_hist_zoom["Region"] == "Total País"]
    df_pred_plot = df_pred[df_pred["Region"] == "Total País"] if not df_pred.empty else pd.DataFrame()
else:
    df_hist_plot = df_hist_zoom[df_hist_zoom["Region"] == region_sel]
    df_pred_plot = df_pred[df_pred["Region"] == region_sel] if not df_pred.empty else pd.DataFrame()

# --- 4. TÍTULO ---
st.markdown("# 🏥 MONITOR ESTRATÉGICO DE URGENCIAS DE SALUD MENTAL")
st.markdown(f"### *Trastornos Neuróticos, Relacionados con el Estrés y Somatomorfos (Incluido el trastorno de Pánico)*")
st.markdown(f"**Análisis Semanal de Situación para: :blue[{region_sel}]**")
st.markdown("---")

# --- 5. KPIs ---
if not df_hist_plot.empty:
    ultimo_dato_real = df_hist_plot.iloc[-1]
    casos_actuales = int(ultimo_dato_real["Casos"])
    fecha_actual = ultimo_dato_real["fecha"].strftime("%d %b %Y")
    promedio_hist = int(df_hist_plot["Casos"].mean())
    
    penultimo_dato = df_hist_plot.iloc[-2] if len(df_hist_plot) >= 2 else None
    
    delta_val = ""
    if penultimo_dato is not None:
        delta = casos_actuales - int(penultimo_dato["Casos"])
        delta_val = f"{delta:+,}".replace(",", ".")

    col1, col2, col3, col4 = st.columns(4)
    
    col1.metric("📅 Cierre de Datos", fecha_actual)
    col2.metric(
        "🚨 Atenciones Última Semana", 
        f"{casos_actuales:,}".replace(",", "."), 
        delta=delta_val, 
        delta_color="inverse"
    )
    col3.metric("📉 Promedio Histórico Semanal", f"{promedio_hist:,}".replace(",", "."))
    
    if not df_pred_plot.empty:
        peak_proyectado = int(df_pred_plot["Casos"].max())
        col4.metric("🔮 Peak Proyectado (Próx. Periodo)", f"{peak_proyectado:,}".replace(",", "."))
    else:
        col4.metric("🔮 Peak Proyectado", "N/A")

st.divider()

# --- 6. GRÁFICO PRINCIPAL ---
st.subheader("📊 Tendencia Histórica y Proyección Futura")
st.markdown(f"Visualización de la demanda de urgencias. La línea <span style='color:{COLOR_PRONOSTICO}'><b>ROJA</b></span> indica la proyección futura esperada.", unsafe_allow_html=True)

fig = go.Figure()

# CAPA 1: Sombra de Confianza
if not df_pred_plot.empty:
    fig.add_trace(go.Scatter(
        x=pd.concat([df_pred_plot["fecha"], df_pred_plot["fecha"][::-1]]),
        y=pd.concat([df_pred_plot["Upper"], df_pred_plot["Lower"][::-1]]),
        fill="toself",
        fillcolor=COLOR_SOMBREADO,
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip",
        showlegend=True,
        name="Rango de Incertidumbre (IC 95%)"
    ))
    
# CAPA 2: Historia
fig.add_trace(go.Scatter(
    x=df_hist_plot["fecha"],
    y=df_hist_plot["Casos"],
    mode="lines",
    name="Historia Real",
    line=dict(color=COLOR_HISTORIA, width=2.5) 
))

# CAPA 3: Pronóstico
if not df_pred_plot.empty:
    fig.add_trace(go.Scatter(
        x=df_pred_plot["fecha"],
        y=df_pred_plot["Casos"],
        mode="lines",
        name="Proyección Modelo",
        line=dict(color=COLOR_PRONOSTICO, width=3.5, dash="solid")
    ))

# CAPA 4: Pandemia
fig.add_vrect(
    x0="2020-03-15", x1="2021-12-31",
    fillcolor=COLOR_PANDEMIA, 
    opacity=0.4,
    layer="below", line_width=0,
    annotation_text="Periodo COVID-19", 
    annotation_position="top left",
    annotation_font=dict(size=10, color="#457B9D")
)

fig.update_layout(
    xaxis_title="Eje Temporal",
    yaxis_title="Nº Atenciones de Urgencia",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    hovermode="x unified",
    height=600,
    template="plotly_white",
    yaxis=dict(tickformat=',.0f'),
    font=dict(family="Arial", size=12)
)

# CORRECCIÓN AQUÍ: width='stretch' en lugar de use_container_width=True
st.plotly_chart(fig, width='stretch')

# --- 7. GRÁFICO ESTACIONAL ---
st.subheader("🔄 Patrones Estacionales (Comparativa Anual)")

fig_season = px.line(
    df_hist_plot,
    x="Semana",
    y="Casos",
    color="Año",
    title="Comportamiento de la Curva Epidemiológica (Semana 1 a 52)",
    color_discrete_sequence=px.colors.qualitative.Safe 
)

fig_season.update_layout(
    xaxis_title="Semana Epidemiológica",
    yaxis_title="Nº Atenciones",
    hovermode="x unified",
    legend_title_text="Año"
)

# CORRECCIÓN AQUÍ: width='stretch'
st.plotly_chart(fig_season, width='stretch')

# --- 8. TABLA DE DATOS ---
with st.expander("📂 Desplegar Datos Tabulados"):
    tab1, tab2 = st.tabs(["📊 Datos de Proyección", "🗄️ Histórico"])
    
    with tab1:
        if not df_pred_plot.empty:
            df_display = (
                df_pred_plot[["fecha", "Region", "Casos", "Lower", "Upper"]]
                .rename(columns={"Casos": "Proyección", "Lower": "Mínimo Estimado", "Upper": "Máximo Estimado"})
            )
            # CORRECCIÓN AQUÍ: width='stretch' para st.dataframe (o use_container_width=True sigue siendo valido en dataframe, pero mejor unificar si da error)
            st.dataframe(
                df_display.style.format({
                    "Proyección": "{:.0f}", 
                    "Mínimo Estimado": "{:.0f}", 
                    "Máximo Estimado": "{:.0f}"
                }), use_container_width=True 
            )
        else:
            st.info("No hay proyección disponible.")
            
    with tab2:
        st.dataframe(
            df_hist_plot.sort_values("fecha", ascending=False).head(100),
            use_container_width=True
        )

    