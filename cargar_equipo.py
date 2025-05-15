import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import date
import calendar

def mostrar_equipo():
    st.title("Reporte de Avance por Vendedor")

    # === CONFIGURACIÓN ===
    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
    service_account_info = dict(st.secrets["gcp_service_account"])
    CREDS = Credentials.from_service_account_info(service_account_info, scopes=SCOPES)
    client = gspread.authorize(CREDS)

    # === CARGA DE DATOS GENERAL ===
    SPREADSHEET_ID = "1vN8Xe2TUbT3aCtoAIGx9u2uRUVsfs7aeNkBfbkXw7lA"
    SHEET_GENERAL = "GENERAL"
    SHEET_WINBACK = "Winback"

    try:
        # Leer hoja GENERAL
        sheet_general = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_GENERAL)
        values_general = sheet_general.get_all_values()
        df_general = pd.DataFrame(values_general[1:], columns=values_general[0])
        
    except Exception as e:
        st.error(f"❌ Error al cargar hoja GENERAL: {e}")
        return

    try:
        # Leer hoja WINBACK
        sheet_winback = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_WINBACK)
        values_winback = sheet_winback.get_all_values()
        df_winback = pd.DataFrame(values_winback[1:], columns=values_winback[0])
      
    except Exception as e:
        st.error(f"❌ Error al cargar hoja WINBACK: {e}")
        return

    # === LIMPIEZA GENERAL ===
    for df in [df_general, df_winback]:
        df.columns = [col.strip() for col in df.columns]
        if "Tipo" in df.columns:
            df["Tipo"] = df["Tipo"].str.strip().str.upper()
        if "Etapa" in df.columns:
            df["Etapa"] = df["Etapa"].str.strip().str.upper()
        if "Nombre del vendedor" in df.columns:
            df["Nombre del vendedor"] = df["Nombre del vendedor"].str.strip().str.upper()

    # === CONVERSIÓN DE VALORES ===
    def convertir_valor(valor_str):
        try:
            valor_str = valor_str.replace(".", "").replace(",", ".")
            return float(valor_str)
        except:
            return 0.0

    if "Valor de la venta" not in df_general.columns or "Valor de la venta" not in df_winback.columns:
        st.error("❌ Falta la columna 'Valor de la venta'. Verifica las hojas.")
        return

    df_general["Valor numérico"] = df_general["Valor de la venta"].apply(convertir_valor)
    df_winback["Valor numérico"] = df_winback["Valor de la venta"].apply(convertir_valor)

    # === FECHA ACTUAL ===
    hoy = date.today()
    año, mes = hoy.year, hoy.month
    _, dias_en_mes = calendar.monthrange(año, mes)
    dias_habiles = [date(año, mes, d) for d in range(1, dias_en_mes + 1) if date(año, mes, d).weekday() != 6]
    dias_transcurridos = [d for d in dias_habiles if d <= hoy]
    avance_tiempo = len(dias_transcurridos) / len(dias_habiles)

    # === CLASIFICACIÓN DE VENDEDORES Y METAS ===
    upgrade_vendedores = [
        "ZACHI HERNANDEZ", "KARLA MCINTYRE", "MABEL GONZALEZ", "KAREN OVALLE",
        "SARAIS OTHON", "ZULEIDI SERRANO", "ASHLEY LEE", "MASSIEL MARTINEZ"
    ]
    winback_vendedores = [
        "CARLOS ARTURO GOMEZ ORTIZ", "ROSMERARY ELIZABETH CASTRO GONZALEZ",
        "NELSON JOSEPH GONZÁLEZ MARTINEZ", "YAURIS KARINA HERAZO NAVARRO",
        "EDIVINA MAYREL DUARTE GARCIA"
    ]

    meta_por_vendedor = {}
    for vendedor in upgrade_vendedores:
        meta_por_vendedor[vendedor] = 17000 / len(upgrade_vendedores)
    for vendedor in winback_vendedores:
        meta_por_vendedor[vendedor] = 6000 / len(winback_vendedores)

    # === UNIFICACIÓN DE DATOS ===
    df_general["Fuente"] = "GENERAL"
    df_winback = df_winback[df_winback["Tipo"] == "FINISHED"]
    df_winback["Etapa"] = "COMPLETADO"  # para compatibilidad
    df_winback["Fuente"] = "WINBACK"
    df = pd.concat([df_general, df_winback], ignore_index=True)

    if df.empty:
        st.warning("⚠️ No hay datos combinados después de unir GENERAL y WINBACK.")
        return

    # === CÁLCULOS POR VENDEDOR ===
    filas = []
    vendedores = df["Nombre del vendedor"].dropna().unique()

    for vendedor in vendedores:
        if vendedor == "KIMBERLY ARBOLEDA":
            continue

        ventas = df[df["Nombre del vendedor"] == vendedor]
        fuente = ventas["Fuente"].iloc[0] if not ventas.empty else "GENERAL"

        if vendedor in winback_vendedores:
            total = ventas["Valor numérico"].sum()
            baja = 0
            equipo = "Winback"
        else:
            total = ventas[ventas["Etapa"] == "COMPLETADO"]["Valor numérico"].sum()
            baja = ventas[ventas["Etapa"] == "CANCELADO"]["Valor numérico"].sum()
            equipo = "Upgrade"

        activo = total - baja
        meta = meta_por_vendedor.get(vendedor, 0)
        porcentaje_real = (total / meta) if meta > 0 else 0

        if porcentaje_real >= 0.6:
            avance = f"🟢 ↑ {porcentaje_real*100:.1f}%"
        elif porcentaje_real >= 0.45:
            avance = f"🟡 → {porcentaje_real*100:.1f}%"
        else:
            avance = f"🔴 ↓ {porcentaje_real*100:.1f}%"

        filas.append({
            "Vendedor": vendedor.title(),
            "Total": total,
            "Baja": baja,
            "Activo": activo,
            "Meta": meta,
            "% Avance": avance
        })

    # Agregar a Kimberly Arboleda como cabeza de equipo diferenciada
    ventas_kimberly = df[df["Nombre del vendedor"] == "KIMBERLY ARBOLEDA"]
    total_kimberly = ventas_kimberly["Valor numérico"].sum()
    meta_kimberly = 17000 / len(upgrade_vendedores)
    porcentaje_kimberly = (total_kimberly / meta_kimberly) if meta_kimberly > 0 else 0
    if porcentaje_kimberly >= 0.6:
        avance_kimberly = f"🟢 ↑ {porcentaje_kimberly*100:.1f}%"
    elif porcentaje_kimberly >= 0.45:
        avance_kimberly = f"🟡 → {porcentaje_kimberly*100:.1f}%"
    else:
        avance_kimberly = f"🔴 ↓ {porcentaje_kimberly*100:.1f}%"

    filas.insert(0, {
        "Vendedor": "   KIMBERLY ARBOLEDA ",
        "Total": total_kimberly,
        "Baja": 0,
        "Activo": total_kimberly,
        "Meta": meta_kimberly,
        "% Avance": avance_kimberly
    })

    tabla = pd.DataFrame(filas)

    if tabla.empty:
        st.warning("⚠️ No se generó la tabla final. Revisa si hay vendedores coincidentes y datos de ventas.")
        return

    # === VISUALIZACIÓN FINAL ===
    st.subheader("Avance por Vendedor")
    st.dataframe(
        tabla.style
            .format({
                "Total": "{:,.2f}",
                "Baja": "{:,.2f}",
                "Activo": "{:,.2f}",
                "Meta": "{:,.2f}"
            })
            .set_properties(**{
                'font-size': '18px',
                'text-align': 'left'
            }),
        use_container_width=True
    )
