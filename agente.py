"""
agente.py — Hormiga inteligente con percepción local y A* por paso.

Ciclo de cada turno:
    1. percibir()  → actualiza mapa_conocido con las celdas adyacentes visibles.
    2. A* sobre mapa_conocido (no el mapa real).
    3. Tomar el primer paso del camino calculado.

El agente empieza sin conocer el mapa (celdas desconocidas asumidas como TIERRA).
"""
import heapq
from mundo import COLS, FILAS, CIELO, TIERRA, OBSTACULO


# ═══════════════════════════════════════════════════════════════════════════════
# ALGORITMO A*
# ═══════════════════════════════════════════════════════════════════════════════
def astar(mapa: list, inicio: tuple, meta: tuple) -> list:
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
        """Retorna inf si la celda es infranqueable, 1 en caso contrario."""
        cell = mapa[f][c]
        if cell == CIELO or cell == OBSTACULO:
            return float('inf')
        return 1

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
    RADIO = 1   # celdas visibles desde la posición actual (vecindad de Moore)

    def __init__(self, col: int, fila: int, meta: tuple):
        self.col   = col
        self.fila  = fila
        self.meta  = meta          # (col, fila) de la manzana
        self.pasos = 0

        # Mapa interno: celdas desconocidas asumidas como TIERRA (costo 3, transitable)
        self.mapa_conocido: list = [[TIERRA] * COLS for _ in range(FILAS)]
        self.descubierto:   set  = set()    # para niebla de guerra
        self.camino:        list = []       # último camino A* calculado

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
                    self.mapa_conocido[nf][nc] = mundo_real.celda_en(nc, nf)
                    self.descubierto.add((nc, nf))

    # ── Paso ─────────────────────────────────────────────────────────────────

    def paso(self, mundo_real) -> bool:
        """
        Ejecuta un ciclo completo: percibir → A* → moverse.

        Retorna True si el agente llegó a la meta en este paso.
        """
        # 1. Ampliar conocimiento del entorno
        self.percibir(mundo_real)

        # 2. Planificar ruta sobre el mapa conocido
        self.camino = astar(
            self.mapa_conocido,
            self.pos,
            self.meta,
        )

        # 3. Moverse al primer paso del camino (camino[0] = posición actual)
        if len(self.camino) > 1:
            self.col, self.fila = self.camino[1]
            self.pasos += 1

        return self.pos == self.meta
