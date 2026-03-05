import sys
import pygame

from mundo   import Mundo, dibujar_manzana, COLS, FILAS, TAM, CESPED, CAMINO, TIERRA
from agente  import Agente
from grillo  import Grillo, dibujar_grillo
from hormiga import dibujar_hormiga

FPS            = 60
FRAMES_HORMIGA = 50     # intervalo de pasos de las hormigas
FRAMES_GRILLO  = 30     # grillo más rápido que las hormigas
NUM_HORMIGAS   = 3

ANCHO          = COLS * TAM
ALTO           = FILAS * TAM
ESC_ENTIDAD    = TAM / 92

DELAY_REINICIO = FPS * 3   # 3 segundos antes de reiniciar

COLORES_HORMIGA = [
    (220, 60,  60),   # H1 — rojo
    (255, 175,  0),   # H2 — naranja
    (230, 230,  50),  # H3 — amarillo
]

JUGANDO  = 0
VICTORIA = 1
DERROTA  = 2

def _posicion_separada(mundo: Mundo, tipos: list, ocupadas: list,
                       min_dist: int = 3) -> tuple:
    """Celda aleatoria del tipo indicado que esté a ≥ min_dist de todas las ocupadas."""
    for _ in range(1000):
        pos = mundo.posicion_aleatoria(tipos)
        if all(abs(pos[0] - o[0]) + abs(pos[1] - o[1]) >= min_dist
               for o in ocupadas):
            return pos
    return mundo.posicion_aleatoria(tipos)   # fallback sin restricción


def reiniciar():
    mundo    = Mundo()
    ocupadas = []

    pos_manzana = mundo.posicion_aleatoria([CESPED])
    ocupadas.append(pos_manzana)

    hormigas = []
    for i in range(NUM_HORMIGAS):
        pos = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
        ocupadas.append(pos)
        hormigas.append(Agente(pos[0], pos[1], meta=pos_manzana))

    pos_grillo = _posicion_separada(mundo, [CESPED], ocupadas, min_dist=6)
    grillo     = Grillo(pos_grillo[0], pos_grillo[1])

    return mundo, hormigas, grillo, pos_manzana


def _centro(col: int, fila: int) -> tuple:
    return (col * TAM + TAM // 2, fila * TAM + TAM // 2)


def dibujar_escena(screen, mundo, hormigas, hormigas_llegaron, grillo_obj,
                   pos_manzana, estado, msg_estado,
                   fuente, fuente_grande, fuente_med, fog_surf):
    # 1. Mapa base
    mundo.dibujar(screen)

    # 2. Rutas planificadas (una por hormiga viva, distintos tonos)
    colores_ruta = [(255, 220, 40), (255, 160, 0), (200, 255, 60)]
    for i, ag in enumerate(hormigas):
        if ag is not None and len(ag.camino) > 1:
            ruta_s = pygame.Surface((TAM, TAM))
            ruta_s.set_alpha(55)
            ruta_s.fill(colores_ruta[i])
            for cc, cf in ag.camino[1:]:
                screen.blit(ruta_s, (cc * TAM, cf * TAM))

    # 3. Manzana
    dibujar_manzana(screen, *_centro(*pos_manzana))

    # 4. Hormigas vivas — halo azul si está en escondite (TIERRA)
    escondite_surf = pygame.Surface((TAM, TAM), pygame.SRCALPHA)
    pygame.draw.ellipse(escondite_surf, (80, 160, 255, 90),
                        pygame.Rect(2, 2, TAM - 4, TAM - 4))
    for i, ag in enumerate(hormigas):
        if ag is not None:
            if mundo.celda_en(ag.col, ag.fila) == TIERRA:
                screen.blit(escondite_surf, (ag.col * TAM, ag.fila * TAM))
            dibujar_hormiga(screen, *_centro(ag.col, ag.fila), escala=ESC_ENTIDAD)

    # 5. Grillo
    dibujar_grillo(screen, *_centro(grillo_obj.col, grillo_obj.fila),
                   escala=ESC_ENTIDAD * 1.15)

    # 6. HUD — barra superior
    barra = pygame.Surface((ANCHO, 40))
    barra.set_alpha(210)
    barra.fill((10, 7, 4))
    screen.blit(barra, (0, 0))

    # Iconos por hormiga: círculo color → viva | ✓ verde → llegó
    for i in range(NUM_HORMIGAS):
        cx_ic = 18 + i * 36
        cy_ic = 20
        if hormigas[i] is not None:
            pygame.draw.circle(screen, COLORES_HORMIGA[i], (cx_ic, cy_ic), 10)
        elif hormigas_llegaron[i]:
            pygame.draw.circle(screen, (50, 200, 70), (cx_ic, cy_ic), 10)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 5, cy_ic), (cx_ic - 1, cy_ic + 5), 2)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 1, cy_ic + 5), (cx_ic + 5, cy_ic - 4), 2)
        else:
            # Atrapada — círculo gris con X
            pygame.draw.circle(screen, (70, 50, 50), (cx_ic, cy_ic), 10)
            pygame.draw.line(screen, (200, 60, 60),
                             (cx_ic - 5, cy_ic - 5), (cx_ic + 5, cy_ic + 5), 2)
            pygame.draw.line(screen, (200, 60, 60),
                             (cx_ic + 5, cy_ic - 5), (cx_ic - 5, cy_ic + 5), 2)

    n_llegaron = sum(hormigas_llegaron)
    n_vivas    = sum(1 for a in hormigas if a is not None)
    txt_hud = fuente.render(
        f"Vivas: {n_vivas}   Llegaron: {n_llegaron}/{NUM_HORMIGAS}",
        True, (220, 210, 190))
    screen.blit(txt_hud, (130, 13))

    # Pantalla de resultado final
    if estado != JUGANDO:
        overlay = pygame.Surface((ANCHO, ALTO))
        overlay.set_alpha(160)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))

        color_msg = (255, 230, 60) if estado == VICTORIA else (255, 80, 60)
        txt = fuente_grande.render(msg_estado, True, color_msg)
        screen.blit(txt, (ANCHO // 2 - txt.get_width() // 2,
                          ALTO  // 2 - txt.get_height() // 2 - 24))
        sub = fuente_med.render("Reiniciando con nuevo mapa...", True, (200, 200, 200))
        screen.blit(sub, (ANCHO // 2 - sub.get_width() // 2,
                          ALTO  // 2 + 40))


def main():
    pygame.init()
    screen        = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Hormigas — A* Simulación")
    clock         = pygame.time.Clock()
    fuente        = pygame.font.SysFont("Arial", 15)
    fuente_med    = pygame.font.SysFont("Arial", 22)
    fuente_grande = pygame.font.SysFont("Arial", 42, bold=True)

    fog_surf = pygame.Surface((TAM, TAM))
    fog_surf.set_alpha(130)
    fog_surf.fill((0, 0, 0))

    def _nuevo_estado():
        """Inicializa todas las variables de partida y las devuelve."""
        m, hs, g, pm = reiniciar()
        return m, list(hs), [False] * NUM_HORMIGAS, g, pm

    mundo, hormigas_estado, hormigas_llegaron, grillo_obj, pos_manzana = _nuevo_estado()
    # hormigas_estado[i]  : Agente vivo  |  None (atrapada o llegó)
    # hormigas_llegaron[i]: True si esa hormiga alcanzó la manzana

    estado         = JUGANDO
    msg_estado     = ""
    frame_h        = 0
    frame_g        = 0
    timer_reinicio = 0

    corriendo = True
    while corriendo:
        clock.tick(FPS)

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False

        if estado == JUGANDO:
            frame_h += 1
            frame_g += 1

            # Paso de cada hormiga viva
            if frame_h >= FRAMES_HORMIGA:
                frame_h = 0
                for i, ag in enumerate(hormigas_estado):
                    if ag is None:
                        continue
                    if ag.paso(mundo):
                        hormigas_llegaron[i] = True
                        hormigas_estado[i]   = None

            # Paso del grillo — PREDICCIÓN + SALTO activos
            if frame_g >= FRAMES_GRILLO and estado == JUGANDO:
                frame_g = 0
                vivas = [(ag, i)
                         for i, ag in enumerate(hormigas_estado) if ag is not None]
                if vivas:
                    # Perseguir a la hormiga viva más cercana
                    ag_objetivo, _ = min(
                        vivas,
                        key=lambda x: (abs(x[0].col - grillo_obj.col) +
                                       abs(x[0].fila - grillo_obj.fila))
                    )
                    # Pasar el camino para que el grillo prediga
                    camino_objetivo = ag_objetivo.camino or [ag_objetivo.pos]
                    grillo_obj.paso(mundo, camino_objetivo)

                    # Captura: misma celda, pero TIERRA protege a la hormiga
                    for i, ag in enumerate(hormigas_estado):
                        if ag is not None and grillo_obj.pos == ag.pos:
                            if mundo.celda_en(ag.col, ag.fila) != TIERRA:
                                hormigas_estado[i] = None

            # ¿Terminaron todas las hormigas?
            if all(ag is None for ag in hormigas_estado):
                n = sum(hormigas_llegaron)
                if n > 0:
                    estado     = VICTORIA
                    msg_estado = f"¡{n} de {NUM_HORMIGAS} hormigas llegaron!"
                else:
                    estado     = DERROTA
                    msg_estado = "¡El grillo atrапó a todas!"
                timer_reinicio = DELAY_REINICIO

        else:
            timer_reinicio -= 1
            if timer_reinicio <= 0:
                mundo, hormigas_estado, hormigas_llegaron, grillo_obj, pos_manzana = \
                    _nuevo_estado()
                estado  = JUGANDO
                frame_h = frame_g = 0

        dibujar_escena(screen, mundo, hormigas_estado, hormigas_llegaron,
                       grillo_obj, pos_manzana, estado, msg_estado,
                       fuente, fuente_grande, fuente_med, fog_surf)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
