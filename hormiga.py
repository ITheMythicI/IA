import pygame

# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
ANCHO, ALTO = 600, 600
FPS = 60
COLOR_FONDO = (180, 120, 60)   # tierra arenosa
TITULO = "Hormiga - Fase 1"

# Paleta — hormiga roja fuego 
COLOR_CUERPO    = (155,  25,  25)   # rojo oscuro principal
COLOR_SOMBRA    = (100,  10,  10)   # rojo muy oscuro para sombras/contorno
COLOR_REFLEJO   = (210,  70,  55)   # rojo claro para brillo quitinoso
COLOR_PATAS     = (120,  18,  18)
COLOR_ANTENAS   = (120,  18,  18)
COLOR_OJO_BG    = ( 20,  10,   5)   # negro para el ojo
COLOR_OJO_IRIS  = (255, 255, 255)   # reflejo blanco del ojo (cartoon)


def dibujar_hormiga(surface: pygame.Surface, cx: int, cy: int, escala: float = 1.0, color_base=(155, 25, 25)):
    """
    Dibuja una hormiga roja fuego (o del color del mutante) estilo cartoon, centrada en (cx, cy).
    Mira hacia la derecha (+X).
    """
    s = escala

    def pt(dx, dy):
        return (int(cx + dx * s), int(cy + dy * s))

    def oval(dx, dy, rx, ry, color, contorno=None, brillo=False):
        """Elipse con contorno oscuro y reflejo quitinoso opcional."""
        if contorno:
            crect = pygame.Rect(
                int(cx + (dx - rx - 1) * s),
                int(cy + (dy - ry - 1) * s),
                int((rx + 1) * 2 * s),
                int((ry + 1) * 2 * s),
            )
            pygame.draw.ellipse(surface, contorno, crect)
        rect = pygame.Rect(
            int(cx + (dx - rx) * s),
            int(cy + (dy - ry) * s),
            int(rx * 2 * s),
            int(ry * 2 * s),
        )
        pygame.draw.ellipse(surface, color, rect)
        if brillo:
            brect = pygame.Rect(
                int(cx + (dx - rx * 0.4) * s),
                int(cy + (dy - ry * 0.65) * s),
                int(rx * 0.5 * s),
                int(ry * 0.32 * s),
            )
            pygame.draw.ellipse(surface, COLOR_REFLEJO, brect)

    gp = max(1, int(2.0 * s))   # grosor pata
    ga = max(1, int(1.5 * s))   # grosor antena

    # 1. PATAS
    patas_arr = [
        ( 8, -3,  14, -17,   6, -24),
        ( 3, -4,   1, -20,  -7, -25),
        (-3, -3,  -9, -17, -17, -22),
    ]
    patas_aba = [
        ( 8,  3,  14,  17,   6,  24),
        ( 3,  4,   1,  20,  -7,  25),
        (-3,  3,  -9,  17, -17,  22),
    ]
    for (ax, ay, kx, ky, tx, ty) in patas_arr + patas_aba:
        pygame.draw.line(surface, COLOR_PATAS, pt(ax, ay), pt(kx, ky), gp)
        pygame.draw.line(surface, COLOR_PATAS, pt(kx, ky), pt(tx, ty), gp)

    # 2. CUERPO (¡Aquí usamos el color_base de la mutación!)
    oval(-19,  0, 17, 14, color_base, contorno=COLOR_SOMBRA, brillo=True)
    oval( -1,  0,  3,  4, COLOR_SOMBRA)
    oval( -1,  0,  3,  3, color_base)
    oval(  6,  0,  8,  7, color_base, contorno=COLOR_SOMBRA, brillo=True)
    oval( 19,  0, 10, 10, color_base, contorno=COLOR_SOMBRA, brillo=True)

    # 3. ANTENAS
    pygame.draw.line(surface, COLOR_ANTENAS, pt(24, -6), pt(32, -17), ga)
    pygame.draw.line(surface, COLOR_ANTENAS, pt(32, -17), pt(43, -14), ga)
    pygame.draw.circle(surface, COLOR_ANTENAS, pt(43, -14), max(2, int(2.5 * s)))
    pygame.draw.line(surface, COLOR_ANTENAS, pt(24,  0), pt(33,  -9), ga)
    pygame.draw.line(surface, COLOR_ANTENAS, pt(33, -9), pt(43,  -5), ga)
    pygame.draw.circle(surface, COLOR_ANTENAS, pt(43, -5), max(2, int(2.5 * s)))

    # 4. OJO
    r_ojo = max(3, int(4.5 * s))
    pygame.draw.circle(surface, COLOR_OJO_BG,   pt(22, -3), r_ojo)
    pygame.draw.circle(surface, COLOR_OJO_IRIS,  pt(20, -5), max(1, int(1.5 * s)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption(TITULO)
    clock = pygame.time.Clock()

    corriendo = True
    while corriendo:
        # --- Eventos ---
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False

        # --- Dibujo ---
        screen.fill(COLOR_FONDO)

        # Hormiga centrada en pantalla, escala 2.5×
        dibujar_hormiga(screen, ANCHO // 2, ALTO // 2, escala=2.5)

        # Etiqueta
        fuente = pygame.font.SysFont("Arial", 18)
        texto  = fuente.render("Presiona ESC para salir", True, (220, 220, 220))
        screen.blit(texto, (10, 10))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
