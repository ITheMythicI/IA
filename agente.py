"""
agente.py — Hormiga inteligente con percepción local y A* por paso.

Ciclo de cada turno:
    1. percibir()  → actualiza mapa_conocido con las celdas adyacentes visibles.
    2. A* sobre mapa_conocido (no el mapa real).
    3. Tomar el primer paso del camino calculado.

El agente empieza sin conocer el mapa (celdas desconocidas asumidas como TIERRA).
"""
import heapq
import random
from mundo import COLS, FILAS, CIELO, TIERRA, OBSTACULO, CESPED, CAMINO, LODO, HOJAS, PASTO, PODER, ESCUDO, TRAMPA, VELOCIDAD
from genetico import ADN

# Costos de movimiento para la hormiga (A* ponderado)
# Powerups tienen costo muy bajo → el A* los buscará activamente
COSTOS_HORMIGA = {
    CAMINO: 1,
    CESPED: 2,
    TIERRA: 3,
    PASTO:  4,
    HOJAS:  5,
    LODO:   8,
    PODER:  0.5,   # vida extra  — muy atractivo, la hormiga se desvía a buscarlo
    ESCUDO: 0.5,   # escudo      — muy atractivo, protege del grillo
    TRAMPA: 0.5,   # trampa      — atractivo, coloca al grillo en desventaja
    VELOCIDAD: 0.5, # velocidad  — muy atractivo, mueve el doble de rápido
}



# ═══════════════════════════════════════════════════════════════════════════════
# ALGORITMO A*
# ═══════════════════════════════════════════════════════════════════════════════
def astar(mapa: list, inicio: tuple, meta: tuple, costos: dict) -> list:
    """
    A* sobre un mapa 2-D (FILAS × COLS) de tipos de celda.

    Parámetros
    ----------
    mapa   : list[list[int]]  — mapa conocido del agente
    inicio : (col, fila)      — posición de partida
    meta   : (col, fila)      — posición objetivo

    Retorna
    -------
    Lista de (col, fila) desde inicio hasta meta (ambos incluidos),
    o lista vacía si no existe camino.
    """
    def h(pos: tuple) -> float:
        """Heurística admisible: distancia Manhattan al objetivo."""
        return abs(pos[0] - meta[0]) + abs(pos[1] - meta[1])

    def coste(c: int, f: int) -> float:
        """Costo de movimiento según tipo de celda (inf si es infranqueable)."""
        cell = mapa[f][c]
        if cell == CIELO or cell == OBSTACULO:
            return float('inf')
        return costos.get(cell, 3)

    # (f_score, g_score, posición, camino_acumulado)
    heap: list    = [(h(inicio), 0, inicio, [inicio])]
    cerrado: dict = {}

    while heap:
        _, g, pos, camino = heapq.heappop(heap)

        if pos in cerrado:
            continue
        cerrado[pos] = g

        if pos == meta:
            return camino

        c, f = pos
        for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nc, nf = c + dc, f + df
            if not (0 <= nc < COLS and 0 <= nf < FILAS):
                continue
            if (nc, nf) in cerrado:
                continue
            cv = coste(nc, nf)
            if cv == float('inf'):
                continue
            g2 = g + cv
            heapq.heappush(heap,
                           (g2 + h((nc, nf)), g2, (nc, nf), camino + [(nc, nf)]))

    return []   # sin camino disponible


# ═══════════════════════════════════════════════════════════════════════════════
# CLASE AGENTE
# ═══════════════════════════════════════════════════════════════════════════════
class Agente:
    """
    Hormiga inteligente con percepción local y ADN genético.

    Estado interno visible desde main.py
    -------------------------------------
    col, fila      — posición actual en el grid
    meta           — (col, fila) objetivo (la manzana)
    pasos          — contador de movimientos realizados
    mapa_conocido  — lo que el agente sabe hasta ahora (empieza todo CIELO)
    descubierto    — set de (col, fila) percibidas al menos una vez (fog-of-war)
    camino         — ruta calculada en el último turno (para visualizar en main)
    adn            — ADN genético [a, b, c, d]
    llego          — True si alcanzó la manzana esta generación
    fue_comida     — True si fue capturada por el grillo sin sobrevivir
    """

    def __init__(self, col: int, fila: int, meta: tuple, adn: ADN = None):
        self.col   = col
        self.fila  = fila
        self.meta  = meta
        self.pasos = 0
        self.velocidad = 1
        self.power_timer = 0
        self.boost_timer = 0
        self.vidas        = 1
        self.escudo_timer = 0

        # ── ADN genético ─────────────────────────────────────────────────────
        self.adn: ADN = adn if adn is not None else ADN()

        # Seguimiento de rendimiento para la función de fitness
        self.llego:     bool = False
        self.fue_comida: bool = False

        # Mapa interno: celdas desconocidas asumidas como TIERRA (costo 3, transitable)
        self.mapa_conocido: list = [[TIERRA] * COLS for _ in range(FILAS)]
        self.descubierto:   set  = set()    # para niebla de guerra
        self.camino:        list = []       # último camino A* calculado
        self._ruta_idx:     int  = 0        # índice del siguiente paso dentro de self.camino
        self._dirty:        bool = True     # fuerza replanteo al inicio

    @property
    def radio_vision(self) -> int:
        """Radio de percepción determinado por gen c."""
        return self.adn.radio_vision

    @property
    def color_cuerpo(self) -> tuple:
        """
        Gen a (0-10) → interpola el color del cuerpo:
        0  = rojo normal  (155,  25,  25)
        10 = rojo vibrante (255,  10,   0)
        La interpolación es lineal.
        """
        t = self.adn.a / 10.0
        r = int(155 + t * (255 - 155))
        g = int(25  + t * (10  -  25))
        b = int(25  + t * (0   -  25))
        return (r, g, b)

    @property
    def escala_visual(self) -> float:
        """
        Escala base (se multiplicará por ESC_ENTIDAD en main.py).
        Gen b ≥ 6 → tipo Reina (escala 1.5×).
        Fuera de eso, crece suavemente con b.
        """
        base = 1.0 + self.adn.b / 25.0   # [1.0 – 1.4] proporcional
        if self.adn.es_reina:
            base *= 1.5
        return base

    def intentar_sobrevivir_grillo(self) -> bool:
        """
        Cuando el grillo captura a la hormiga sin escudo, lanza el dado
        usando gen d (resistencia).  Retorna True si logra sobrevivir.
        """
        return random.random() < self.adn.prob_resistencia

    @property
    def pos(self) -> tuple:
        return (self.col, self.fila)

    # ── Percepción ───────────────────────────────────────────────────────────

    def percibir(self, mundo_real) -> None:
        """
        Actualiza mapa_conocido con las celdas visibles desde la posición actual.
        El radio de visión depende del gen c del ADN.
        Registra celdas nuevas en el conjunto descubierto.
        """
        radio = self.radio_vision
        for df in range(-radio, radio + 1):
            for dc in range(-radio, radio + 1):
                nc, nf = self.col + dc, self.fila + df
                if 0 <= nc < COLS and 0 <= nf < FILAS:
                    nuevo = mundo_real.celda_en(nc, nf)
                    if self.mapa_conocido[nf][nc] != nuevo:
                        self.mapa_conocido[nf][nc] = nuevo
                        self._dirty = True  # cambió info → replantear
                    else:
                        self.mapa_conocido[nf][nc] = nuevo
                    self.descubierto.add((nc, nf))

    # ── Paso ─────────────────────────────────────────────────────────────────

    # def paso(self, mundo_real) -> bool:
    #     """Ejecuta un ciclo: percibir → (re)planificar si hace falta → moverse.

    #     (a) Optimización: NO recalcula A* en cada tick; solo replantea si:
    #     - Cambió la info percibida (self._dirty)
    #     - No hay camino o se agotó
    #     - El siguiente paso dejó de ser transitable
    #     """
    #     if self.pos == self.meta:
    #         return True

    #     # 1) Percibir
    #     self.percibir(mundo_real)

    #     # 2) Decidir replanteo
    #     necesita_replan = self._dirty or (not self.camino) or (self._ruta_idx >= len(self.camino) - 1)
    #     if not necesita_replan:
    #         nc, nf = self.camino[self._ruta_idx + 1]
    #         tipo = self.mapa_conocido[nf][nc]
    #         if tipo in (CIELO, OBSTACULO):
    #             necesita_replan = True

    #     if necesita_replan:
    #         self.camino = astar(self.mapa_conocido, self.pos, self.meta, COSTOS_HORMIGA)
    #         self._ruta_idx = 0
    #         self._dirty = False

    #     # 3) Mover EXACTAMENTE 1 casilla
    #     if self.camino and self._ruta_idx < len(self.camino) - 1:
    #         self._ruta_idx += 1
    #         self.col, self.fila = self.camino[self._ruta_idx]
    #         self.pasos += 1

    #     # 4) Si cae en poder: activar boost (pero NO mover 2 casillas)
    #     if mundo_real.consumir_powerup(self.col, self.fila):
    #         self.boost_timer = 60 * 5   # 5 segundos si FPS=60

    #         return self.pos == self.meta
        
    #     tipo = mundo_real.celda_en(self.col, self.fila)

    #     if tipo == 8:   # PODER
    #         self.velocidad = 2
    #         self.power_timer = 200
            
    #     if self.power_timer > 0:
    #         self.power_timer -= 1
    #     else:
    #         self.velocidad = 1

    #         return self.pos == self.meta
    
    def paso(self, mundo_real) -> bool:
        if self.pos == self.meta:
            return True

        self.percibir(mundo_real)

        necesita_replan = self._dirty or (not self.camino) or (self._ruta_idx >= len(self.camino) - 1)
        if not necesita_replan:
            nc, nf = self.camino[self._ruta_idx + 1]
            tipo = self.mapa_conocido[nf][nc]
            if tipo in (CIELO, OBSTACULO):
                necesita_replan = True

        if necesita_replan:
            self.camino = astar(self.mapa_conocido, self.pos, self.meta, COSTOS_HORMIGA)
            self._ruta_idx = 0
            self._dirty = False

        # Mover EXACTAMENTE 1 casilla
        if self.camino and self._ruta_idx < len(self.camino) - 1:
            self._ruta_idx += 1
            self.col, self.fila = self.camino[self._ruta_idx]
            self.pasos += 1

        # Powerup: PODER = vida extra, ESCUDO = protección temporal
        tipo_pu = mundo_real.consumir_powerup(self.col, self.fila)
        if tipo_pu == PODER:
            self.vidas = min(self.vidas + 1, 3)
        elif tipo_pu == ESCUDO:
            self.escudo_timer = 60 * 4
        elif tipo_pu == VELOCIDAD:
            self.boost_timer = 60 * 5

        if self.pos == self.meta:
            self.llego = True
            return True
        return False
        
