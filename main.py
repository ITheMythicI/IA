"""
main.py — Bucle principal de la simulación con Ecosistema de Mutaciones y AG.
"""
import sys
import pygame
import random

from mundo import Mundo, dibujar_manzana, COLS, FILAS, TAM, CESPED, CAMINO, HOJAS, PASTO, TRAMPA
from agente import Agente
from hormiga import dibujar_hormiga
from grillo import dibujar_grillo, Grillo

# Importamos los Entrenamientos Genéticos
from entrenamiento import main_entrenamiento
from entrenamiento_grillo import main_entrenamiento_grillo

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTES Y COLORES DE MUTACIÓN
# ═══════════════════════════════════════════════════════════════════════════════
FPS = 60
FRAMES_HORMIGA = 50  # intervalo de pasos normal de las hormigas
FRAMES_GRILLO = 35  # El grillo es físicamente más rápido
NUM_HORMIGAS = 3

ANCHO = COLS * TAM
ALTO = FILAS * TAM
ESC_ENTIDAD = TAM / 92

DELAY_REINICIO = FPS * 3  # 3 segundos antes de reiniciar

COLORES_MUTANTES_H = {
    'normal': (155, 25, 25),
    'rapida': (255, 215, 0),
    'tanque': (120, 120, 130),
    'bala': (30, 30, 30),
    'egoista': (128, 0, 128)
}

COLORES_MUTANTES_G = {
    'normal': (88, 158, 22),
    'rapido': (173, 255, 47),
    'lento': (139, 69, 19),
    'reina': (138, 43, 226),  # Morado Real
    'vision': (200, 255, 255)
}

JUGANDO = 0
VICTORIA = 1


# ═══════════════════════════════════════════════════════════════════════════════
# INICIALIZACIÓN
# ═══════════════════════════════════════════════════════════════════════════════
def _posicion_separada(mundo: Mundo, tipos: list, ocupadas: list, min_dist: int = 3) -> tuple:
    """Busca una posición aleatoria separada de las demás entidades."""
    for _ in range(1000):
        pos = mundo.posicion_aleatoria(tipos)
        if all(abs(pos[0] - o[0]) + abs(pos[1] - o[1]) >= min_dist for o in ocupadas):
            return pos
    return mundo.posicion_aleatoria(tipos)


def reiniciar(cromosoma_ganador=None, genes_grillo=None):
    """Crea un nuevo mapa y asigna mutaciones y genes a las entidades."""
    mundo = Mundo()
    ocupadas = []

    pos_manzana = mundo.posicion_aleatoria([CESPED, HOJAS, PASTO])
    ocupadas.append(pos_manzana)

    hormigas = []
    for i in range(NUM_HORMIGAS):
        pos = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
        ocupadas.append(pos)

        # Tiramos los dados para la mutación de la hormiga (20% prob)
        tipo_mut_h = 'normal'
        if random.random() < 0.80:
            tipo_mut_h = random.choice(['rapida', 'tanque', 'bala', 'egoista'])

        hormigas.append(Agente(pos[0], pos[1], meta=pos_manzana, cromosoma=cromosoma_ganador, mutacion=tipo_mut_h))

    pos_grillo = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=5)

    # Tiramos los dados para la mutación del grillo (20% prob)
    tipo_mut_g = 'normal'
    if random.random() < 0.80:
        tipo_mut_g = random.choice(['rapido', 'lento', 'reina', 'vision'])

    grillo = Grillo(pos_grillo[0], pos_grillo[1], cromosoma=genes_grillo, mutacion=tipo_mut_g)

    return mundo, hormigas, grillo, pos_manzana


# ═══════════════════════════════════════════════════════════════════════════════
# RENDERIZADO
# ═══════════════════════════════════════════════════════════════════════════════
def _centro(col: int, fila: int) -> tuple:
    return (col * TAM + TAM // 2, fila * TAM + TAM // 2)


def dibujar_escena(screen, mundo, hormigas, hormigas_llegaron,
                   pos_manzana, grillo, estado, msg_estado,
                   fuente, fuente_grande, fuente_med, fog_surf):
    mundo.dibujar(screen)

    # 1. Dibujar Rutas
    colores_ruta = [(255, 220, 40), (255, 160, 0), (200, 255, 60)]
    for i, ag in enumerate(hormigas):
        if ag is not None and len(ag.camino) > 1:
            ruta_s = pygame.Surface((TAM, TAM))
            ruta_s.set_alpha(55)
            ruta_s.fill(colores_ruta[i])
            for cc, cf in ag.camino[1:]:
                screen.blit(ruta_s, (cc * TAM, cf * TAM))

    # 2. Dibujar Manzana
    dibujar_manzana(screen, *_centro(*pos_manzana))

    # 3. Dibujar Hormigas con su color mutante
    for i, ag in enumerate(hormigas):
        if ag is not None:
            dibujar_hormiga(screen, *_centro(ag.col, ag.fila), escala=ESC_ENTIDAD,
                            color_base=COLORES_MUTANTES_H[ag.mutacion])

    # 4. Dibujar Grillo con su color mutante y corona si es reina
    if grillo is not None:
        dibujar_grillo(screen, *_centro(grillo.col, grillo.fila), escala=ESC_ENTIDAD,
                       color_base=COLORES_MUTANTES_G[grillo.mutacion], es_reina=(grillo.mutacion == 'reina'))

    # 5. HUD Superior
    barra = pygame.Surface((ANCHO, 40))
    barra.set_alpha(210)
    barra.fill((10, 7, 4))
    screen.blit(barra, (0, 0))

    for i in range(NUM_HORMIGAS):
        cx_ic = 18 + i * 50
        cy_ic = 20
        if hormigas[i] is not None:
            ag = hormigas[i]
            color_ic = COLORES_MUTANTES_H[ag.mutacion]
            if ag.escudo_timer > 0: color_ic = (0, 210, 210)
            pygame.draw.circle(screen, color_ic, (cx_ic, cy_ic), 10)
            if ag.boost_timer > 0:
                pygame.draw.circle(screen, (255, 140, 0), (cx_ic, cy_ic), 10, 2)
            for v in range(ag.vidas - 1):
                pygame.draw.circle(screen, (220, 30, 30), (cx_ic + 12 + v * 10, cy_ic), 4)
        else:
            pygame.draw.circle(screen, (50, 200, 70), (cx_ic, cy_ic), 10)

    # Contadores de estado del grillo
    if grillo is not None:
        if grillo.freeze_timer > 0:
            txt_g = fuente.render(f"❄ {grillo.freeze_timer // FPS + 1}s", True, (100, 200, 255))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 12))
        elif grillo.slow_timer > 0:
            txt_g = fuente.render(f"🐢 {grillo.slow_timer // FPS + 1}s", True, (180, 0, 180))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 12))

    # 6. Pantalla de Fin de Juego
    if estado != JUGANDO:
        overlay = pygame.Surface((ANCHO, ALTO))
        overlay.set_alpha(160)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))

        color_msg = (255, 230, 60)
        txt = fuente_grande.render(msg_estado, True, color_msg)
        screen.blit(txt, (ANCHO // 2 - txt.get_width() // 2, ALTO // 2 - txt.get_height() // 2 - 24))


# ═══════════════════════════════════════════════════════════════════════════════
# BUCLE PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    print("Iniciando simulación. Por favor espera mientras la IA evoluciona...")

    print("\n--- ENTRENANDO HORMIGAS ---")
    mejores_costos = main_entrenamiento()

    print("\n--- ENTRENANDO GRILLO ---")
    mejores_genes_g = main_entrenamiento_grillo()

    print("\n¡Evolución terminada! Abriendo entorno visual...")

    pygame.init()
    screen = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Hormigas — A* Ecosistema Mutante")
    clock = pygame.time.Clock()
    fuente = pygame.font.SysFont("Arial", 15)
    fuente_med = pygame.font.SysFont("Arial", 22)
    fuente_grande = pygame.font.SysFont("Arial", 42, bold=True)

    fog_surf = pygame.Surface((TAM, TAM))
    fog_surf.set_alpha(130)
    fog_surf.fill((0, 0, 0))

    def _nuevo_estado():
        m, hs, gr, pm = reiniciar(cromosoma_ganador=mejores_costos, genes_grillo=mejores_genes_g)
        return m, list(hs), gr, [False] * NUM_HORMIGAS, pm

    mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = _nuevo_estado()

    estado = JUGANDO
    msg_estado = ""
    frame_hs = [0] * NUM_HORMIGAS
    frame_g = 0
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
            # Reducir timers
            for ag in hormigas_estado:
                if ag is not None:
                    if ag.boost_timer > 0: ag.boost_timer -= 1
                    if ag.escudo_timer > 0: ag.escudo_timer -= 1
            if grillo is not None:
                if grillo.freeze_timer > 0: grillo.freeze_timer -= 1
                if grillo.slow_timer > 0: grillo.slow_timer -= 1

            # ── 1. TURNO DE LAS HORMIGAS ──
            for i, ag in enumerate(hormigas_estado):
                if ag is None: continue

                # Ajuste de velocidad por mutación o powerup
                if ag.mutacion == 'bala':
                    intervalo = FRAMES_HORMIGA * 2
                elif ag.boost_timer > 0:
                    intervalo = FRAMES_HORMIGA // 2
                else:
                    intervalo = FRAMES_HORMIGA

                frame_hs[i] += 1
                if frame_hs[i] >= intervalo:
                    frame_hs[i] = 0

                    # CEREBRO TELEDIRIGIDO
                    if ag.mutacion == 'egoista':
                        presas = [otra for j, otra in enumerate(hormigas_estado) if otra is not None and j != i]
                        if presas:
                            cercana = min(presas, key=lambda x: abs(x.col - ag.col) + abs(x.fila - ag.fila))
                            nueva_meta = cercana.pos
                        else:
                            nueva_meta = pos_manzana

                        if ag.meta != nueva_meta:
                            ag.meta = nueva_meta
                            ag._dirty = True

                    elif ag.mutacion == 'bala':
                        nueva_meta = grillo.pos if grillo is not None else pos_manzana
                        if ag.meta != nueva_meta:
                            ag.meta = nueva_meta
                            ag._dirty = True

                    # Movimiento A*
                    if ag.paso(mundo):
                        if ag.pos == pos_manzana:
                            hormigas_llegaron[i] = True
                            hormigas_estado[i] = None

                    # Colisiones Activas de Hormigas
                    if ag is not None:
                        # Asesinato Activo (Bala -> Grillo)
                        if ag.mutacion == 'bala' and grillo is not None and ag.pos == grillo.pos:
                            if grillo.mutacion == 'reina':
                                hormigas_estado[i] = None
                            else:
                                grillo = None
                                estado = VICTORIA
                                msg_estado = "¡La Hormiga Bala asesinó al Grillo!"
                                timer_reinicio = DELAY_REINICIO
                                break

                                # Canibalismo (Egoísta -> Otras Hormigas)
                        elif ag.mutacion == 'egoista':
                            for j, victima in enumerate(hormigas_estado):
                                if i != j and victima is not None and ag.pos == victima.pos:
                                    hormigas_estado[j] = None

                                    # ── 2. TURNO DEL GRILLO ──
            if estado == JUGANDO and grillo is not None and grillo.freeze_timer <= 0:
                intervalo_g = FRAMES_GRILLO * 2 if grillo.slow_timer > 0 else FRAMES_GRILLO
                frame_g += 1
                if frame_g >= intervalo_g:
                    frame_g = 0

                    candidatos = [(ag, i) for i, ag in enumerate(hormigas_estado) if
                                  ag is not None and ag.escudo_timer <= 0]
                    if candidatos:
                        # PRIORIDAD TÁCTICA DE CAZA
                        presas_ideales = [c for c in candidatos if c[0].mutacion not in ('bala', 'egoista')]
                        presas_egoistas = [c for c in candidatos if c[0].mutacion == 'egoista']

                        if presas_ideales:
                            ag_obj, _ = min(presas_ideales,
                                            key=lambda x: abs(x[0].col - grillo.col) + abs(x[0].fila - grillo.fila))
                        elif presas_egoistas:
                            ag_obj, _ = min(presas_egoistas,
                                            key=lambda x: abs(x[0].col - grillo.col) + abs(x[0].fila - grillo.fila))
                        else:
                            ag_obj, _ = min(candidatos,
                                            key=lambda x: abs(x[0].col - grillo.col) + abs(x[0].fila - grillo.fila))

                        grillo.paso(mundo, (ag_obj.col, ag_obj.fila))

                        # Pisar trampas
                        if mundo.consumir_trampa(grillo.col, grillo.fila):
                            if grillo.mutacion != 'reina':
                                grillo.freeze_timer = FPS * 3

                                # Detección de captura de presa
                        for i, ag in enumerate(hormigas_estado):
                            if ag is None or ag.escudo_timer > 0: continue
                            if (ag.col, ag.fila) == (grillo.col, grillo.fila):
                                if ag.mutacion == 'bala':
                                    if grillo.mutacion == 'reina':
                                        hormigas_estado[i] = None
                                    else:
                                        grillo = None
                                        estado = VICTORIA
                                        msg_estado = "¡La Hormiga Bala asesinó al Grillo!"
                                        timer_reinicio = DELAY_REINICIO
                                        break
                                elif ag.vidas > 1:
                                    ag.vidas -= 1
                                    if grillo.mutacion != 'reina':
                                        grillo.freeze_timer = FPS * 3
                                else:
                                    hormigas_estado[i] = None

            # ── 3. FIN DE PARTIDA ──
            if estado == JUGANDO and all(ag is None for ag in hormigas_estado):
                n = sum(hormigas_llegaron)
                comidas = NUM_HORMIGAS - n
                if n > 0:
                    estado = VICTORIA
                    msg_estado = f"¡{n} hormigas llegaron! ({comidas} eliminadas)"
                else:
                    estado = VICTORIA
                    msg_estado = f"Todas las hormigas fueron eliminadas."
                timer_reinicio = DELAY_REINICIO

        else:
            timer_reinicio -= 1
            if timer_reinicio <= 0:
                mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = _nuevo_estado()
                estado = JUGANDO
                frame_hs = [0] * NUM_HORMIGAS
                frame_g = 0

        # ── 4. RENDERIZADO EN PANTALLA ──
        dibujar_escena(screen, mundo, hormigas_estado, hormigas_llegaron, pos_manzana, grillo, estado, msg_estado,
                       fuente, fuente_grande, fuente_med, fog_surf)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()