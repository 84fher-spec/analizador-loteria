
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
        # CUATRO COLUMNAS EN UNA SOLA FILA
        # =========================================

        columnas = st.columns(4, gap="small")

        for i, periodo in enumerate(periodos):

            with columnas[i]:

                st.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        font-size:12px;
                        font-weight:bold;
                        margin-bottom:5px;
                        white-space:nowrap;
                    ">
                        {periodo}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if periodo in resultados:

                    serie = resultados[periodo]

                    for numero, frecuencia in serie.items():

                        st.markdown(
                            f"""
                            <div style="
                                display:flex;
                                justify-content:space-between;
                                align-items:center;
                                padding:1px 1px;
                                margin:0;
                                font-size:12px;
                                line-height:1.15;
                                white-space:nowrap;
                            ">
                                <span style="
                                    font-weight:600;
                                ">
                                    {int(numero)}
                                </span>

                                <span style="
                                    color:#888;
                                ">
                                    ({int(frecuencia)})
                                </span>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                else:

                    st.caption("Sin datos")
