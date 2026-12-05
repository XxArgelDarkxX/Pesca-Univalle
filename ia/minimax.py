"""Minimax con decisiones aleatorias (expectiminimax)
Usa reglas.py:
  estado_inicial, es_terminal, utilidad, jugador_actual, acciones, resultados
  y estado.puntos indexado por PERSONA / PNJ.
Nodos: PNJ = MAX, PERSONA = MIN, resultados() = AZAR (probabilidades Fraction exactas).
Búsqueda hasta el final, sin función de evaluación; memoización por estado.
"""
import time
from dataclasses import dataclass, field
from fractions import Fraction
from reglas import PNJ, PERSONA

def ganancia_esperada(juego, estado, accion, jugador):
    """Puntos esperados que gana 'jugador' con 'accion' en este turno (para desempate/voraz)."""
    base = estado.puntos[jugador]
    return sum((p * (s.puntos[jugador] - base) for p, s in juego.resultados(estado, accion)),
               Fraction(0))

@dataclass
class InfoAccion:
    accion: object
    valor: Fraction          # valor minimax desde el punto de vista del PNJ

@dataclass
class Analisis:
    jugador: int
    acciones: list = field(default_factory=list)   # lista de InfoAccion
    elegida: object = None
    valor: Fraction = Fraction(0)
    nodos: int = 0           # recorridos = expandidos + aciertos de memo + terminales
    expandidos: int = 0
    aciertos_memo: int = 0
    nodos_azar: int = 0
    segundos: float = 0.0

class Minimax:
    def __init__(self, juego):
        self.juego = juego
        self.memo = {}
        self.expandidos = self.aciertos = self.azar = self.terminales = 0

    def valor(self, estado):
        """V(s): nodo MAX/MIN (o terminal)."""
        j = self.juego
        if j.es_terminal(estado):
            self.terminales += 1
            return Fraction(j.utilidad(estado))
        v = self.memo.get(estado)
        if v is not None:
            self.aciertos += 1
            return v
        self.expandidos += 1
        escoger = max if j.jugador_actual(estado) == PNJ else min
        v = escoger(self.valor_accion(estado, a) for a in j.acciones(estado))
        self.memo[estado] = v
        return v

    def valor_accion(self, estado, accion):
        """Nodo AZAR: suma de P(r) * V(s')."""
        self.azar += 1
        return sum((p * self.valor(s) for p, s in self.juego.resultados(estado, accion)),
                   Fraction(0))

    def analizar(self, estado, desde_cero=False):
        """Valor de cada acción + acción elegida + nodos + tiempo.

        Desempate (documentado): 1) mejor valor minimax para quien decide;
        2) más puntos esperados en el turno; 3) primera en el orden de juego.acciones().
        desde_cero=True vacía la memoización (nodos 'de cero' para el informe).
        """
        j = self.juego
        if desde_cero:
            self.memo.clear()
        antes = (self.expandidos, self.aciertos, self.azar, self.terminales)
        t0 = time.perf_counter()
        jugador = j.jugador_actual(estado)
        infos = [InfoAccion(a, self.valor_accion(estado, a)) for a in j.acciones(estado)]
        signo = 1 if jugador == PNJ else -1
        mejor = max(signo * i.valor for i in infos)
        empatadas = [i for i in infos if signo * i.valor == mejor]
        elegida = max(empatadas, key=lambda i: ganancia_esperada(j, estado, i.accion, jugador))
        r = Analisis(jugador=jugador, acciones=infos, elegida=elegida.accion, valor=elegida.valor)
        r.segundos = time.perf_counter() - t0
        r.expandidos = self.expandidos - antes[0]
        r.aciertos_memo = self.aciertos - antes[1]
        r.nodos_azar = self.azar - antes[2]
        r.nodos = r.expandidos + r.aciertos_memo + (self.terminales - antes[3])
        return r