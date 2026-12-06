"""
gui.py  -  Interfaz gráfica (Tkinter) para "Pesca en el Pacífico"  (Persona C)

Interfaz cómoda y visual sin dependencias externas (solo biblioteca estándar).
Reutiliza sin duplicar lógica:
    - reglas.py        (Persona A): motor de reglas y estados
    - ia/minimax.py    (Persona B): expectiminimax y análisis del PNJ
    - interfaz.py      (Persona C): resolver_turno_con_dado()

Ejecutar directamente:
    python gui.py
o desde el script principal:
    python main.py gui [--juego base|A|B] [--semilla 42]
"""

import argparse
import ctypes
import queue
import random
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from reglas import (
    ANZUELO,
    ANZUELO_BASE,
    ARRECIFE,
    BAHIA,
    CARNADA,
    MANGLAR,
    MAR_ABIERTO,
    NOMBRE_JUGADOR,
    NOMBRE_ZONA,
    PERSONA,
    PNJ,
    PUERTO,
    PUNTOS_POR_PEZ,
    RED,
    SIN_PESCA,
    TOTAL_TURNOS,
    VECINOS,
    JuegoCarnada,
    JuegoMalTiempo,
    crear_juego,
)
from ia.minimax import Minimax, ganancia_esperada
from interfaz import resolver_turno_con_dado


# Paleta náutica moderna (alto contraste y cómoda a la vista)
COLOR_BG = "#0F172A"          # Azul pizarra oscuro
COLOR_PANEL = "#1E293B"       # Superficie de tarjetas
COLOR_PANEL_ALT = "#263449"   # Tarjeta secundaria
COLOR_BORDER = "#334155"      # Bordes sutiles
COLOR_TEXT = "#F1F5F9"        # Texto principal
COLOR_MUTED = "#94A3B8"       # Texto secundario

COLOR_OCEAN = "#0B2545"       # Fondo del mapa
COLOR_OCEAN_WAVE = "#133C68"  # Líneas de olas decorativas
COLOR_ROUTE = "#3B6B9A"       # Rutas entre zonas
COLOR_ROUTE_ACT = "#38BDF8"   # Rutas alcanzables en el turno

COLOR_PERSONA = "#10B981"     # Esmeralda (Persona / Tú)
COLOR_PNJ = "#F97316"         # Naranja coral (PNJ)
COLOR_ANZUELO = "#0284C7"     # Azul océano
COLOR_RED = "#D97706"         # Ámbar
COLOR_CARNADA = "#059669"     # Verde esmeralda
COLOR_SIN_PESCA = "#475569"   # Gris pizarra
COLOR_TORMENTA = "#EF4444"    # Rojo tormenta
COLOR_GOLD = "#FACC15"        # Resaltado de selección / victoria

MODOS_UI = [
    ("Juego base", "base"),
    ("Variante A: carnada", "A"),
    ("Variante B: mal tiempo", "B"),
]
CLAVE_A_ETIQUETA = {clave: etiqueta for etiqueta, clave in MODOS_UI}
ETIQUETA_A_CLAVE = {etiqueta: clave for etiqueta, clave in MODOS_UI}

# Coordenadas normalizadas (0..1) de las 5 zonas en el Canvas del mapa
POSICIONES_MAPA = {
    PUERTO:      (0.14, 0.50),
    MANGLAR:     (0.39, 0.22),
    BAHIA:       (0.39, 0.78),
    ARRECIFE:    (0.65, 0.50),
    MAR_ABIERTO: (0.88, 0.50),
}

ARISTAS_MAPA = [
    (PUERTO, MANGLAR),
    (PUERTO, BAHIA),
    (MANGLAR, ARRECIFE),
    (BAHIA, ARRECIFE),
    (ARRECIFE, MAR_ABIERTO),
]


def _activar_hidpi_windows():
    """Activa DPI awareness en Windows para que Tkinter no se vea borroso en pantallas HiDPI."""
    if sys.platform != "win32":
        return
    try:
        # Per-Monitor DPI Aware v2 (Windows 10+)
        ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
    except Exception:
        try:
            # System DPI Aware (Windows 8.1+)
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def _crear_rect_redondeado(canvas, x1, y1, x2, y2, radio=12, **kwargs):
    """Dibuja un rectángulo con esquinas redondeadas suaves en un Canvas."""
    r = min(radio, (x2 - x1) // 2, (y2 - y1) // 2)
    puntos = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(puntos, smooth=True, splinesteps=18, **kwargs)


def _dibujar_pez(canvas, cx, cy, color="#38BDF8"):
    """Dibuja un icono vectorial nítido de pez (evita emojis borrosos en Tk)."""
    # Cuerpo ovalado
    canvas.create_oval(cx - 7, cy - 4, cx + 4, cy + 4, fill=color, outline="")
    # Cola triangular
    canvas.create_polygon(cx + 3, cy, cx + 9, cy - 4, cx + 9, cy + 4, fill=color, outline="")
    # Ojo
    canvas.create_oval(cx - 5, cy - 2, cx - 3, cy, fill=COLOR_OCEAN, outline="")


def _texto_requisito_accion(juego, estado, accion):
    """Devuelve (etiqueta_corta, detalle, hay_estorbo) para botones de acción."""
    jugador = juego.jugador_actual(estado)
    zona = accion.destino
    hay_estorbo = estado.posicion[1 - jugador] == zona

    if accion.forma == SIN_PESCA:
        return f"Navegar a {NOMBRE_ZONA[zona]}", "Sin pescar (sin dado)", False

    if accion.forma in (ANZUELO, CARNADA):
        con_carnada = accion.forma == CARNADA
        umbral = ANZUELO_BASE[zona] + (1 if hay_estorbo else 0) - (1 if con_carnada else 0)
        if umbral > 6:
            req = "d6: imposible (0/6)"
        elif umbral <= 1:
            req = "d6 ≥ 1 (seguro 6/6)"
        else:
            req = f"d6 ≥ {umbral} ({7 - umbral}/6)"
        verbo = "Anzuelo + Carnada" if con_carnada else "Anzuelo"
        est = " · [Estorbo]" if hay_estorbo else ""
        return f"{NOMBRE_ZONA[zona]} · {verbo}", f"{req}{est}", hay_estorbo

    # RED
    est = " · [Estorbo: -1 pez]" if hay_estorbo else ""
    return f"{NOMBRE_ZONA[zona]} · Red (única)", f"d4 − 2 peces{est}", hay_estorbo


class PescaGUI:
    """Aplicación principal de Tkinter para Pesca en el Pacífico."""

    def __init__(self, root, modo_inicial="base", semilla_inicial=None):
        self.root = root
        self.root.title("Pesca en el Pacífico — Minimax con Decisiones Aleatorias")
        self.root.configure(bg=COLOR_BG)
        self.root.geometry("1240x790")
        self.root.minsize(1060, 680)

        # Estado de la partida
        self.modo_clave = modo_inicial if modo_inicial.lower() in ("base", "a", "b") else "base"
        if self.modo_clave.lower() in ("a", "b"):
            self.modo_clave = self.modo_clave.upper()
        self.semilla_actual = (
            semilla_inicial if semilla_inicial is not None else random.SystemRandom().randint(1, 99999)
        )
        self.juego = None
        self.solver = None
        self.rng = None
        self.estado = None
        self.partida_id = 0
        self.pnj_pensando = False
        self.zona_filtrada = None   # Si el jugador hace clic en una zona del mapa
        self._cajas_zonas = {}      # zona -> (x1, y1, x2, y2) para clicks en el Canvas
        self._cola_pnj = queue.Queue()

        self._configurar_estilos()
        self._construir_ui()
        self.iniciar_partida(nueva_semilla=False)
        self.root.after(30, self._revisar_cola_pnj)

    # ------------------------------------------------------------------
    # Estilos y construcción de la interfaz
    # ------------------------------------------------------------------

    def _configurar_estilos(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            background=COLOR_PANEL_ALT,
            foreground=COLOR_TEXT,
            fieldbackground=COLOR_PANEL_ALT,
            borderwidth=0,
            rowheight=26,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=COLOR_PANEL,
            foreground=COLOR_MUTED,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", "#1D4ED8")],
            foreground=[("selected", "#FFFFFF")],
        )
        style.configure(
            "TCombobox",
            fieldbackground=COLOR_PANEL_ALT,
            background=COLOR_PANEL_ALT,
            foreground=COLOR_TEXT,
            arrowcolor=COLOR_TEXT,
        )

    def _construir_ui(self):
        # === BARRA SUPERIOR ===
        barra = tk.Frame(self.root, bg=COLOR_PANEL, padx=14, pady=10, highlightbackground=COLOR_BORDER, highlightthickness=1)
        barra.pack(fill="x", padx=10, pady=(10, 6))

        titulo_frame = tk.Frame(barra, bg=COLOR_PANEL)
        titulo_frame.pack(side="left")
        tk.Label(
            titulo_frame,
            text="Pesca en el Pacífico",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            titulo_frame,
            text="Expectiminimax exacto (profundidad 6)",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
        ).pack(anchor="w")

        controles = tk.Frame(barra, bg=COLOR_PANEL)
        controles.pack(side="right")

        tk.Label(controles, text="Modo:", bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        self.var_modo = tk.StringVar(value=CLAVE_A_ETIQUETA[self.modo_clave])
        self.combo_modo = ttk.Combobox(
            controles,
            textvariable=self.var_modo,
            values=[e for e, _ in MODOS_UI],
            state="readonly",
            width=22,
            font=("Segoe UI", 9),
        )
        self.combo_modo.pack(side="left", padx=(0, 12))

        tk.Label(controles, text="Semilla:", bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        self.var_semilla = tk.StringVar(value=str(self.semilla_actual))
        self.entry_semilla = tk.Entry(
            controles,
            textvariable=self.var_semilla,
            width=8,
            bg=COLOR_PANEL_ALT,
            fg=COLOR_TEXT,
            insertbackground=COLOR_TEXT,
            relief="flat",
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
            font=("Consolas", 10),
            justify="center",
        )
        self.entry_semilla.pack(side="left", padx=(0, 4))

        tk.Button(
            controles,
            text="Azar",
            command=self._semilla_aleatoria_y_reiniciar,
            bg=COLOR_PANEL_ALT,
            fg=COLOR_TEXT,
            activebackground=COLOR_BORDER,
            activeforeground=COLOR_TEXT,
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            controles,
            text="Nueva partida",
            command=lambda: self.iniciar_partida(nueva_semilla=False),
            bg=COLOR_ANZUELO,
            fg="#FFFFFF",
            activebackground="#0369A1",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            controles,
            text="Repetir semilla",
            command=self._repetir_semilla,
            bg=COLOR_PANEL_ALT,
            fg=COLOR_TEXT,
            activebackground=COLOR_BORDER,
            activeforeground=COLOR_TEXT,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 12))

        self.lbl_turno = tk.Label(
            controles,
            text="Turno 1/6",
            bg=COLOR_PERSONA,
            fg="#052E16",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
        )
        self.lbl_turno.pack(side="left")

        # === CUERPO PRINCIPAL (2 COLUMNAS) ===
        cuerpo = tk.Frame(self.root, bg=COLOR_BG)
        cuerpo.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        cuerpo.columnconfigure(0, weight=3)
        cuerpo.columnconfigure(1, weight=2)
        cuerpo.rowconfigure(0, weight=1)

        # --- COLUMNA IZQUIERDA: MAPA + MARCADOR + ACCIONES ---
        izq = tk.Frame(cuerpo, bg=COLOR_BG)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        izq.rowconfigure(0, weight=3)
        izq.rowconfigure(1, weight=0)
        izq.rowconfigure(2, weight=2)
        izq.columnconfigure(0, weight=1)

        # Mapa interactivo
        mapa_card = tk.Frame(izq, bg=COLOR_PANEL, highlightbackground=COLOR_BORDER, highlightthickness=1)
        mapa_card.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        mapa_hdr = tk.Frame(mapa_card, bg=COLOR_PANEL, padx=10, pady=6)
        mapa_hdr.pack(fill="x")
        tk.Label(
            mapa_hdr,
            text="Mapa del Pacífico  (clic en una zona vecina para filtrar acciones)",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        self.lbl_regla_extra = tk.Label(
            mapa_hdr,
            text="",
            bg=COLOR_PANEL,
            fg=COLOR_GOLD,
            font=("Segoe UI", 8, "bold"),
        )
        self.lbl_regla_extra.pack(side="right")

        self.canvas = tk.Canvas(mapa_card, bg=COLOR_OCEAN, highlightthickness=0, height=300)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.canvas.bind("<Configure>", lambda _e: self._dibujar_mapa())
        self.canvas.bind("<Button-1>", self._al_clic_mapa)

        # Marcador de jugadores
        marcador = tk.Frame(izq, bg=COLOR_BG)
        marcador.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        marcador.columnconfigure(0, weight=1)
        marcador.columnconfigure(1, weight=1)

        self.card_persona = self._crear_tarjeta_jugador(marcador, "Persona (Tú)", COLOR_PERSONA, col=0)
        self.card_pnj = self._crear_tarjeta_jugador(marcador, "PNJ (Minimax)", COLOR_PNJ, col=1)

        # Panel de acciones del turno
        acc_card = tk.Frame(izq, bg=COLOR_PANEL, highlightbackground=COLOR_BORDER, highlightthickness=1)
        acc_card.grid(row=2, column=0, sticky="nsew")
        acc_hdr = tk.Frame(acc_card, bg=COLOR_PANEL, padx=10, pady=6)
        acc_hdr.pack(fill="x")
        self.lbl_acciones_titulo = tk.Label(
            acc_hdr,
            text="Acciones legales disponibles",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_acciones_titulo.pack(side="left")
        self.btn_limpiar_filtro = tk.Button(
            acc_hdr,
            text="Mostrar todas las zonas",
            command=self._limpiar_filtro_zona,
            bg=COLOR_PANEL_ALT,
            fg=COLOR_GOLD,
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        )

        self.frame_acciones = tk.Frame(acc_card, bg=COLOR_PANEL, padx=10, pady=6)
        self.frame_acciones.pack(fill="both", expand=True)

        # --- COLUMNA DERECHA: DADO + ANÁLISIS PNJ + HISTORIAL ---
        der = tk.Frame(cuerpo, bg=COLOR_BG)
        der.grid(row=0, column=1, sticky="nsew")
        der.rowconfigure(0, weight=0)
        der.rowconfigure(1, weight=3)
        der.rowconfigure(2, weight=2)
        der.columnconfigure(0, weight=1)

        # Tarjeta de último dado / resultado
        dado_card = tk.Frame(der, bg=COLOR_PANEL, padx=12, pady=10, highlightbackground=COLOR_BORDER, highlightthickness=1)
        dado_card.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            dado_card,
            text="Último lanzamiento de dado",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        dado_body = tk.Frame(dado_card, bg=COLOR_PANEL)
        dado_body.pack(fill="x", pady=(6, 0))

        self.lbl_dado_caja = tk.Label(
            dado_body,
            text="—",
            bg=COLOR_PANEL_ALT,
            fg=COLOR_GOLD,
            font=("Consolas", 18, "bold"),
            width=5,
            height=2,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
        )
        self.lbl_dado_caja.pack(side="left", padx=(0, 10))

        self.lbl_dado_texto = tk.Label(
            dado_body,
            text="Esperando primera jugada de la Persona...",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            justify="left",
            anchor="w",
            wraplength=340,
        )
        self.lbl_dado_texto.pack(side="left", fill="both", expand=True)

        # Tarjeta de análisis del PNJ
        an_card = tk.Frame(der, bg=COLOR_PANEL, padx=10, pady=8, highlightbackground=COLOR_BORDER, highlightthickness=1)
        an_card.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        an_hdr = tk.Frame(an_card, bg=COLOR_PANEL)
        an_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(
            an_hdr,
            text="Análisis Minimax del PNJ (nodo MAX)",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")
        self.lbl_pnj_valor = tk.Label(
            an_hdr,
            text="",
            bg=COLOR_PANEL,
            fg=COLOR_GOLD,
            font=("Consolas", 9, "bold"),
        )
        self.lbl_pnj_valor.pack(side="right")

        tree_frame = tk.Frame(an_card, bg=COLOR_PANEL)
        tree_frame.pack(fill="both", expand=True)
        self.tree_analisis = ttk.Treeview(
            tree_frame,
            columns=("accion", "exacto", "decimal", "estado"),
            show="headings",
            height=7,
        )
        self.tree_analisis.heading("accion", text="Acción legal")
        self.tree_analisis.heading("exacto", text="Valor exacto")
        self.tree_analisis.heading("decimal", text="Decimal")
        self.tree_analisis.heading("estado", text="")
        self.tree_analisis.column("accion", width=210, anchor="w")
        self.tree_analisis.column("exacto", width=95, anchor="e")
        self.tree_analisis.column("decimal", width=75, anchor="e")
        self.tree_analisis.column("estado", width=65, anchor="center")
        self.tree_analisis.tag_configure("elegida", background="#1E3A5F", foreground=COLOR_GOLD)

        sb_tree = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree_analisis.yview)
        self.tree_analisis.configure(yscrollcommand=sb_tree.set)
        self.tree_analisis.pack(side="left", fill="both", expand=True)
        sb_tree.pack(side="right", fill="y")

        self.lbl_pnj_metricas = tk.Label(
            an_card,
            text="El análisis aparecerá en el turno del PNJ.\nDesempate: 1) valor minimax, 2) ganancia esperada, 3) orden legal.",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
            justify="left",
            anchor="w",
            wraplength=420,
        )
        self.lbl_pnj_metricas.pack(fill="x", pady=(6, 0))

        # Tarjeta de historial de turnos
        hist_card = tk.Frame(der, bg=COLOR_PANEL, padx=10, pady=8, highlightbackground=COLOR_BORDER, highlightthickness=1)
        hist_card.grid(row=2, column=0, sticky="nsew")
        tk.Label(
            hist_card,
            text="Historial de la partida",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        hist_wrap = tk.Frame(hist_card, bg=COLOR_PANEL)
        hist_wrap.pack(fill="both", expand=True)
        self.txt_historial = tk.Text(
            hist_wrap,
            bg=COLOR_PANEL_ALT,
            fg=COLOR_TEXT,
            font=("Consolas", 9),
            relief="flat",
            wrap="word",
            state="disabled",
            padx=8,
            pady=6,
            height=6,
        )
        sb_hist = ttk.Scrollbar(hist_wrap, orient="vertical", command=self.txt_historial.yview)
        self.txt_historial.configure(yscrollcommand=sb_hist.set)
        self.txt_historial.pack(side="left", fill="both", expand=True)
        sb_hist.pack(side="right", fill="y")

    def _crear_tarjeta_jugador(self, parent, titulo, color_acento, col):
        padx = (0, 4) if col == 0 else (4, 0)
        card = tk.Frame(parent, bg=COLOR_PANEL, padx=12, pady=8, highlightbackground=color_acento, highlightthickness=1)
        card.grid(row=0, column=col, sticky="ew", padx=padx)

        top = tk.Frame(card, bg=COLOR_PANEL)
        top.pack(fill="x")
        tk.Label(top, text=titulo, bg=COLOR_PANEL, fg=color_acento, font=("Segoe UI", 10, "bold")).pack(side="left")
        lbl_pts = tk.Label(top, text="0 pts", bg=COLOR_PANEL, fg=COLOR_TEXT, font=("Segoe UI", 13, "bold"))
        lbl_pts.pack(side="right")

        lbl_info = tk.Label(card, text="Zona: Puerto", bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9), anchor="w")
        lbl_info.pack(fill="x", pady=(2, 0))
        return {"pts": lbl_pts, "info": lbl_info}

    # ------------------------------------------------------------------
    # Ciclo de partida
    # ------------------------------------------------------------------

    def _leer_semilla(self):
        texto = self.var_semilla.get().strip()
        if not texto:
            nueva = random.SystemRandom().randint(1, 99999)
            self.var_semilla.set(str(nueva))
            return nueva
        try:
            return int(texto)
        except ValueError:
            messagebox.showwarning(
                "Semilla inválida",
                f"La semilla debe ser un número entero (se recibió {texto!r}).",
            )
            return None

    def _semilla_aleatoria_y_reiniciar(self):
        nueva = random.SystemRandom().randint(1, 99999)
        self.var_semilla.set(str(nueva))
        self.iniciar_partida(nueva_semilla=False)

    def _repetir_semilla(self):
        self.var_semilla.set(str(self.semilla_actual))
        self.iniciar_partida(nueva_semilla=False)

    def iniciar_partida(self, nueva_semilla=False):
        if nueva_semilla:
            self.var_semilla.set(str(random.SystemRandom().randint(1, 99999)))
        semilla = self._leer_semilla()
        if semilla is None:
            return

        clave = ETIQUETA_A_CLAVE[self.var_modo.get()]
        # Reutilizar el solver si seguimos en el mismo modo de juego (acelera muchísimo!)
        if self.juego is None or clave != self.modo_clave:
            self.modo_clave = clave
            self.juego = crear_juego(clave)
            self.solver = Minimax(self.juego)

        self.semilla_actual = semilla
        self.rng = random.Random(semilla)
        self.estado = self.juego.estado_inicial()
        self.partida_id += 1
        self.pnj_pensando = False
        self.zona_filtrada = None

        # Limpiar vistas de turno anterior
        self._limpiar_analisis()
        self._limpiar_historial()
        self._agregar_historial(f"=== {self.juego.nombre} | Semilla: {semilla} ===")
        self.lbl_dado_caja.config(text="—", fg=COLOR_GOLD)
        self.lbl_dado_texto.config(text="Tu turno: elige una acción o haz clic en una zona vecina del mapa.")

        if isinstance(self.juego, JuegoCarnada):
            self.lbl_regla_extra.config(text="Variante A: cada lancha tiene 1 carnada (−1 en d6 con anzuelo)")
        elif isinstance(self.juego, JuegoMalTiempo):
            self.lbl_regla_extra.config(text="Variante B: tormenta (d4=1) al pescar en Arrecife / Mar abierto")
        else:
            self.lbl_regla_extra.config(text="Juego base: 6 turnos alternados")

        self._refrescar_todo()

    # ------------------------------------------------------------------
    # Renderizado de mapa, marcador, acciones y resultados
    # ------------------------------------------------------------------

    def _refrescar_todo(self):
        self._actualizar_barra_y_marcador()
        self._dibujar_mapa()
        self._actualizar_panel_acciones()

    def _actualizar_barra_y_marcador(self):
        est = self.estado
        es_carnada = isinstance(self.juego, JuegoCarnada)

        if self.juego.es_terminal(est):
            u = self.juego.utilidad(est)
            if u == -1:
                self.lbl_turno.config(text="FIN · ¡Ganaste!", bg=COLOR_PERSONA, fg="#052E16")
            elif u == 1:
                self.lbl_turno.config(text="FIN · Gana PNJ", bg=COLOR_PNJ, fg="#431407")
            else:
                self.lbl_turno.config(text="FIN · Empate", bg=COLOR_GOLD, fg="#422006")
        elif self.pnj_pensando:
            self.lbl_turno.config(text=f"Turno {est.turno + 1}/6 · PNJ pensando...", bg=COLOR_PNJ, fg="#431407")
        else:
            jug = self.juego.jugador_actual(est)
            if jug == PERSONA:
                self.lbl_turno.config(text=f"Turno {est.turno + 1}/6 · Tu turno", bg=COLOR_PERSONA, fg="#052E16")
            else:
                self.lbl_turno.config(text=f"Turno {est.turno + 1}/6 · Turno PNJ", bg=COLOR_PNJ, fg="#431407")

        for jug, card in ((PERSONA, self.card_persona), (PNJ, self.card_pnj)):
            red_txt = "Red: usada" if est.red_usada[jug] else "Red: disponible"
            carn_txt = ""
            if es_carnada:
                carn_txt = "  |  " + ("Carnada: usada" if est.carnada_usada[jug] else "Carnada: disponible")
            card["pts"].config(text=f"{est.puntos[jug]} pts")
            card["info"].config(text=f"Zona: {NOMBRE_ZONA[est.posicion[jug]]}  |  {red_txt}{carn_txt}")

    def _dibujar_mapa(self):
        c = self.canvas
        c.delete("all")
        if self.estado is None:
            return

        w = max(c.winfo_width(), 500)
        h = max(c.winfo_height(), 280)

        # Olas decorativas sutiles
        for y in range(28, h, 42):
            c.create_line(0, y, w, y, fill=COLOR_OCEAN_WAVE, dash=(6, 14), width=1)

        coords = {z: (int(nx * w), int(ny * h)) for z, (nx, ny) in POSICIONES_MAPA.items()}

        # Zonas alcanzables para la persona en su turno
        alcanzables = set()
        if not self.juego.es_terminal(self.estado) and not self.pnj_pensando:
            if self.juego.jugador_actual(self.estado) == PERSONA:
                pos_p = self.estado.posicion[PERSONA]
                alcanzables = {pos_p} | set(VECINOS[pos_p])

        # Dibujar aristas (rutas marítimas)
        for z1, z2 in ARISTAS_MAPA:
            x1, y1 = coords[z1]
            x2, y2 = coords[z2]
            pos_p = self.estado.posicion[PERSONA]
            activa = (
                not self.juego.es_terminal(self.estado)
                and self.juego.jugador_actual(self.estado) == PERSONA
                and (z1 == pos_p or z2 == pos_p)
            )
            c.create_line(
                x1, y1, x2, y2,
                fill=COLOR_ROUTE_ACT if activa else COLOR_ROUTE,
                width=3 if activa else 2,
                dash=() if activa else (5, 4),
            )

        # Dibujar nodos de cada zona
        es_tormenta = isinstance(self.juego, JuegoMalTiempo)
        box_w = min(148, max(112, int(w * 0.19)))
        box_h = min(98, max(82, int(h * 0.29)))
        self._cajas_zonas = {}

        for z in (PUERTO, MANGLAR, BAHIA, ARRECIFE, MAR_ABIERTO):
            cx, cy = coords[z]
            x1, y1 = cx - box_w // 2, cy - box_h // 2
            x2, y2 = cx + box_w // 2, cy + box_h // 2
            self._cajas_zonas[z] = (x1, y1, x2, y2)

            es_zona_tormenta = es_tormenta and z in (ARRECIFE, MAR_ABIERTO)
            seleccionada = self.zona_filtrada == z
            borde = COLOR_GOLD if seleccionada else (COLOR_ROUTE_ACT if z in alcanzables else COLOR_BORDER)
            grosor = 3 if (seleccionada or z in alcanzables) else 1
            relleno = "#1D3557" if z in alcanzables else COLOR_PANEL

            # Sombra sutil + tarjeta redondeada
            _crear_rect_redondeado(
                c, x1 + 3, y1 + 4, x2 + 3, y2 + 4, radio=14,
                fill="#07172E", outline="",
            )
            _crear_rect_redondeado(
                c, x1, y1, x2, y2, radio=14,
                fill=relleno, outline=borde, width=grosor,
            )

            # Título de zona
            titulo = NOMBRE_ZONA[z] + (" [Tormenta]" if es_zona_tormenta else "")
            c.create_text(
                cx, y1 + 16,
                text=titulo,
                fill=COLOR_TORMENTA if es_zona_tormenta else COLOR_TEXT,
                font=("Segoe UI", 9, "bold"),
            )

            # Subtítulo: puntos y umbral d6
            if z == PUERTO:
                sub = "Salida · sin pesca"
            else:
                req = "d6=6" if ANZUELO_BASE[z] == 6 else f"d6≥{ANZUELO_BASE[z]}"
                sub = f"{PUNTOS_POR_PEZ[z]} pt/pez · {req}"
            c.create_text(cx, y1 + 33, text=sub, fill=COLOR_MUTED, font=("Segoe UI", 8))

            # Peces restantes (iconos vectoriales nítidos)
            if z != PUERTO:
                n_peces = self.estado.peces[z]
                if n_peces > 0:
                    espaciado = 22
                    inicio_x = cx - ((n_peces - 1) * espaciado) // 2
                    for k in range(n_peces):
                        _dibujar_pez(c, inicio_x + k * espaciado, y1 + 54, "#38BDF8")
                else:
                    c.create_text(
                        cx, y1 + 54,
                        text="Sin peces",
                        fill="#64748B",
                        font=("Segoe UI", 8, "italic"),
                    )

            # Badges redondeados de lanchas presentes
            tiene_per = self.estado.posicion[PERSONA] == z
            tiene_pnj = self.estado.posicion[PNJ] == z
            by = y2 - 15
            if tiene_per and tiene_pnj:
                self._dibujar_badge(c, cx - 28, by, "TÚ", COLOR_PERSONA, "#052E16")
                self._dibujar_badge(c, cx + 28, by, "PNJ", COLOR_PNJ, "#431407")
            elif tiene_per:
                self._dibujar_badge(c, cx, by, "TÚ", COLOR_PERSONA, "#052E16")
            elif tiene_pnj:
                self._dibujar_badge(c, cx, by, "PNJ", COLOR_PNJ, "#431407")

    @staticmethod
    def _dibujar_badge(canvas, cx, cy, texto, bg, fg):
        w = 24 if len(texto) <= 3 else 30
        _crear_rect_redondeado(canvas, cx - w, cy - 9, cx + w, cy + 9, radio=7, fill=bg, outline="")
        canvas.create_text(cx, cy, text=texto, fill=fg, font=("Segoe UI", 8, "bold"))

    def _al_clic_mapa(self, event):
        if self.juego.es_terminal(self.estado) or self.pnj_pensando:
            return
        if self.juego.jugador_actual(self.estado) != PERSONA:
            return
        pos_p = self.estado.posicion[PERSONA]
        alcanzables = {pos_p} | set(VECINOS[pos_p])
        for z, (x1, y1, x2, y2) in self._cajas_zonas.items():
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                if z in alcanzables:
                    self.zona_filtrada = None if self.zona_filtrada == z else z
                    self._dibujar_mapa()
                    self._actualizar_panel_acciones()
                return

    def _limpiar_filtro_zona(self):
        self.zona_filtrada = None
        self._dibujar_mapa()
        self._actualizar_panel_acciones()

    def _actualizar_panel_acciones(self):
        for w in self.frame_acciones.winfo_children():
            w.destroy()

        if self.zona_filtrada is not None:
            self.btn_limpiar_filtro.pack(side="right")
        else:
            self.btn_limpiar_filtro.pack_forget()

        if self.juego.es_terminal(self.estado):
            self.lbl_acciones_titulo.config(text="Partida finalizada")
            u = self.juego.utilidad(self.estado)
            if u == -1:
                msg, col = "¡Felicidades, ganaste la partida!", COLOR_PERSONA
            elif u == 1:
                msg, col = "El PNJ (Minimax) ganó la partida.", COLOR_PNJ
            else:
                msg, col = "La partida terminó en empate.", COLOR_GOLD

            tk.Label(
                self.frame_acciones,
                text=msg,
                bg=COLOR_PANEL,
                fg=col,
                font=("Segoe UI", 13, "bold"),
            ).pack(pady=(12, 4))
            tk.Label(
                self.frame_acciones,
                text=(
                    f"Marcador final: Persona {self.estado.puntos[PERSONA]} — "
                    f"{self.estado.puntos[PNJ]} PNJ  |  Utilidad (vista PNJ): {u:+d}  |  "
                    f"Semilla: {self.semilla_actual}"
                ),
                bg=COLOR_PANEL,
                fg=COLOR_TEXT,
                font=("Segoe UI", 10),
            ).pack(pady=(0, 12))

            btns = tk.Frame(self.frame_acciones, bg=COLOR_PANEL)
            btns.pack()
            tk.Button(
                btns,
                text="Jugar otra vez (nueva semilla)",
                command=self._semilla_aleatoria_y_reiniciar,
                bg=COLOR_PERSONA,
                fg="#052E16",
                relief="flat",
                padx=14,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9, "bold"),
            ).pack(side="left", padx=6)
            tk.Button(
                btns,
                text="Repetir esta semilla",
                command=self._repetir_semilla,
                bg=COLOR_PANEL_ALT,
                fg=COLOR_TEXT,
                relief="flat",
                padx=14,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9),
            ).pack(side="left", padx=6)
            return

        if self.pnj_pensando or self.juego.jugador_actual(self.estado) == PNJ:
            self.lbl_acciones_titulo.config(text="Turno del PNJ (Minimax)")
            tk.Label(
                self.frame_acciones,
                text="Calculando el árbol completo hasta el final de la partida...",
                bg=COLOR_PANEL,
                fg=COLOR_GOLD,
                font=("Segoe UI", 10, "italic"),
            ).pack(pady=24)
            return

        # Turno de la Persona: botones cómodos en cuadrícula de 2 columnas
        acciones = self.juego.acciones(self.estado)
        if self.zona_filtrada is not None:
            acciones = [a for a in acciones if a.destino == self.zona_filtrada]
            self.lbl_acciones_titulo.config(
                text=f"Acciones en {NOMBRE_ZONA[self.zona_filtrada]} ({len(acciones)})"
            )
        else:
            self.lbl_acciones_titulo.config(text=f"Tu turno — elige una acción ({len(acciones)} legales)")

        grid = tk.Frame(self.frame_acciones, bg=COLOR_PANEL)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        colores = {
            ANZUELO: COLOR_ANZUELO,
            RED: COLOR_RED,
            CARNADA: COLOR_CARNADA,
            SIN_PESCA: COLOR_SIN_PESCA,
        }

        for idx, acc in enumerate(acciones):
            titulo, detalle, _ = _texto_requisito_accion(self.juego, self.estado, acc)
            bg = colores.get(acc.forma, COLOR_PANEL_ALT)
            btn = tk.Button(
                grid,
                text=f"{titulo}\n{detalle}",
                command=lambda a=acc: self._ejecutar_turno_persona(a),
                bg=bg,
                fg="#FFFFFF",
                activebackground=COLOR_PANEL_ALT,
                activeforeground="#FFFFFF",
                relief="flat",
                padx=10,
                pady=7,
                cursor="hand2",
                font=("Segoe UI", 9, "bold"),
                justify="left",
                anchor="w",
            )
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=4)

    # ------------------------------------------------------------------
    # Ejecución de turnos (Persona y PNJ en hilo separado)
    # ------------------------------------------------------------------

    def _ejecutar_turno_persona(self, accion):
        if self.pnj_pensando or self.juego.es_terminal(self.estado):
            return
        if self.juego.jugador_actual(self.estado) != PERSONA:
            return

        self.zona_filtrada = None
        turno_num = self.estado.turno + 1
        res = resolver_turno_con_dado(self.juego, self.estado, accion, self.rng)
        self._mostrar_resultado_dado(turno_num, PERSONA, accion, res)
        self.estado = res.estado_siguiente

        if self.juego.es_terminal(self.estado):
            self._finalizar_partida_log()
            self._refrescar_todo()
        else:
            self._iniciar_turno_pnj()

    def _iniciar_turno_pnj(self):
        self.pnj_pensando = True
        self._refrescar_todo()
        pid = self.partida_id
        estado_actual = self.estado

        def _worker():
            analisis = self.solver.analizar(estado_actual)
            self._cola_pnj.put((pid, estado_actual, analisis))

        threading.Thread(target=_worker, daemon=True).start()

    def _revisar_cola_pnj(self):
        try:
            while True:
                pid, estado_esperado, analisis = self._cola_pnj.get_nowait()
                self._completar_turno_pnj(pid, estado_esperado, analisis)
        except queue.Empty:
            pass
        self.root.after(30, self._revisar_cola_pnj)

    def _completar_turno_pnj(self, pid, estado_esperado, analisis):
        # Ignorar si el usuario reinició la partida mientras el PNJ calculaba
        if pid != self.partida_id or self.estado != estado_esperado:
            return

        self.pnj_pensando = False
        self._mostrar_analisis_pnj(estado_esperado, analisis)

        turno_num = self.estado.turno + 1
        accion = analisis.elegida
        res = resolver_turno_con_dado(self.juego, self.estado, accion, self.rng)
        self._mostrar_resultado_dado(turno_num, PNJ, accion, res)
        self.estado = res.estado_siguiente

        if self.juego.es_terminal(self.estado):
            self._finalizar_partida_log()
        self._refrescar_todo()

    def _mostrar_resultado_dado(self, turno_num, jugador, accion, res):
        nombre = NOMBRE_JUGADOR[jugador]
        if res.tipo_dado == "ninguno":
            caja = "—"
            detalle = "Sin pesca (no se lanza dado)."
        elif res.tipo_dado == "d6":
            caja = f"d6:{res.valor_dado}"
            req = "imposible" if res.umbral > 6 else f"≥{max(1, res.umbral)}"
            est = " con estorbo" if res.hay_estorbo else ""
            if res.capturados > 0:
                detalle = f"Dado d6 = {res.valor_dado} (req. {req}{est}) -> ¡Captura 1 pez (+{res.puntos_ganados} pts)!"
            else:
                detalle = f"Dado d6 = {res.valor_dado} (req. {req}{est}) -> Sin captura."
        else:
            caja = f"d4:{res.valor_dado}"
            est = " con estorbo" if res.hay_estorbo else ""
            if res.capturados > 0:
                plural = "pez" if res.capturados == 1 else "peces"
                detalle = f"Red d4 = {res.valor_dado}{est} -> ¡Captura {res.capturados} {plural} (+{res.puntos_ganados} pts)!"
            else:
                detalle = f"Red d4 = {res.valor_dado}{est} -> Sin captura (red gastada)."

        if res.dado_tormenta is not None:
            caja += f"\nT:{res.dado_tormenta}"
            if res.hubo_tormenta:
                detalle += f"\n¡TORMENTA (d4=1)! Pierde {res.puntos_perdidos_tormenta} pt y vuelve al Puerto."
            else:
                detalle += f"\nClima d4 = {res.dado_tormenta} -> Sin tormenta."

        self.lbl_dado_caja.config(
            text=caja,
            fg=COLOR_TORMENTA if res.hubo_tormenta else (COLOR_PERSONA if res.capturados > 0 else COLOR_GOLD),
        )
        self.lbl_dado_texto.config(text=f"T{turno_num} · {nombre}: {accion}\n{detalle}")
        self._agregar_historial(
            f"T{turno_num} [{nombre:7s}] {accion} | {detalle.replace(chr(10), ' ')} "
            f"-> Marcador {res.estado_siguiente.puntos[PERSONA]}-{res.estado_siguiente.puntos[PNJ]}"
        )

    def _mostrar_analisis_pnj(self, estado, analisis):
        self._limpiar_analisis()
        self.lbl_pnj_valor.config(text=f"V = {analisis.valor} ({float(analisis.valor):+.5f})")

        ordenadas = sorted(analisis.acciones, key=lambda i: i.valor, reverse=True)
        for info in ordenadas:
            es_el = info.accion == analisis.elegida
            self.tree_analisis.insert(
                "",
                "end",
                values=(
                    str(info.accion),
                    str(info.valor),
                    f"{float(info.valor):+.5f}",
                    "★ ELEGIDA" if es_el else "",
                ),
                tags=("elegida",) if es_el else (),
            )

        empatadas = [i for i in analisis.acciones if i.valor == analisis.valor]
        texto = (
            f"Nodos: {analisis.nodos:,} (decisión {analisis.expandidos:,}, "
            f"azar {analisis.nodos_azar:,}, memo {analisis.aciertos_memo:,}) "
            f"| Tiempo: {analisis.segundos:.4f} s"
        )
        if len(empatadas) > 1:
            gan = ganancia_esperada(self.juego, estado, analisis.elegida, PNJ)
            texto += (
                f"\nDesempate ({len(empatadas)} acciones con {analisis.valor}): "
                f"mayor ganancia esperada ({float(gan):.3f} pts) / orden legal."
            )
        self.lbl_pnj_metricas.config(text=texto)

    def _limpiar_analisis(self):
        for item in self.tree_analisis.get_children():
            self.tree_analisis.delete(item)
        self.lbl_pnj_valor.config(text="")
        self.lbl_pnj_metricas.config(
            text="El análisis aparecerá en el turno del PNJ.\n"
                 "Desempate: 1) valor minimax, 2) ganancia esperada, 3) orden legal."
        )

    def _limpiar_historial(self):
        self.txt_historial.config(state="normal")
        self.txt_historial.delete("1.0", "end")
        self.txt_historial.config(state="disabled")

    def _agregar_historial(self, linea):
        self.txt_historial.config(state="normal")
        self.txt_historial.insert("end", linea + "\n")
        self.txt_historial.see("end")
        self.txt_historial.config(state="disabled")

    def _finalizar_partida_log(self):
        u = self.juego.utilidad(self.estado)
        ganador = "PNJ" if u == 1 else ("Persona" if u == -1 else "Empate")
        self._agregar_historial(
            f"=== FIN: {ganador} | Persona {self.estado.puntos[PERSONA]} - "
            f"{self.estado.puntos[PNJ]} PNJ (utilidad {u:+d}) ==="
        )


def lanzar_gui(modo="base", semilla=None):
    """Abre la ventana principal de la interfaz gráfica."""
    _activar_hidpi_windows()
    root = tk.Tk()
    PescaGUI(root, modo_inicial=modo, semilla_inicial=semilla)
    root.mainloop()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Interfaz gráfica de Pesca en el Pacífico.")
    ap.add_argument("--juego", choices=["base", "A", "B", "a", "b"], default="base")
    ap.add_argument("--semilla", type=int, default=None)
    args = ap.parse_args()
    lanzar_gui(modo=args.juego, semilla=args.semilla)
