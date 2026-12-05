"""Pruebas de la IA contra el motor real. Ejecutar: python prueba_ia.py"""
from fractions import Fraction
from reglas import *
from ia.minimax import Minimax
from ia.agentes import AgenteMinimax, AgenteVoraz, AgenteAzar
from ia.simulacion import simular

def valor_ingenuo(j, s):
    """Expectiminimax SIN memoización, para comprobar que la memo no cambia el valor."""
    if j.es_terminal(s):
        return Fraction(j.utilidad(s))
    vs = [sum((p * valor_ingenuo(j, n) for p, n in j.resultados(s, a)), Fraction(0))
          for a in j.acciones(s)]
    return max(vs) if j.jugador_actual(s) == PNJ else min(vs)

def prueba_ejemplo_4_1():
    j = JuegoBase()
    s = Estado(5, (MAR_ABIERTO, MANGLAR), (0, 1, 0, 4, 1), (2, 2), (False, True), (False, False))
    an = Minimax(j).analizar(s)
    v = {i.accion.destino: i.valor for i in an.acciones}
    assert v == {MANGLAR: Fraction(5, 6), PUERTO: 0, ARRECIFE: Fraction(1, 2)}, v
    assert an.elegida == Accion(MANGLAR, ANZUELO) and an.valor == Fraction(5, 6)
    print("ok: ejemplo 4.1 (5/6, 0, 1/2) y el PNJ se queda en el Manglar")

def prueba_memo_igual_a_ingenuo():
    for nombre in ("base", "A", "B"):
        j = crear_juego(nombre)
        s = j.estado_inicial()
        for _ in range(3):   # avanzar 3 turnos con la primera acción -> quedan 3 por buscar
            s = j.resultados(s, j.acciones(s)[0])[0][1]
        assert Minimax(j).valor(s) == valor_ingenuo(j, s)
    print("ok: memoización == sin memoización (base, A, B)")

def prueba_agentes_y_simulacion():
    j = crear_juego("base")
    sol = Minimax(j)
    mm = AgenteMinimax(j, sol)
    c = simular(j, mm, AgenteAzar(j), 300, 1)
    assert sum(c.values()) == 300 and c[1] > c[-1]
    voraz = AgenteVoraz(j)
    assert voraz.elegir(j.estado_inicial()) in j.acciones(j.estado_inicial())
    # misma semilla -> misma partida
    assert simular(j, mm, voraz, 200, 7) == simular(j, mm, voraz, 200, 7)
    print("ok: agentes y semilla reproducible")

if __name__ == "__main__":
    prueba_ejemplo_4_1(); prueba_memo_igual_a_ingenuo(); prueba_agentes_y_simulacion()
    print("\nTODAS LAS PRUEBAS DE LA IA PASARON")