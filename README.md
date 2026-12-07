# Pesca en el Pacífico — Minimax con Decisiones Aleatorias

Proyecto de **Introducción a la Inteligencia Artificial** (Escuela de Ingeniería de Sistemas y Computación, Universidad del Valle).

Implementación completa en Python estándar (sin dependencias externas) del juego **Pesca en el Pacífico**, incluyendo:
- **Juego base** (sección 2 del enunciado)
- **Variante A: carnada** (sección 3.1)
- **Variante B: mal tiempo / tormentas** (sección 3.2)
- **Expectiminimax** exacto hasta el final de la partida (profundidad 6, nodos MAX, MIN y AZAR con `fractions.Fraction`, sin función de evaluación y con memoización de estados)
- **Interfaz de consola** interactiva con semilla configurable y análisis del PNJ
- **Experimentos 1 a 4** reproducibles

---

## Estructura del proyecto

La lógica del juego, la IA y la interfaz/experimentos están estrictamente separadas:

| Archivo | Responsabilidad | Autoría |
| :--- | :--- | :--- |
| `reglas.py` | Motor de reglas (`JuegoBase`, `JuegoCarnada`, `JuegoMalTiempo`), estados inmutables, acciones legales y transiciones exactas con `Fraction`. | Persona A |
| `prueba_reglas.py` | Pruebas unitarias del motor de reglas y del ejemplo 4.1 del enunciado. | Persona A |
| `ia/minimax.py` | Algoritmo expectiminimax genérico (`Minimax`), memoización, contadores de nodos, tiempo y criterio de desempate. | Persona B |
| `ia/agentes.py` | Agentes `AgenteMinimax`, `AgenteVoraz` y `AgenteAzar`. | Persona B |
| `ia/simulacion.py` | Simulación de partidas con probabilidades exactas y semilla configurable. | Persona B |
| `experimentos_b.py` | Experimentos 1 y 2 (valor del estado inicial, primeras acciones y 10 000 partidas minimax vs minimax). | Persona B |
| `prueba_ia.py` | Pruebas unitarias del minimax, memoización y agentes. | Persona B |
| `interfaz.py` | Interfaz por consola: mapa ASCII, validación de entradas, lanzamiento de dados detallado y análisis del PNJ. | Persona C |
| `gui.py` | Interfaz gráfica (Tkinter): mapa interactivo del Pacífico, botones de acciones legales, dado visual, análisis del PNJ e historial. | Persona C |
| `experimentos_c.py` | Corredor de partidas con estadísticas, Experimento 3 (3 PNJ vs 2 personas simuladas) y Experimento 4 (comparación de Variantes A y B frente al juego base). | Persona C |
| `main.py` | Script unificado de ejecución (menú interactivo y comandos CLI). | Persona C |
| `prueba_interfaz_y_experimentos.py` | Pruebas de la interfaz por consola, coherencia de dados y experimentos 3 y 4. | Persona C |

---

## Requisitos

- **Python 3.10+** (solo biblioteca estándar; no requiere `pip install`).

---

## Instrucciones de uso

### 1. Menú interactivo (recomendado)

```bash
python main.py
```

Permite jugar por consola o ejecutar cualquiera de los experimentos (1 a 4) desde un menú numérico.

### 2. Jugar una partida (GUI o consola)

```bash
# Interfaz gráfica (Tkinter, recomendada):
python main.py gui
python main.py gui --juego base --semilla 42
python gui.py --juego B --semilla 42

# Consola (elegir modo de juego y semilla de forma interactiva):
python main.py jugar

# Consola con modo de juego (base, A o B) y semilla fija:
python main.py jugar --juego base --semilla 42
python main.py jugar --juego A --semilla 42
python main.py jugar --juego B --semilla 42
```

En cada turno la consola muestra:
- El mapa ASCII con posiciones de ambas lanchas, peces restantes, puntos, red y carnada (en Variante A).
- En el turno de la persona: acciones legales numeradas con umbral del dado e indicador de estorbo, con validación de entrada.
- En el turno del PNJ: valor exacto (`Fraction` y decimal) de cada acción posible, acción elegida, nodos recorridos (decisión, azar y aciertos de memoización), tiempo y criterio de desempate.
- El resultado exacto de cada dado lanzado (d6 para anzuelo/carnada, d4 para red y d4 de tormenta en Variante B).

**Criterio de desempate del PNJ** (definido en `ia/minimax.py`):
1. Mejor valor minimax para quien decide (MAX para el PNJ, MIN para la persona).
2. Mayor ganancia esperada de puntos en el turno actual (`ganancia_esperada`).
3. Primera acción según el orden estable de `juego.acciones(estado)`.

### 3. Ejecutar los experimentos

```bash
# Experimentos 1 y 2 (valor inicial, primeras acciones y 10 000 partidas minimax vs minimax):
python main.py exp12 --juego todos --n 10000 --semilla 1
# (o por juego individual: --juego base | A | B)

# Experimento 3 (3 PNJ: minimax, voraz, azar vs 2 personas simuladas: azar, voraz; 1 000 partidas c/u):
python main.py exp3 --juego todos --n 1000 --semilla 1

# Experimento 4 (comparación de Variantes A y B vs Base: valor inicial, uso de carnada por zona/turno,
# y visitas al Arrecife y Mar abierto):
python main.py exp4 --n 2000 --semilla 1

# Ejecutar todos los experimentos (1 a 4) de una sola vez:
python main.py todos --semilla 1
```

También se pueden invocar directamente los scripts individuales:
- `python experimentos_b.py --juego base --n 10000 --semilla 1`
- `python experimentos_c.py --exp 3 --juego todos --n 1000 --semilla 1`
- `python experimentos_c.py --exp 4 --n 2000 --semilla 1`

### 4. Ejecutar las pruebas

```bash
python prueba_reglas.py
python prueba_ia.py
python prueba_interfaz_y_experimentos.py
```
