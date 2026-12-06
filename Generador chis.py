import random
import sys


UNIDADES = list(range(1, 10))     # 1..9 (9 números)
DECENAS = list(range(10, 20))    # 10..19 (10 números)
VEINTENAS = list(range(20, 29))  # 20..28 (9 números)
TODO_CONJUNTO = set(range(1, 29))


def es_secuencia_predecible(nums: list[int]) -> bool:
    """Detecta progresiones aritméticas obvias o bloques totalmente consecutivos."""
    s = sorted(nums)
    diffs = [s[i + 1] - s[i] for i in range(len(s) - 1)]
    # Paso constante (ej. 2, 4, 6, 8, 10 o 1, 2, 3, 4, 5)
    if len(set(diffs)) == 1:
        return True
    # 3 o más consecutivos seguidos
    consecutivos_seguidos = 1
    for d in diffs:
        if d == 1:
            consecutivos_seguidos += 1
            if consecutivos_seguidos >= 3:
                return True
        else:
            consecutivos_seguidos = 1
    return False


def contar_consecutivos(nums: list[int]) -> int:
    """Cuenta pares adyacentes consecutivos dentro de una combinación."""
    s = sorted(nums)
    return sum(1 for i in range(len(s) - 1) if s[i + 1] - s[i] == 1)


def validar_tablero_global(combos: list[list[int]], max_consecutivos_total: int = 2) -> bool:
    """Verifica cobertura total (1-28), 30 casillas y repetición exacta (1 unidad + 1 veintena)."""
    todos = [n for c in combos for n in c]
    if len(todos) != 30:
        return False
    if set(todos) != TODO_CONJUNTO:
        return False

    repetidos = [n for n in TODO_CONJUNTO if todos.count(n) > 1]
    if len(repetidos) != 2:
        return False
    if any(todos.count(n) != 2 for n in repetidos):
        return False

    rep_u = [n for n in repetidos if 1 <= n <= 9]
    rep_d = [n for n in repetidos if 10 <= n <= 19]
    rep_v = [n for n in repetidos if 20 <= n <= 28]

    if len(rep_u) != 1 or len(rep_d) != 0 or len(rep_v) != 1:
        return False

    total_consec = sum(contar_consecutivos(c) for c in combos)
    if total_consec > max_consecutivos_total:
        return False

    return True


def elegir_grupo_sin_patron(pool: list[int], cantidad: int, evitar_consec: bool = True) -> list[int] | None:
    """Selecciona 'cantidad' elementos de 'pool' intentando evitar consecutivos y patrones."""
    for _ in range(250):
        muestra = sorted(random.sample(pool, cantidad))
        if es_secuencia_predecible(muestra):
            continue
        if evitar_consec and contar_consecutivos(muestra) > 0:
            continue
        return muestra

    # Respaldo si el pool es muy reducido (ej. 5 de 9 en unidades/veintenas)
    for _ in range(250):
        muestra = sorted(random.sample(pool, cantidad))
        if not es_secuencia_predecible(muestra) and contar_consecutivos(muestra) <= 1:
            return muestra
    return None


def generar_combinaciones_g1() -> list[list[int]]:
    """
    Generador 1:
    - 2 combinaciones de puras unidades (1-9)
    - 2 combinaciones de puras decenas (10-19)
    - 2 combinaciones de puras veintenas (20-28)
    """
    for _ in range(2000):
        combos: list[list[int]] = []
        ok = True
        for _ in range(2):
            g = elegir_grupo_sin_patron(UNIDADES, 5)
            if g is None:
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        for _ in range(2):
            g = elegir_grupo_sin_patron(DECENAS, 5)
            if g is None:
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        for _ in range(2):
            g = elegir_grupo_sin_patron(VEINTENAS, 5)
            if g is None:
                ok = False
                break
            combos.append(g)
        if not ok:
            continue

        combos_ordenados = sorted(c[:] for c in combos)
        if validar_tablero_global(combos_ordenados, max_consecutivos_total=4):
            return combos_ordenados

    raise RuntimeError("No se pudo generar una solución válida para el Generador 1.")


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

    for _ in range(3000):
        combos: list[list[int]] = []
        ok = True
        for n_u, n_d, n_v in distribuciones:
            partes: list[int] = []
            if n_u > 0:
                gu = elegir_grupo_sin_patron(UNIDADES, n_u)
                if gu is None:
                    ok = False
                    break
                partes.extend(gu)
            if n_d > 0:
                gd = elegir_grupo_sin_patron(DECENAS, n_d)
                if gd is None:
                    ok = False
                    break
                partes.extend(gd)
            if n_v > 0:
                gv = elegir_grupo_sin_patron(VEINTENAS, n_v)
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
        if validar_tablero_global(combos_ordenados, max_consecutivos_total=3):
            return combos_ordenados

    raise RuntimeError("No se pudo generar una solución válida para el Generador 2.")


def formatear_bloque(titulo: str, combos: list[list[int]]) -> str:
    todos = [n for c in combos for n in c]
    repetidos = sorted({n for n in todos if todos.count(n) > 1})
    lineas = [f"=== {titulo} ==="]
    for idx, c in enumerate(combos, start=1):
        nums_str = " - ".join(f"{n:02d}" for n in c)
        lineas.append(f"Comb {idx}: [{nums_str}]")
    lineas.append(f"Repetidos (1 unidad + 1 veintena): {repetidos}")
    return "\n".join(lineas)


def iniciar_gui() -> None:
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Generadores 1–28")
    root.geometry("460x760")

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    main_frame = ttk.Frame(root, padding=12)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # --- SECCIÓN GENERADOR 1 ---
    lbl_g1 = ttk.Label(
        main_frame,
        text="Generador 1 (2 U · 2 D · 2 V)",
        font=("Sans", 12, "bold"),
    )
    lbl_g1.pack(anchor="w", pady=(0, 4))

    txt_g1 = tk.Text(main_frame, height=11, font=("Courier", 10), wrap=tk.WORD)
    txt_g1.pack(fill=tk.X, pady=(0, 6))

    def refrescar_g1() -> None:
        combos = generar_combinaciones_g1()
        txt_g1.delete("1.0", tk.END)
        txt_g1.insert(tk.END, formatear_bloque("GENERADOR 1", combos))

    btn_g1 = ttk.Button(main_frame, text="Regenerar Generador 1", command=refrescar_g1)
    btn_g1.pack(fill=tk.X, pady=(0, 14))

    ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 12))

    # --- SECCIÓN GENERADOR 2 ---
    lbl_g2 = ttk.Label(
        main_frame,
        text="Generador 2 (Distribución mixta exacta)",
        font=("Sans", 12, "bold"),
    )
    lbl_g2.pack(anchor="w", pady=(0, 4))

    txt_g2 = tk.Text(main_frame, height=11, font=("Courier", 10), wrap=tk.WORD)
    txt_g2.pack(fill=tk.X, pady=(0, 6))

    def refrescar_g2() -> None:
        combos = generar_combinaciones_g2()
        txt_g2.delete("1.0", tk.END)
        txt_g2.insert(tk.END, formatear_bloque("GENERADOR 2", combos))

    btn_g2 = ttk.Button(main_frame, text="Regenerar Generador 2", command=refrescar_g2)
    btn_g2.pack(fill=tk.X, pady=(0, 6))

    refrescar_g1()
    refrescar_g2()
    root.mainloop()


def iniciar_consola() -> None:
    g1 = generar_combinaciones_g1()
    g2 = generar_combinaciones_g2()
    print(formatear_bloque("GENERADOR 1", g1))
    print()
    print(formatear_bloque("GENERADOR 2", g2))

    while True:
        print("\nOpciones: [1] Regenerar Generador 1 | [2] Regenerar Generador 2 | [S] Salir")
        op = input("Elige una opción: ").strip().lower()
        if op == "1":
            print("\n" + formatear_bloque("GENERADOR 1", generar_combinaciones_g1()))
        elif op == "2":
            print("\n" + formatear_bloque("GENERADOR 2", generar_combinaciones_g2()))
        elif op in ("s", "salir", "q"):
            break


if __name__ == "__main__":
    try:
        iniciar_gui()
    except Exception as exc:
        print(f"Modo consola activado ({exc}).", file=sys.stderr)
        iniciar_consola()
