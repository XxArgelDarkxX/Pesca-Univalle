"""
prueba_interfaz_y_experimentos.py  -  Pruebas de Persona C (interfaz y experimentos).

Ejecutar:  python prueba_interfaz_y_experimentos.py
Si todo está bien imprime "TODAS LAS PRUEBAS DE PERSONA C PASARON".
"""

from collections import Counter
from contextlib import redirect_stdout
import io
import random

from reglas import crear_juego, TOTAL_TURNOS
from ia.agentes import AgenteAzar, AgenteVoraz
from interfaz import (
    jugar_consola,
    pedir_opcion_entera,
    resolver_turno_con_dado,
)
from experimentos_c import correr_partidas, experimento3, experimento4


def prueba_resolver_dado_coherente_con_reglas():
    """
    Comprueba que resolver_turno_con_dado produce SIEMPRE estados legales
    de juego.resultados() y que la frecuencia empírica concuerda con las
    probabilidades exactas en base, A y B.
    """
    rng = random.Random(123)
    for clave in ("base", "A", "B"):
        juego = crear_juego(clave)
        for _ in range(120):
            est = juego.estado_inicial()
            while not juego.es_terminal(est):
                acc = rng.choice(juego.acciones(est))
                res = resolver_turno_con_dado(juego, est, acc, rng)
                legales = {s for _, s in juego.resultados(est, acc)}
                assert res.estado_siguiente in legales
                est = res.estado_siguiente
            assert est.turno == TOTAL_TURNOS

    # Verificación empírica en Variante B (Arrecife: anzuelo + tormenta)
    jb = crear_juego("B")
    s0 = jb.estado_inicial()
    # Llevar a Persona al Arrecife en 2 pasos
    s1 = jb.resultados(s0, [a for a in jb.acciones(s0) if a.destino == 1][0])[0][1]
    s2 = jb.resultados(s1, [a for a in jb.acciones(s1) if a.destino == 2][0])[0][1]
    acc_arr = [a for a in jb.acciones(s2) if a.destino == 3 and a.forma == "anzuelo"][0]
    conteo = Counter()
    rng2 = random.Random(7)
    n = 4000
    for _ in range(n):
        conteo[resolver_turno_con_dado(jb, s2, acc_arr, rng2).estado_siguiente] += 1
    for prob, est_esp in jb.resultados(s2, acc_arr):
        freq = conteo[est_esp] / n
        assert abs(freq - float(prob)) < 0.03, (freq, float(prob))
    print("ok: resolver_turno_con_dado coherente con reglas (base, A y B)")


def prueba_validacion_entrada():
    """Valida que pedir_opcion_entera rechace entradas inválidas hasta recibir una correcta."""
    entradas = iter(["", "abc", "0", "9", "-1", "2"])
    buf = io.StringIO()
    with redirect_stdout(buf):
        val = pedir_opcion_entera("> ", 1, 3, input_fn=lambda _: next(entradas))
    assert val == 2
    print("ok: validación de entrada por consola")


def prueba_partida_consola_completa_y_reproducible():
    """Simula partidas completas por consola en base, A y B y comprueba reproducibilidad."""
    for clave in ("base", "A", "B"):
        j = crear_juego(clave)
        # Siempre elegir opción 1 (con algunas entradas inválidas intercaladas)
        entradas1 = iter(["x", "99", "1", "1", "1"])
        entradas2 = iter(["1", "1", "1"])
        with redirect_stdout(io.StringIO()):
            fin1 = jugar_consola(juego=j, semilla=42, input_fn=lambda _: next(entradas1))
            fin2 = jugar_consola(juego=j, semilla=42, input_fn=lambda _: next(entradas2))
        assert fin1.turno == TOTAL_TURNOS
        assert fin1 == fin2, f"Partida con misma semilla difiere en {clave}"
    print("ok: partida por consola completa y reproducible (base, A y B)")


def prueba_corredor_y_experimentos():
    """Comprueba correr_partidas, experimento3 y experimento4 con n pequeño."""
    j = crear_juego("base")
    st = correr_partidas(j, AgenteVoraz(j), AgenteAzar(j), n=50, semilla=5)
    assert st.victorias_pnj + st.empates + st.derrotas_pnj == 50
    assert abs((st.pct_victorias + st.pct_empates + st.pct_derrotas) - 100.0) < 1e-6

    with redirect_stdout(io.StringIO()):
        res3 = experimento3(j, n=20, semilla=1)
        res4 = experimento4(n=30, semilla=1)

    assert len(res3) == 6
    assert all(r.n == 20 for r in res3)
    assert set(res4["inicial"].keys()) == {"base", "A", "B"}
    assert "Minimax vs Minimax" in res4["carnada"]
    assert "Minimax vs Minimax" in res4["visitas_b"]
    print("ok: corredor de partidas y experimentos 3 y 4")


if __name__ == "__main__":
    prueba_resolver_dado_coherente_con_reglas()
    prueba_validacion_entrada()
    prueba_partida_consola_completa_y_reproducible()
    prueba_corredor_y_experimentos()
    print("\nTODAS LAS PRUEBAS DE PERSONA C PASARON")
