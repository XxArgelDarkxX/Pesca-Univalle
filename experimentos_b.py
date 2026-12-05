"""Experimentos 1 y 2 (Persona B).
Uso:  python experimentos_b.py --juego base|A|B [--n 10000] [--semilla 1]
"""
import argparse, math
from reglas import crear_juego
from ia.minimax import Minimax
from ia.agentes import AgenteMinimax
from ia.simulacion import simular

def experimento1(juego):
    sol = Minimax(juego)
    s0 = juego.estado_inicial()
    an = sol.analizar(s0, desde_cero=True)
    print(f"[{juego.nombre}] V(estado inicial) = {an.valor} = {float(an.valor):+.5f}")
    print(f"Nodos recorridos: {an.nodos} (decisión {an.expandidos}, azar {an.nodos_azar}, "
          f"memo {an.aciertos_memo}) en {an.segundos:.2f}s\n")
    print("Primeras acciones de la persona (MIN: le conviene el menor valor):")
    for i in sorted(an.acciones, key=lambda i: i.valor):
        print(f"  {str(i.accion):38s} {str(i.valor):>12s}  ({float(i.valor):+.5f})")
    print(f"\nMejor primera jugada de la persona: {an.elegida}")
    v = float(an.valor)
    print("Ventaja:", "PNJ" if v > 0 else "persona" if v < 0 else "ninguna")
    return an.valor

def experimento2(juego, v0, n, semilla):
    sol = Minimax(juego)
    c = simular(juego, AgenteMinimax(juego, sol), AgenteMinimax(juego, sol), n, semilla)
    media = (c[1] - c[-1]) / n
    se = math.sqrt(max(0.0, (c[1] + c[-1]) / n - media ** 2) / n)
    print(f"\n{n} partidas minimax vs minimax: PNJ gana {c[1]}, empates {c[0]}, pierde {c[-1]}")
    print(f"Promedio = {media:+.4f} (error estándar {se:.4f})  vs  V(s0) = {float(v0):+.4f}")
    print("OK: dentro de 3 errores estándar" if abs(media - float(v0)) <= 3 * se
          else "REVISAR: el promedio está lejos del valor teórico")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--juego", default="base")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--semilla", type=int, default=1)
    a = ap.parse_args()
    j = crear_juego(a.juego)
    experimento2(j, experimento1(j), a.n, a.semilla)