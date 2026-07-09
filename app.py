import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_workbook  # O directamente load_dotenv
from dotenv import load_dotenv

# Cargar las variables del archivo .env
load_dotenv()

st.set_page_config(page_title="Sistema de Auditoría de Nómina", layout="wide")
st.title("📊 Extractor y Filtro de Nómina Dinámico")

# Leer la URL oculta de forma segura
DATABASE_URL = os.getenv("DATABASE_URL")

@st.cache_resource
def conectar_bd():
    return create_engine(DATABASE_URL)

engine = conectar_bd()
# 2. Barra lateral para los controles principales
st.sidebar.header("Configuración del Reporte")
tipo_reporte = st.sidebar.selectbox(
    "Selecciona la vista:",
    ["Ver Empleados", "Ver Conceptos", "Cruzar Empleados con sus Conceptos"]
)

# 3. Cargar datos base según la elección usando consultas SQL eficaces
if tipo_reporte == "Ver Empleados":
    query = "SELECT * FROM empleados"
elif tipo_reporte == "Ver Conceptos":
    query = "SELECT * FROM conceptos"
else:
    # Cruzamos ambas tablas por la columna común num_cons
    query = """
        SELECT e.num_cons, e.nom_emp, e.rfc, c.perc_ded, c.concepto, c.importe 
        FROM empleados e
        JOIN conceptos c ON e.num_cons = c.num_cons
    """

df = pd.read_sql(query, engine)

# 4. Filtros dinámicos en la interfaz principal
st.subheader("🔍 Filtros aplicados")
col1, col2 = st.columns(2)

with col1:
    # Filtro de búsqueda por texto (ignora mayúsculas/minúsculas)
    buscar_nombre = st.text_input("Buscar por Nombre de Empleado o RFC:").upper()
    if buscar_nombre:
        if 'nom_emp' in df.columns:
            df = df[df['nom_emp'].str.contains(buscar_nombre, na=False) | df['rfc'].str.contains(buscar_nombre, na=False)]

with col2:
    # Si la tabla tiene importes, permitimos filtrar por rango numérico
    if 'importe' in df.columns:
        min_import, max_import = float(df['importe'].min()), float(df['importe'].max())
        rango_precio = st.slider("Rango de Importe ($):", min_import, max_import, (min_import, max_import))
        df = df[(df['importe'] >= rango_precio[0]) & (df['importe'] <= rango_precio[1])]

# 5. Mostrar la tabla resultante en tiempo real
st.write(f"Resultados encontrados: **{len(df)}** registros.")
st.dataframe(df, use_container_width=True)

# 6. Generación y descarga del Excel personalizado
st.subheader("📥 Exportar Resultados")

# Convertir el DataFrame filtrado en un archivo binario de Excel en memoria
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
    df.to_excel(writer, index=False, sheet_name='Reporte_Filtrado')

st.download_button(
    label="📥 Descargar Reporte en Excel",
    data=buffer.getvalue(),
    file_name="reporte_nomina_personalizado.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)