import random
import streamlit as st


UNIDADES = list(range(1, 10))     # 1..9 (9 números)
DECENAS = list(range(10, 20))    # 10..19 (10 números)
VEINTENAS = list(range(20, 29))  # 20..28 (9 números)
TODO_CONJUNTO = set(range(1, 29))


def es_secuencia_predecible(nums: list[int]) -> bool:
    """Evita pasos aritméticos constantes o 3 o más números consecutivos seguidos."""
    s = sorted(nums)
    diffs = [s[i + 1] - s[i] for i in range(len(s) - 1)]
    if len(set(diffs)) == 1:
        return True

    seguidos = 1
    for d in diffs:
        if d == 1:
            seguidos += 1
            if seguidos >= 3:
                return True
        else:
            seguidos = 1
    return False


def contar_consecutivos(nums: list[int]) -> int:
    """Cuenta pares adyacentes consecutivos en una combinación."""
    s = sorted(nums)
    return sum(1 for i in range(len(s) - 1) if s[i + 1] - s[i] == 1)


def validar_tablero_global(combos: list[list[int]], max_consec_total: int = 8) -> bool:
    """
    Valida 30 casillas, cobertura completa (1-28) y repetición exacta:
    1 unidad repetida y 1 veintena repetida (cada uno aparece 2 veces).
    """
    todos = [n for c in combos for n in c]
    if len(todos) != 30 or set(todos) != TODO_CONJUNTO:
        return False

    repetidos = [n for n in TODO_CONJUNTO if todos.count(n) > 1]
    if len(repetidos) != 2 or any(todos.count(n) != 2 for n in repetidos):
        return False

    rep_u = [n for n in repetidos if 1 <= n <= 9]
    rep_d = [n for n in repetidos if 10 <= n <= 19]
    rep_v = [n for n in repetidos if 20 <= n <= 28]

    if len(rep_u) != 1 or len(rep_d) != 0 or len(rep_v) != 1:
        return False

    total_consec = sum(contar_consecutivos(c) for c in combos)
    return total_consec <= max_consec_total


def elegir_grupo_sin_patron(pool: list[int], cantidad: int, evitar_consec: bool = True) -> list[int] | None:
    """Elige 'cantidad' números de 'pool' evitando patrones y, si es posible, consecutivos."""
    for _ in range(120):
        muestra = sorted(random.sample(pool, cantidad))
        if es_secuencia_predecible(muestra):
            continue
        if evitar_consec and contar_consecutivos(muestra) > 0:
            continue
        return muestra

    for _ in range(120):
        muestra = sorted(random.sample(pool, cantidad))
        if not es_secuencia_predecible(muestra):
            return muestra
    return None


def generar_combinaciones_g1() -> list[list[int]]:
    """
    Generador 1:
    - 2 combinaciones de puras unidades (1-9)
    - 2 combinaciones de puras decenas (10-19)
    - 2 combinaciones de puras veintenas (20-28)
    """
    # Intento estricto (pocos consecutivos)
    for _ in range(5000):
        combos: list[list[int]] = []
        ok = True

        for _ in range(2):
            g = elegir_grupo_sin_patron(UNIDADES, 5, evitar_consec=False)
            if g is None or es_secuencia_predecible(g):
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        for _ in range(2):
            g = elegir_grupo_sin_patron(DECENAS, 5, evitar_consec=True)
            if g is None:
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        for _ in range(2):
            g = elegir_grupo_sin_patron(VEINTENAS, 5, evitar_consec=False)
            if g is None or es_secuencia_predecible(g):
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        combos_ordenados = sorted(c[:] for c in combos)
        if validar_tablero_global(combos_ordenados, max_consec_total=10):
            return combos_ordenados

    # Respaldo amplio (mantiene cobertura 1-28, 1 unidad + 1 veintena repetidas y sin secuencias obvias)
    for _ in range(8000):
        combos = (
            [sorted(random.sample(UNIDADES, 5)) for _ in range(2)]
            + [sorted(random.sample(DECENAS, 5)) for _ in range(2)]
            + [sorted(random.sample(VEINTENAS, 5)) for _ in range(2)]
        )
        if any(es_secuencia_predecible(c) for c in combos):
            continue
        combos_ordenados = sorted(c[:] for c in combos)
        if validar_tablero_global(combos_ordenados, max_consec_total=14):
            return combos_ordenados

    raise RuntimeError("No se pudo generar el Generador 1 en esta iteración.")


def generar_combinaciones_g2() -> list[list[int]]:
    """
    Generador 2:
    - Comb 1: 2 unidades, 3 decenas
    - Comb 2: 3 unidades, 2 decenas
    - Comb 3: 2 decenas, 3 veintenas
    - Comb 4: 3 decenas, 2 veintenas
    - Comb 5: 2 veintenas, 3 unidades
    - Comb 6: 3 veintenas, 2 unidades
    """
    distribuciones = [
        (2, 3, 0),
        (3, 2, 0),
        (0, 2, 3),
        (0, 3, 2),
        (3, 0, 2),
        (2, 0, 3),
    ]

    for _ in range(6000):
        combos: list[list[int]] = []
        ok = True

        for n_u, n_d, n_v in distribuciones:
            partes: list[int] = []
            if n_u > 0:
                gu = elegir_grupo_sin_patron(UNIDADES, n_u, evitar_consec=True)
                if gu is None:
                    ok = False
                    break
                partes.extend(gu)
            if n_d > 0:
                gd = elegir_grupo_sin_patron(DECENAS, n_d, evitar_consec=True)
                if gd is None:
                    ok = False
                    break
                partes.extend(gd)
            if n_v > 0:
                gv = elegir_grupo_sin_patron(VEINTENAS, n_v, evitar_consec=True)
                if gv is None:
                    ok = False
                    break
                partes.extend(gv)

            combo = sorted(partes)
            if es_secuencia_predecible(combo) or contar_consecutivos(combo) > 1:
                ok = False
                break
            combos.append(combo)

        if not ok:
            continue

        combos_ordenados = sorted(c[:] for c in combos)
        if validar_tablero_global(combos_ordenados, max_consec_total=5):
            return combos_ordenados

    # Respaldo si se busca mayor flexibilidad en consecutivos
    for _ in range(8000):
        combos = []
        for n_u, n_d, n_v in distribuciones:
            partes = (
                (random.sample(UNIDADES, n_u) if n_u else [])
                + (random.sample(DECENAS, n_d) if n_d else [])
                + (random.sample(VEINTENAS, n_v) if n_v else [])
            )
            combos.append(sorted(partes))
        if any(es_secuencia_predecible(c) for c in combos):
            continue
        combos_ordenados = sorted(c[:] for c in combos)
        if validar_tablero_global(combos_ordenados, max_consec_total=10):
            return combos_ordenados

    raise RuntimeError("No se pudo generar el Generador 2 en esta iteración.")


def mostrar_bloque(titulo: str, subtitulo: str, combos: list[list[int]]) -> None:
    st.subheader(titulo)
    st.caption(subtitulo)

    todos = [n for c in combos for n in c]
    repetidos = sorted({n for n in todos if todos.count(n) > 1})

    for idx, c in enumerate(combos, start=1):
        nums_txt = "  -  ".join(f"**{n:02d}**" for n in c)
        st.markdown(f"**Comb {idx}:** {nums_txt}")

    st.info(f"Números repetidos (1 unidad + 1 veintena): **{repetidos}** | Total casillas: **{len(todos)}**")


def main() -> None:
    st.set_page_config(page_title="Generadores 1–28", page_icon="🎲", layout="centered")
    st.title("🎲 Generadores 1–28")
    st.write("Conjunto `1–28` (30 casillas, todos los números presentes, 1 unidad repetida y 1 veintena repetida).")

    if "g1" not in st.session_state:
        st.session_state.g1 = generar_combinaciones_g1()
    if "g2" not in st.session_state:
        st.session_state.g2 = generar_combinaciones_g2()

    if st.button("🔄 Regenerar Generador 1", key="btn_g1", use_container_width=True):
        st.session_state.g1 = generar_combinaciones_g1()

    mostrar_bloque(
        "Generador 1",
        "2 combinaciones de unidades (1–9), 2 de decenas (10–19) y 2 de veintenas (20–28).",
        st.session_state.g1,
    )

    st.divider()

    if st.button("🔄 Regenerar Generador 2", key="btn_g2", use_container_width=True):
        st.session_state.g2 = generar_combinaciones_g2()

    mostrar_bloque(
        "Generador 2",
        "Distribución exacta: 2U+3D, 3U+2D, 2D+3V, 3D+2V, 2V+3U y 3V+2U.",
        st.session_state.g2,
    )


if __name__ == "__main__":
    main()
