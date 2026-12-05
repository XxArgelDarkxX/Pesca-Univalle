"""
prueba_reglas.py  -  Pruebas del motor de reglas.

Ejecutar:  python prueba_reglas.py
Si todo está bien imprime "TODAS LAS PRUEBAS PASARON".
"""

import random
from dataclasses import replace
from fractions import Fraction

from reglas import (
    PERSONA, PNJ, PUERTO, MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO,
    SIN_PESCA, ANZUELO, RED, CARNADA, TOTAL_TURNOS,
    Accion, Estado, JuegoBase, JuegoCarnada, JuegoMalTiempo, crear_juego,
)


def prueba_estado_inicial_y_acciones():
    base, a = JuegoBase(), JuegoCarnada()
    inicial = base.estado_inicial()
    assert inicial.turno == 0 and inicial.puntos == (0, 0)
    assert inicial.posicion == (PUERTO, PUERTO)
    assert base.jugador_actual(inicial) == PERSONA          # empieza la persona

    # Desde el puerto: quedarse (sin pescar) + Manglar y Bahía con anzuelo o red.
    acciones = base.acciones(inicial)
    assert len(acciones) == 1 + 2 + 2, acciones
    assert Accion(PUERTO, SIN_PESCA) in acciones
    assert Accion(MANGLAR, RED) in acciones and Accion(BAHIA, ANZUELO) in acciones
    # En la variante A se suma la carnada: 1 + 3 + 3.
    assert len(a.acciones(a.estado_inicial())) == 7
    print("ok: estado inicial y acciones")


def prueba_tabla_anzuelo_variante_a():
    """Reproduce la tabla de la sección 3.1: número mínimo que se necesita en el d6."""
    # (zona, sin carnada, con carnada, rival sin carnada, rival con carnada)
    tabla = [
        (MANGLAR,     2, 1, 3, 2),
        (BAHIA,       3, 2, 4, 3),
        (ARRECIFE,    4, 3, 5, 4),
        (MAR_ABIERTO, 6, 5, 7, 6),   # 7 = imposible
    ]
    p = JuegoBase.probabilidad_anzuelo
    for zona, sin, con, rival_sin, rival_con in tabla:
        assert p(zona, False, False) == Fraction(7 - sin, 6)
        assert p(zona, False, True) == Fraction(min(6, 7 - con), 6)
        assert p(zona, True, False) == Fraction(max(0, 7 - rival_sin), 6)
        assert p(zona, True, True) == Fraction(7 - rival_con, 6)
    assert p(MANGLAR, False, True) == 1          # seguro
    assert p(MAR_ABIERTO, True, False) == 0      # imposible
    print("ok: tabla del anzuelo (variante A)")


def prueba_red():
    d = JuegoBase._distribucion_red
    assert d(4, False) == {0: Fraction(1, 2), 1: Fraction(1, 4), 2: Fraction(1, 4)}
    assert d(4, True) == {0: Fraction(3, 4), 1: Fraction(1, 4)}        # estorbo: 1 menos
    assert d(1, False) == {0: Fraction(1, 2), 1: Fraction(1, 2)}       # solo queda 1 pez
    assert d(0, False) == {0: Fraction(1)}
    print("ok: red (d4 - 2, estorbo, tope de peces)")


def prueba_red_una_sola_vez_y_carnada_una_sola_vez():
    juego = JuegoCarnada()
    est = juego.estado_inicial()
    est = juego.resultados(est, Accion(MANGLAR, RED))[0][1]             # persona usa red
    assert est.red_usada == (True, False)
    est = juego.resultados(est, Accion(MANGLAR, CARNADA))[0][1]         # PNJ usa carnada
    assert est.carnada_usada == (False, True)
    # Turno 3 (persona): ya no tiene red, pero sí carnada.
    formas = {a.forma for a in juego.acciones(est) if a.destino == MANGLAR}
    assert RED not in formas and CARNADA in formas and ANZUELO in formas
    # Turno 4 (PNJ): ya gastó la carnada; todavía tiene red.
    est = juego.resultados(est, Accion(MANGLAR, ANZUELO))[0][1]
    formas = {a.forma for a in juego.acciones(est) if a.destino == MANGLAR}
    assert CARNADA not in formas and RED in formas
    print("ok: red y carnada se gastan")


def prueba_estorbo_y_zona_agotada():
    juego = JuegoBase()
    est = replace(juego.estado_inicial(), posicion=(BAHIA, BAHIA))
    # Persona pesca en la bahía con el PNJ en la misma zona: necesita 4 o más -> 3/6.
    res = dict((e.puntos, p) for p, e in juego.resultados(est, Accion(BAHIA, ANZUELO)))
    assert res == {(2, 0): Fraction(1, 2), (0, 0): Fraction(1, 2)}, res
    # Zona sin peces: la única opción de ese destino es no pescar.
    vacio = replace(est, peces=(0, 3, 0, 4, 1))
    assert Accion(BAHIA, SIN_PESCA) in juego.acciones(vacio)
    assert Accion(BAHIA, ANZUELO) not in juego.acciones(vacio)
    print("ok: estorbo y zona agotada")


def prueba_tormenta():
    juego = JuegoMalTiempo()
    # Turno de la persona, en el Arrecife, con 5 puntos. Pesca con anzuelo (prob. 1/2).
    est = replace(juego.estado_inicial(), posicion=(ARRECIFE, MANGLAR), puntos=(5, 0))
    res = {(e.puntos[PERSONA], e.posicion[PERSONA], e.peces[ARRECIFE]): p
           for p, e in juego.resultados(est, Accion(ARRECIFE, ANZUELO))}
    # Captura (1/2) y tormenta (1/4): 5+3-1 = 7 pts, al puerto, pez desaparece.
    assert res[(7, PUERTO, 3)] == Fraction(1, 8)
    assert res[(8, ARRECIFE, 3)] == Fraction(3, 8)
    # No captura (1/2): tormenta pierde 1 punto igual.
    assert res[(4, PUERTO, 4)] == Fraction(1, 8)
    assert res[(5, ARRECIFE, 4)] == Fraction(3, 8)
    # Nunca baja de 0 puntos.
    cero = replace(est, puntos=(0, 0), peces=(0, 3, 3, 0, 1))  # Arrecife sin peces: no se pesca
    en_mar = replace(est, posicion=(MAR_ABIERTO, MANGLAR), puntos=(0, 0))
    assert all(e.puntos[PERSONA] >= 0
               for _, e in juego.resultados(en_mar, Accion(MAR_ABIERTO, ANZUELO)))
    # Moverse sin pescar (zona sin peces) no provoca tormenta.
    sin_peces = replace(est, peces=(0, 3, 3, 0, 1))
    assert juego.resultados(sin_peces, Accion(ARRECIFE, SIN_PESCA)) == [
        (Fraction(1), replace(sin_peces, turno=1))]
    # Pescar en Manglar/Bahía no provoca tormenta.
    assert all(p == 1 or e.posicion[PERSONA] == MANGLAR
               for p, e in juego.resultados(est, Accion(MANGLAR, RED)))
    print("ok: tormenta (variante B)")


def valor(juego, estado):
    """Minimax/expectimax mínimo, SOLO para verificar el ejemplo del PDF."""
    if juego.es_terminal(estado):
        return Fraction(juego.utilidad(estado))
    valores = [valor_accion(juego, estado, a) for a in juego.acciones(estado)]
    return max(valores) if juego.jugador_actual(estado) == PNJ else min(valores)


def valor_accion(juego, estado, accion):
    return sum(p * valor(juego, s) for p, s in juego.resultados(estado, accion))


def prueba_ejemplo_seccion_4_1():
    """Último turno del juego base: valores 5/6 (Manglar), 0 (Puerto) y 1/2 (Arrecife)."""
    juego = JuegoBase()
    est = Estado(
        turno=5,                          # le toca al PNJ en el turno 6
        posicion=(MAR_ABIERTO, MANGLAR),
        peces=(0, 1, 0, 4, 1),            # Manglar 1 pez, Arrecife 4 peces
        puntos=(2, 2),
        red_usada=(False, True),          # el PNJ ya usó su red
        carnada_usada=(False, False),
    )
    acciones = juego.acciones(est)
    assert len(acciones) == 3, acciones
    valores = {a.destino: valor_accion(juego, est, a) for a in acciones}
    assert valores == {MANGLAR: Fraction(5, 6), PUERTO: Fraction(0), ARRECIFE: Fraction(1, 2)}, valores
    print("ok: ejemplo 4.1 del enunciado (5/6, 0, 1/2)")


def prueba_partidas_aleatorias():
    """Partidas al azar en los 3 juegos: probabilidades suman 1 y el juego termina bien."""
    rng = random.Random(0)
    for nombre in ("base", "A", "B"):
        juego = crear_juego(nombre)
        for _ in range(300):
            est = juego.estado_inicial()
            while not juego.es_terminal(est):
                accion = rng.choice(juego.acciones(est))
                salidas = juego.resultados(est, accion)
                assert sum(p for p, _ in salidas) == 1
                assert len({s for _, s in salidas}) == len(salidas)   # estados sin repetir
                assert all(p > 0 for p, _ in salidas)
                for _, s in salidas:
                    assert all(n >= 0 for n in s.peces) and all(n >= 0 for n in s.puntos)
                    assert s.turno == est.turno + 1
                est = rng.choice(salidas)[1]
            assert est.turno == TOTAL_TURNOS
            assert juego.utilidad(est) in (-1, 0, 1)
    print("ok: partidas aleatorias en base, A y B")


if __name__ == "__main__":
    prueba_estado_inicial_y_acciones()
    prueba_tabla_anzuelo_variante_a()
    prueba_red()
    prueba_red_una_sola_vez_y_carnada_una_sola_vez()
    prueba_estorbo_y_zona_agotada()
    prueba_tormenta()
    prueba_ejemplo_seccion_4_1()
    prueba_partidas_aleatorias()
    print("\nTODAS LAS PRUEBAS PASARON")
