"""Agentes (todos con elegir(estado, rng) -> acción): minimax, voraz y al azar."""
from .minimax import Minimax, ganancia_esperada

class AgenteMinimax:
    """Sirve para el PNJ (maximiza) y para la persona simulada (minimiza)."""
    def __init__(self, juego, solver=None):
        self.juego = juego
        self.solver = solver or Minimax(juego)
        self._decisiones = {}          # acelera las simulaciones de miles de partidas

    def elegir(self, estado, rng=None):
        if estado not in self._decisiones:
            self._decisiones[estado] = self.solver.analizar(estado).elegida
        return self._decisiones[estado]

class AgenteVoraz:
    """Acción con más puntos esperados en ese turno (empate: la primera)."""
    def __init__(self, juego):
        self.juego = juego

    def elegir(self, estado, rng=None):
        j = self.juego
        jugador = j.jugador_actual(estado)
        return max(j.acciones(estado), key=lambda a: ganancia_esperada(j, estado, a, jugador))

class AgenteAzar:
    def __init__(self, juego):
        self.juego = juego

    def elegir(self, estado, rng):
        return rng.choice(self.juego.acciones(estado))