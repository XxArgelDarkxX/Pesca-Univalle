"""
main.py  -  Script principal de ejecución de "Pesca en el Pacífico"  (Persona C)

Permite jugar por consola o ejecutar cualquiera de los experimentos (1 a 4)
desde la línea de comandos o mediante menú interactivo.

Ejemplos de uso:
    python main.py                                       # Menú interactivo
    python main.py gui [--juego base|A|B] [--semilla 42] # Jugar con interfaz gráfica (GUI)
    python main.py jugar                                 # Jugar por consola (elige modo y semilla)
    python main.py jugar --juego base --semilla 42       # Jugar por consola con parámetros fijos
    python main.py exp12 --juego todos --n 10000         # Experimentos 1 y 2 (Persona B)
    python main.py exp3  --juego todos --n 1000          # Experimento 3 (Persona C)
    python main.py exp4  --n 2000                        # Experimento 4 (Persona C)
    python main.py todos --semilla 1                     # Todos los experimentos (1 a 4)
"""

import argparse
import sys

from reglas import crear_juego
from interfaz import jugar_consola, pedir_opcion_entera
from gui import lanzar_gui
from experimentos_b import experimento1, experimento2
from experimentos_c import experimento3, experimento4


def _claves_juegos(valor):
    if valor.strip().lower() == "todos":
        return ["base", "A", "B"]
    return [valor]


def _correr_exp12(juegos, n, semilla):
    for clave in juegos:
        j = crear_juego(clave)
        print("\n" + "=" * 78)
        print(f"  EXPERIMENTOS 1 Y 2 - {j.nombre}")
        print("=" * 78)
        v0 = experimento1(j)
        experimento2(j, v0, n, semilla)


def _menu_interactivo():
    while True:
        print("\n" + "=" * 60)
        print("  PESCA EN EL PACÍFICO - MINIMAX CON DECISIONES ALEATORIAS")
        print("=" * 60)
        print("  1. Jugar una partida contra el PNJ (interfaz gráfica / GUI)")
        print("  2. Jugar una partida contra el PNJ (consola)")
        print("  3. Ejecutar Experimentos 1 y 2 (valor inicial + 10 000 partidas)")
        print("  4. Ejecutar Experimento 3 (3 PNJ vs 2 personas simuladas)")
        print("  5. Ejecutar Experimento 4 (comparación Variantes A y B vs Base)")
        print("  6. Ejecutar todos los experimentos (1 a 4)")
        print("  0. Salir")
        opcion = pedir_opcion_entera("Seleccione una opción (0-6): ", 0, 6)

        if opcion == 0:
            print("Hasta pronto.")
            return
        if opcion == 1:
            lanzar_gui()
        elif opcion == 2:
            jugar_consola()
        elif opcion == 3:
            _correr_exp12(["base", "A", "B"], n=10000, semilla=1)
        elif opcion == 4:
            for clave in ("base", "A", "B"):
                experimento3(crear_juego(clave), n=1000, semilla=1)
        elif opcion == 5:
            experimento4(n=2000, semilla=1)
        elif opcion == 6:
            _correr_exp12(["base", "A", "B"], n=10000, semilla=1)
            for clave in ("base", "A", "B"):
                experimento3(crear_juego(clave), n=1000, semilla=1)
            experimento4(n=2000, semilla=1)


def construir_parser():
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Pesca en el Pacífico: juego por consola y experimentos (Minimax con azar).",
    )
    sub = parser.add_subparsers(dest="comando")

    p_gui = sub.add_parser("gui", help="Abrir la interfaz gráfica (Tkinter) para jugar contra el PNJ.")
    p_gui.add_argument(
        "--juego",
        choices=["base", "A", "B", "a", "b"],
        default="base",
        help="Modo de juego inicial: base, A (carnada) o B (mal tiempo).",
    )
    p_gui.add_argument(
        "--semilla",
        type=int,
        default=None,
        help="Semilla entera para los dados (permite repetir partidas).",
    )

    p_jugar = sub.add_parser("jugar", help="Jugar una partida por consola contra el PNJ.")
    p_jugar.add_argument(
        "--juego",
        choices=["base", "A", "B", "a", "b"],
        default=None,
        help="Modo de juego: base, A (carnada) o B (mal tiempo). Si se omite, se pregunta.",
    )
    p_jugar.add_argument(
        "--semilla",
        type=int,
        default=None,
        help="Semilla entera para los dados (permite repetir partidas).",
    )

    p_exp12 = sub.add_parser("exp12", help="Ejecutar Experimentos 1 y 2 (Persona B).")
    p_exp12.add_argument("--juego", default="todos", help="base, A, B o todos (default: todos).")
    p_exp12.add_argument("--n", type=int, default=10000, help="Partidas minimax vs minimax (default: 10000).")
    p_exp12.add_argument("--semilla", type=int, default=1, help="Semilla aleatoria (default: 1).")

    p_exp3 = sub.add_parser("exp3", help="Ejecutar Experimento 3: 3 PNJ vs 2 personas simuladas.")
    p_exp3.add_argument("--juego", default="todos", help="base, A, B o todos (default: todos).")
    p_exp3.add_argument("--n", type=int, default=1000, help="Partidas por combinación (default: 1000).")
    p_exp3.add_argument("--semilla", type=int, default=1, help="Semilla aleatoria (default: 1).")

    p_exp4 = sub.add_parser("exp4", help="Ejecutar Experimento 4: comparación de Variantes A y B vs Base.")
    p_exp4.add_argument("--n", type=int, default=2000, help="Partidas por escenario (default: 2000).")
    p_exp4.add_argument("--semilla", type=int, default=1, help="Semilla aleatoria (default: 1).")

    p_todos = sub.add_parser("todos", help="Ejecutar todos los experimentos (1 a 4).")
    p_todos.add_argument("--n12", type=int, default=10000, help="Partidas para Exp. 2 (default: 10000).")
    p_todos.add_argument("--n3", type=int, default=1000, help="Partidas por combinación para Exp. 3 (default: 1000).")
    p_todos.add_argument("--n4", type=int, default=2000, help="Partidas por escenario para Exp. 4 (default: 2000).")
    p_todos.add_argument("--semilla", type=int, default=1, help="Semilla base (default: 1).")

    return parser


def main(argv=None):
    parser = construir_parser()
    args = parser.parse_args(argv)

    try:
        if args.comando is None:
            _menu_interactivo()
        elif args.comando == "gui":
            lanzar_gui(modo=args.juego, semilla=args.semilla)
        elif args.comando == "jugar":
            juego = crear_juego(args.juego) if args.juego is not None else None
            jugar_consola(juego=juego, semilla=args.semilla)
        elif args.comando == "exp12":
            _correr_exp12(_claves_juegos(args.juego), n=args.n, semilla=args.semilla)
        elif args.comando == "exp3":
            for clave in _claves_juegos(args.juego):
                experimento3(crear_juego(clave), n=args.n, semilla=args.semilla)
        elif args.comando == "exp4":
            experimento4(n=args.n, semilla=args.semilla)
        elif args.comando == "todos":
            _correr_exp12(["base", "A", "B"], n=args.n12, semilla=args.semilla)
            for clave in ("base", "A", "B"):
                experimento3(crear_juego(clave), n=args.n3, semilla=args.semilla)
            experimento4(n=args.n4, semilla=args.semilla)
    except (KeyboardInterrupt, EOFError):
        print("\nEjecución interrumpida por el usuario.")
        sys.exit(0)


if __name__ == "__main__":
    main()
