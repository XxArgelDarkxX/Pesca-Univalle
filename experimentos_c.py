"""
experimentos_c.py  -  Corredor de partidas y Experimentos 3 y 4  (Persona C)

Reutiliza:
    - reglas.py        (Persona A)
    - ia/minimax.py    (Persona B)
    - ia/agentes.py    (Persona B)
    - ia/simulacion.py (Persona B)

Uso directo:
    python experimentos_c.py --exp 3 --juego todos --n 1000 --semilla 1
    python experimentos_c.py --exp 4 --n 2000 --semilla 1
    python experimentos_c.py --exp todos --juego todos --n 1000 --semilla 1
"""

import argparse
from collections import Counter
from dataclasses import dataclass
import math
import random

from reglas import (
    ARRECIFE,
    BAHIA,
    CARNADA,
    MANGLAR,
    MAR_ABIERTO,
    NOMBRE_ZONA,
    PERSONA,
    PNJ,
    PUERTO,
    SIN_PESCA,
    crear_juego,
)
from ia.agentes import AgenteAzar, AgenteMinimax, AgenteVoraz
from ia.minimax import Minimax
from ia.simulacion import lanzar_dado, simular


SEPARADOR = "=" * 78
SUBSEPARADOR = "-" * 78


# ======================================================================
# 1. CORREDOR DE PARTIDAS Y ESTADÍSTICAS
# ======================================================================

@dataclass
class EstadisticasPartidas:
    """Resumen de victorias, empates y derrotas desde el punto de vista del PNJ."""
    nombre_juego: str
    nombre_pnj: str
    nombre_persona: str
    n: int
    victorias_pnj: int
    empates: int
    derrotas_pnj: int

    @property
    def pct_victorias(self):
        return 100.0 * self.victorias_pnj / self.n if self.n else 0.0

    @property
    def pct_empates(self):
        return 100.0 * self.empates / self.n if self.n else 0.0

    @property
    def pct_derrotas(self):
        return 100.0 * self.derrotas_pnj / self.n if self.n else 0.0

    @property
    def promedio_utilidad(self):
        return (self.victorias_pnj - self.derrotas_pnj) / self.n if self.n else 0.0

    @property
    def error_estandar(self):
        if self.n == 0:
            return 0.0
        media = self.promedio_utilidad
        var = max(0.0, (self.victorias_pnj + self.derrotas_pnj) / self.n - media ** 2)
        return math.sqrt(var / self.n)


def correr_partidas(juego, pnj, persona, n, semilla=1, nombre_pnj="PNJ", nombre_persona="Persona"):
    """
    Ejecuta `n` partidas entre `pnj` y `persona` usando `ia.simulacion.simular`
    y devuelve un objeto `EstadisticasPartidas`.
    """
    conteo = simular(juego, pnj, persona, n, semilla=semilla)
    return EstadisticasPartidas(
        nombre_juego=juego.nombre,
        nombre_pnj=nombre_pnj,
        nombre_persona=nombre_persona,
        n=n,
        victorias_pnj=conteo[1],
        empates=conteo[0],
        derrotas_pnj=conteo[-1],
    )


def jugar_con_registro(juego, pnj, persona, rng):
    """
    Ejecuta una partida completa registrando cada turno para análisis de comportamiento.
    Devuelve (utilidad, historial), donde cada entrada del historial es:
        (numero_turno_1_a_6, jugador, estado_antes, accion, estado_despues)
    """
    estado = juego.estado_inicial()
    historial = []
    while not juego.es_terminal(estado):
        jugador = juego.jugador_actual(estado)
        agente = pnj if jugador == PNJ else persona
        accion = agente.elegir(estado, rng)
        siguiente = lanzar_dado(juego, estado, accion, rng)
        historial.append((estado.turno + 1, jugador, estado, accion, siguiente))
        estado = siguiente
    return juego.utilidad(estado), historial


# ======================================================================
# 2. EXPERIMENTO 3: 3 PNJ CONTRA 2 PERSONAS SIMULADAS
# ======================================================================

def experimento3(juego, n=1000, semilla=1, solver=None):
    """
    Enfrenta tres PNJ (Minimax, Voraz, Al azar) contra dos personas simuladas
    (Al azar, Voraz), `n` partidas por combinación (6 combinaciones).
    """
    sol = solver or Minimax(juego)
    agentes_pnj = [
        ("Minimax", AgenteMinimax(juego, sol)),
        ("Voraz", AgenteVoraz(juego)),
        ("Al azar", AgenteAzar(juego)),
    ]
    agentes_persona = [
        ("Al azar", AgenteAzar(juego)),
        ("Voraz", AgenteVoraz(juego)),
    ]

    resultados = []
    semilla_actual = semilla
    for nombre_persona, persona in agentes_persona:
        for nombre_pnj, pnj in agentes_pnj:
            stats = correr_partidas(
                juego,
                pnj,
                persona,
                n=n,
                semilla=semilla_actual,
                nombre_pnj=nombre_pnj,
                nombre_persona=nombre_persona,
            )
            resultados.append(stats)
            semilla_actual += 1

    print(f"\n{SEPARADOR}")
    print(f"  EXPERIMENTO 3 - {juego.nombre}  ({n} partidas por combinación, semilla base={semilla})")
    print(SEPARADOR)
    print(
        f"  {'PNJ':10s} {'vs Persona':11s} | {'Gana PNJ':>14s} | {'Empates':>13s} | "
        f"{'Gana Pers.':>14s} | {'Util. media':>11s}"
    )
    print(SUBSEPARADOR)
    for st in resultados:
        print(
            f"  {st.nombre_pnj:10s} {st.nombre_persona:11s} | "
            f"{st.victorias_pnj:4d} ({st.pct_victorias:5.1f}%) | "
            f"{st.empates:4d} ({st.pct_empates:4.1f}%) | "
            f"{st.derrotas_pnj:4d} ({st.pct_derrotas:5.1f}%) | "
            f"{st.promedio_utilidad:+11.4f}"
        )
    print(SUBSEPARADOR)

    # Resumen comparativo automático
    por_rival = {}
    for st in resultados:
        por_rival.setdefault(st.nombre_persona, []).append(st)
    for rival, grupo in por_rival.items():
        mejor = max(grupo, key=lambda s: s.promedio_utilidad)
        peor = min(grupo, key=lambda s: s.promedio_utilidad)
        print(
            f"  Contra persona '{rival}': mejor PNJ = {mejor.nombre_pnj} "
            f"(util. {mejor.promedio_utilidad:+.4f}, {mejor.pct_victorias:.1f}% victorias) "
            f"vs {peor.nombre_pnj} (util. {peor.promedio_utilidad:+.4f})."
        )
    return resultados


# ======================================================================
# 3. EXPERIMENTO 4: COMPARACIÓN DE VARIANTES A Y B FRENTE AL JUEGO BASE
# ======================================================================

def _medir_uso_carnada(juego_a, solver_a, n, semilla):
    """Mide uso de carnada por zona, turno y estorbo en Variante A."""
    enfrentamientos = [
        ("Minimax vs Minimax", AgenteMinimax(juego_a, solver_a), AgenteMinimax(juego_a, solver_a)),
        ("Minimax vs Voraz", AgenteMinimax(juego_a, solver_a), AgenteVoraz(juego_a)),
        ("Minimax vs Al azar", AgenteMinimax(juego_a, solver_a), AgenteAzar(juego_a)),
    ]

    resumen = {}
    sem = semilla
    for etiqueta, pnj, persona in enfrentamientos:
        rng = random.Random(sem)
        sem += 1
        por_zona_pnj = Counter()
        por_turno_pnj = Counter()
        zona_turno_pnj = Counter()
        estorbo_pnj = Counter()
        partidas_con_carnada_pnj = 0

        por_zona_per = Counter()
        por_turno_per = Counter()
        partidas_con_carnada_per = 0

        for _ in range(n):
            _, historial = jugar_con_registro(juego_a, pnj, persona, rng)
            uso_pnj = False
            uso_per = False
            for turno, jug, est_antes, acc, _ in historial:
                if acc.forma == CARNADA:
                    hay_est = est_antes.posicion[1 - jug] == acc.destino
                    if jug == PNJ:
                        uso_pnj = True
                        por_zona_pnj[acc.destino] += 1
                        por_turno_pnj[turno] += 1
                        zona_turno_pnj[(acc.destino, turno)] += 1
                        estorbo_pnj[hay_est] += 1
                    else:
                        uso_per = True
                        por_zona_per[acc.destino] += 1
                        por_turno_per[turno] += 1
            if uso_pnj:
                partidas_con_carnada_pnj += 1
            if uso_per:
                partidas_con_carnada_per += 1

        resumen[etiqueta] = {
            "n": n,
            "partidas_pnj": partidas_con_carnada_pnj,
            "por_zona_pnj": por_zona_pnj,
            "por_turno_pnj": por_turno_pnj,
            "zona_turno_pnj": zona_turno_pnj,
            "estorbo_pnj": estorbo_pnj,
            "partidas_per": partidas_con_carnada_per,
            "por_zona_per": por_zona_per,
            "por_turno_per": por_turno_per,
        }
    return resumen


def _medir_visitas_zonas(juego, solver, n, semilla):
    """Mide visitas por zona (en especial Arrecife y Mar abierto) y tormentas."""
    enfrentamientos = [
        ("Minimax vs Minimax", AgenteMinimax(juego, solver), AgenteMinimax(juego, solver)),
        ("Minimax vs Voraz", AgenteMinimax(juego, solver), AgenteVoraz(juego)),
        ("Minimax vs Al azar", AgenteMinimax(juego, solver), AgenteAzar(juego)),
    ]

    resumen = {}
    sem = semilla
    for etiqueta, pnj, persona in enfrentamientos:
        rng = random.Random(sem)
        sem += 1
        visitas_pnj = Counter()
        pesca_pnj = Counter()
        visitas_total = Counter()
        tormentas_pnj = 0
        tormentas_total = 0

        for _ in range(n):
            _, historial = jugar_con_registro(juego, pnj, persona, rng)
            for _, jug, _, acc, est_despues in historial:
                visitas_total[acc.destino] += 1
                if jug == PNJ:
                    visitas_pnj[acc.destino] += 1
                    if acc.forma != SIN_PESCA:
                        pesca_pnj[acc.destino] += 1
                # Tormenta: pescó en Arrecife o Mar abierto y fue arrastrado al Puerto.
                if (
                    acc.forma != SIN_PESCA
                    and acc.destino in (ARRECIFE, MAR_ABIERTO)
                    and est_despues.posicion[jug] == PUERTO
                ):
                    tormentas_total += 1
                    if jug == PNJ:
                        tormentas_pnj += 1

        resumen[etiqueta] = {
            "n": n,
            "visitas_pnj": visitas_pnj,
            "pesca_pnj": pesca_pnj,
            "visitas_total": visitas_total,
            "tormentas_pnj": tormentas_pnj,
            "tormentas_total": tormentas_total,
        }
    return resumen


def experimento4(n=2000, semilla=1):
    """
    Experimento 4 completo:
      4.1 Comparación de valor inicial y mejor primera jugada (base vs A vs B)
      4.2 Variante A: uso de carnada por zona, turno y estorbo
      4.3 Variante B: visitas al Arrecife y Mar abierto frente al juego base
    """
    juegos = {clave: crear_juego(clave) for clave in ("base", "A", "B")}
    solvers = {clave: Minimax(j) for clave, j in juegos.items()}
    analisis_inicial = {
        clave: solvers[clave].analizar(juegos[clave].estado_inicial(), desde_cero=True)
        for clave in ("base", "A", "B")
    }

    # ------------------------------------------------------------------
    # 4.1 Comparación teórica (valor inicial y mejor primera jugada)
    # ------------------------------------------------------------------
    print(f"\n{SEPARADOR}")
    print("  EXPERIMENTO 4.1 - COMPARACIÓN DEL VALOR INICIAL Y PRIMERA JUGADA")
    print(SEPARADOR)
    v_base = float(analisis_inicial["base"].valor)
    print(
        f"  {'Juego':24s} | {'V(s0) exacto':>13s} | {'V(s0)':>9s} | "
        f"{'Δ vs base':>9s} | {'Nodos':>8s} | {'Mejor 1a jugada (Persona)'}"
    )
    print(SUBSEPARADOR)
    for clave in ("base", "A", "B"):
        an = analisis_inicial[clave]
        vf = float(an.valor)
        delta = vf - v_base
        delta_txt = "   ---   " if clave == "base" else f"{delta:+9.5f}"
        print(
            f"  {juegos[clave].nombre:24s} | {str(an.valor):>13s} | {vf:+9.5f} | "
            f"{delta_txt} | {an.nodos:8,d} | {an.elegida}"
        )
    print(SUBSEPARADOR)

    # ------------------------------------------------------------------
    # 4.2 Variante A: uso de carnada por zona y turno
    # ------------------------------------------------------------------
    print(f"\n{SEPARADOR}")
    print(f"  EXPERIMENTO 4.2 - VARIANTE A (CARNADA): USO POR ZONA Y TURNO ({n} partidas/escenario)")
    print(SEPARADOR)
    datos_a = _medir_uso_carnada(juegos["A"], solvers["A"], n=n, semilla=semilla)

    for etiqueta, d in datos_a.items():
        usos_pnj = d["partidas_pnj"]
        pct_pnj = 100.0 * usos_pnj / d["n"]
        print(f"\n  Escenario: {etiqueta} (PNJ usa carnada en {usos_pnj}/{d['n']} partidas = {pct_pnj:.1f}%)")
        if usos_pnj > 0:
            zonas_txt = " | ".join(
                f"{NOMBRE_ZONA[z]}: {d['por_zona_pnj'][z]} ({100.0 * d['por_zona_pnj'][z] / usos_pnj:.1f}%)"
                for z in (MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO)
            )
            turnos_txt = " | ".join(
                f"Turno {t}: {d['por_turno_pnj'][t]} ({100.0 * d['por_turno_pnj'][t] / usos_pnj:.1f}%)"
                for t in (2, 4, 6)
            )
            con_est = d["estorbo_pnj"][True]
            sin_est = d["estorbo_pnj"][False]
            print(f"    PNJ por zona : {zonas_txt}")
            print(f"    PNJ por turno: {turnos_txt}")
            print(
                f"    PNJ estorbo  : con estorbo {con_est} ({100.0 * con_est / usos_pnj:.1f}%) | "
                f"sin estorbo {sin_est} ({100.0 * sin_est / usos_pnj:.1f}%)"
            )
            # Matriz Zona x Turno del PNJ
            print("    Matriz Zona x Turno (PNJ):")
            print(f"      {'Zona':12s} | {'Turno 2':>9s} | {'Turno 4':>9s} | {'Turno 6':>9s} | {'Total':>7s}")
            for z in (MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO):
                t2 = d["zona_turno_pnj"][(z, 2)]
                t4 = d["zona_turno_pnj"][(z, 4)]
                t6 = d["zona_turno_pnj"][(z, 6)]
                tot = d["por_zona_pnj"][z]
                print(f"      {NOMBRE_ZONA[z]:12s} | {t2:9d} | {t4:9d} | {t6:9d} | {tot:7d}")

        if etiqueta == "Minimax vs Minimax":
            usos_per = d["partidas_per"]
            pct_per = 100.0 * usos_per / d["n"]
            print(
                f"    (Referencia Persona Minimax: usa carnada en {usos_per}/{d['n']} = {pct_per:.1f}%)"
            )
            if usos_per > 0:
                z_per = " | ".join(
                    f"{NOMBRE_ZONA[z]}: {100.0 * d['por_zona_per'][z] / usos_per:.1f}%"
                    for z in (MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO)
                )
                t_per = " | ".join(
                    f"T{t}: {100.0 * d['por_turno_per'][t] / usos_per:.1f}%"
                    for t in (1, 3, 5)
                )
                print(f"      Persona por zona : {z_per}")
                print(f"      Persona por turno: {t_per}")

    # ------------------------------------------------------------------
    # 4.3 Variante B: visitas al Arrecife y Mar abierto frente al juego base
    # ------------------------------------------------------------------
    print(f"\n{SEPARADOR}")
    print(f"  EXPERIMENTO 4.3 - VARIANTE B (MAL TIEMPO) VS JUEGO BASE ({n} partidas/escenario)")
    print(SEPARADOR)
    datos_base = _medir_visitas_zonas(juegos["base"], solvers["base"], n=n, semilla=semilla)
    datos_b = _medir_visitas_zonas(juegos["B"], solvers["B"], n=n, semilla=semilla)

    for etiqueta in ("Minimax vs Minimax", "Minimax vs Voraz", "Minimax vs Al azar"):
        db = datos_base[etiqueta]
        dv = datos_b[etiqueta]
        turnos_pnj = 3 * n

        arr_base = db["visitas_pnj"][ARRECIFE]
        arr_var = dv["visitas_pnj"][ARRECIFE]
        mar_base = db["visitas_pnj"][MAR_ABIERTO]
        mar_var = dv["visitas_pnj"][MAR_ABIERTO]
        tot_base = arr_base + mar_base
        tot_var = arr_var + mar_var

        def _delta_pct(nuevo, viejo):
            if viejo == 0:
                return "   N/A  "
            return f"{100.0 * (nuevo - viejo) / viejo:+7.1f}%"

        print(f"\n  Escenario: {etiqueta} ({turnos_pnj} turnos del PNJ)")
        print(
            f"    {'Zona':14s} | {'Base (vis/part)':>16s} | {'Var. B (vis/part)':>18s} | {'Cambio %':>8s}"
        )
        print("    " + "-" * 66)
        print(
            f"    {'Arrecife':14s} | {arr_base:5d} ({arr_base / n:5.3f}/p) | "
            f"{arr_var:5d} ({arr_var / n:5.3f}/p) | {_delta_pct(arr_var, arr_base)}"
        )
        print(
            f"    {'Mar abierto':14s} | {mar_base:5d} ({mar_base / n:5.3f}/p) | "
            f"{mar_var:5d} ({mar_var / n:5.3f}/p) | {_delta_pct(mar_var, mar_base)}"
        )
        print(
            f"    {'Arrecife+Mar':14s} | {tot_base:5d} ({tot_base / n:5.3f}/p) | "
            f"{tot_var:5d} ({tot_var / n:5.3f}/p) | {_delta_pct(tot_var, tot_base)}"
        )

        dist_base = " | ".join(
            f"{NOMBRE_ZONA[z]}:{100.0 * db['visitas_pnj'][z] / turnos_pnj:.1f}%"
            for z in (PUERTO, MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO)
        )
        dist_var = " | ".join(
            f"{NOMBRE_ZONA[z]}:{100.0 * dv['visitas_pnj'][z] / turnos_pnj:.1f}%"
            for z in (PUERTO, MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO)
        )
        print(f"    Distribución PNJ Base  : {dist_base}")
        print(f"    Distribución PNJ Var. B: {dist_var}")
        pescas_riesgo = dv["pesca_pnj"][ARRECIFE] + dv["pesca_pnj"][MAR_ABIERTO]
        tasa_tormenta = (100.0 * dv["tormentas_pnj"] / pescas_riesgo) if pescas_riesgo else 0.0
        print(
            f"    Tormentas sufridas por PNJ en Var. B: {dv['tormentas_pnj']}/{pescas_riesgo} "
            f"turnos pescando en zona de tormenta ({tasa_tormenta:.1f}%, teórico 25.0%)."
        )

    return {
        "inicial": analisis_inicial,
        "carnada": datos_a,
        "visitas_base": datos_base,
        "visitas_b": datos_b,
    }


def _resolver_juegos(opcion):
    if opcion.strip().lower() == "todos":
        return ["base", "A", "B"]
    return [opcion]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="Experimentos 3 y 4 de Pesca en el Pacífico (Persona C)."
    )
    ap.add_argument(
        "--exp",
        choices=["3", "4", "todos"],
        default="todos",
        help="Experimento a ejecutar: 3, 4 o todos (default: todos).",
    )
    ap.add_argument(
        "--juego",
        default="todos",
        help="Para exp 3: base, A, B o todos (default: todos).",
    )
    ap.add_argument(
        "--n",
        type=int,
        default=1000,
        help="Número de partidas por combinación/escenario (default: 1000).",
    )
    ap.add_argument(
        "--semilla",
        type=int,
        default=1,
        help="Semilla base para reproducibilidad (default: 1).",
    )
    args = ap.parse_args()

    if args.exp in ("3", "todos"):
        for clave in _resolver_juegos(args.juego):
            experimento3(crear_juego(clave), n=args.n, semilla=args.semilla)

    if args.exp in ("4", "todos"):
        experimento4(n=args.n, semilla=args.semilla)
