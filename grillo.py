"""
grillo.py — Saltamontes/grillo verde: dibujo estilo cartoon + IA reactiva.

El grillo CONOCE el mapa completo (a diferencia de la hormiga).
Usa A* sobre el mapa real para perseguir a la hormiga.
"""
import pygame
import heapq
from mundo import COLS, FILAS, TIERRA
import random


# ── Paleta de colores ────────────────────────
COLOR_CUERPO_G  = ( 88, 158,  22)   # verde principal
COLOR_SOMBRA_G  = ( 48,  88,   8)   # verde oscuro / contorno
COLOR_REFLEJO_G = (148, 208,  58)   # verde claro / brillo quitinoso
COLOR_ALAS_G    = (118, 178,  38)   # alas ligeramente más claras
COLOR_PATAS_G   = ( 58, 105,  14)   # patas verdes oscuras
COLOR_OJO_G     = ( 18,  12,   4)   # ojo marrón oscuro
COLOR_OJO_REFL  = (255, 255, 255)   # reflejo blanco del ojo (cartoon)

# GENÉTICA DEL GRILLO
GENES_GRILLO_DEFAULT = {
    "reaccion": 2,      # Cada cuántos ticks recalcula el A* (menor es más rápido pensando)
    "vision": 20,       # Distancia Manhattan para detectar hormigas
    "error_p": 0.15,    # Probabilidad de moverse al azar y "distraerse" (0.0 a 1.0)
    "jump_cd_max": 2    # Tiempo de enfriamiento para dar saltos largos
}
# ═══════════════════════════════════════════════════════════════════════════════
# DIBUJO
# ═══════════════════════════════════════════════════════════════════════════════
def dibujar_grillo(surface: pygame.Surface, cx: int, cy: int, escala: float = 1.0):
    """
    Saltamontes verde estilo cartoon centrado en (cx, cy), mirando a la derecha (+X).
    Misma firma que dibujar_hormiga → intercambiable en el bucle de renderizado.
    """
    s = escala

    def pt(dx: float, dy: float) -> tuple:
        return (int(cx + dx * s), int(cy + dy * s))

    def oval(dx, dy, rx, ry, color, contorno=None, brillo=False):
        """Elipse con contorno oscuro y reflejo opcional."""
        if contorno:
            pygame.draw.ellipse(surface, contorno, pygame.Rect(
                int(cx + (dx - rx - 1) * s), int(cy + (dy - ry - 1) * s),
                int((rx + 1) * 2 * s),       int((ry + 1) * 2 * s)))
        pygame.draw.ellipse(surface, color, pygame.Rect(
            int(cx + (dx - rx) * s), int(cy + (dy - ry) * s),
            int(rx * 2 * s),         int(ry * 2 * s)))
        if brillo:
            pygame.draw.ellipse(surface, COLOR_REFLEJO_G, pygame.Rect(
                int(cx + (dx - rx * 0.4) * s),  int(cy + (dy - ry * 0.65) * s),
                max(1, int(rx * 0.5 * s)),       max(1, int(ry * 0.35 * s))))

    gp = max(1, int(2 * s))   # grosor pata normal
    gf = max(1, int(3 * s))   # grosor fémur trasero (más grueso)
    ga = max(1, int(1 * s))   # grosor antena

    # ------------------------------------------------------------------
    # 1. PATAS TRASERAS — fémur + tibia (forma de Z invertida)
    #    El rasgo más icónico del saltamontes: fémur sube, tibia baja.
    # ------------------------------------------------------------------
    # Superior
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-4, -2), pt(-16, -21), gf)  # fémur
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-16, -21), pt(-4, -12), gp) # tibia
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-4, -12), pt(1,  -17), gp)  # tarso
    # Inferior
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-4,  2), pt(-16,  21), gf)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-16,  21), pt(-4,  12), gp)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(-4,  12), pt(1,   17), gp)

    # ------------------------------------------------------------------
    # 2. PATAS MEDIAS Y DELANTERAS (pequeñas, colgantes)
    # ------------------------------------------------------------------
    # Medias
    pygame.draw.line(surface, COLOR_PATAS_G, pt(6, -3), pt(3, -16), gp)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(3, -16), pt(8, -21), gp)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(6,  3), pt(3,  16), gp)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(3,  16), pt(8,  21), gp)
    # Delanteras
    pygame.draw.line(surface, COLOR_PATAS_G, pt(13, -3), pt(14, -15), gp)
    pygame.draw.line(surface, COLOR_PATAS_G, pt(13,  3), pt(14,  15), gp)

    # ------------------------------------------------------------------
    # 3. ABDOMEN largo + ALAS encima
    # ------------------------------------------------------------------
    oval(-15,  0, 16,  9, COLOR_CUERPO_G, contorno=COLOR_SOMBRA_G, brillo=True)
    # Alas: franja más clara sobre la parte superior del abdomen
    oval(-15, -3, 14,  4, COLOR_ALAS_G)
    # Nervaduras de las alas (líneas finas)
    for ox in (-20, -14, -8):
        pygame.draw.line(surface, COLOR_SOMBRA_G,
                         pt(ox, -6), pt(ox + 2, -2), max(1, int(0.8 * s)))

    # ------------------------------------------------------------------
    # 4. PRONOTO — escudo elevado sobre el tórax (muy característico)
    # ------------------------------------------------------------------
    oval(3, -6,  9, 5, COLOR_SOMBRA_G)
    oval(3, -6,  8, 4, COLOR_CUERPO_G)

    # ------------------------------------------------------------------
    # 5. TÓRAX
    # ------------------------------------------------------------------
    oval(4,  0,  8, 7, COLOR_CUERPO_G, contorno=COLOR_SOMBRA_G)

    # ------------------------------------------------------------------
    # 6. CABEZA redonda y elevada
    # ------------------------------------------------------------------
    oval(18, -5, 10, 9, COLOR_CUERPO_G, contorno=COLOR_SOMBRA_G, brillo=True)

    # ------------------------------------------------------------------
    # 7. ANTENAS largas hacia adelante-arriba
    # ------------------------------------------------------------------
    pygame.draw.line(surface, COLOR_SOMBRA_G, pt(24, -10), pt(45, -30), ga)
    pygame.draw.line(surface, COLOR_SOMBRA_G, pt(24,  -7), pt(47, -19), ga)

    # ------------------------------------------------------------------
    # 8. OJO GRANDE cartoon con reflejo blanco
    # ------------------------------------------------------------------
    r = max(3, int(5 * s))
    pygame.draw.circle(surface, COLOR_OJO_G,    pt(21, -7), r)
    pygame.draw.circle(surface, COLOR_OJO_REFL, pt(19, -9), max(1, int(1.8 * s)))


# ═══════════════════════════════════════════════════════════════════════════════
# IA DEL GRILLO
# ═══════════════════════════════════════════════════════════════════════════════
def _astar_real(mundo_real, inicio: tuple, meta: tuple) -> list:
    """A* sobre el mapa REAL completo (el grillo conoce el terreno).
    El grillo evita celdas de TIERRA (escondites) asignándoles un costo muy alto.
    """
    def h(pos):
        return abs(pos[0] - meta[0]) + abs(pos[1] - meta[1])

    def coste_grillo(nc, nf):
        """TIERRA tiene costo 99 para el grillo — prefiere evitarla."""
        if mundo_real.celda_en(nc, nf) == TIERRA:
            return 99
        return 1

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
            if not mundo_real.es_transitable(nc, nf):
                continue
            costo = coste_grillo(nc, nf)
            g2 = g + costo
            heapq.heappush(heap,
                           (g2 + h((nc, nf)), g2, (nc, nf), camino + [(nc, nf)]))

    return []


class Grillo:
    """
    Enemigo reactivo que conoce el mapa completo.
    Persigue a la hormiga usando A* sobre el mapa real en cada turno.
    Se mueve más lento que la hormiga (coordinado por main.py con FRAMES_GRILLO).
    """

    def __init__(self, col: int, fila: int, cromosoma: dict = None):
        self.col = col
        self.fila = fila

        # 🧬 Asignar genes (cromosoma)
        if cromosoma is None:
            self.genes = GENES_GRILLO_DEFAULT.copy()
        else:
            self.genes = cromosoma

        # Transformar los genes en los atributos físicos/mentales (Fenotipo)
        self.reaccion = max(1, int(self.genes["reaccion"]))  # Evitar división por 0
        self.vision = int(self.genes["vision"])
        self.error_p = float(self.genes["error_p"])
        self.jump_cd_max = max(0, int(self.genes["jump_cd_max"]))

        self._t = 0
        self._cache = []
        self.jump_cd = self.jump_cd_max
        self.freeze_timer = 0  # grillo congelado (hormiga usó vida extra)
        self.slow_timer = 0  # grillo lento (pisó trampa)

    @property
    def pos(self) -> tuple:
        return (self.col, self.fila)

    def paso(self, mundo_real, pos_hormiga: tuple) -> None:
        """
        Grillo balanceado:
        - Salta 2 nodos cuando persigue
        - Solo recalcula A* cada N ticks (reacción)
        - Visión limitada
        - Patrulla si no ve a la hormiga
        """

        # ===== CONTADORES =====
        if not hasattr(self, "_t"):
            self._t = 0
            self._cache = []

        self._t += 1

        # ===== VISIÓN LIMITADA =====
        dc = abs(pos_hormiga[0] - self.col)
        dr = abs(pos_hormiga[1] - self.fila)
        if dc + dr > self.vision:  # <-- Cambiado a self.vision
            self._mover_aleatorio(mundo_real)
            return

        # ===== ERROR HUMANO =====
        if random.random() < self.error_p:  # <-- Cambiado a self.error_p
            self._mover_aleatorio(mundo_real)
            return

        # ===== REACCIÓN (cache de camino) =====
        if self._t % self.reaccion == 0 or not self._cache:  # <-- Cambiado a self.reaccion
            self._cache = _astar_real(mundo_real, self.pos, pos_hormiga)

        camino = self._cache
        # si el siguiente paso no es transitable, replantea ya
        if len(camino) > 1:
            nc, nf = camino[1]
            if not mundo_real.es_transitable(nc, nf):
                self._cache = _astar_real(mundo_real, self.pos, pos_hormiga)
                camino = self._cache

                # ===== MOVIMIENTO (salto seguro en línea recta) =====
        if self.jump_cd > 0:
           self.jump_cd -= 1

        if self.jump_cd == 0 and len(camino) > 2:
            c1, f1 = camino[1]  # intermedia
            c2, f2 = camino[2]  # destino

            # ¡NUEVO!: Solo salta si es en línea recta (misma columna o misma fila)
            es_linea_recta = (self.col == c2) or (self.fila == f2)

            if es_linea_recta and mundo_real.es_transitable(c1, f1):
                self.col, self.fila = c2, f2
                self.jump_cd = self.jump_cd_max
                return
            else:
                self._cache = []  # Si era curva o bloqueado, no salta y recalcula

        # si no saltó, camina normal
        if len(camino) > 1:
            self.col, self.fila = camino[1]
            
            
    def _mover_aleatorio(self, mundo_real):
        pasos = [(1,0), (-1,0), (0,1), (0,-1)]
        random.shuffle(pasos)
        for dc, dr in pasos:
            nc, nr = self.col + dc, self.fila + dr
            if mundo_real.es_transitable(nc, nr):
                self.col, self.fila = nc, nr
                return