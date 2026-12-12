import streamlit as st
import pandas as pd
import io
from datetime import timedelta

# =========================================
# CONFIG
# =========================================
st.set_page_config(page_title="Analizador", layout="centered")
st.title("📊 Analizador de Frecuencias")

archivo = st.file_uploader("📂 CSV", type=None)

PERIODOS = [
    ("4 meses", 120),
    ("8 meses", 240),
    ("16 meses", 480),
    ("24 meses", 720),
]

# =========================================
# FUNCIONES
# =========================================
def frec(data, columnas):
    if data.empty:
        c = pd.Series(0, index=range(1, 40))
        return c.sort_values(ascending=False)
    nums = data[columnas].apply(pd.to_numeric, errors="coerce")
    nums = pd.Series(nums.values.flatten()).dropna().astype(int)
    nums = nums[(nums >= 1) & (nums <= 39)]
    c = nums.value_counts().reindex(range(1, 40), fill_value=0)
    return c.sort_values(ascending=False)

def solo_nivel2_descartando_previos(freq_series, ya_aparecidos):
    """
    Descarta los números ya aparecidos en periodos anteriores (de 24m hacia 4m)
    y toma estrictamente los números del 2.º nivel de frecuencia más alto disponible.
    """
    disponibles = freq_series[[int(n) for n in freq_series.index if int(n) not in ya_aparecidos]]
    if disponibles.empty:
        return []

    niveles_ordenados = sorted(disponibles.unique(), reverse=True)
    if len(niveles_ordenados) < 2:
        return []

    segundo_nivel = niveles_ordenados[1]
    seleccion = [int(n) for n, cnt in disponibles.items() if cnt == segundo_nivel]
    return sorted(seleccion)

def extraer_nums_sorteos(data, columnas):
    if data.empty:
        return []
    nums = data[columnas].apply(pd.to_numeric, errors="coerce")
    vals = pd.Series(nums.values.flatten()).dropna().astype(int)
    return [int(n) for n in vals if 1 <= int(n) <= 39]

def formatear_lista_roja(numeros, destacados_rojos):
    if not numeros:
        return "<span class='freq-gris'>—</span>"
    partes = []
    for n in numeros:
        if n in destacados_rojos:
            partes.append(f"<span style='color:#d92626; font-weight:700;'>{n}</span>")
        else:
            partes.append(f"<span>{n}</span>")
    return ", ".join(partes)

# =========================================
# PROCESO PRINCIPAL
# =========================================
if archivo is not None:
    df = pd.read_csv(io.BytesIO(archivo.read()), sep=",", encoding="latin-1")
    df.columns = df.columns.str.strip().str.lower()

    columnas = (
        ["r1", "r2", "r3", "r4", "r5"]
        if "r1" in df.columns
        else ["f1", "f2", "f3", "f4", "f5", "f6", "f7"]
    )

    df["fecha"] = pd.to_datetime(df["fecha"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["fecha"]).copy()
    df["_orden_original"] = range(len(df))
    df_ordenado = df.sort_values(["fecha", "_orden_original"], ascending=[True, True])

    if st.button("🔍 Calcular frecuencias"):
        fecha_base = df_ordenado["fecha"].max()

        resultados = {
            nombre: frec(df_ordenado[df_ordenado["fecha"] >= fecha_base - timedelta(days=dias)], columnas)
            for nombre, dias in PERIODOS
        }

        # Descarte acumulativo de derecha a izquierda: 24m -> 16m -> 8m -> 4m (estricto nivel 2)
        orden_descarte = ["24 meses", "16 meses", "8 meses", "4 meses"]
        ya_aparecidos = set()
        nivel2_por_periodo = {}
        for nombre in orden_descarte:
            seleccion = solo_nivel2_descartando_previos(resultados[nombre], ya_aparecidos)
            nivel2_por_periodo[nombre] = seleccion
            ya_aparecidos.update(seleccion)

        # Top 10 más frecuentes en los 4 periodos
        frec_acumulada = pd.Series(0, index=range(1, 40), dtype=int)
        for nombre, _ in PERIODOS:
            frec_acumulada = frec_acumulada.add(resultados[nombre].reindex(range(1, 40), fill_value=0), fill_value=0)
        top10_4periodos = [int(n) for n in frec_acumulada.sort_values(ascending=False).head(10).index]

        # Último sorteo y últimos 4 sorteos (2 o más apariciones)
        ultimos_4_df = df_ordenado.tail(4)
        ultimo_sorteo_df = df_ordenado.tail(1)

        nums_ultimo_sorteo = extraer_nums_sorteos(ultimo_sorteo_df, columnas)
        nums_ultimos_4 = extraer_nums_sorteos(ultimos_4_df, columnas)

        conteo_u4 = pd.Series(nums_ultimos_4, dtype=int).value_counts() if nums_ultimos_4 else pd.Series(dtype=int)
        repetidos_u4 = sorted([int(num) for num, cnt in conteo_u4.items() if cnt >= 2])

        st.session_state.analisis = {
            "resultados": resultados,
            "nivel2_por_periodo": nivel2_por_periodo,
            "top10_4periodos": top10_4periodos,
            "nums_ultimo_sorteo": nums_ultimo_sorteo,
            "repetidos_u4": repetidos_u4,
        }

# =========================================
# MOSTRAR RESULTADOS
# =========================================
if "analisis" in st.session_state:
    datos = st.session_state.analisis
    resultados = datos["resultados"]
    nivel2_por_periodo = datos["nivel2_por_periodo"]
    top10_4periodos = datos["top10_4periodos"]
    nums_ultimo_sorteo = datos["nums_ultimo_sorteo"]
    repetidos_u4 = datos["repetidos_u4"]

    destacados_rojos = set(nums_ultimo_sorteo) | set(repetidos_u4)

    st.markdown(
        """
        <style>
        .tabla-frec-4col {
            width: 100%;
            table-layout: fixed;
            border-collapse: collapse;
            text-align: center;
        }
        .tabla-frec-4col th {
            padding: 6px 1px;
            font-size: 16px;
            font-weight: 700;
            white-space: nowrap;
        }
        .tabla-frec-4col td.celda-periodo {
            padding: 4px 1px;
            border-bottom: 1px solid rgba(128, 128, 128, 0.22);
            font-size: 18px;
            font-weight: 600;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .fila-nivel2 td {
            padding-top: 10px;
            padding-bottom: 10px;
            padding-left: 2px;
            padding-right: 2px;
            border-top: 2px solid rgba(128, 128, 128, 0.45);
            border-bottom: 2px solid rgba(128, 128, 128, 0.45);
            font-size: 16px;
            font-weight: 600;
            white-space: normal;
            overflow-wrap: anywhere;
            line-height: 1.4;
        }
        @media (max-width: 480px) {
            .tabla-frec-4col th {
                padding: 4px 1px;
                font-size: 13px;
            }
            .tabla-frec-4col td.celda-periodo {
                padding: 3px 0px;
                font-size: 15px;
            }
            .fila-nivel2 td {
                padding-left: 1px;
                padding-right: 1px;
                font-size: 14px;
                line-height: 1.35;
            }
        }
        .freq-gris {
            color: #808080;
            font-size: 0.85em;
            font-weight: 400;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # Tabla de 4 columnas + fila debajo de cada periodo con estricto nivel 2 (descarte 24m -> 4m)
    st.subheader("📊 Frecuencias")
    nombres_periodos = [nombre for nombre, _ in PERIODOS]

    html = "<table class='tabla-frec-4col'><thead><tr>"
    html += "".join([f"<th>{k}</th>" for k in nombres_periodos])
    html += "</tr></thead><tbody>"

    for i in range(39):
        html += "<tr>"
        for k in nombres_periodos:
            num = int(resultados[k].index[i])
            f = int(resultados[k].iloc[i])
            html += f"<td class='celda-periodo'>{num} <span class='freq-gris'>({f})</span></td>"
        html += "</tr>"

    html += "<tr class='fila-nivel2'>"
    for k in nombres_periodos:
        nums_col = nivel2_por_periodo.get(k, [])
        html += f"<td>{formatear_lista_roja(nums_col, destacados_rojos)}</td>"
    html += "</tr>"

    html += "</tbody></table>"
    st.markdown(html, unsafe_allow_html=True)

    # 10 números más frecuentes en los 4 periodos
    st.markdown("---")
    st.subheader("🏆 10 más frecuentes en los 4 periodos")
    st.markdown(formatear_lista_roja(top10_4periodos, destacados_rojos), unsafe_allow_html=True)

    # Último sorteo y últimos 4 sorteos con 2 o más apariciones en rojo
    st.markdown("---")
    st.subheader("🔴 Sorteos recientes")

    ultimo_rojo_html = ", ".join(
        f"<span style='color:#d92626; font-weight:700;'>{n}</span>" for n in nums_ultimo_sorteo
    ) if nums_ultimo_sorteo else "Ninguno"
    st.markdown(f"**Último sorteo:** {ultimo_rojo_html}", unsafe_allow_html=True)

    rep4_rojo_html = ", ".join(
        f"<span style='color:#d92626; font-weight:700;'>{n}</span>" for n in repetidos_u4
    ) if repetidos_u4 else "Ninguno"
    st.markdown(f"**Últimos 4 sorteos (2 o más apariciones):** {rep4_rojo_html}", unsafe_allow_html=True)
