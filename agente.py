"""
agente.py — Hormiga inteligente con percepción local y A* por paso.

Ciclo de cada turno:
    1. percibir()  → actualiza mapa_conocido con las celdas adyacentes visibles.
    2. A* sobre mapa_conocido (no el mapa real).
    3. Tomar el primer paso del camino calculado.

El agente empieza sin conocer el mapa (celdas desconocidas asumidas como TIERRA).
"""
import heapq
from mundo import COLS, FILAS, CIELO, TIERRA, OBSTACULO, CESPED, CAMINO, LODO, HOJAS, PASTO, PODER, ESCUDO, TRAMPA, VELOCIDAD

# Costos de movimiento para la hormiga (A* ponderado)
# Powerups tienen costo muy bajo → el A* los buscará activamente

GENES_HORMIGA_DEFAULT = {
    CAMINO: 2.26,
    CESPED: 13.39,
    TIERRA: 2.16,
    PASTO:  10.59,
    HOJAS:  6.44,
    LODO:   0.72,
    PODER:  8.78,
    ESCUDO: 3.09,
    TRAMPA: 3.67,
    VELOCIDAD: 3.36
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
    Hormiga inteligente con percepción local (radio = 1 celda).

    Estado interno visible desde main.py
    -------------------------------------
    col, fila      — posición actual en el grid
    meta           — (col, fila) objetivo (la manzana)
    pasos          — contador de movimientos realizados
    mapa_conocido  — lo que el agente sabe hasta ahora (empieza todo CIELO)
    descubierto    — set de (col, fila) percibidas al menos una vez (fog-of-war)
    camino         — ruta calculada en el último turno (para visualizar en main)
    """
    RADIO = 2  # celdas visibles desde la posición actual (vecindad de Moore)

    def __init__(self, col: int, fila: int, meta: tuple, cromosoma: dict = None, mutacion: str = 'normal'):
        self.col   = col
        self.fila  = fila
        self.meta  = meta
        self.pasos = 0
        self.velocidad = 1
        self.power_timer = 0
        self.boost_timer = 0
        self.vidas       = 1
        self.escudo_timer = 0
        self.mutacion = mutacion

        # Efectos físicos inmediatos de la mutación
        if self.mutacion == 'tanque':
            self.vidas = 3  # Resiste 3 golpes desde el inicio
        elif self.mutacion == 'rapida':
            self.boost_timer = float('inf')  # Velocidad permanente

        # 🧬 GENÉTICA: Si le pasamos un cromosoma, lo usa. Si no, usa el default.
        if cromosoma is None:
            self.costos_propios = GENES_HORMIGA_DEFAULT.copy()
        else:
            self.costos_propios = cromosoma



        self.mapa_conocido: list = [[TIERRA] * COLS for _ in range(FILAS)]
        self.descubierto:   set  = set()
        self.camino:        list = []
        self._ruta_idx:     int  = 0
        self._dirty:        bool = True

    @property
    def pos(self) -> tuple:
        return (self.col, self.fila)

    # ── Percepción ───────────────────────────────────────────────────────────

    def percibir(self, mundo_real) -> None:
        """
        Actualiza mapa_conocido con las celdas visibles desde la posición actual.
        Registra celdas nuevas en el conjunto descubierto.
        """
        for df in range(-self.RADIO, self.RADIO + 1):
            for dc in range(-self.RADIO, self.RADIO + 1):
                nc, nf = self.col + dc, self.fila + df
                if 0 <= nc < COLS and 0 <= nf < FILAS:
                    nuevo = mundo_real.celda_en(nc, nf)
                    if self.mapa_conocido[nf][nc] != nuevo:
                        self.mapa_conocido[nf][nc] = nuevo
                        self._dirty = True  # cambió info → replantear
                    else:
                        self.mapa_conocido[nf][nc] = nuevo
                    self.descubierto.add((nc, nf))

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
            self.camino = astar(self.mapa_conocido, self.pos, self.meta, self.costos_propios)  # <-- Usar costos propios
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
            self.vidas = min(self.vidas + 1, 3)   # máx 3 vidas
        elif tipo_pu == ESCUDO:
            self.escudo_timer = 60 * 4             # 4 s a 60 FPS
        elif tipo_pu == VELOCIDAD:
            self.boost_timer = 60 * 5              # 5 s a 60 FPS

        return self.pos == self.meta
        
