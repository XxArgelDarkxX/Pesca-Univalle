"""
reglas.py  -  Motor de reglas de "Pesca en el Pacífico"  (Persona A)

Contiene SOLO la lógica del juego. No sabe nada de minimax ni de la consola.

Tres juegos con la MISMA interfaz (para que el minimax no cambie):

    JuegoBase      -> reglas de la sección 2 del enunciado
    JuegoCarnada   -> variante A (cada lancha tiene 1 carnada)
    JuegoMalTiempo -> variante B (tormentas en Arrecife y Mar abierto)

Interfaz pública que usan el minimax y la consola:

    juego.estado_inicial()            -> Estado
    juego.es_terminal(estado)         -> bool
    juego.utilidad(estado)            -> +1, 0 o -1 (desde el punto de vista del PNJ)
    juego.jugador_actual(estado)      -> PERSONA o PNJ   (PNJ = nodo MAX, PERSONA = nodo MIN)
    juego.acciones(estado)            -> lista de Accion legales
    juego.resultados(estado, accion)  -> lista de (probabilidad, estado_siguiente)
                                         con probabilidades Fraction que suman 1
                                         (nodo de AZAR)

Fábrica:  crear_juego("base") / crear_juego("A") / crear_juego("B")
"""

from dataclasses import dataclass, replace
from fractions import Fraction


# ======================================================================
# 1. CONSTANTES DEL JUEGO
# ======================================================================

# Jugadores. El índice sirve para leer las tuplas del estado
# (por ejemplo estado.puntos[PNJ]).
PERSONA = 0
PNJ = 1
NOMBRE_JUGADOR = {PERSONA: "Persona", PNJ: "PNJ"}

# Zonas. El número es el índice dentro de las tuplas de datos de abajo.
PUERTO, MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO = 0, 1, 2, 3, 4
NOMBRE_ZONA = ["Puerto", "Manglar", "Bahía", "Arrecife", "Mar abierto"]

# Mapa: qué zonas son vecinas (las líneas del dibujo del enunciado).
VECINOS = {
    PUERTO:      (MANGLAR, BAHIA),
    MANGLAR:     (PUERTO, ARRECIFE),
    BAHIA:       (PUERTO, ARRECIFE),
    ARRECIFE:    (MANGLAR, BAHIA, MAR_ABIERTO),
    MAR_ABIERTO: (ARRECIFE,),
}

# Datos de cada zona, indexados por zona:         Puerto, Manglar, Bahía, Arrecife, Mar abierto
PUNTOS_POR_PEZ  = (0, 1, 2, 3, 4)
PECES_INICIALES = (0, 3, 3, 4, 1)
# Número que hay que sacar (o superar) en el d6 con anzuelo. El puerto no se pesca.
ANZUELO_BASE    = (None, 2, 3, 4, 6)

TOTAL_TURNOS = 6

# Formas de pescar (parte de la decisión del jugador)
SIN_PESCA = "sin pesca"   # puerto o zona sin peces: solo navega
ANZUELO = "anzuelo"
RED = "red"
CARNADA = "carnada"       # anzuelo gastando la carnada (solo variante A)


# ======================================================================
# 2. ESTADO Y ACCIÓN
# ======================================================================

@dataclass(frozen=True)
class Estado:
    """
    Foto completa de la partida. Es INMUTABLE y hashable, así el minimax
    puede usarlo como llave de un diccionario (memoización).

    Las tuplas de 2 elementos se leen con PERSONA / PNJ:
        estado.puntos[PNJ]  ->  puntos del PNJ
    """
    turno: int             # turnos ya jugados (0..6). El turno 6 = partida terminada
    posicion: tuple        # (zona de la persona, zona del PNJ)
    peces: tuple           # peces que quedan en cada zona (índice = zona)
    puntos: tuple          # (puntos persona, puntos PNJ)
    red_usada: tuple       # (bool, bool): ya gastó su única red
    carnada_usada: tuple   # (bool, bool): ya gastó su carnada (en el juego base nunca cambia)

    def resumen(self):
        """Texto corto para depurar."""
        peces = ", ".join(f"{NOMBRE_ZONA[z]}:{self.peces[z]}" for z in range(1, 5))
        return (f"turno {self.turno}/{TOTAL_TURNOS} | "
                f"Persona en {NOMBRE_ZONA[self.posicion[PERSONA]]} ({self.puntos[PERSONA]} pts) | "
                f"PNJ en {NOMBRE_ZONA[self.posicion[PNJ]]} ({self.puntos[PNJ]} pts) | "
                f"peces [{peces}] | red usada {self.red_usada} | carnada usada {self.carnada_usada}")


@dataclass(frozen=True)
class Accion:
    """Una decisión = navegar + pescar (ej.: «ir a la Bahía y usar la red»)."""
    destino: int   # zona a la que navega (puede ser la misma en la que está)
    forma: str     # SIN_PESCA, ANZUELO, RED o CARNADA

    def __str__(self):
        zona = NOMBRE_ZONA[self.destino]
        if self.forma == SIN_PESCA:
            return f"ir a {zona} (sin pescar)"
        return f"ir a {zona} y pescar con {self.forma}"


# ======================================================================
# 3. JUEGO BASE
# ======================================================================

class JuegoBase:
    """
    Reglas de la sección 2. Las variantes heredan de esta clase y solo
    sobrescriben los "ganchos" marcados con  # GANCHO.
    """

    nombre = "Juego base"

    # ------------------------------------------------------------------
    # Interfaz pública
    # ------------------------------------------------------------------

    def estado_inicial(self):
        """Ambas lanchas en el puerto, peces completos, 0 puntos, turno 0."""
        return Estado(
            turno=0,
            posicion=(PUERTO, PUERTO),
            peces=PECES_INICIALES,
            puntos=(0, 0),
            red_usada=(False, False),
            carnada_usada=(False, False),
        )

    def es_terminal(self, estado):
        return estado.turno >= TOTAL_TURNOS

    def utilidad(self, estado):
        """+1 si gana el PNJ, -1 si gana la persona, 0 si empatan."""
        diferencia = estado.puntos[PNJ] - estado.puntos[PERSONA]
        if diferencia > 0:
            return 1
        if diferencia < 0:
            return -1
        return 0

    def jugador_actual(self, estado):
        """Empieza la persona (turno 0) y se alternan: pares = persona, impares = PNJ."""
        return PERSONA if estado.turno % 2 == 0 else PNJ

    def acciones(self, estado):
        """
        Todas las decisiones legales del jugador al que le toca.
        Orden estable: primero quedarse, luego los vecinos; en cada zona,
        anzuelo, red, (carnada).
        """
        jugador = self.jugador_actual(estado)
        actual = estado.posicion[jugador]

        lista = []
        for destino in (actual,) + VECINOS[actual]:
            if estado.peces[destino] == 0:
                # Puerto (nunca tiene peces) o zona agotada: solo navega.
                lista.append(Accion(destino, SIN_PESCA))
            else:
                # Si hay peces, el jugador DEBE pescar.
                for forma in self._formas_de_pesca(estado, jugador):
                    lista.append(Accion(destino, forma))
        return lista

    def resultados(self, estado, accion):
        """
        Nodo de AZAR: devuelve [(probabilidad, estado_siguiente), ...].
        Las probabilidades son Fraction exactas y suman 1. Los resultados
        del dado que dejan el MISMO estado se juntan sumando probabilidades.
        """
        jugador = self.jugador_actual(estado)

        # Paso 1: navegar y pasar al turno siguiente (esto no tiene azar).
        posicion = _cambiar(estado.posicion, jugador, accion.destino)
        despues_de_navegar = replace(estado, posicion=posicion, turno=estado.turno + 1)

        if accion.forma == SIN_PESCA:
            return [(Fraction(1), despues_de_navegar)]

        # Paso 2: pescar. Primero la distribución de peces capturados...
        distribucion = self._distribucion_captura(estado, jugador, accion)

        # ...y luego el estado que deja cada cantidad (+ gancho de la variante B).
        resultado = {}   # estado siguiente -> probabilidad acumulada
        for capturados, prob in distribucion.items():
            tras_pescar = self._aplicar_captura(despues_de_navegar, jugador, accion, capturados)
            for prob_extra, final in self._despues_de_pescar(tras_pescar, jugador, accion):
                resultado[final] = resultado.get(final, Fraction(0)) + prob * prob_extra

        return [(prob, est) for est, prob in resultado.items()]

    # ------------------------------------------------------------------
    # Ganchos que las variantes pueden sobrescribir
    # ------------------------------------------------------------------

    def _formas_de_pesca(self, estado, jugador):  # GANCHO
        """Formas de pescar disponibles cuando la zona tiene peces."""
        formas = [ANZUELO]
        if not estado.red_usada[jugador]:      # la red solo se puede usar una vez
            formas.append(RED)
        return formas

    def _despues_de_pescar(self, estado, jugador, accion):  # GANCHO
        """
        Azar adicional tras resolver la pesca. Devuelve [(prob, estado), ...].
        En el juego base no pasa nada más.
        """
        return [(Fraction(1), estado)]

    # ------------------------------------------------------------------
    # Pesca (común a los tres juegos)
    # ------------------------------------------------------------------

    def _distribucion_captura(self, estado, jugador, accion):
        """
        Devuelve {peces capturados: probabilidad}.
        'estado' es el estado ANTES de navegar: de ahí se lee dónde está el
        rival, que no se mueve en este turno.
        """
        zona = accion.destino
        hay_estorbo = estado.posicion[1 - jugador] == zona   # rival en la misma zona

        if accion.forma == RED:
            return self._distribucion_red(estado.peces[zona], hay_estorbo)
        # ANZUELO o CARNADA
        con_carnada = accion.forma == CARNADA
        prob = self.probabilidad_anzuelo(zona, hay_estorbo, con_carnada)
        return _quitar_ceros({1: prob, 0: 1 - prob})

    @staticmethod
    def probabilidad_anzuelo(zona, hay_estorbo, con_carnada):
        """
        Probabilidad de capturar 1 pez con anzuelo en el d6.

        Se necesita sacar 'umbral' o más:
            umbral = base de la zona  (+1 si el rival estorba)  (-1 si hay carnada)
        Caras que sirven: de 'umbral' a 6  ->  7 - umbral  (entre 0 y 6).
        Así, en Mar abierto con estorbo el umbral es 7 y la probabilidad es 0
        (imposible), y en Manglar con carnada el umbral es 1 (seguro).
        """
        umbral = ANZUELO_BASE[zona]
        if hay_estorbo:
            umbral += 1
        if con_carnada:
            umbral -= 1
        caras_buenas = max(0, min(6, 7 - umbral))
        return Fraction(caras_buenas, 6)

    @staticmethod
    def _distribucion_red(peces_en_zona, hay_estorbo):
        """
        Red: se lanza un d4 y se capturan d4 - 2 peces (mínimo 0).
        Con estorbo, 1 pez menos (mínimo 0). Nunca más peces de los que quedan.
        Los resultados del d4 que capturan lo mismo se juntan.
        """
        distribucion = {}
        for d4 in (1, 2, 3, 4):
            capturados = max(0, d4 - 2)
            if hay_estorbo:
                capturados = max(0, capturados - 1)
            capturados = min(capturados, peces_en_zona)
            distribucion[capturados] = distribucion.get(capturados, Fraction(0)) + Fraction(1, 4)
        return distribucion

    @staticmethod
    def _aplicar_captura(estado, jugador, accion, capturados):
        """
        Descuenta los peces de la zona, suma los puntos y marca la red o
        la carnada como gastadas (se gastan aunque no capturen nada).
        """
        zona = accion.destino
        cambios = {
            "peces": _cambiar(estado.peces, zona, estado.peces[zona] - capturados),
            "puntos": _cambiar(estado.puntos, jugador,
                               estado.puntos[jugador] + capturados * PUNTOS_POR_PEZ[zona]),
        }
        if accion.forma == RED:
            cambios["red_usada"] = _cambiar(estado.red_usada, jugador, True)
        elif accion.forma == CARNADA:
            cambios["carnada_usada"] = _cambiar(estado.carnada_usada, jugador, True)
        return replace(estado, **cambios)


# ======================================================================
# 4. VARIANTE A: CARNADA
# ======================================================================

class JuegoCarnada(JuegoBase):
    """
    Cada lancha empieza con 1 carnada. Al pescar con anzuelo puede gastarla
    (necesita 1 menos en el d6). Es una decisión distinta de pescar sin carnada.
    No sirve con la red y no se recupera.
    """

    nombre = "Variante A: carnada"

    def _formas_de_pesca(self, estado, jugador):
        formas = super()._formas_de_pesca(estado, jugador)   # anzuelo (+ red)
        if not estado.carnada_usada[jugador]:
            formas.append(CARNADA)
        return formas


# ======================================================================
# 5. VARIANTE B: MAL TIEMPO
# ======================================================================

class JuegoMalTiempo(JuegoBase):
    """
    Cada vez que una lancha pesca (anzuelo o red) en el Arrecife o en Mar abierto,
    después de resolver la pesca se lanza un d4:
        1 -> tormenta: pierde 1 punto (nunca baja de 0) y es arrastrada al puerto.
        2, 3, 4 -> no pasa nada.
    Los puntos capturados en el turno se suman ANTES de restar, y los peces
    capturados no vuelven al mar. Moverse sin pescar no provoca tormenta.
    """

    nombre = "Variante B: mal tiempo"

    ZONAS_DE_TORMENTA = (ARRECIFE, MAR_ABIERTO)

    def _despues_de_pescar(self, estado, jugador, accion):
        if accion.destino not in self.ZONAS_DE_TORMENTA:
            return [(Fraction(1), estado)]

        # El d4 sale 1 con probabilidad 1/4 (tormenta); 2, 3 o 4 con 3/4 (nada).
        con_tormenta = replace(
            estado,
            puntos=_cambiar(estado.puntos, jugador, max(0, estado.puntos[jugador] - 1)),
            posicion=_cambiar(estado.posicion, jugador, PUERTO),
        )
        return [(Fraction(1, 4), con_tormenta), (Fraction(3, 4), estado)]


# ======================================================================
# 6. FUNCIONES AUXILIARES
# ======================================================================

def _cambiar(tupla, indice, valor):
    """Copia de la tupla con un solo elemento reemplazado (las tuplas son inmutables)."""
    lista = list(tupla)
    lista[indice] = valor
    return tuple(lista)


def _quitar_ceros(distribucion):
    """Elimina los resultados con probabilidad 0 (ej.: anzuelo imposible)."""
    return {k: p for k, p in distribucion.items() if p > 0}


def crear_juego(nombre):
    """Fábrica: 'base', 'A' (carnada) o 'B' (mal tiempo)."""
    juegos = {"base": JuegoBase, "a": JuegoCarnada, "b": JuegoMalTiempo}
    clave = nombre.strip().lower()
    if clave not in juegos:
        raise ValueError(f"Juego desconocido: {nombre!r}. Use 'base', 'A' o 'B'.")
    return juegos[clave]()
