"""
main.py — Bucle principal de la simulación.

    3 Hormigas (A* con mapa desconocido)

Reglas:
    - Hay 3 hormigas. Cuando todas llegan a la manzana → VICTORIA y reinicio.
    - El mapa se regenera en cada reinicio (distinto cada vez).

Controles de desarrollo: ESC cierra la ventana.
"""
import sys
import pygame

from mundo   import Mundo, dibujar_manzana, COLS, FILAS, TAM, CESPED, CAMINO, HOJAS, PASTO, TRAMPA
from agente  import Agente
from hormiga import dibujar_hormiga
from grillo  import dibujar_grillo, Grillo
from genetico import ADN, evolucionar, calcular_fitness, resumen_poblacion

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTES
# ═══════════════════════════════════════════════════════════════════════════════
FPS            = 60
FRAMES_HORMIGA = 50     # intervalo de pasos de las hormigas
FRAMES_GRILLO  = 60     # intervalo de pasos del grillo 
NUM_HORMIGAS   = 3

ANCHO          = COLS * TAM
ALTO           = FILAS * TAM
ESC_ENTIDAD    = TAM / 92

DELAY_REINICIO = FPS * 3   # 3 segundos antes de reiniciar

# Colores identificadores de cada hormiga (para HUD)
COLORES_HORMIGA = [
    (220, 60,  60),   # H1 — rojo
    (255, 175,  0),   # H2 — naranja
    (230, 230,  50),  # H3 — amarillo
]

JUGANDO  = 0
VICTORIA = 1


# ═══════════════════════════════════════════════════════════════════════════════
# INICIALIZACIÓN
# ═══════════════════════════════════════════════════════════════════════════════
def _posicion_separada(mundo: Mundo, tipos: list, ocupadas: list,
                       min_dist: int = 3) -> tuple:
    """Celda aleatoria del tipo indicado que esté a ≥ min_dist de todas las ocupadas."""
    for _ in range(1000):
        pos = mundo.posicion_aleatoria(tipos)
        if all(abs(pos[0] - o[0]) + abs(pos[1] - o[1]) >= min_dist
               for o in ocupadas):
            return pos
    return mundo.posicion_aleatoria(tipos)   # fallback sin restricción


def reiniciar(adns: list = None):
    """
    Genera un nuevo mundo y coloca:
        - 3 hormigas con sus ADN genéticos
        - 1 grillo en celda CAMINO
        - 1 manzana en CESPED
    Si adns es None se generan ADN aleatorios.
    Retorna (mundo, hormigas, grillo, pos_manzana).
    """
    mundo    = Mundo()
    ocupadas = []

    pos_manzana = mundo.posicion_aleatoria([CESPED, HOJAS, PASTO])
    ocupadas.append(pos_manzana)

    hormigas = []
    for i in range(NUM_HORMIGAS):
        pos = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
        ocupadas.append(pos)
        adn_i = adns[i] if (adns and i < len(adns)) else ADN()
        hormigas.append(Agente(pos[0], pos[1], meta=pos_manzana, adn=adn_i))

    # Crear grillo en posición separada
    pos_grillo = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=5)
    grillo = Grillo(pos_grillo[0], pos_grillo[1])

    return mundo, hormigas, grillo, pos_manzana


# ═══════════════════════════════════════════════════════════════════════════════
# RENDERIZADO
# ═══════════════════════════════════════════════════════════════════════════════
def _centro(col: int, fila: int) -> tuple:
    return (col * TAM + TAM // 2, fila * TAM + TAM // 2)


def dibujar_escena(screen, mundo, hormigas, hormigas_llegaron,
                   pos_manzana, grillo, estado, msg_estado,
                   fuente, fuente_grande, fuente_med, fog_surf,
                   num_generacion: int = 1, fitnesses: list = None):
    """
    hormigas         : list[Agente|None]  — None = ya llegó o fue comida
    hormigas_llegaron: list[bool]         — True si esa hormiga llegó a la manzana
    grillo           : Grillo|None        — None si fue eliminado
    num_generacion   : número de generación actual
    fitnesses        : lista de fitness por hormiga (para HUD)
    """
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

    # 4. Hormigas vivas — color y escala genéticos
    for i, ag in enumerate(hormigas):
        if ag is not None:
            escala_ag = ESC_ENTIDAD * ag.escala_visual
            dibujar_hormiga(screen, *_centro(ag.col, ag.fila),
                            escala=escala_ag,
                            color_cuerpo=ag.color_cuerpo)
            # Corona para Reina (gen b dominante)
            if ag.adn.es_reina:
                cx_q, cy_q = _centro(ag.col, ag.fila)
                txt_q = fuente.render("👑", True, (255, 215, 0))
                screen.blit(txt_q, (cx_q - txt_q.get_width() // 2,
                                    cy_q - int(TAM * 0.55)))

    # 4b. Grillo
    if grillo is not None:
        dibujar_grillo(screen, *_centro(grillo.col, grillo.fila), escala=ESC_ENTIDAD)

    # 5. HUD — barra superior
    barra = pygame.Surface((ANCHO, 56))
    barra.set_alpha(210)
    barra.fill((10, 7, 4))
    screen.blit(barra, (0, 0))

    # Generación
    txt_gen = fuente.render(f"Gen · {num_generacion}", True, (255, 215, 0))
    screen.blit(txt_gen, (ANCHO - txt_gen.get_width() - 8, 2))

    # Iconos por hormiga: círculo color genético → viva | ✓ verde → llegó
    for i in range(NUM_HORMIGAS):
        cx_ic = 18 + i * 95
        cy_ic = 14
        _fit  = fitnesses[i] if fitnesses else 0.0
        if hormigas[i] is not None:
            ag = hormigas[i]
            # Círculo con el color genético del gen a
            color_ic = (0, 210, 210) if ag.escudo_timer > 0 else ag.color_cuerpo
            pygame.draw.circle(screen, color_ic, (cx_ic, cy_ic), 10)
            # Rayo si boost activo
            if ag.boost_timer > 0:
                txt_boost = fuente.render("⚡", True, (255, 180, 0))
                screen.blit(txt_boost, (cx_ic + 8, cy_ic - 10))
            # Corona si es Reina
            if ag.adn.es_reina:
                pygame.draw.circle(screen, (255, 215, 0), (cx_ic, cy_ic), 10, 2)
            # Vidas extra
            for v in range(ag.vidas - 1):
                pygame.draw.circle(screen, (220, 30, 30),
                                   (cx_ic + 12 + v * 10, cy_ic), 4)
            # Info genética pequeña
            txt_adn = fuente.render(
                f"a{ag.adn.a:.0f}b{ag.adn.b:.0f}c{ag.adn.c:.0f}d{ag.adn.d:.0f} f{_fit:.2f}",
                True, (200, 200, 160))
            screen.blit(txt_adn, (cx_ic - 9, cy_ic + 13))
        else:
            pygame.draw.circle(screen, (50, 200, 70), (cx_ic, cy_ic), 10)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 5, cy_ic), (cx_ic - 1, cy_ic + 5), 2)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 1, cy_ic + 5), (cx_ic + 5, cy_ic - 4), 2)
            txt_adn = fuente.render(f"fit={_fit:.2f}", True, (150, 200, 150))
            screen.blit(txt_adn, (cx_ic - 9, cy_ic + 13))

    # Estado del grillo (congelado / lento) — junto al contador de generación
    if grillo is not None:
        if grillo.freeze_timer > 0:
            txt_g = fuente.render(f"❄ {grillo.freeze_timer // FPS + 1}s", True, (100, 200, 255))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 20))
        elif grillo.slow_timer > 0:
            txt_g = fuente.render(f"🐢 {grillo.slow_timer // FPS + 1}s", True, (180, 0, 180))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 20))

    n_llegaron = sum(hormigas_llegaron)
    n_vivas    = sum(1 for a in hormigas if a is not None)
    txt_hud = fuente.render(
        f"Vivas: {n_vivas}   Llegaron: {n_llegaron}/{NUM_HORMIGAS}",
        True, (220, 210, 190))
    screen.blit(txt_hud, (310, 2))

    # 7. Pantalla de resultado final
    if estado != JUGANDO:
        overlay = pygame.Surface((ANCHO, ALTO))
        overlay.set_alpha(160)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))

        color_msg = (255, 230, 60)
        txt = fuente_grande.render(msg_estado, True, color_msg)
        screen.blit(txt, (ANCHO // 2 - txt.get_width() // 2,
                          ALTO  // 2 - txt.get_height() // 2 - 24))
        sub = fuente_med.render("Reiniciando con nuevo mapa...", True, (200, 200, 200))
        screen.blit(sub, (ANCHO // 2 - sub.get_width() // 2,
                          ALTO  // 2 + 40))


# ═══════════════════════════════════════════════════════════════════════════════
# BUCLE PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    pygame.init()
    screen        = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Hormigas — Algoritmo Genético + A*")
    clock         = pygame.time.Clock()
    fuente        = pygame.font.SysFont("Arial", 13)
    fuente_med    = pygame.font.SysFont("Arial", 22)
    fuente_grande = pygame.font.SysFont("Arial", 42, bold=True)

    fog_surf = pygame.Surface((TAM, TAM))
    fog_surf.set_alpha(130)
    fog_surf.fill((0, 0, 0))

    # ── Estado genético ──────────────────────────────────────────────────────
    adns_actuales  = [ADN() for _ in range(NUM_HORMIGAS)]  # generación 0 aleatoria
    bonos_ronda    = [10.0] * NUM_HORMIGAS                 # bono por defecto = sobrevivió
    fitnesses_ronda= [0.0]  * NUM_HORMIGAS                 # fitness mostrado en HUD
    num_generacion : int   = 1

    def _nuevo_estado(adns):
        """Inicializa todas las variables de partida usando los ADN dados."""
        m, hs, gr, pm = reiniciar(adns)
        return m, list(hs), gr, [False] * NUM_HORMIGAS, pm

    mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = \
        _nuevo_estado(adns_actuales)
    adns_ronda_actual = adns_actuales[:]   # copia antes de que comiencen

    estado         = JUGANDO
    msg_estado     = ""
    frame_hs       = [0] * NUM_HORMIGAS
    frame_g        = 0
    timer_reinicio = 0

    corriendo = True
    while corriendo:
        clock.tick(FPS)

        # ── Eventos ──────────────────────────────────────────────────────────
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False

        # ── Lógica ───────────────────────────────────────────────────────────
        if estado == JUGANDO:
            # Timers de powerup y efectos de grillo
            for ag in hormigas_estado:
                if ag is not None:
                    if ag.boost_timer  > 0: ag.boost_timer  -= 1
                    if ag.escudo_timer > 0: ag.escudo_timer -= 1
            if grillo is not None:
                if grillo.freeze_timer > 0: grillo.freeze_timer -= 1
                if grillo.slow_timer   > 0: grillo.slow_timer   -= 1

            # Paso de cada hormiga viva
            # Velocidad genética: gen a reduce el intervalo de frames
            # a=0 → 50 frames/paso   a=10 → 17 frames/paso (3× más rápida)
            for i, ag in enumerate(hormigas_estado):
                if ag is None:
                    continue
                intervalo_base = max(17, int(FRAMES_HORMIGA - ag.adn.a * 3.3))
                intervalo = intervalo_base // 2 if ag.boost_timer > 0 else intervalo_base

                frame_hs[i] += 1
                if frame_hs[i] >= intervalo:
                    frame_hs[i] = 0
                    if ag.paso(mundo):
                        hormigas_llegaron[i] = True
                        bonos_ronda[i] = 30.0   # llegó a la manzana
                        hormigas_estado[i] = None

            # Paso del grillo
            if grillo is not None and grillo.freeze_timer <= 0:
                intervalo_g = FRAMES_GRILLO * 2 if grillo.slow_timer > 0 else FRAMES_GRILLO
                frame_g += 1
                if frame_g >= intervalo_g:
                    frame_g = 0
                    candidatos = [(ag, i) for i, ag in enumerate(hormigas_estado)
                                  if ag is not None and ag.escudo_timer <= 0]
                    if candidatos:
                        ag_obj, _ = min(candidatos,
                            key=lambda x: abs(x[0].col - grillo.col) +
                                          abs(x[0].fila - grillo.fila))
                        grillo.paso(mundo, (ag_obj.col, ag_obj.fila))

                        # ¿El grillo pisó trampa?
                        if mundo.consumir_trampa(grillo.col, grillo.fila):
                            grillo.freeze_timer = FPS * 3

                        # Detección de captura
                        for i, ag in enumerate(hormigas_estado):
                            if ag is None or ag.escudo_timer > 0:
                                continue
                            if (ag.col, ag.fila) == (grillo.col, grillo.fila):
                                if ag.vidas > 1:
                                    # Vida extra acumulada
                                    ag.vidas -= 1
                                    grillo.freeze_timer = FPS * 3
                                elif ag.intentar_sobrevivir_grillo():
                                    # Gen d: resistencia genética
                                    grillo.freeze_timer = FPS * 2  # pequeña penalización al grillo
                                else:
                                    ag.fue_comida = True
                                    bonos_ronda[i] = 0.0   # comida por el grillo
                                    hormigas_estado[i] = None

            # ── ¿Terminó la ronda? ────────────────────────────────────────
            if all(ag is None for ag in hormigas_estado):
                n      = sum(hormigas_llegaron)
                comidas= NUM_HORMIGAS - n

                # Fitness de la generación que acaba de terminar
                fitnesses_ronda = [calcular_fitness(a, b)
                                   for a, b in zip(adns_ronda_actual, bonos_ronda)]

                if n > 0:
                    estado     = VICTORIA
                    msg_estado = (f"Gen {num_generacion} · "
                                  f"¡{n}/{NUM_HORMIGAS} llegaron! ({comidas} comidas)")
                else:
                    estado     = VICTORIA
                    msg_estado = f"Gen {num_generacion} · El grillo se comió todas"
                timer_reinicio = DELAY_REINICIO

        else:
            timer_reinicio -= 1
            if timer_reinicio <= 0:
                # ── Evolución genética ────────────────────────────────────
                adns_actuales = evolucionar(adns_ronda_actual, bonos_ronda)
                num_generacion += 1
                bonos_ronda    = [10.0] * NUM_HORMIGAS   # reset: bono base = sobrevivió
                fitnesses_ronda = [calcular_fitness(a, b)
                                   for a, b in zip(adns_actuales, bonos_ronda)]

                mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = \
                    _nuevo_estado(adns_actuales)
                adns_ronda_actual = adns_actuales[:]   # guardar copia
                estado  = JUGANDO
                frame_hs = [0] * NUM_HORMIGAS
                frame_g  = 0

        # ── Dibujo ───────────────────────────────────────────────────────────
        dibujar_escena(screen, mundo, hormigas_estado, hormigas_llegaron,
                       pos_manzana, grillo, estado, msg_estado,
                       fuente, fuente_grande, fuente_med, fog_surf,
                       num_generacion=num_generacion,
                       fitnesses=fitnesses_ronda)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
