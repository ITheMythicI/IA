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
from entrenamiento import main_entrenamiento
from entrenamiento_grillo import main_entrenamiento_grillo  # <-- NUEVO

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTES
# ═══════════════════════════════════════════════════════════════════════════════
FPS            = 60
FRAMES_HORMIGA = 50     # intervalo de pasos de las hormigas
FRAMES_GRILLO  = 35     # intervalo de pasos del grillo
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


# NUEVO: Agregamos genes_grillo=None
def reiniciar(cromosoma_ganador=None, genes_grillo=None):
    mundo    = Mundo()
    ocupadas = []

    pos_manzana = mundo.posicion_aleatoria([CESPED, HOJAS, PASTO])
    ocupadas.append(pos_manzana)

    hormigas = []
    for i in range(NUM_HORMIGAS):
        pos = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
        ocupadas.append(pos)
        hormigas.append(Agente(pos[0], pos[1], meta=pos_manzana, cromosoma=cromosoma_ganador))

    pos_grillo = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=5)
    # NUEVO: Le pasamos su cromosoma evolucionado al grillo
    grillo = Grillo(pos_grillo[0], pos_grillo[1], cromosoma=genes_grillo)

    return mundo, hormigas, grillo, pos_manzana


# ═══════════════════════════════════════════════════════════════════════════════
# RENDERIZADO
# ═══════════════════════════════════════════════════════════════════════════════
def _centro(col: int, fila: int) -> tuple:
    return (col * TAM + TAM // 2, fila * TAM + TAM // 2)


def dibujar_escena(screen, mundo, hormigas, hormigas_llegaron,
                   pos_manzana, grillo, estado, msg_estado,
                   fuente, fuente_grande, fuente_med, fog_surf):
    """
    hormigas        : list[Agente|None]  — None = ya llegó o fue comida
    hormigas_llegaron: list[bool]        — True si esa hormiga llegó a la manzana
    grillo          : Grillo|None        — None si fue eliminado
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

    # 4. Hormigas vivas
    for i, ag in enumerate(hormigas):
        if ag is not None:
            dibujar_hormiga(screen, *_centro(ag.col, ag.fila), escala=ESC_ENTIDAD)

    # 4b. Grillo
    if grillo is not None:
        dibujar_grillo(screen, *_centro(grillo.col, grillo.fila), escala=ESC_ENTIDAD)

    # 5. HUD — barra superior
    barra = pygame.Surface((ANCHO, 40))
    barra.set_alpha(210)
    barra.fill((10, 7, 4))
    screen.blit(barra, (0, 0))

    # Iconos por hormiga: círculo color → viva | ✓ verde → llegó
    for i in range(NUM_HORMIGAS):
        cx_ic = 18 + i * 50
        cy_ic = 20
        if hormigas[i] is not None:
            ag = hormigas[i]
            # Círculo base
            color_ic = (0, 210, 210) if ag.escudo_timer > 0 else COLORES_HORMIGA[i]
            pygame.draw.circle(screen, color_ic, (cx_ic, cy_ic), 10)
            # Rayo naranja si boost de velocidad activo
            if ag.boost_timer > 0:
                pygame.draw.circle(screen, (255, 140, 0), (cx_ic, cy_ic), 10, 2)
                txt_boost = fuente.render("⚡", True, (255, 180, 0))
                screen.blit(txt_boost, (cx_ic + 8, cy_ic - 10))
            # Corazones extra (vidas adicionales)
            for v in range(ag.vidas - 1):
                pygame.draw.circle(screen, (220, 30, 30),
                                   (cx_ic + 12 + v * 10, cy_ic), 4)
        else:
            pygame.draw.circle(screen, (50, 200, 70), (cx_ic, cy_ic), 10)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 5, cy_ic), (cx_ic - 1, cy_ic + 5), 2)
            pygame.draw.line(screen, (255, 255, 255),
                             (cx_ic - 1, cy_ic + 5), (cx_ic + 5, cy_ic - 4), 2)

    # Estado del grillo (congelado / lento)
    if grillo is not None:
        if grillo.freeze_timer > 0:
            txt_g = fuente.render(f"❄ {grillo.freeze_timer // FPS + 1}s", True, (100, 200, 255))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 12))
        elif grillo.slow_timer > 0:
            txt_g = fuente.render(f"🐢 {grillo.slow_timer // FPS + 1}s", True, (180, 0, 180))
            screen.blit(txt_g, (ANCHO - txt_g.get_width() - 8, 12))

    n_llegaron = sum(hormigas_llegaron)
    n_vivas    = sum(1 for a in hormigas if a is not None)
    txt_hud = fuente.render(
        f"Vivas: {n_vivas}   Llegaron: {n_llegaron}/{NUM_HORMIGAS}",
        True, (220, 210, 190))
    screen.blit(txt_hud, (130, 13))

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


# BUCLE PRINCIPAL
def main():
    print("Iniciando simulación. Por favor espera mientras la IA evoluciona...")

    print("\n--- ENTRENANDO HORMIGAS ---")
    mejores_costos = main_entrenamiento()

    print("\n--- ENTRENANDO GRILLO ---")
    mejores_genes_g = main_entrenamiento_grillo()

    print("\n¡Evolución terminada! Abriendo entorno visual...")

    pygame.init()
    screen = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Hormigas — A* Simulación")
    clock = pygame.time.Clock()
    fuente = pygame.font.SysFont("Arial", 15)
    fuente_med = pygame.font.SysFont("Arial", 22)
    fuente_grande = pygame.font.SysFont("Arial", 42, bold=True)

    fog_surf = pygame.Surface((TAM, TAM))
    fog_surf.set_alpha(130)
    fog_surf.fill((0, 0, 0))

    def _nuevo_estado():
        # NUEVO: Le pasamos ambos cromosomas a reiniciar
        m, hs, gr, pm = reiniciar(cromosoma_ganador=mejores_costos, genes_grillo=mejores_genes_g)
        return m, list(hs), gr, [False] * NUM_HORMIGAS, pm

    mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = _nuevo_estado()
    # hormigas_estado[i]  : Agente vivo  |  None (llegó o fue comido)
    # hormigas_llegaron[i]: True si esa hormiga alcanzó la manzana
    # grillo              : Grillo vivo  |  None (eliminado)

    estado         = JUGANDO
    msg_estado     = ""
    frame_hs = [0] * NUM_HORMIGAS 
    frame_g        = 0
    timer_reinicio = 0

    corriendo = True
    while corriendo:
        clock.tick(FPS)

        #  Eventos 
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False

        #  Lógica 
        if estado == JUGANDO:
            # Decrementar timers de powerup por frame
            for ag in hormigas_estado:
                if ag is not None:
                    if ag.boost_timer   > 0: ag.boost_timer   -= 1
                    if ag.escudo_timer  > 0: ag.escudo_timer  -= 1
            if grillo is not None:
                if grillo.freeze_timer > 0: grillo.freeze_timer -= 1
                if grillo.slow_timer   > 0: grillo.slow_timer   -= 1

            # Paso de cada hormiga viva
            for i, ag in enumerate(hormigas_estado):
                if ag is None:
                    continue

                # intervalo: normal 50, con boost 25 (mitad del tiempo)
                intervalo = FRAMES_HORMIGA // 2 if ag.boost_timer > 0 else FRAMES_HORMIGA

                frame_hs[i] += 1
                if frame_hs[i] >= intervalo:
                    frame_hs[i] = 0
                    if ag.paso(mundo):
                        hormigas_llegaron[i] = True
                        hormigas_estado[i] = None

            # Paso del grillo
            if grillo is not None and grillo.freeze_timer <= 0:
                intervalo_g = FRAMES_GRILLO * 2 if grillo.slow_timer > 0 else FRAMES_GRILLO
                frame_g += 1
                if frame_g >= intervalo_g:
                    frame_g = 0
                    # Solo puede atacar hormigas sin escudo
                    candidatos = [(ag, i) for i, ag in enumerate(hormigas_estado)
                                  if ag is not None and ag.escudo_timer <= 0]
                    if candidatos:
                        ag_obj, _ = min(candidatos,
                            key=lambda x: abs(x[0].col - grillo.col) +
                                          abs(x[0].fila - grillo.fila))
                        grillo.paso(mundo, (ag_obj.col, ag_obj.fila))

                        # ¿El grillo pisó una trampa?
                        if mundo.consumir_trampa(grillo.col, grillo.fila):
                            grillo.freeze_timer = FPS * 3   # congelado 3 s

                        # Detección de captura
                        for i, ag in enumerate(hormigas_estado):
                            if ag is None or ag.escudo_timer > 0:
                                continue
                            if (ag.col, ag.fila) == (grillo.col, grillo.fila):
                                if ag.vidas > 1:
                                    ag.vidas -= 1
                                    grillo.freeze_timer = FPS * 3  # grillo se congela 3 s
                                else:
                                    hormigas_estado[i] = None

            # Todas las hormigas llegaron O fueron comidas?
            if all(ag is None for ag in hormigas_estado):
                n = sum(hormigas_llegaron)
                comidas = NUM_HORMIGAS - n
                if n > 0:
                    estado     = VICTORIA
                    msg_estado = f"¡{n} de {NUM_HORMIGAS} hormigas llegaron! ({comidas} comidas)"
                else:
                    estado     = VICTORIA
                    msg_estado = f"El grillo se comió todas las hormigas"
                timer_reinicio = DELAY_REINICIO

        else:
            timer_reinicio -= 1
            if timer_reinicio <= 0:
                mundo, hormigas_estado, grillo, hormigas_llegaron, pos_manzana = \
                    _nuevo_estado()
                estado  = JUGANDO
                frame_h = 0
                frame_g = 0

        # ── Dibujo ───────────────────────────────────────────────────────────
        dibujar_escena(screen, mundo, hormigas_estado, hormigas_llegaron,
                       pos_manzana, grillo, estado, msg_estado,
                       fuente, fuente_grande, fuente_med, fog_surf)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
