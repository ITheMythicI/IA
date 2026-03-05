"""
mundo.py — Grid discreto con tipos de suelo, costos y obstáculos.

Importado por agente.py y main.py.
Ejecutar directamente para previsualizar el mapa (R para regenerar).
"""
import pygame
import random
from hormiga import dibujar_hormiga

# ═══════════════════════════════════════════════════════════════════════════════
# TIPOS DE CELDA
# ═══════════════════════════════════════════════════════════════════════════════
CIELO     = 0   # aire
CESPED    = 1   # hierba superficial (objetivo aparece aquí)
TIERRA    = 2   # subsuelo compacto
CAMINO    = 3   # camino de arena
OBSTACULO = 4   # roca — infranqueable

# Terrenos extra con costo (transitables)
LODO      = 5   # barro — muy lento
HOJAS     = 6   # hojas secas — medio lento
PASTO     = 7   # pasto alto — lento
PODER     = 8   # vida extra (dorado)
ESCUDO    = 9   # escudo temporal (cian)
TRAMPA    = 10  # trampa para el grillo (morado)
VELOCIDAD = 11  # boost de velocidad para la hormiga (naranja)

COLORES = {
    CIELO:     (128, 198, 232),
    CESPED:    ( 78, 132,  36),
    TIERRA:    (138,  88,  42),
    CAMINO:    (214, 188, 146),
    OBSTACULO: ( 42,  32,  28),

    LODO:      ( 92,  72,  58),
    HOJAS:     (155, 102,  35),
    PASTO:     ( 42, 102,  32),
    PODER:     (255, 215,  0),       # dorado — vida extra
    ESCUDO:    (  0, 210, 210),       # cian   — escudo
    TRAMPA:    (180,   0, 180),       # morado — trampa grillo
    VELOCIDAD: (255, 140,   0),       # naranja — boost velocidad
}

# Costos base para entrar a cada celda
# (inf = infranqueable)
COSTOS_BASE = {
    CIELO:     float("inf"),
    OBSTACULO: float("inf"),

    CAMINO: 1,
    CESPED: 2,
    TIERRA: 3,

    HOJAS:  4,
    PASTO:  5,
    LODO:   7,

    PODER:  1,
    ESCUDO: 1,
    TRAMPA: 1,
    VELOCIDAD: 1,
}

# ═══════════════════════════════════════════════════════════════════════════════
# DIMENSIONES
# ═══════════════════════════════════════════════════════════════════════════════
COLS  = 30
FILAS = 20
TAM   = 40          # píxeles por celda
ANCHO = COLS * TAM  # 800 px
ALTO  = FILAS * TAM # 600 px

# ═══════════════════════════════════════════════════════════════════════════════
# GENERADOR PROCEDURAL DE MAPA
# ═══════════════════════════════════════════════════════════════════════════════

def _tallar_camino(grid: list, c: int, f: int, visitados: set):
    """
    Tallado recursivo (DFS con aleatorización) desde (c,f).
    Trabaja solo en la zona de tierra (filas 5-14).
    Marca celdas como CAMINO abriendo pasajes de ancho 1.
    """
    visitados.add((c, f))
    grid[f][c] = CAMINO

    direcciones = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    random.shuffle(direcciones)
    for dc, df in direcciones:
        nc, nf = c + dc * 2, f + df * 2  # saltar de 2 en 2 celdas
        if (5 <= nf <= FILAS - 2) and (1 <= nc <= COLS - 2) and (nc, nf) not in visitados:
            grid[f + df][c + dc] = CAMINO  # tallar celda intermedia
            _tallar_camino(grid, nc, nf, visitados)


def _poner_parches(grid, tipo_objetivo, candidatos, num_parches, radio_min=2, radio_max=5):
    """Rellena parches irregulares de 'tipo_objetivo' sobre celdas 'candidatos'."""
    for _ in range(num_parches):
        c0 = random.randrange(COLS)
        f0 = random.randrange(FILAS)
        r  = random.randint(radio_min, radio_max)
        for df in range(-r, r + 1):
            for dc in range(-r, r + 1):
                c, f = c0 + dc, f0 + df
                if 0 <= c < COLS and 0 <= f < FILAS:
                    # “borde” irregular
                    if (dc * dc + df * df) <= (r * r + random.randint(-2, 2)):
                        if grid[f][c] in candidatos:
                            grid[f][c] = tipo_objetivo


def generar_mapa() -> list:
    """
    Devuelve un grid 15×20 nuevo con caminos aleatorios, obstáculos y terrenos con costo.

    Estructura fija:
        filas 0-3  → CIELO
        fila  4    → CESPED (superficie)
        filas 5-14 → TIERRA + red de CAMINOS + obstáculos + LODO

    Nota:
        - La manzana spawnea en CESPED (main.py usa posicion_aleatoria([CESPED])).
        - Las hormigas spawnean en CAMINO (main.py usa [CAMINO]).
        Por eso garantizamos que ambos existan siempre.
    """
    # 1) Base
    grid = []
    for f in range(FILAS):
        if f < 4:
            grid.append([CIELO] * COLS)
        elif f == 4:
            grid.append([CESPED] * COLS)
        else:
            grid.append([TIERRA] * COLS)

    # 2) Red de caminos (DFS desde múltiples semillas)
    visitados: set = set()
    semillas = [
        (random.randrange(1, COLS - 1, 2), 5),
        (random.randrange(1, COLS - 1, 2), 5),
        (random.randrange(1, COLS - 1, 2), 7),
    ]
    for sc, sf in semillas:
        if (sc, sf) not in visitados:
            _tallar_camino(grid, sc, sf, visitados)

    # 3) Conexiones extra para más bifurcaciones
    for _ in range(4):
        f_rand = random.randint(5, 13)
        for c_rand in range(1, 19):
            if grid[f_rand][c_rand] == CAMINO and grid[f_rand + 1][c_rand] == TIERRA:
                grid[f_rand + 1][c_rand] = CAMINO

    # 4) Obstáculos aleatorios (solo en TIERRA)
    n_obstaculos = random.randint(22, 32)
    intentos = 0
    colocados = 0
    while colocados < n_obstaculos and intentos < 1000:
        intentos += 1
        c_o = random.randint(1, COLS - 2)
        f_o = random.randint(5, FILAS - 2)
        if grid[f_o][c_o] == TIERRA:
            grid[f_o][c_o] = OBSTACULO
            colocados += 1

    # 5) Parches de variedad
    # LODO solo sobre TIERRA subterránea
    _poner_parches(grid, LODO,  candidatos=[TIERRA], num_parches=10, radio_min=2, radio_max=5)

    # HOJAS / PASTO solo sobre CESPED (superficie).
    # Importante: NO tocamos CAMINO para que el spawn de hormigas no falle.
    _poner_parches(grid, HOJAS, candidatos=[CESPED], num_parches=12, radio_min=2, radio_max=6)
    _poner_parches(grid, PASTO, candidatos=[CESPED], num_parches=10, radio_min=2, radio_max=5)

    # 6) GARANTÍAS PARA EL MAIN
    # 6.1) Siempre existir CAMINO
    if not any(cell == CAMINO for row in grid for cell in row):
        r = max(5, FILAS // 2)
        for c in range(1, COLS - 1):
            if grid[r][c] != OBSTACULO:
                grid[r][c] = CAMINO

    # 6.2) Siempre existir CESPED "puro" para manzana
    fila_superficie = 4
    if not any(grid[fila_superficie][c] == CESPED for c in range(COLS)):
        for c in random.sample(range(1, COLS - 1), k=min(8, COLS - 2)):
            grid[fila_superficie][c] = CESPED
            
    return grid


# ═══════════════════════════════════════════════════════════════════════════════
# CLASE MUNDO
# ═══════════════════════════════════════════════════════════════════════════════
class Mundo:
    """
    Cuadrícula discreta del escenario.

    API pública para el agente A*:
        celda_en(c, f)            → int (tipo de celda)
        es_transitable(c, f)      → bool
        vecinos(c, f)             → list[(c, f)]
        costo(c, f)               → float
        posicion_aleatoria(tipos) → (col, fila)
        dibujar(surface)
    """

    def __init__(self):
        self.grid = generar_mapa()
        
        self.powerups = {}   # (c,f) -> tipo_original
        self.colocar_powerups(6)

        # Texturas pre-generadas para que no "parpadeen"
        self._manchas_tierra: dict = {}
        self._manchas_lodo: dict = {}
        self._puntos_hojas: dict = {}
        self._pasto_lineas: dict = {}

        for f in range(FILAS):
            for c in range(COLS):
                t = self.grid[f][c]

                if t == TIERRA:
                    self._manchas_tierra[(c, f)] = [
                        (random.randint(5, TAM - 5),
                         random.randint(5, TAM - 5),
                         random.randint(3, 7))
                        for _ in range(random.randint(1, 3))
                    ]

                elif t == LODO:
                    self._manchas_lodo[(c, f)] = [
                        (random.randint(6, TAM - 6),
                         random.randint(6, TAM - 6),
                         random.randint(2, 4))
                        for _ in range(3)
                    ]

                elif t == HOJAS:
                    self._puntos_hojas[(c, f)] = [
                        (random.randint(3, TAM - 3),
                         random.randint(3, TAM - 3))
                        for _ in range(10)
                    ]

                elif t == PASTO:
                    self._pasto_lineas[(c, f)] = [
                        (random.randint(4, TAM - 4),
                         random.randint(10, 20))
                        for _ in range(6)
                    ]

    # ── Consultas ──────────────────────────────────────────────────────────────

    def celda_en(self, col: int, fila: int) -> int:
        """Tipo de celda. Devuelve OBSTACULO si (col,fila) está fuera del mapa."""
        if 0 <= col < COLS and 0 <= fila < FILAS:
            return self.grid[fila][col]
        return OBSTACULO

    def es_transitable(self, col: int, fila: int) -> bool:
        return self.celda_en(col, fila) not in (OBSTACULO, CIELO)

    def costo(self, col: int, fila: int) -> float:
        """Costo base de entrar a la celda (inf si es infranqueable)."""
        tipo = self.celda_en(col, fila)
        return COSTOS_BASE.get(tipo, 3)

    def vecinos(self, col: int, fila: int) -> list:
        """Vecinos transitables en 4 direcciones cardinales."""
        return [
            (col + dc, fila + df)
            for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0))
            if self.es_transitable(col + dc, fila + df)
        ]

    def posicion_aleatoria(self, tipos: list) -> tuple:
        """Devuelve una (col, fila) aleatoria de entre celdas del tipo indicado."""
        opciones = [
            (c, f)
            for f in range(FILAS)
            for c in range(COLS)
            if self.grid[f][c] in tipos
        ]
        if not opciones:
            # fallback defensivo (idealmente no debería pasar por las garantías)
            opciones = [
                (c, f)
                for f in range(FILAS)
                for c in range(COLS)
                if self.es_transitable(c, f)
            ]
        return random.choice(opciones)

    # ── Renderizado ────────────────────────────────────────────────────────────

    def dibujar(self, surface: pygame.Surface):
        for f in range(FILAS):
            for c in range(COLS):
                self._dibujar_celda(surface, c, f)

    def _dibujar_celda(self, surface: pygame.Surface, c: int, f: int):
        tipo = self.grid[f][c]
        x, y = c * TAM, f * TAM
        rect = pygame.Rect(x, y, TAM, TAM)

        pygame.draw.rect(surface, COLORES[tipo], rect)

        if tipo == TIERRA:
            # manchas (precalculadas)
            for ox, oy, r in self._manchas_tierra.get((c, f), []):
                pygame.draw.circle(surface, (112, 70, 28), (x + ox, y + oy), r)

        elif tipo == LODO:
            # charquitos oscuros
            for ox, oy, r in self._manchas_lodo.get((c, f), []):
                pygame.draw.circle(surface, (70, 55, 45), (x + ox, y + oy), r)

        elif tipo == HOJAS:
            # puntitos tipo hojarasca
            for ox, oy in self._puntos_hojas.get((c, f), []):
                pygame.draw.circle(surface, (120, 80, 25), (x + ox, y + oy), 1)

        elif tipo == PASTO:
            # líneas verticales como pasto alto
            for ox, h in self._pasto_lineas.get((c, f), []):
                pygame.draw.line(surface, (30, 80, 20),
                                 (x + ox, y + TAM - 4),
                                 (x + ox, y + TAM - h), 1)

        elif tipo == CESPED:
            # franja de hierba oscura al fondo de la celda
            pygame.draw.rect(surface, (55, 102, 22),
                             pygame.Rect(x, y + TAM - 9, TAM, 9))

        elif tipo == CAMINO:
            # borde sutil para dar profundidad al sendero
            pygame.draw.rect(surface, (188, 162, 120), rect, 1)

        elif tipo == OBSTACULO:
            # roca (igual que tu estilo)
            pygame.draw.rect(surface, (20, 14, 10), rect)

            pygame.draw.ellipse(surface, (15, 10, 8),
                                pygame.Rect(x + 6, y + 9, TAM - 8, TAM - 10))
            pygame.draw.ellipse(surface, (105, 90, 80),
                                pygame.Rect(x + 4, y + 6, TAM - 8, TAM - 12))
            pygame.draw.ellipse(surface, (148, 130, 118),
                                pygame.Rect(x + 7, y + 8, TAM - 18, TAM - 22))

            pygame.draw.line(surface, (60, 48, 42),
                             (x + 10, y + 12), (x + 18, y + 22), 1)
            pygame.draw.line(surface, (60, 48, 42),
                             (x + 20, y + 10), (x + 26, y + 20), 1)

            pygame.draw.rect(surface, (0, 0, 0), rect, 2)
            
        elif tipo == PODER:
            cx, cy = x + TAM//2, y + TAM//2
            pygame.draw.circle(surface, (255, 215, 0), (cx, cy), TAM//4)
            # Corazón → dos círculos + triángulo
            r = max(3, TAM//9)
            pygame.draw.circle(surface, (220, 30, 30), (cx - r, cy - 2), r)
            pygame.draw.circle(surface, (220, 30, 30), (cx + r, cy - 2), r)
            pts = [(cx - TAM//5, cy), (cx + TAM//5, cy), (cx, cy + TAM//5)]
            pygame.draw.polygon(surface, (220, 30, 30), pts)

        elif tipo == ESCUDO:
            cx, cy = x + TAM//2, y + TAM//2
            pygame.draw.circle(surface, (0, 210, 210), (cx, cy), TAM//4)
            # Escudo: arco cerrado
            pygame.draw.circle(surface, (255, 255, 255), (cx, cy), TAM//4, 2)
            d = TAM//7
            pygame.draw.line(surface, (255,255,255), (cx, cy-d), (cx, cy+d), 2)
            pygame.draw.line(surface, (255,255,255), (cx-d, cy), (cx+d, cy), 2)

        elif tipo == TRAMPA:
            cx, cy = x + TAM//2, y + TAM//2
            pygame.draw.circle(surface, (180, 0, 180), (cx, cy), TAM//4)
            # X blanca
            d = TAM//7
            pygame.draw.line(surface, (255,255,255), (cx-d, cy-d), (cx+d, cy+d), 2)
            pygame.draw.line(surface, (255,255,255), (cx+d, cy-d), (cx-d, cy+d), 2)

        elif tipo == VELOCIDAD:
            cx, cy = x + TAM//2, y + TAM//2
            pygame.draw.circle(surface, (255, 140, 0), (cx, cy), TAM//4)
            # Rayo: polígono en forma de ⚡
            d = TAM//7
            rayo = [
                (cx + 2,   cy - d*2),
                (cx + 2,   cy),
                (cx + d,   cy),
                (cx - 2,   cy + d*2),
                (cx - 2,   cy),
                (cx - d,   cy),
            ]
            pygame.draw.polygon(surface, (255, 255, 255), rayo)
        
    
    def colocar_powerups(self, n: int = 6, bloqueadas: set = None):
        """Coloca n powerups aleatorios (PODER/ESCUDO/TRAMPA) en celdas transitables."""
        if bloqueadas is None:
            bloqueadas = set()
        tipos_pu = [PODER, PODER, ESCUDO, ESCUDO, TRAMPA, TRAMPA, VELOCIDAD, VELOCIDAD]
        random.shuffle(tipos_pu)
        intentos = 0
        colocados = 0
        while colocados < n and intentos < 5000:
            intentos += 1
            c = random.randint(0, COLS - 1)
            f = random.randint(0, FILAS - 1)
            if (c, f) in bloqueadas:
                continue
            if not self.es_transitable(c, f):
                continue
            if (c, f) in self.powerups:
                continue
            tipo_original = self.grid[f][c]
            tipo_pu = tipos_pu[colocados % len(tipos_pu)]
            self.powerups[(c, f)] = tipo_original
            self.grid[f][c] = tipo_pu
            colocados += 1
            

    def consumir_powerup(self, col: int, fila: int):
        """Consume PODER o ESCUDO (hormigas). Retorna el tipo de powerup o None."""
        key = (col, fila)
        if key not in self.powerups:
            return None
        tipo_pu = self.grid[fila][col]
        if tipo_pu == TRAMPA:
            return None   # las hormigas no activan trampas
        # VELOCIDAD sí puede ser consumido por hormigas (ya no filtramos)
        self.grid[fila][col] = self.powerups[key]
        del self.powerups[key]
        return tipo_pu

    def consumir_trampa(self, col: int, fila: int) -> bool:
        """Consume TRAMPA (para el grillo). Retorna True si había trampa."""
        key = (col, fila)
        if key not in self.powerups or self.grid[fila][col] != TRAMPA:
            return False
        self.grid[fila][col] = self.powerups[key]
        del self.powerups[key]
        return True


# ═══════════════════════════════════════════════════════════════════════════════
# DIBUJO DE LA MANZANA (objetivo)
# ═══════════════════════════════════════════════════════════════════════════════
def dibujar_manzana(surface: pygame.Surface, cx: int, cy: int, r: int = 12):
    """Manzana roja centrada en (cx, cy) con tallo y hoja."""
    pygame.draw.circle(surface, (192, 26, 26), (cx, cy), r)
    pygame.draw.circle(surface, (232, 88, 65),
                       (cx - r // 3, cy - r // 3), max(2, r // 4))
    pygame.draw.line(surface, (78, 46, 16), (cx, cy - r), (cx + 3, cy - r - 7), 2)
    pygame.draw.ellipse(surface, (72, 150, 32),
                        pygame.Rect(cx + 2, cy - r - 8, 9, 5))
