"""
grillo.py — Saltamontes/grillo verde: dibujo estilo cartoon + IA reactiva.

Mutaciones activas:
    SALTO      — puede moverse 2 celdas saltando obstáculos intermedios.
    PREDICCIÓN — apunta PASOS_PREDICCION pasos adelante en el camino de la hormiga.
"""
import pygame
import heapq
from mundo import COLS, FILAS, TIERRA

# ── Parámetros de mutación ────────────────────────────────────────────────────
PASOS_PREDICCION = 3   # cuántos pasos adelante predice el grillo

# ── Paleta de colores (fiel a la imagen de referencia) ────────────────────────
COLOR_CUERPO_G  = ( 88, 158,  22)   # verde principal
COLOR_SOMBRA_G  = ( 48,  88,   8)   # verde oscuro / contorno
COLOR_REFLEJO_G = (148, 208,  58)   # verde claro / brillo quitinoso
COLOR_ALAS_G    = (118, 178,  38)   # alas ligeramente más claras
COLOR_PATAS_G   = ( 58, 105,  14)   # patas verdes oscuras
COLOR_OJO_G     = ( 18,  12,   4)   # ojo marrón oscuro
COLOR_OJO_REFL  = (255, 255, 255)   # reflejo blanco del ojo (cartoon)


# DIBUJO
def dibujar_grillo(surface: pygame.Surface, cx: int, cy: int, escala: float = 1.0):
    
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
    """A* sobre el mapa REAL completo. El grillo persigue ants en cualquier terreno."""
    def h(pos):
        return abs(pos[0] - meta[0]) + abs(pos[1] - meta[1])

    def coste_grillo(nc, nf):
        c = mundo_real.costo(nc, nf)
        return c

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
        # ── Movimientos normales (1 celda) ──────────────────────────────────
        for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nc, nf = c + dc, f + df
            if not (0 <= nc < COLS and 0 <= nf < FILAS):
                continue
            if (nc, nf) in cerrado:
                continue
            if not mundo_real.es_transitable(nc, nf):
                continue
            costo = coste_grillo(nc, nf)
            if costo == float('inf'):
                continue
            g2 = g + costo
            heapq.heappush(heap,
                           (g2 + h((nc, nf)), g2, (nc, nf), camino + [(nc, nf)]))

        # ── SALTO (2 celdas, ignora obstáculo intermedio) ───────────────────
        for dc, df in ((0, -2), (0, 2), (-2, 0), (2, 0)):
            nc, nf = c + dc, f + df
            if not (0 <= nc < COLS and 0 <= nf < FILAS):
                continue
            if (nc, nf) in cerrado:
                continue
            if not mundo_real.es_transitable(nc, nf):
                continue
            cj = coste_grillo(nc, nf) * 2   # equivale a 2 pasos normales
            if cj == float('inf'):
                continue
            g2 = g + cj
            heapq.heappush(heap,
                           (g2 + h((nc, nf)), g2, (nc, nf), camino + [(nc, nf)]))

    return []


class Grillo:
    """
    Enemigo reactivo que conoce el mapa completo.
    Persigue a la hormiga usando A* sobre el mapa real en cada turno.
    Se mueve más lento que la hormiga (coordinado por main.py con FRAMES_GRILLO).
    """

    def __init__(self, col: int, fila: int):
        self.col  = col
        self.fila = fila

    @property
    def pos(self) -> tuple:
        return (self.col, self.fila)

    def paso(self, mundo_real, camino_hormiga: list) -> None:
        """Mueve el grillo hacia la posición PREDICHA de la hormiga.

        Si el camino tiene más de PASOS_PREDICCION pasos restantes, apunta
        a esa posición para interceptar. Si no, apunta directo a la hormiga.
        """
        if len(camino_hormiga) > PASOS_PREDICCION:
            pos_objetivo = camino_hormiga[PASOS_PREDICCION]  # intercepción adelantada
        else:
            pos_objetivo = camino_hormiga[0] if camino_hormiga else self.pos  # perseguir directo

        camino = _astar_real(mundo_real, self.pos, pos_objetivo)
        if len(camino) > 2:
            # SALTO solo si los 2 pasos van en la misma dirección (sin diagonales)
            dc1 = camino[1][0] - camino[0][0]
            df1 = camino[1][1] - camino[0][1]
            dc2 = camino[2][0] - camino[1][0]
            df2 = camino[2][1] - camino[1][1]
            if dc1 == dc2 and df1 == df2:
                self.col, self.fila = camino[2]  # salto recto
            else:
                self.col, self.fila = camino[1]  # giro: solo 1 paso
        elif len(camino) > 1:
            self.col, self.fila = camino[1]
