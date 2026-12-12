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

def niveles_1_2_y_3_estrictos(freq_series, ya_aparecidos):
    """
    Toma estrictamente los números de los niveles 1, 2 y 3 de frecuencia del periodo,
    descartando los que ya aparecieron en periodos anteriores (24m -> 16m -> 8m -> 4m).
    """
    if freq_series.empty:
        return []

    tres_niveles_frec = set(sorted(freq_series.unique(), reverse=True)[:3])
    candidatos_n1_n2_n3 = [
        int(num)
        for num, cnt in freq_series.items()
        if cnt in tres_niveles_frec and int(num) not in ya_aparecidos
    ]
    return sorted(candidatos_n1_n2_n3)

def extraer_nums_sorteos(data, columnas):
    if data.empty:
        return []
    nums = data[columnas].apply(pd.to_numeric, errors="coerce")
    vals = pd.Series(nums.values.flatten()).dropna().astype(int)
    return [int(n) for n in vals if 1 <= int(n) <= 39]

def formatear_lista_roja(numeros, destacados_rojos):
    if not numeros:
        return "<span class='freq-gris'>ninguno</span>"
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

        # Descarte de derecha a izquierda: 24m -> 16m -> 8m -> 4m (estricto niveles 1, 2 y 3)
        orden_descarte = ["24 meses", "16 meses", "8 meses", "4 meses"]
        ya_aparecidos = set()
        niveles_por_periodo = {}
        for nombre in orden_descarte:
            seleccion = niveles_1_2_y_3_estrictos(resultados[nombre], ya_aparecidos)
            niveles_por_periodo[nombre] = seleccion
            ya_aparecidos.update(seleccion)

        # Top 10 más frecuentes en los 4 periodos
        frec_acumulada = pd.Series(0, index=range(1, 40), dtype=int)
        for nombre, _ in PERIODOS:
            frec_acumulada = frec_acumulada.add(resultados[nombre].reindex(range(1, 40), fill_value=0), fill_value=0)
        top10_4periodos = [int(n) for n in frec_acumulada.sort_values(ascending=False).head(10).index]

        # Último sorteo y últimos 3 sorteos (2 o más apariciones)
        ultimos_3_df = df_ordenado.tail(3)
        ultimo_sorteo_df = df_ordenado.tail(1)

        nums_ultimo_sorteo = extraer_nums_sorteos(ultimo_sorteo_df, columnas)
        nums_ultimos_3 = extraer_nums_sorteos(ultimos_3_df, columnas)

        conteo_u3 = pd.Series(nums_ultimos_3, dtype=int).value_counts() if nums_ultimos_3 else pd.Series(dtype=int)
        repetidos_u3 = sorted([int(num) for num, cnt in conteo_u3.items() if cnt >= 2])

        st.session_state.analisis = {
            "resultados": resultados,
            "niveles_por_periodo": niveles_por_periodo,
            "top10_4periodos": top10_4periodos,
            "nums_ultimo_sorteo": nums_ultimo_sorteo,
            "repetidos_u3": repetidos_u3,
        }

# =========================================
# MOSTRAR RESULTADOS
# =========================================
if "analisis" in st.session_state:
    datos = st.session_state.analisis
    resultados = datos["resultados"]
    niveles_por_periodo = datos["niveles_por_periodo"]
    top10_4periodos = datos["top10_4periodos"]
    nums_ultimo_sorteo = datos["nums_ultimo_sorteo"]
    repetidos_u3 = datos["repetidos_u3"]

    destacados_rojos = set(nums_ultimo_sorteo) | set(repetidos_u3)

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

    # Tabla de 4 columnas + fila debajo de cada periodo (estricto niveles 1, 2 y 3, descarte 24m -> 4m)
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
        nums_col = niveles_por_periodo.get(k, [])
        html += f"<td>{formatear_lista_roja(nums_col, destacados_rojos)}</td>"
    html += "</tr>"

    html += "</tbody></table>"
    st.markdown(html, unsafe_allow_html=True)

    # 10 números más frecuentes en los 4 periodos
    st.markdown("---")
    st.subheader("🏆 10 más frecuentes en los 4 periodos")
    st.markdown(formatear_lista_roja(top10_4periodos, destacados_rojos), unsafe_allow_html=True)

    # Último sorteo y últimos 3 sorteos con 2 o más apariciones en rojo
    st.markdown("---")
    st.subheader("🔴 Sorteos recientes")

    ultimo_rojo_html = ", ".join(
        f"<span style='color:#d92626; font-weight:700;'>{n}</span>" for n in nums_ultimo_sorteo
    ) if nums_ultimo_sorteo else "ninguno"
    st.markdown(f"**Último sorteo:** {ultimo_rojo_html}", unsafe_allow_html=True)

    rep3_rojo_html = ", ".join(
        f"<span style='color:#d92626; font-weight:700;'>{n}</span>" for n in repetidos_u3
    ) if repetidos_u3 else "ninguno"
    st.markdown(f"**Últimos 3 sorteos (2 o más apariciones):** {rep3_rojo_html}", unsafe_allow_html=True)
