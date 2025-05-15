import streamlit as st
from metricas import mostrar_metricas
from cargar_equipo import mostrar_equipo

st.set_page_config(page_title="Equipo Ventas PJC", layout="wide")

# Mostrar métricas generales
mostrar_metricas()

# Separador visual
st.markdown("---")

# Mostrar tabla por equipo
mostrar_equipo()
