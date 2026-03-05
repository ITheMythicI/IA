import pygame
import random
from hormiga import dibujar_hormiga

CIELO     = 0   # aire          — infranqueable
CESPED    = 1   # hierba         — costo 1  (objetivo aparece aquí)
TIERRA    = 2   # subsuelo       — costo 3  (difícil de atravesar)
CAMINO    = 3   # camino arena   — costo 1  (ruta favorable)
OBSTACULO = 4   # roca           — infranqueable

COLORES = {
    CIELO:     (128, 198, 232),
    CESPED:    ( 78, 132,  36),
    TIERRA:    (138,  88,  42),
    CAMINO:    (214, 188, 146),
    OBSTACULO: ( 42,  32,  28),
}

# Costos usados por A* en el agente
COSTOS = {
    CIELO:     float('inf'),
    CESPED:    1,
    TIERRA:    3,
    CAMINO:    1,
    OBSTACULO: float('inf'),
}

COLS  = 20
FILAS = 15
TAM   = 40          # píxeles por celda
ANCHO = COLS * TAM  # 800 px
ALTO  = FILAS * TAM # 600 px



def _tallar_camino(grid: list, c: int, f: int, visitados: set):
    visitados.add((c, f))
    grid[f][c] = CAMINO

    direcciones = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    random.shuffle(direcciones)
    for dc, df in direcciones:
        nc, nf = c + dc * 2, f + df * 2          # saltar de 2 en 2 celdas
        if (5 <= nf <= 14) and (1 <= nc <= 18) and (nc, nf) not in visitados:
            # Tallar la celda intermedia también
            grid[f + df][c + dc] = CAMINO
            _tallar_camino(grid, nc, nf, visitados)


def generar_mapa() -> list:
    
    grid = []
    for f in range(FILAS):
        if f < 4:
            grid.append([CIELO] * COLS)
        elif f == 4:
            grid.append([CESPED] * COLS)
        else:
            grid.append([TIERRA] * COLS)

    visitados: set = set()
    semillas = [
        (random.randrange(1, 18, 2), 5),
        (random.randrange(1, 18, 2), 5),
        (random.randrange(1, 18, 2), 7),
    ]
    for sc, sf in semillas:
        if (sc, sf) not in visitados:
            _tallar_camino(grid, sc, sf, visitados)

    for _ in range(4):
        f_rand = random.randint(5, 13)
        for c_rand in range(1, 19):
            if grid[f_rand][c_rand] == CAMINO and grid[f_rand + 1][c_rand] == TIERRA:
                grid[f_rand + 1][c_rand] = CAMINO

    n_obstaculos = random.randint(22, 32)
    intentos = 0
    colocados = 0
    while colocados < n_obstaculos and intentos < 1000:
        intentos += 1
        c_o = random.randint(1, COLS - 2)
        f_o = random.randint(5, FILAS - 2)
        if grid[f_o][c_o] == TIERRA:
            # No bloquear completamente: verificar que los vecinos CAMINO
            # no queden aislados
            grid[f_o][c_o] = OBSTACULO
            colocados += 1

    return grid


class Mundo:
    def __init__(self):
        # Mapa generado proceduralmente (distinto en cada ejecución)
        self.grid = generar_mapa()

        # Textura pre-generada: manchas oscuras en celdas de TIERRA
        self._manchas: dict = {}
        for f in range(FILAS):
            for c in range(COLS):
                if self.grid[f][c] == TIERRA:
                    self._manchas[(c, f)] = [
                        (random.randint(5, TAM - 5),
                         random.randint(5, TAM - 5),
                         random.randint(3, 7))
                        for _ in range(random.randint(1, 3))
                    ]

    def celda_en(self, col: int, fila: int) -> int:
        if 0 <= col < COLS and 0 <= fila < FILAS:
            return self.grid[fila][col]
        return OBSTACULO

    def es_transitable(self, col: int, fila: int) -> bool:
        return self.celda_en(col, fila) not in (OBSTACULO, CIELO)

    def costo(self, col: int, fila: int) -> float:
        return COSTOS[self.celda_en(col, fila)]

    def vecinos(self, col: int, fila: int) -> list:
        return [
            (col + dc, fila + df)
            for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0))
            if self.es_transitable(col + dc, fila + df)
        ]

    def posicion_aleatoria(self, tipos: list) -> tuple:
        opciones = [
            (c, f)
            for f in range(FILAS)
            for c in range(COLS)
            if self.grid[f][c] in tipos
        ]
        return random.choice(opciones)

    def dibujar(self, surface: pygame.Surface):
        for f in range(FILAS):
            for c in range(COLS):
                self._dibujar_celda(surface, c, f)

    def _dibujar_celda(self, surface: pygame.Surface, c: int, f: int):
        tipo   = self.grid[f][c]
        x, y   = c * TAM, f * TAM
        rect   = pygame.Rect(x, y, TAM, TAM)

        pygame.draw.rect(surface, COLORES[tipo], rect)

        if tipo == TIERRA:
            for ox, oy, r in self._manchas.get((c, f), []):
                pygame.draw.circle(surface, (112, 70, 28), (x + ox, y + oy), r)

        elif tipo == CESPED:
            pygame.draw.rect(surface, (55, 102, 22),
                             pygame.Rect(x, y + TAM - 9, TAM, 9))

        elif tipo == CAMINO:
            pygame.draw.rect(surface, (188, 162, 120), rect, 1)

        elif tipo == OBSTACULO:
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


def dibujar_manzana(surface: pygame.Surface, cx: int, cy: int, r: int = 12):
    """Manzana roja centrada en (cx, cy) con tallo y hoja."""
    pygame.draw.circle(surface, (192, 26, 26), (cx, cy), r)
    pygame.draw.circle(surface, (232, 88, 65),
                       (cx - r // 3, cy - r // 3), max(2, r // 4))
    pygame.draw.line(surface, (78, 46, 16), (cx, cy - r), (cx + 3, cy - r - 7), 2)
    pygame.draw.ellipse(surface, (72, 150, 32),
                        pygame.Rect(cx + 2, cy - r - 8, 9, 5))


def main():
    pygame.init()
    screen = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Previsualización del mapa — R para regenerar")
    clock  = pygame.time.Clock()
    fuente = pygame.font.SysFont("Arial", 15)

    ESC = TAM / 92   # escala entidades en celda

    def nuevo():
        m = Mundo()
        opciones_camino  = [(c, f) for f in range(FILAS) for c in range(COLS)
                            if m.grid[f][c] == CAMINO]
        opciones_cesped  = [(c, f) for f in range(FILAS) for c in range(COLS)
                            if m.grid[f][c] == CESPED]
        random.shuffle(opciones_camino)
        random.shuffle(opciones_cesped)
        hormigas = opciones_camino[:3]
        manzana  = opciones_cesped[0]
        return m, hormigas, manzana

    mundo, pos_hormigas, pos_manzana = nuevo()

    corriendo = True
    while corriendo:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    corriendo = False
                if evento.key == pygame.K_r:
                    mundo, pos_hormigas, pos_manzana = nuevo()

        mundo.dibujar(screen)

        mx = pos_manzana[0] * TAM + TAM // 2
        my = pos_manzana[1] * TAM + TAM // 2
        dibujar_manzana(screen, mx, my)

        for hc, hf in pos_hormigas:
            dibujar_hormiga(screen, hc * TAM + TAM // 2, hf * TAM + TAM // 2, escala=ESC)

        leyenda_bg = pygame.Surface((162, 102))
        leyenda_bg.set_alpha(190)
        leyenda_bg.fill((12, 10, 8))
        screen.blit(leyenda_bg, (5, 5))

        entradas = [
            (COLORES[CESPED],    "Césped"),
            (COLORES[CAMINO],    "Camino"),
            (COLORES[TIERRA],    "Tierra"),
            (COLORES[OBSTACULO], "Obstáculo"),
        ]
        for i, (color, label) in enumerate(entradas):
            pygame.draw.rect(screen, color, pygame.Rect(9, 9 + i * 23, 13, 13))
            screen.blit(fuente.render(label, True, (230, 230, 230)),
                        (26, 7 + i * 23))

        hint = fuente.render("R reposicionar  |  ESC salir", True, (215, 215, 215))
        screen.blit(hint, (ANCHO - hint.get_width() - 6, 6))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
