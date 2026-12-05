"""Simulación de partidas (experimentos 1-3; C lo reutiliza)."""
import random
from collections import Counter
from reglas import PNJ

def lanzar_dado(juego, estado, accion, rng):
    """Muestrea el resultado real con las probabilidades exactas (solo al jugar/simular;
    el minimax nunca muestrea)."""
    salidas = juego.resultados(estado, accion)
    r, acumulado = rng.random(), 0.0
    for prob, siguiente in salidas:
        acumulado += float(prob)
        if r < acumulado:
            return siguiente
    return salidas[-1][1]

def jugar(juego, pnj, persona, rng):
    """Una partida completa. Devuelve la utilidad (+1, 0, -1) desde el punto de vista del PNJ."""
    s = juego.estado_inicial()
    while not juego.es_terminal(s):
        agente = pnj if juego.jugador_actual(s) == PNJ else persona
        s = lanzar_dado(juego, s, agente.elegir(s, rng), rng)
    return juego.utilidad(s)

def simular(juego, pnj, persona, n, semilla=0):
    """Counter {+1: gana PNJ, 0: empate, -1: gana persona}."""
    rng = random.Random(semilla)
    return Counter(jugar(juego, pnj, persona, rng) for _ in range(n))