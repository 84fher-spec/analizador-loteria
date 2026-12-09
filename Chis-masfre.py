import streamlit as st
import pandas as pd
import io
from datetime import timedelta

# =========================================
# CONFIGURACIÓN GENERAL
# =========================================

st.set_page_config(
    page_title="Analizador de Frecuencias",
    layout="centered"
)

st.title("📊 Analizador de Frecuencias por Sorteo")


# =========================================
# CARGA CSV
# =========================================

archivo = st.file_uploader("📂 Selecciona el archivo CSV")

if archivo is not None:

    archivo.seek(0)

    df = pd.read_csv(
        io.BytesIO(archivo.read()),
        encoding="latin-1"
    )

    df.columns = df.columns.str.strip().str.lower()

    df["fecha"] = pd.to_datetime(
        df["fecha"],
        dayfirst=True,
        errors="coerce"
    )

    df = df.dropna(subset=["fecha"])

    if df.empty:
        st.error("❌ No hay fechas válidas en el archivo.")
        st.stop()

    columnas_numeros = ["r1", "r2", "r3", "r4", "r5"]

    if not all(col in df.columns for col in columnas_numeros):
        st.error("❌ No se encontraron las columnas R1–R5.")
        st.stop()

    # =========================================
    # REGISTRO MANUAL
    # =========================================

    st.markdown("---")
    st.subheader("✍️ Agregar registro manual")

    col1, col2, col3, col4, col5 = st.columns(5)

    r1 = col1.number_input("R1", 1, 28)
    r2 = col2.number_input("R2", 1, 28)
    r3 = col3.number_input("R3", 1, 28)
    r4 = col4.number_input("R4", 1, 28)
    r5 = col5.number_input("R5", 1, 28)

    usar_manual = st.checkbox(
        "Usar este registro en el cálculo"
    )

    # =========================================
    # CÁLCULO DE FRECUENCIAS
    # =========================================

    if st.button("🔍 Calcular frecuencias"):

        df_calculo = df.copy()

        if usar_manual:

            nueva_fecha = (
                df["fecha"].max() + timedelta(days=1)
            )

            nuevo = pd.DataFrame([{
                "r1": r1,
                "r2": r2,
                "r3": r3,
                "r4": r4,
                "r5": r5,
                "fecha": nueva_fecha
            }])

            df_calculo = pd.concat(
                [df_calculo, nuevo],
                ignore_index=True
            )

        fecha_base = df_calculo["fecha"].max()

        # =========================================
        # FUNCIÓN PARA CALCULAR FRECUENCIAS
        # =========================================

        def calcular_frecuencias(df_bloque):

            nums = df_bloque[columnas_numeros]

            nums = nums.apply(
                pd.to_numeric,
                errors="coerce"
            )

            nums = pd.Series(
                nums.values.flatten()
            ).dropna().astype(int)

            nums = nums[nums.between(1, 28)]

            conteo = nums.value_counts()

            conteo = conteo.reindex(
                range(1, 29),
                fill_value=0
            )

            conteo = conteo.sort_values(
                ascending=False,
                kind="stable"
            )

            return conteo

        # =========================================
        # PERIODOS
        # =========================================

        etiquetas = {
            "15 días": 15,
            "1 mes": 30,
            "2 meses": 60,
            "3 meses": 90
        }

        resultados = {}

        for periodo, dias in etiquetas.items():

            datos = df_calculo[
                df_calculo["fecha"] >=
                fecha_base - timedelta(days=dias)
            ]

            if not datos.empty:

                resultados[periodo] = (
                    calcular_frecuencias(datos)
                )

        st.session_state["resultados"] = resultados

    # =========================================
    # VISUALIZACIÓN DE RESULTADOS
    # =========================================

    if "resultados" in st.session_state:

        resultados = st.session_state["resultados"]

        st.markdown("---")
        st.subheader("📊 Resultados por periodo")

        periodos = [
            "15 días",
            "1 mes",
            "2 meses",
            "3 meses"
        ]

        # =========================================
        # CUADRÍCULA HTML DE CUATRO COLUMNAS FIJAS
        # =========================================

        bloques = []

        for periodo in periodos:

            contenido = ""

            contenido += (
                "<div style='"
                "text-align:center;"
                "font-size:clamp(10px,3vw,13px);"
                "font-weight:bold;"
                "margin-bottom:7px;"
                "white-space:nowrap;"
                "'>"
                + periodo +
                "</div>"
            )

            if periodo in resultados:

                serie = resultados[periodo]

                for numero, frecuencia in serie.items():

                    contenido += (
                        "<div style='"
                        "display:flex;"
                        "justify-content:space-between;"
                        "align-items:center;"
                        "gap:1px;"
                        "padding:1px 0;"
                        "margin:0;"
                        "font-size:clamp(10px,3.2vw,14px);"
                        "line-height:1.2;"
                        "white-space:nowrap;"
                        "'>"
                        "<span style='font-weight:600;'>"
                        + str(int(numero)) +
                        "</span>"
                        "<span style='color:#888;'>"
                        "(" + str(int(frecuencia)) + ")"
                        "</span>"
                        "</div>"
                    )

            else:

                contenido += (
                    "<div style='font-size:11px;'>"
                    "Sin datos"
                    "</div>"
                )

            bloques.append(
                "<div style='"
                "min-width:0;"
                "overflow:hidden;"
                "padding:0 2px;"
                "'>"
                + contenido +
                "</div>"
            )

        html_resultados = (
            "<div style='"
            "display:grid;"
            "grid-template-columns:repeat(4,minmax(0,1fr));"
            "gap:5px;"
            "width:100%;"
            "max-width:100%;"
            "box-sizing:border-box;"
            "align-items:start;"
            "'>"
            + "".join(bloques) +
            "</div>"
        )

        st.markdown(
            html_resultados,
            unsafe_allow_html=True
        )
        
