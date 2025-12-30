import streamlit as st
import pandas as pd
import requests
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="Dashboard Cantidad Víctimas Art.18",
    page_icon="🛡️",
    layout="wide")

@st.cache_data
def cargar_datos_limpios():
    url = "https://datos.gob.cl/api/3/action/datastore_search?resource_id=41eba1a1-375f-4300-9057-0f75d93a4f33&limit=2000"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code == 200:
            data = response.json()
            df_raw = pd.DataFrame(data['result']['records'])
            
            id_vars = ['_id', 'Delitos segun Agrupacion por modernizacion']
            df = df_raw.melt(id_vars=id_vars, var_name='Region', value_name='Cantidad')

            df['Cantidad'] = pd.to_numeric(df['Cantidad'], errors='coerce')
            df = df.dropna(subset=['Cantidad'])
            df = df[df['Cantidad'] > 0]
            
            df = df.rename(columns={'Delitos segun Agrupacion por modernizacion': 'Tipo de Delito'})
            
            palabras_filtro = ['Total', 'FUENTES', 'se utilizó', 'del suceso']
            df = df[~df['Tipo de Delito'].str.contains('|'.join(palabras_filtro), case=False)]
            
            df = df[df['Region'].str.upper() != 'TOTAL GENERAL']
            df['Region'] = df['Region'].str.replace('REGION DE ', '').str.replace('REGION DEL ', '')
            
            return df
        return None
    except Exception:
        return None

df = cargar_datos_limpios()

if df is not None and not df.empty:
    col_logo, col_tit = st.columns([1, 6])
    with col_logo:
        st.image("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTRQdt0jQs8VpLQHCW5MeisIo00UZNS57jZ-A&s", width=100)
    with col_tit:
        st.title("Estadísticas Policiales - PDI Chile")
        st.markdown("**Personas asociadas a denuncias, Orden de investigar, instrucción particular, primeras diligencias y procedimientos por flagrancia en calidad de “víctima”, “denunciante y víctima” y “víctima menor de edad”, desagregadas por tipo de delito y región de la unidad. Datos comprende información desde el 01/01/2025 al 31/03/2025.**")
        st.markdown("<br><br>", unsafe_allow_html=True)
    with st.sidebar:
        st.header("Filtros")
        regiones = sorted(df['Region'].unique())
        reg_sel = st.multiselect("✅ Seleccione Regiones:", regiones, default=regiones[:5])
        st.divider()
        n_delitos_pie = st.slider("Cantidad de delitos en el gráfico:", 3, 10, 5)

    if reg_sel:
        df_filtrado = df[df['Region'].isin(reg_sel)]
        
        m1, m2, m3 = st.columns(3)
        m1.metric("Casos Totales", f"{int(df_filtrado['Cantidad'].sum()):,}")
        m2.metric("Regiones", len(reg_sel))
        m3.metric("Tipos de Delito", df_filtrado['Tipo de Delito'].nunique())

        st.divider()

        c1, c2 = st.columns(2)

        with c1:
            st.subheader("📍 Total por Región")
            df_reg = df_filtrado.groupby('Region')['Cantidad'].sum().sort_values()
            fig_bar, ax_bar = plt.subplots(figsize=(8, 6))
            ax_bar.barh(df_reg.index, df_reg.values, color='#1c3c5a')
            ax_bar.set_xlabel("Cantidad")
            plt.tight_layout()
            st.pyplot(fig_bar)

        with c2:
            st.subheader("📈 Distribución de Delitos")
            
            df_pie = df_filtrado.groupby('Tipo de Delito')['Cantidad'].sum().sort_values(ascending=False).head(n_delitos_pie)
            total_otros = df_filtrado.groupby('Tipo de Delito')['Cantidad'].sum().sort_values(ascending=False).iloc[n_delitos_pie:].sum()
            if total_otros > 0:
                df_pie['Otros'] = total_otros

            fig_pie, ax_pie = plt.subplots(figsize=(8, 6))
            colores = plt.cm.tab10(range(len(df_pie)))
            
            wedges, texts, autotexts = ax_pie.pie(
                df_pie.values, 
                autopct='%1.1f%%', 
                startangle=140, 
                colors=colores,
                pctdistance=0.85,
                textprops={'fontsize': 9, 'color': 'black'}
            )
            
            ax_pie.legend(wedges, df_pie.index,
                      title="Delitos",
                      loc="center left",
                      bbox_to_anchor=(1, 0, 0.5, 1))
            
            plt.tight_layout()
            st.pyplot(fig_pie)

        st.divider()

        with st.expander("Ver Tabla de Datos Detallada"):
            st.dataframe(df_filtrado, use_container_width=True)
    else:
        st.warning("Selecciona al menos una región.")
else:
    st.error("Error al cargar los datos.")