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

def seleccionar_nivel2(freq_series, excluidos, cantidad=18):
    """Selecciona números priorizando balance por rango y paridad, descartando excluidos."""
    disponibles = [int(n) for n in freq_series.index if int(n) not in excluidos]

    grupos = [
        [n for n in disponibles if 1 <= n <= 9],
        [n for n in disponibles if 10 <= n <= 19],
        [n for n in disponibles if 20 <= n <= 29],
        [n for n in disponibles if 30 <= n <= 39],
    ]

    sel = []
    for g in grupos:
        pares = [n for n in g if n % 2 == 0]
        nones = [n for n in g if n % 2 != 0]
        sel += pares[:2] + nones[:2]

    faltan = [n for n in disponibles if n not in sel]
    while len(sel) < cantidad and faltan:
        sel.append(faltan.pop(0))

    return sorted(sel[:cantidad])

def extraer_nums_sorteos(data, columnas):
    if data.empty:
        return []
    nums = data[columnas].apply(pd.to_numeric, errors="coerce")
    vals = pd.Series(nums.values.flatten()).dropna().astype(int)
    return [int(n) for n in vals if 1 <= int(n) <= 39]

def formatear_numeros_rojos(numeros, destacados_rojos):
    partes = []
    for n in numeros:
        if n in destacados_rojos:
            partes.append(f"<span style='color:#d92626; font-weight:700;'>{n}</span>")
        else:
            partes.append(f"<span>{n}</span>")
    return ", ".join(partes) if partes else "Ninguno"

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

        # Nivel 2 descartando de derecha a izquierda: 24m -> 16m -> 8m -> 4m
        orden_descarte = ["24 meses", "16 meses", "8 meses", "4 meses"]
        usados = set()
        nivel2_por_periodo = {}
        for nombre in orden_descarte:
            seleccion = seleccionar_nivel2(resultados[nombre], usados, cantidad=18)
            nivel2_por_periodo[nombre] = seleccion
            usados.update(seleccion)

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
        .tabla-frec-4col th, .tabla-frec-4col td {
            padding: 4px 2px;
            border-bottom: 1px solid rgba(128, 128, 128, 0.2);
            font-size: 13px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        @media (max-width: 480px) {
            .tabla-frec-4col th, .tabla-frec-4col td {
                padding: 3px 1px;
                font-size: 11px;
            }
        }
        .freq-gris {
            color: #808080;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # 1, 2 y 3: Tabla de 4 columnas ajustada a móvil con frecuencias en gris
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
            html += f"<td>{num} <span class='freq-gris'>({f})</span></td>"
        html += "</tr>"

    html += "</tbody></table>"
    st.markdown(html, unsafe_allow_html=True)

    # 5 y 8: Más frecuentes nivel 2 por periodo (descarte derecha -> izquierda)
    st.markdown("---")
    st.subheader("🎯 Más frecuentes nivel 2 (descarte 24m → 4m)")
    for nombre in nombres_periodos:
        nums_periodo = nivel2_por_periodo.get(nombre, [])
        texto_nums = formatear_numeros_rojos(nums_periodo, destacados_rojos)
        st.markdown(f"**{nombre}:** {texto_nums}", unsafe_allow_html=True)

    # 6 y 8: 10 números más frecuentes en los 4 periodos
    st.markdown("---")
    st.subheader("🏆 10 más frecuentes en los 4 periodos")
    st.markdown(formatear_numeros_rojos(top10_4periodos, destacados_rojos), unsafe_allow_html=True)

    # 7: Último sorteo y últimos 4 sorteos con 2 o más apariciones en rojo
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
