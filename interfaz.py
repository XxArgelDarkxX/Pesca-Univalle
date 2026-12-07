"""
interfaz.py  -  Interfaz de consola para "Pesca en el Pacífico"  (Persona C)

Contiene SOLO la interfaz de usuario por consola y la ejecución interactiva
de partidas (persona vs PNJ minimax). Reutiliza:
    - reglas.py      (Persona A): motor de reglas y estados
    - ia/minimax.py  (Persona B): algoritmo expectiminimax y análisis del PNJ

No modifica ni duplica la lógica del minimax.
"""

from dataclasses import dataclass, replace
import random

from reglas import (
    ANZUELO,
    ANZUELO_BASE,
    ARRECIFE,
    BAHIA,
    CARNADA,
    MANGLAR,
    MAR_ABIERTO,
    NOMBRE_JUGADOR,
    NOMBRE_ZONA,
    PERSONA,
    PNJ,
    PUERTO,
    PUNTOS_POR_PEZ,
    RED,
    SIN_PESCA,
    TOTAL_TURNOS,
    JuegoCarnada,
    JuegoMalTiempo,
    crear_juego,
)
from ia.minimax import Minimax, ganancia_esperada


SEPARADOR = "=" * 72
SUBSEPARADOR = "-" * 72


@dataclass
class ResultadoDado:
    """Detalle legible del lanzamiento de dado(s) en un turno real."""
    estado_siguiente: object
    tipo_dado: str           # "ninguno", "d6", "d4"
    valor_dado: int | None   # cara obtenida en el dado de pesca (o None)
    umbral: int | None       # mínimo necesario en d6 (anzuelo/carnada)
    hay_estorbo: bool
    capturados: int
    puntos_ganados: int
    dado_tormenta: int | None = None
    hubo_tormenta: bool = False
    puntos_perdidos_tormenta: int = 0


def _cambiar(tupla, indice, valor):
    lista = list(tupla)
    lista[indice] = valor
    return tuple(lista)


def resolver_turno_con_dado(juego, estado, accion, rng):
    """
    Ejecuta un turno real lanzando los dados físicos (d6/d4) con `rng`,
    devuelve un ResultadoDado con el detalle exacto para mostrar en consola
    y verifica que el estado resultante sea uno de los legales en
    `juego.resultados(estado, accion)`.
    """
    jugador = juego.jugador_actual(estado)
    zona = accion.destino
    hay_estorbo = estado.posicion[1 - jugador] == zona

    posicion = _cambiar(estado.posicion, jugador, zona)
    siguiente = replace(estado, posicion=posicion, turno=estado.turno + 1)

    if accion.forma == SIN_PESCA:
        res = ResultadoDado(
            estado_siguiente=siguiente,
            tipo_dado="ninguno",
            valor_dado=None,
            umbral=None,
            hay_estorbo=False,
            capturados=0,
            puntos_ganados=0,
        )
    elif accion.forma in (ANZUELO, CARNADA):
        con_carnada = accion.forma == CARNADA
        umbral = ANZUELO_BASE[zona] + (1 if hay_estorbo else 0) - (1 if con_carnada else 0)
        d6 = rng.randint(1, 6)
        capturados = 1 if d6 >= umbral else 0
        puntos_ganados = capturados * PUNTOS_POR_PEZ[zona]
        siguiente = juego._aplicar_captura(siguiente, jugador, accion, capturados)
        res = ResultadoDado(
            estado_siguiente=siguiente,
            tipo_dado="d6",
            valor_dado=d6,
            umbral=umbral,
            hay_estorbo=hay_estorbo,
            capturados=capturados,
            puntos_ganados=puntos_ganados,
        )
    elif accion.forma == RED:
        d4 = rng.randint(1, 4)
        brutos = max(0, d4 - 2)
        if hay_estorbo:
            brutos = max(0, brutos - 1)
        capturados = min(brutos, estado.peces[zona])
        puntos_ganados = capturados * PUNTOS_POR_PEZ[zona]
        siguiente = juego._aplicar_captura(siguiente, jugador, accion, capturados)
        res = ResultadoDado(
            estado_siguiente=siguiente,
            tipo_dado="d4",
            valor_dado=d4,
            umbral=None,
            hay_estorbo=hay_estorbo,
            capturados=capturados,
            puntos_ganados=puntos_ganados,
        )
    else:
        raise ValueError(f"Forma de pesca desconocida: {accion.forma!r}")

    # Variante B (mal tiempo): tras pescar en Arrecife o Mar abierto se lanza d4.
    if (
        isinstance(juego, JuegoMalTiempo)
        and accion.forma != SIN_PESCA
        and zona in juego.ZONAS_DE_TORMENTA
    ):
        d4_tormenta = rng.randint(1, 4)
        res.dado_tormenta = d4_tormenta
        if d4_tormenta == 1:
            res.hubo_tormenta = True
            puntos_antes = siguiente.puntos[jugador]
            puntos_despues = max(0, puntos_antes - 1)
            res.puntos_perdidos_tormenta = puntos_antes - puntos_despues
            siguiente = replace(
                siguiente,
                puntos=_cambiar(siguiente.puntos, jugador, puntos_despues),
                posicion=_cambiar(siguiente.posicion, jugador, PUERTO),
            )
            res.estado_siguiente = siguiente

    # Garantizar coherencia total con el motor de reglas (Persona A).
    estados_legales = {est for _, est in juego.resultados(estado, accion)}
    if res.estado_siguiente not in estados_legales:
        raise RuntimeError(
            "Inconsistencia entre lanzamiento de dado y juego.resultados()."
        )
    return res


def _marca_lanchas(estado, zona):
    """Etiqueta corta de qué lanchas están en `zona`."""
    presentes = []
    if estado.posicion[PERSONA] == zona:
        presentes.append("PER")
    if estado.posicion[PNJ] == zona:
        presentes.append("PNJ")
    return f"[{','.join(presentes)}]" if presentes else "[   ]"


def mostrar_mapa_y_estado(juego, estado):
    """Imprime el mapa ASCII con peces, posiciones, puntos y recursos."""
    es_carnada = isinstance(juego, JuegoCarnada)
    es_tormenta = isinstance(juego, JuegoMalTiempo)

    turno_label = (
        f"FIN DE PARTIDA ({estado.turno}/{TOTAL_TURNOS})"
        if juego.es_terminal(estado)
        else f"Turno {estado.turno + 1}/{TOTAL_TURNOS}  ->  Juega: {NOMBRE_JUGADOR[juego.jugador_actual(estado)]}"
    )

    print(f"\n{SEPARADOR}")
    print(f"  {juego.nombre.upper()}  |  {turno_label}")
    print(SEPARADOR)

    p_puerto = _marca_lanchas(estado, PUERTO)
    p_manglar = _marca_lanchas(estado, MANGLAR)
    p_bahia = _marca_lanchas(estado, BAHIA)
    p_arrecife = _marca_lanchas(estado, ARRECIFE)
    p_mar = _marca_lanchas(estado, MAR_ABIERTO)

    tormenta_tag = " (!)" if es_tormenta else ""
    print(f"                  +--- Manglar (1pt, d6>=2) peces:{estado.peces[MANGLAR]} {p_manglar} ---+")
    print(f"                 /                                                    \\")
    print(
        f"  Puerto {p_puerto}                                                     "
        f"Arrecife{tormenta_tag} (3pt, d6>=4) peces:{estado.peces[ARRECIFE]} {p_arrecife}"
        f" --- Mar abierto{tormenta_tag} (4pt, d6=6) peces:{estado.peces[MAR_ABIERTO]} {p_mar}"
    )
    print(f"                 \\                                                    /")
    print(f"                  +--- Bahía   (2pt, d6>=3) peces:{estado.peces[BAHIA]} {p_bahia} ---+")
    if es_tormenta:
        print("  (!) Zona de tormenta: tras pescar se lanza d4; con 1 pierde 1 pt y vuelve al Puerto.")

    print(SUBSEPARADOR)
    for jug in (PERSONA, PNJ):
        red_txt = "usada" if estado.red_usada[jug] else "disponible"
        extra = ""
        if es_carnada:
            carn_txt = "usada" if estado.carnada_usada[jug] else "disponible"
            extra = f" | Carnada: {carn_txt}"
        print(
            f"  {NOMBRE_JUGADOR[jug]:8s}: {estado.puntos[jug]:2d} pts | "
            f"Zona: {NOMBRE_ZONA[estado.posicion[jug]]:11s} | Red: {red_txt:10s}{extra}"
        )
    print(SUBSEPARADOR)


def _descripcion_accion(juego, estado, accion):
    """Descripción clara de una acción incluyendo umbral/estorbo para ayudar al jugador."""
    jugador = juego.jugador_actual(estado)
    zona = accion.destino
    hay_estorbo = estado.posicion[1 - jugador] == zona

    if accion.forma == SIN_PESCA:
        return str(accion)

    if accion.forma in (ANZUELO, CARNADA):
        con_carnada = accion.forma == CARNADA
        umbral = ANZUELO_BASE[zona] + (1 if hay_estorbo else 0) - (1 if con_carnada else 0)
        if umbral > 6:
            req = "d6: imposible"
        elif umbral <= 1:
            req = "d6>=1 (seguro)"
        else:
            req = f"d6>={umbral}"
        est_txt = ", estorbo" if hay_estorbo else ""
        return f"{accion} [{req}{est_txt}]"

    # RED
    est_txt = " (estorbo: -1 pez)" if hay_estorbo else ""
    return f"{accion} [d4-2{est_txt}]"


def mostrar_analisis_pnj(juego, estado, analisis):
    """Muestra el análisis completo del PNJ (valores exactos, nodos, tiempo y desempate)."""
    print("\n  [Análisis Minimax del PNJ (nodo MAX)]")
    print(f"  {'Acción':42s} {'Valor exacto':>14s}  {'Decimal':>10s}")
    print("  " + "-" * 68)

    acciones_ordenadas = sorted(analisis.acciones, key=lambda i: i.valor, reverse=True)
    empatadas = [i for i in analisis.acciones if i.valor == analisis.valor]

    for info in acciones_ordenadas:
        marca = "  <-- ELEGIDA" if info.accion == analisis.elegida else ""
        print(
            f"  {str(info.accion):42s} {str(info.valor):>14s}  "
            f"{float(info.valor):+10.5f}{marca}"
        )

    print("  " + "-" * 68)
    print(
        f"  Valor del estado (MAX): {analisis.valor} ({float(analisis.valor):+.5f})"
    )
    print(
        f"  Nodos recorridos: {analisis.nodos:,} "
        f"(decisión: {analisis.expandidos:,}, azar: {analisis.nodos_azar:,}, "
        f"memo: {analisis.aciertos_memo:,}) | Tiempo: {analisis.segundos:.4f} s"
    )
    if len(empatadas) > 1:
        gan = ganancia_esperada(juego, estado, analisis.elegida, PNJ)
        print(
            f"  Desempate ({len(empatadas)} acciones con valor {analisis.valor}): "
            f"se elige mayor ganancia esperada en el turno ({float(gan):.3f} pts); "
            f"si persiste, primera en orden legal."
        )


def mostrar_resultado_turno(jugador, accion, res):
    """Imprime la acción elegida y el resultado exacto de los dados."""
    nombre = NOMBRE_JUGADOR[jugador]
    print(f"\n  >> {nombre} elige: {accion}")

    if res.tipo_dado == "ninguno":
        print("     No se pesca en este turno (sin dado).")
    elif res.tipo_dado == "d6":
        est_txt = " (con estorbo del rival)" if res.hay_estorbo else ""
        req_txt = "imposible" if res.umbral > 6 else f"{max(1, res.umbral)} o más"
        if res.capturados > 0:
            print(
                f"     Dado d6: {res.valor_dado} (necesitaba {req_txt}{est_txt}) "
                f"-> ¡Capturó 1 pez! (+{res.puntos_ganados} pts)"
            )
        else:
            print(
                f"     Dado d6: {res.valor_dado} (necesitaba {req_txt}{est_txt}) "
                f"-> No capturó peces."
            )
    elif res.tipo_dado == "d4":
        est_txt = " (con estorbo: -1 pez)" if res.hay_estorbo else ""
        if res.capturados > 0:
            plural = "pez" if res.capturados == 1 else "peces"
            print(
                f"     Dado d4 (red): {res.valor_dado}{est_txt} "
                f"-> ¡Capturó {res.capturados} {plural}! (+{res.puntos_ganados} pts)"
            )
        else:
            print(
                f"     Dado d4 (red): {res.valor_dado}{est_txt} "
                f"-> No capturó peces (la red se gasta)."
            )

    if res.dado_tormenta is not None:
        if res.hubo_tormenta:
            print(
                f"     Dado d4 (tormenta): {res.dado_tormenta} "
                f"-> ¡TORMENTA! Pierde {res.puntos_perdidos_tormenta} pt "
                f"y la lancha es arrastrada al Puerto."
            )
        else:
            print(
                f"     Dado d4 (tormenta): {res.dado_tormenta} -> Buen clima, sin tormenta."
            )


def pedir_opcion_entera(prompt, minimo, maximo, input_fn=input):
    """Pide un entero en [minimo, maximo] con validación robusta."""
    while True:
        crudo = input_fn(prompt).strip()
        if not crudo:
            print(f"  Entrada vacía. Ingrese un número entre {minimo} y {maximo}.")
            continue
        try:
            valor = int(crudo)
        except ValueError:
            print(f"  Entrada inválida ({crudo!r}). Ingrese un número entero.")
            continue
        if minimo <= valor <= maximo:
            return valor
        print(f"  Opción fuera de rango. Debe estar entre {minimo} y {maximo}.")


def pedir_accion_persona(juego, estado, input_fn=input):
    """Muestra las acciones legales y solicita una elección válida a la persona."""
    acciones = juego.acciones(estado)
    print("\n  Acciones legales disponibles:")
    for idx, acc in enumerate(acciones, start=1):
        print(f"    {idx}. {_descripcion_accion(juego, estado, acc)}")
    eleccion = pedir_opcion_entera(
        f"  Seleccione una acción (1-{len(acciones)}): ",
        1,
        len(acciones),
        input_fn=input_fn,
    )
    return acciones[eleccion - 1]


def seleccionar_juego_consola(input_fn=input):
    """Menú interactivo para escoger el modo de juego."""
    print("\nSeleccione el modo de juego:")
    print("  1. Juego base")
    print("  2. Variante A: carnada")
    print("  3. Variante B: mal tiempo (tormenta)")
    opcion = pedir_opcion_entera("Opción (1-3): ", 1, 3, input_fn=input_fn)
    clave = {1: "base", 2: "A", 3: "B"}[opcion]
    return crear_juego(clave)


def pedir_semilla_consola(input_fn=input):
    """Permite al usuario ingresar una semilla entera o generar una aleatoria."""
    while True:
        crudo = input_fn("Semilla para los dados (Enter para aleatoria): ").strip()
        if not crudo:
            semilla = random.SystemRandom().randint(0, 999_999)
            print(f"  Semilla generada: {semilla}")
            return semilla
        try:
            return int(crudo)
        except ValueError:
            print(f"  Semilla inválida ({crudo!r}). Debe ser un número entero o Enter.")


def jugar_consola(juego=None, semilla=None, input_fn=input):
    """
    Ejecuta una partida completa por consola de Persona contra PNJ (minimax).
    Devuelve el estado terminal alcanzado.
    """
    if juego is None:
        juego = seleccionar_juego_consola(input_fn=input_fn)
    if semilla is None:
        semilla = pedir_semilla_consola(input_fn=input_fn)

    rng = random.Random(semilla)
    solver = Minimax(juego)
    estado = juego.estado_inicial()

    print(f"\n{SEPARADOR}")
    print(f"  INICIO DE PARTIDA: {juego.nombre}  |  Semilla: {semilla}")
    print("  Regla de desempate del PNJ: 1) mayor valor minimax,")
    print("  2) mayor ganancia esperada en el turno, 3) orden legal de acciones.")
    print(SEPARADOR)

    while not juego.es_terminal(estado):
        mostrar_mapa_y_estado(juego, estado)
        jugador = juego.jugador_actual(estado)

        if jugador == PERSONA:
            accion = pedir_accion_persona(juego, estado, input_fn=input_fn)
        else:
            print("\n  Calculando decisión óptima del PNJ...")
            analisis = solver.analizar(estado)
            mostrar_analisis_pnj(juego, estado, analisis)
            accion = analisis.elegida

        res = resolver_turno_con_dado(juego, estado, accion, rng)
        mostrar_resultado_turno(jugador, accion, res)
        estado = res.estado_siguiente

    # Resumen final
    mostrar_mapa_y_estado(juego, estado)
    util = juego.utilidad(estado)
    if util == 1:
        veredicto = "¡Gana el PNJ!"
    elif util == -1:
        veredicto = "¡Gana la Persona!"
    else:
        veredicto = "¡Empate!"

    print(f"\n  RESULTADO FINAL: {veredicto}")
    print(
        f"  Marcador: Persona {estado.puntos[PERSONA]} - {estado.puntos[PNJ]} PNJ "
        f"| Utilidad (vista PNJ): {util:+d} | Semilla: {semilla}"
    )
    print(SEPARADOR)
    return estado
