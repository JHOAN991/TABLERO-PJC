# metricas.py
import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import date
import calendar

def mostrar_metricas():
    # === CONFIGURACIÓN ===
    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
    service_account_info = dict(st.secrets["gcp_service_account"])
    CREDS = Credentials.from_service_account_info(service_account_info, scopes=SCOPES)
    client = gspread.authorize(CREDS)

    # === CARGA DE DATOS COMO TEXTO PARA EVITAR ERRORES DE CONVERSIÓN ===
    SPREADSHEET_ID = "1vN8Xe2TUbT3aCtoAIGx9u2uRUVsfs7aeNkBfbkXw7lA"
    SHEET_NAME = "GENERAL"
    SHEET_WINBACK = "Winback"

    sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)
    values = sheet.get_all_values()

    sheet_winback = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_WINBACK)
    values_winback = sheet_winback.get_all_values()

    df = pd.DataFrame(values[1:], columns=values[0])
    df_winback = pd.DataFrame(values_winback[1:], columns=values_winback[0])

    # === FUNCIONES DE LIMPIEZA ===
    def limpiar_df(df, columnas_a_normalizar):
        df.columns = [col.strip() for col in df.columns]
        for col in columnas_a_normalizar:
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper()
        return df

    def convertir_valor(valor_str):
        try:
            valor_str = valor_str.replace(".", "").replace(",", ".")
            return float(valor_str)
        except:
            return 0.0

    # Limpiar columnas
    df = limpiar_df(df, ["Tipo", "Etapa"])
    df_winback = limpiar_df(df_winback, ["Tipo"])

    # Convertir valores a numérico
    df["Valor numérico"] = df["Valor de la venta"].apply(convertir_valor)
    df_winback["Valor numérico"] = df_winback["Valor de la venta"].apply(convertir_valor)

    # === CÁLCULOS DE MÉTRICAS ===
    def porcentaje_avance_tiempo():
        hoy = date.today()
        año, mes = hoy.year, hoy.month
        _, dias_en_mes = calendar.monthrange(año, mes)
        dias_totales = [date(año, mes, d) for d in range(1, dias_en_mes + 1) if date(año, mes, d).weekday() != 6]
        dias_hasta_hoy = [d for d in dias_totales if d <= hoy]
        return len(dias_hasta_hoy) / len(dias_totales)

    avance_esperado = porcentaje_avance_tiempo()

    # Ventas Upgrade y Addons desde df GENERAL, solo con Etapa COMPLETADO
    ventas_upgrade = df[(df["Tipo"].isin(["UPGRADE", "ADDONS"])) & (df["Etapa"] == "COMPLETADO")]["Valor numérico"].sum()

    # Ventas Winback desde df_winback, sin filtrar Etapa porque no existe
    ventas_winback = df_winback["Valor numérico"].sum()

    # Metas y cumplimiento
    meta_upgrade = 17000
    meta_winback = 6000
    meta_total = meta_upgrade + meta_winback

    cumplimiento_upgrade = ventas_upgrade / meta_upgrade if meta_upgrade else 0
    cumplimiento_winback = ventas_winback / meta_winback if meta_winback else 0
    cumplimiento_total = (ventas_upgrade + ventas_winback) / meta_total if meta_total else 0

    # === INTERFAZ STREAMLIT ===
    st.title("Equipo Ventas PJC")
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        st.metric(label="Ventas Upgrade", value=f"${ventas_upgrade:,.2f}")
        st.metric(label="Ventas Winback", value=f"${ventas_winback:,.2f}")

    with col2:
        st.metric(label="% Cumplimiento Upgrade", value=f"{cumplimiento_upgrade*100:.1f}%", delta=f"{(cumplimiento_upgrade - avance_esperado)*100:.1f}%")
        st.metric(label="% Cumplimiento Winback", value=f"{cumplimiento_winback*100:.1f}%", delta=f"{(cumplimiento_winback - avance_esperado)*100:.1f}%")

    with col3:
        st.metric(label="Meta General (Completados)", value=f"${ventas_upgrade + ventas_winback:,.2f}")
        st.metric(label="% Cumplimiento Total", value=f"{cumplimiento_total*100:.1f}%", delta=f"{(cumplimiento_total - avance_esperado)*100:.1f}%")
