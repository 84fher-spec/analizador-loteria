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

# Reducir espacios verticales generales
st.markdown("""
<style>
div[data-testid="stVerticalBlock"] {
    gap: 0.5rem;
}
</style>
""", unsafe_allow_html=True)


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

        st.session_state["df_calculo"] = df_calculo.copy()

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
        # OBTENER LOS DOS NIVELES MÁS FRECUENTES
        # =========================================

        mas_frecuentes = {}

        for periodo in periodos:

            if periodo not in resultados:
                mas_frecuentes[periodo] = set()
                continue

            serie = resultados[periodo]

            frecuencias_positivas = sorted(
                set(int(f) for f in serie.values if f > 0),
                reverse=True
            )

            dos_niveles = frecuencias_positivas[:2]

            candidatos = {
                int(numero)
                for numero, frecuencia in serie.items()
                if int(frecuencia) in dos_niveles
                and int(frecuencia) > 0
            }

            mas_frecuentes[periodo] = candidatos

        # =========================================
        # ELIMINAR REPETIDOS DE DERECHA A IZQUIERDA
        # =========================================

        prioridad = [
            "3 meses",
            "2 meses",
            "1 mes",
            "15 días"
        ]

        numeros_ya_utilizados = set()

        mas_frecuentes_finales = {}

        for periodo in prioridad:

            candidatos = mas_frecuentes[periodo]

            exclusivos = (
                candidatos - numeros_ya_utilizados
            )

            mas_frecuentes_finales[periodo] = exclusivos

            numeros_ya_utilizados.update(exclusivos)

        # =========================================
        # CUADRÍCULA HTML DE CUATRO COLUMNAS
        # =========================================

        bloques = []

        for periodo in periodos:

            contenido = ""

            contenido += (
                "<div style='"
                "text-align:center;"
                "font-size:clamp(10px,3vw,13px);"
                "font-weight:bold;"
                "margin-bottom:4px;"
                "white-space:nowrap;"
                "'>"
                + periodo +
                "</div>"
            )

            # FRECUENCIAS COMPLETAS

            if periodo in resultados:

                serie = resultados[periodo]

                for numero, frecuencia in serie.items():

                    contenido += (
                        "<div style='"
                        "display:flex;"
                        "justify-content:space-between;"
                        "align-items:center;"
                        "gap:1px;"
                        "padding:0;"
                        "margin:0;"
                        "font-size:clamp(10px,3.2vw,14px);"
                        "line-height:1.1;"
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

            # =====================================
            # MÁS FRECUENTES
            # =====================================

            contenido += (
                "<div style='"
                "border-top:1px solid #999;"
                "margin-top:5px;"
                "padding-top:4px;"
                "text-align:center;"
                "font-size:clamp(9px,2.5vw,12px);"
                "font-weight:bold;"
                "white-space:normal;"
                "'>"
                "Más frecuentes"
                "</div>"
            )

            numeros_finales = sorted(
                mas_frecuentes_finales[periodo],
                key=lambda n: (
                    -int(resultados[periodo][n]),
                    n
                )
            ) if periodo in resultados else []

            if numeros_finales:

                for numero in numeros_finales:

                    contenido += (
                        "<div style='"
                        "text-align:center;"
                        "font-size:clamp(11px,3.2vw,14px);"
                        "font-weight:700;"
                        "line-height:1.2;"
                        "padding:0;"
                        "white-space:nowrap;"
                        "'>"
                        + str(numero) +
                        "</div>"
                    )

            else:

                contenido += (
                    "<div style='"
                    "text-align:center;"
                    "font-size:10px;"
                    "color:#888;"
                    "padding:2px 0;"
                    "'>"
                    "Ninguno"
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

        # =========================================
        # MOSTRAR CUATRO COLUMNAS
        # =========================================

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

        # =========================================
        # 7 NÚMEROS MÁS FRECUENTES
        # EN LOS CUATRO PERIODOS COMPLETOS
        # =========================================

        st.markdown(
            "<div style='"
            "border-top:1px solid #ddd;"
            "margin:7px 0 4px 0;"
            "'></div>",
            unsafe_allow_html=True
        )

        st.markdown(
            """
            <div style="
                font-size:19px;
                font-weight:600;
                line-height:1.2;
                margin:0;
                padding:0;
            ">
                🏆 7 números más frecuentes en los 4 periodos
            </div>
            """,
            unsafe_allow_html=True
        )

        if all(periodo in resultados for periodo in periodos):

            candidatos_comunes = []

            for numero in range(1, 29):

                frecuencias_numero = [
                    int(resultados[periodo].get(numero, 0))
                    for periodo in periodos
                ]

                if all(frecuencia > 0 for frecuencia in frecuencias_numero):

                    suma_frecuencias = sum(
                        frecuencias_numero
                    )

                    candidatos_comunes.append((
                        numero,
                        suma_frecuencias,
                        frecuencias_numero
                    ))

            candidatos_comunes.sort(
                key=lambda x: (
                    -x[1],
                    -x[2][0],
                    -x[2][1],
                    -x[2][2],
                    -x[2][3],
                    x[0]
                )
            )

            siete_numeros = candidatos_comunes[:7]

            if siete_numeros:

                numeros_texto = ", ".join(
                    str(item[0])
                    for item in siete_numeros
                )

                st.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        font-size:16px;
                        font-weight:700;
                        line-height:1.5;
                        padding:2px;
                        margin:0;
                    ">
                        {numeros_texto}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.caption(
                    f"Se encontraron {len(candidatos_comunes)} "
                    f"números presentes en los cuatro periodos. "
                    f"Se muestran los 7 mejor posicionados."
                )

            else:

                st.info(
                    "No hay números que hayan aparecido "
                    "en los cuatro periodos."
                )

        else:

            st.warning(
                "No están disponibles los cuatro periodos "
                "para realizar esta selección."
            )

        # =========================================
        # ÚLTIMA SECCIÓN: ÚLTIMOS SORTEOS
        # =========================================

        st.markdown(
            "<div style='"
            "border-top:1px solid #ddd;"
            "margin:7px 0 4px 0;"
            "'></div>",
            unsafe_allow_html=True
        )

        st.markdown(
            """
            <div style="
                font-size:19px;
                font-weight:600;
                line-height:1.2;
                margin:0;
                padding:0;
            ">
                🎯 Últimos sorteos
            </div>
            """,
            unsafe_allow_html=True
        )

        if "df_calculo" in st.session_state:

            df_sorteos = st.session_state["df_calculo"].copy()

            df_sorteos = df_sorteos.sort_values(
                "fecha",
                ascending=False,
                kind="stable"
            )

            # =====================================
            # ÚLTIMA COMBINACIÓN GANADORA
            # =====================================

            st.markdown(
                """
                <div style="
                    text-align:center;
                    font-size:16px;
                    font-weight:600;
                    margin:0;
                    padding:0;
                    line-height:1.2;
                ">
                    Última combinación ganadora
                </div>
                """,
                unsafe_allow_html=True
            )

            ultimo_sorteo = df_sorteos.head(1)

            numeros_ultimo = (
                ultimo_sorteo[columnas_numeros]
                .apply(pd.to_numeric, errors="coerce")
                .values.flatten()
            )

            numeros_ultimo = sorted(
                int(n)
                for n in numeros_ultimo
                if pd.notna(n) and 1 <= int(n) <= 28
            )

            if numeros_ultimo:

                st.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        font-size:16px;
                        font-weight:700;
                        color:red;
                        padding:2px;
                        margin:0;
                        line-height:1.3;
                    ">
                        {", ".join(map(str, numeros_ultimo))}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            else:

                st.info("No se encontró una combinación válida.")

            # =====================================
            # NÚMEROS REPETIDOS EN LOS ÚLTIMOS
            # TRES SORTEOS
            # =====================================

            st.markdown(
                "<div style='"
                "border-top:1px solid #ddd;"
                "margin:5px 0 4px 0;"
                "'></div>",
                unsafe_allow_html=True
            )

            st.markdown(
                """
                <div style="
                    text-align:center;
                    font-size:16px;
                    font-weight:600;
                    margin:0;
                    padding:0;
                    line-height:1.2;
                ">
                    Números que salieron 2 o más veces
                    en los últimos 3 sorteos
                </div>
                """,
                unsafe_allow_html=True
            )

            ultimos_tres = df_sorteos.head(3)

            numeros_tres = (
                ultimos_tres[columnas_numeros]
                .apply(pd.to_numeric, errors="coerce")
                .values.flatten()
            )

            numeros_tres = pd.Series(
                numeros_tres
            ).dropna().astype(int)

            numeros_tres = numeros_tres[
                numeros_tres.between(1, 28)
            ]

            conteo_tres = numeros_tres.value_counts()

            repetidos_tres = sorted(
                int(numero)
                for numero, frecuencia in conteo_tres.items()
                if frecuencia >= 2
            )

            if repetidos_tres:

                st.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        font-size:16px;
                        font-weight:700;
                        color:red;
                        padding:2px;
                        margin:0;
                        line-height:1.3;
                    ">
                        {", ".join(map(str, repetidos_tres))}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            else:

                st.info(
                    "Ningún número salió dos o más veces "
                    "en los últimos tres sorteos."
                )

        else:

            st.info(
                "Calcula las frecuencias para mostrar "
                "los últimos sorteos."
            )
k
