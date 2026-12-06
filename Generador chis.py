import random
import streamlit as st


UNIDADES = list(range(1, 10))     # 1..9 (9 números)
DECENAS = list(range(10, 20))    # 10..19 (10 números)
VEINTENAS = list(range(20, 29))  # 20..28 (9 números)


def es_secuencia_predecible(nums: list[int]) -> bool:
    """Evita pasos aritméticos constantes o 3 o más números consecutivos seguidos."""
    s = sorted(nums)
    if len(s) >= 3:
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
    """Cuenta pares adyacentes consecutivos dentro de una combinación."""
    s = sorted(nums)
    return sum(1 for i in range(len(s) - 1) if s[i + 1] - s[i] == 1)


def _repartir_pool_con_un_repetido(pool: list[int], tamanos_bloques: list[int]) -> list[list[int]]:
    """
    Reparte un pool de 9 números (1..9 o 20..28) en bloques cuya suma sea 10,
    garantizando que 1 número aparezca exactamente 2 veces y los otros 8 aparezcan 1 vez.
    """
    if sum(tamanos_bloques) != 10 or len(pool) != 9:
        raise ValueError("Se requieren 9 números y bloques que sumen 10 casillas.")

    for _ in range(300):
        repetido = random.choice(pool)
        restantes = [n for n in pool if n != repetido]
        random.shuffle(restantes)

        indices = list(range(len(tamanos_bloques)))
        idx_rep_1, idx_rep_2 = random.sample(indices, 2)

        bloques: list[list[int]] = []
        cursor = 0
        valido = True

        for idx, tam in enumerate(tamanos_bloques):
            parte: list[int] = []
            if idx in (idx_rep_1, idx_rep_2):
                parte.append(repetido)
            faltan = tam - len(parte)
            if faltan < 0:
                valido = False
                break
            parte.extend(restantes[cursor : cursor + faltan])
            cursor += faltan
            parte.sort()
            if es_secuencia_predecible(parte):
                valido = False
                break
            bloques.append(parte)

        if valido and cursor == len(restantes):
            return bloques

    repetido = random.choice(pool)
    restantes = [n for n in pool if n != repetido]
    random.shuffle(restantes)
    idx_rep_1, idx_rep_2 = random.sample(range(len(tamanos_bloques)), 2)

    bloques = []
    cursor = 0
    for idx, tam in enumerate(tamanos_bloques):
        parte = [repetido] if idx in (idx_rep_1, idx_rep_2) else []
        faltan = tam - len(parte)
        parte.extend(restantes[cursor : cursor + faltan])
        cursor += faltan
        bloques.append(sorted(parte))
    return bloques


def _repartir_decenas_sin_repetir(tamanos_bloques: list[int]) -> list[list[int]]:
    """Reparte las 10 decenas (10..19) una sola vez en bloques que sumen 10."""
    if sum(tamanos_bloques) != 10:
        raise ValueError("Los bloques de decenas deben sumar 10 casillas.")

    for _ in range(300):
        mezcla = DECENAS[:]
        random.shuffle(mezcla)
        bloques: list[list[int]] = []
        cursor = 0
        valido = True
        for tam in tamanos_bloques:
            parte = sorted(mezcla[cursor : cursor + tam])
            cursor += tam
            if es_secuencia_predecible(parte) or contar_consecutivos(parte) > 1:
                valido = False
                break
            bloques.append(parte)
        if valido:
            return bloques

    mezcla = DECENAS[:]
    random.shuffle(mezcla)
    bloques = []
    cursor = 0
    for tam in tamanos_bloques:
        bloques.append(sorted(mezcla[cursor : cursor + tam]))
        cursor += tam
    return bloques


def generar_combinaciones_g1() -> list[list[int]]:
    """
    Generador 1:
    - 2 combinaciones de puras unidades (1-9)
    - 2 combinaciones de puras decenas (10-19)
    - 2 combinaciones de puras veintenas (20-28)
    """
    mejor_resultado: list[list[int]] | None = None
    mejor_consec = 999

    for _ in range(150):
        u_combos = _repartir_pool_con_un_repetido(UNIDADES, [5, 5])
        d_combos = _repartir_decenas_sin_repetir([5, 5])
        v_combos = _repartir_pool_con_un_repetido(VEINTENAS, [5, 5])

        combos = [sorted(c) for c in (u_combos + d_combos + v_combos)]
        consec = sum(contar_consecutivos(c) for c in combos)
        if consec < mejor_consec:
            mejor_consec = consec
            mejor_resultado = combos
        if consec <= 4:
            return combos

    assert mejor_resultado is not None
    return mejor_resultado


def generar_combinaciones_g2() -> list[list[int]]:
    """
    Generador 2:
    - Comb 1: 2 unidades, 3 decenas
    - Comb 2: 3 unidades, 2 decenas
    - Comb 3: 2 decenas, 3 veintenas
    - Comb 4: 3 decenas, 2 veintenas
    - Comb 5: 2 unidades, 3 veintenas
    - Comb 6: 3 unidades, 2 veintenas
    """
    u_slots = [(0, 2), (1, 3), (4, 2), (5, 3)]
    d_slots = [(0, 3), (1, 2), (2, 2), (3, 3)]
    v_slots = [(2, 3), (3, 2), (4, 3), (5, 2)]

    mejor_resultado: list[list[int]] | None = None
    mejor_consec = 999

    for _ in range(150):
        u_parts = _repartir_pool_con_un_repetido(UNIDADES, [tam for _, tam in u_slots])
        d_parts = _repartir_decenas_sin_repetir([tam for _, tam in d_slots])
        v_parts = _repartir_pool_con_un_repetido(VEINTENAS, [tam for _, tam in v_slots])

        armadas: list[list[int]] = [[] for _ in range(6)]
        for (idx_c, _), parte in zip(u_slots, u_parts):
            armadas[idx_c].extend(parte)
        for (idx_c, _), parte in zip(d_slots, d_parts):
            armadas[idx_c].extend(parte)
        for (idx_c, _), parte in zip(v_slots, v_parts):
            armadas[idx_c].extend(parte)

        combos = [sorted(c) for c in armadas]
        consec = sum(contar_consecutivos(c) for c in combos)
        if consec < mejor_consec:
            mejor_consec = consec
            mejor_resultado = combos
        if consec <= 3:
            return combos

    assert mejor_resultado is not None
    return mejor_resultado


def mostrar_bloque(titulo: str, combos: list[list[int]]) -> None:
    st.subheader(titulo)
    for idx, c in enumerate(combos, start=1):
        nums_txt = "  -  ".join(f"**{n:02d}**" for n in c)
        st.markdown(
            f'<span style="color: #808080; font-weight: 600;">Comb {idx}:</span> {nums_txt}',
            unsafe_allow_html=True,
        )


def main() -> None:
    st.set_page_config(page_title="🎲 Generadores", layout="centered")
    st.title("🎲 Generadores")

    if "g1" not in st.session_state:
        st.session_state.g1 = generar_combinaciones_g1()
    if "g2" not in st.session_state:
        st.session_state.g2 = generar_combinaciones_g2()

    if st.button("Regenerar Generador 1", key="btn_g1", use_container_width=True):
        st.session_state.g1 = generar_combinaciones_g1()

    mostrar_bloque("Generador 1", st.session_state.g1)

    st.divider()

    if st.button("Regenerar Generador 2", key="btn_g2", use_container_width=True):
        st.session_state.g2 = generar_combinaciones_g2()

    mostrar_bloque("Generador 2", st.session_state.g2)


if __name__ == "__main__":
    main()
