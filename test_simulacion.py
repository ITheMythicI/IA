import unittest
from agente import astar, Agente
from mundo import CAMINO, OBSTACULO, Mundo, PODER
from grillo import Grillo
from entrenamiento_grillo import mutacion, generar_cromosoma_grillo


class TestAlgoritmos(unittest.TestCase):
    """Pruebas de Caja Blanca / Algoritmos (Verificamos la matemática interna)"""

    def test_astar_ruta_optima(self):
        print("\n" + "=" * 50)
        print("CAJA BLANCA Prueba de Algoritmo A*")
        print("Escenario: Mapa 3x3 con un obstáculo en el centro.")
        print("Objetivo: Ir de (0,0) a (2,2) evadiendo el obstáculo.")

        # 1. Preparación
        mapa_prueba = [
            [CAMINO, CAMINO, OBSTACULO],
            [OBSTACULO, CAMINO, OBSTACULO],
            [CAMINO, CAMINO, CAMINO]
        ]
        inicio = (0, 0)
        meta = (2, 2)
        costos = {CAMINO: 1.0}

        # Ajuste temporal para el mapa pequeño
        import agente
        agente.COLS = 3
        agente.FILAS = 3

        # 2. Acción
        ruta = astar(mapa_prueba, inicio, meta, costos)

        # 3. Verificación
        ruta_esperada = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)]
        print(f"Ruta calculada por IA: {ruta}")
        print(f"Ruta matemática esperada: {ruta_esperada}")

        self.assertEqual(ruta, ruta_esperada, "El algoritmo A* no encontró la ruta óptima esperada.")
        print("Resultado: El algoritmo A* se ejecuto correctamente")


class TestCajaNegra(unittest.TestCase):
    """Pruebas de Caja Negra (Comprobamos Comportamientos y Reglas del Ecosistema)"""

    def test_consumo_powerup_vida(self):
        print("\n" + "=" * 50)
        print("CAJA NEGRA Prueba de Consumo de PowerUp")
        print("Escenario: Hormiga pisa una casilla con un corazón (PODER).")

        # 1. Preparación
        mundo = Mundo()
        mundo.powerups[(5, 5)] = CAMINO
        mundo.grid[5][5] = PODER

        hormiga = Agente(5, 5, meta=(0, 0), mutacion='normal')
        vidas_iniciales = hormiga.vidas
        print(f"Vidas iniciales: {vidas_iniciales}")

        # 2. Acción
        tipo_consumido = mundo.consumir_powerup(hormiga.col, hormiga.fila)
        if tipo_consumido == PODER:
            hormiga.vidas += 1

        # 3. Verificación
        print(f"Vidas finales: {hormiga.vidas}")
        self.assertEqual(hormiga.vidas, vidas_iniciales + 1, "La hormiga no sumó la vida.")
        self.assertNotEqual(mundo.grid[5][5], PODER, "El powerup no desapareció.")
        print("PowerUp consumido y vida otorgada")
"""
    def test_interaccion_hormiga_bala_vs_grillo_normal(self):
        print("\n" + "=" * 50)
        print("CAJA NEGRA Prueba de Ecosistema: Asesinato Mutante")
        print("Escenario: Hormiga Bala choca con un Grillo Normal.")


        # 1. Preparación
        hormiga_bala = Agente(10, 10, meta=(0, 0), mutacion='bala')
        grillo_normal = Grillo(10, 10, mutacion='normal')
        print("Entrada -> Entidades en la misma coordenada (10, 10).")

        # 2. Acción
        grillo_muerto = False
        if hormiga_bala.pos == grillo_normal.pos:
            if grillo_normal.mutacion != 'reina':
                grillo_muerto = True

        # 3. Verificación
        print(f"Salida -> ¿El grillo murió?: {grillo_muerto}")
        self.assertTrue(grillo_muerto, "La hormiga bala debería haber asesinado al grillo normal.")
        print("✅ Resultado: ¡La Hormiga Bala eliminó al depredador exitosamente!")

"""
"""
class TestAlgoritmoGenetico(unittest.TestCase):
    #Pruebas para el motor evolutivo (Validación de Límites)

    def test_limites_mutacion_grillo(self):
        print("\n" + "=" * 50)
        print("🧬 [CAJA BLANCA] Prueba Genética: Límites de Mutación")
        print("Escenario: Mutar al grillo 100 veces con 100% de probabilidad de cambio.")

        cromosoma_base = generar_cromosoma_grillo()
        mutaciones_exitosas = 0

        for i in range(100):
            mutante = mutacion(cromosoma_base, prob_mutacion=1.0)

            self.assertTrue(1 <= mutante["reaccion"] <= 6, f"Fallo: Reacción {mutante['reaccion']}")
            self.assertTrue(5 <= mutante["vision"] <= 30, f"Fallo: Visión {mutante['vision']}")
            self.assertTrue(0.0 <= mutante["error_p"] <= 0.4, f"Fallo: Error_p {mutante['error_p']}")
            self.assertTrue(0 <= mutante["jump_cd_max"] <= 5, f"Fallo: Jump_cd_max {mutante['jump_cd_max']}")

            cromosoma_base = mutante
            mutaciones_exitosas += 1

        print(f"Salida -> Ciclos de mutación evaluados: {mutaciones_exitosas}/100")
        print("✅ Resultado: ¡Ningún gen mutante rompió las leyes de la naturaleza!")

"""
if __name__ == '__main__':
    # Usar verbosity=2 nos da un reporte mucho más detallado de cada test
    unittest.main(verbosity=2)