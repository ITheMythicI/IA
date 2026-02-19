"""
grillo.py — Saltamontes/grillo verde: dibujo estilo cartoon + IA reactiva.

El grillo CONOCE el mapa completo (a diferencia de la hormiga).
Usa A* sobre el mapa real para perseguir a la hormiga.
"""
import pygame
import heapq
from mundo import COLS, FILAS, TIERRA

# ── Paleta de colores (fiel a la imagen de referencia) ────────────────────────
COLOR_CUERPO_G  = ( 88, 158,  22)   # verde principal
COLOR_SOMBRA_G  = ( 48,  88,   8)   # verde oscuro / contorno
COLOR_REFLEJO_G = (148, 208,  58)   # verde claro / brillo quitinoso
COLOR_ALAS_G    = (118, 178,  38)   # alas ligeramente más claras
COLOR_PATAS_G   = ( 58, 105,  14)   # patas verdes oscuras
COLOR_OJO_G     = ( 18,  12,   4)   # ojo marrón oscuro
COLOR_OJO_REFL  = (255, 255, 255)   # reflejo blanco del ojo (cartoon)


# ═══════════════════════════════════════════════════════════════════════════════
# DIBUJO
# ═══════════════════════════════════════════════════════════════════════════════
def dibujar_grillo(surface: pygame.Surface, cx: int, cy: int, escala: float = 1.0):
    """
    Saltamontes verde estilo cartoon centrado en (cx, cy), mirando a la derecha (+X).
    Misma firma que dibujar_hormiga → intercambiable en el bucle de renderizado.

    Anatomía (atrás → adelante):
        Abdomen largo con alas encima
        Pronoto (escudo característico sobre el tórax)
        Tórax (de donde salen las 6 patas)
        Cabeza redonda elevada con ojo grande
        Patas traseras con fémur+tibia (forma de Z, el rasgo más icónico)
        Patas medias y delanteras (pequeñas)
        2 antenas largas hacia adelante-arriba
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
        """TIERRA tiene costo 99 para el grillo — prefiere esperar fuera."""
        c = mundo_real.costo(nc, nf)
        if c == float('inf'):
            return c
        if mundo_real.celda_en(nc, nf) == TIERRA:
            return 99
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

    def paso(self, mundo_real, pos_hormiga: tuple) -> None:
        """Mueve el grillo un paso hacia la hormiga."""
        camino = _astar_real(mundo_real, self.pos, pos_hormiga)
        if len(camino) > 1:
            self.col, self.fila = camino[1]
