"""
entrenamiento.py — Algoritmo Genético para evolucionar la IA de la Hormiga.
Ejecuta partidas sin interfaz gráfica (headless) para evaluar miles de
posibilidades en segundos.
"""
import random
from mundo import Mundo, COLS, FILAS, CAMINO, CESPED, TIERRA, PASTO, HOJAS, LODO, PODER, ESCUDO, TRAMPA, VELOCIDAD
from agente import Agente
from grillo import Grillo

def _posicion_separada(mundo: Mundo, tipos: list, ocupadas: list,
                       min_dist: int = 3) -> tuple:
    """Celda aleatoria del tipo indicado que esté a ≥ min_dist de todas las ocupadas."""
    for _ in range(1000):
        pos = mundo.posicion_aleatoria(tipos)
        if all(abs(pos[0] - o[0]) + abs(pos[1] - o[1]) >= min_dist
               for o in ocupadas):
            return pos
    return mundo.posicion_aleatoria(tipos)   # fallback sin restricción

# ═══════════════════════════════════════════════════════════════════════════════
# 1. CODIFICACIÓN DEL PROBLEMA [cite: 19]
# ═══════════════════════════════════════════════════════════════════════════════
# Mapeamos las llaves del diccionario a un arreglo (Cromosoma)[cite: 283].
LLAVES_COSTOS = [CAMINO, CESPED, TIERRA, PASTO, HOJAS, LODO, PODER, ESCUDO, TRAMPA, VELOCIDAD]

# NUEVO: Diccionario para traducir el número al nombre del terreno
NOMBRES_TERRENOS = {
    CAMINO: "CAMINO",
    CESPED: "CESPED",
    TIERRA: "TIERRA",
    PASTO: "PASTO",
    HOJAS: "HOJAS",
    LODO: "LODO",
    PODER: "PODER (Vida)",
    ESCUDO: "ESCUDO",
    TRAMPA: "TRAMPA",
    VELOCIDAD: "VELOCIDAD"
}

def generar_cromosoma_aleatorio() -> dict:
    """Crea un individuo con costos aleatorios (el gen codifica números reales)[cite: 445]."""
    cromosoma = {}
    for llave in LLAVES_COSTOS:
        # Costos entre 0.1 y 15.0 para dar variedad genética
        cromosoma[llave] = round(random.uniform(0.1, 15.0), 2)
    return cromosoma


# ═══════════════════════════════════════════════════════════════════════════════
# 2. EVALUACIÓN (FITNESS) [cite: 74, 477]
# ═══════════════════════════════════════════════════════════════════════════════
def simular_partida(cromosoma: dict, semilla_mapa: int = 42) -> float:
    estado_previo = random.getstate()
    random.seed(semilla_mapa)

    mundo = Mundo()
    ocupadas = []

    pos_manzana = mundo.posicion_aleatoria([CESPED, HOJAS, PASTO])
    ocupadas.append(pos_manzana)
    pos_hormiga = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
    ocupadas.append(pos_hormiga)
    pos_grillo = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=5)

    hormiga = Agente(pos_hormiga[0], pos_hormiga[1], meta=pos_manzana, cromosoma=cromosoma)
    grillo = Grillo(pos_grillo[0], pos_grillo[1])

    pasos_maximos = 200
    pasos_dados = 0
    fitness_final = 1.0
    bono_powerups = 0.0  # ¡NUEVA VARIABLE!

    while pasos_dados < pasos_maximos:
        # Guardamos el estado anterior para ver si agarró algo
        vidas_antes = hormiga.vidas
        escudo_antes = hormiga.escudo_timer
        boost_antes = hormiga.boost_timer

        llegó = hormiga.paso(mundo)
        pasos_dados += 1

        # ¡EL SOBORNO EVOLUTIVO! Si agarró algo, le damos 50 puntos
        if hormiga.vidas > vidas_antes or hormiga.escudo_timer > escudo_antes or hormiga.boost_timer > boost_antes:
            bono_powerups += 50.0

        if llegó:
            fitness_final = 100.0 + (pasos_maximos - pasos_dados) + bono_powerups
            break

        if grillo.freeze_timer <= 0:
            if hormiga.escudo_timer <= 0:
                grillo.paso(mundo, hormiga.pos)
                if (hormiga.col, hormiga.fila) == (grillo.col, grillo.fila):
                    if hormiga.vidas > 1:
                        hormiga.vidas -= 1
                        grillo.freeze_timer = 3
                    else:
                        dist_manhattan = abs(hormiga.col - pos_manzana[0]) + abs(hormiga.fila - pos_manzana[1])
                        fitness_final = max(1.0, 10.0 - dist_manhattan) + bono_powerups
                        break
        else:
            grillo.freeze_timer -= 1
    else:
        dist_manhattan = abs(hormiga.col - pos_manzana[0]) + abs(hormiga.fila - pos_manzana[1])
        fitness_final = max(1.0, 5.0 - dist_manhattan) + bono_powerups

    random.setstate(estado_previo)
    return fitness_final


# ═══════════════════════════════════════════════════════════════════════════════
# 3. OPERADORES GENÉTICOS [cite: 71, 72]
# ═══════════════════════════════════════════════════════════════════════════════
def seleccion_ruleta(poblacion: list, fitnesses: list) -> dict:
    """Selección de la ruleta: Cada organismo tendrá un segmento de la ruleta; el tamaño del segmento depende de su adaptación[cite: 334, 335]."""
    suma_total = sum(fitnesses)
    probabilidades = [f / suma_total for f in fitnesses]  # [cite: 489]

    # Calcular la probabilidad acumulada [cite: 493]
    prob_acumulada = []
    acumulado = 0.0
    for p in probabilidades:
        acumulado += p
        prob_acumulada.append(acumulado)

    # Generar número aleatorio R en el rango 0-1 [cite: 502]
    r = random.random()
    for i, prob_ac in enumerate(prob_acumulada):
        if r <= prob_ac:
            return poblacion[i]
    return poblacion[-1]  # Fallback de seguridad


def cruce_punto_sencillo(padre1: dict, padre2: dict) -> dict:
    """Punto sencillo: Se selecciona una posición al azar en el cromosoma[cite: 364, 365]."""
    hijo = {}
    punto_corte = random.randint(1, len(LLAVES_COSTOS) - 2)

    for i, llave in enumerate(LLAVES_COSTOS):
        if i < punto_corte:
            hijo[llave] = padre1[llave]  # Toma genes desde el inicio hasta la posición [cite: 366]
        else:
            hijo[llave] = padre2[llave]  # Toma genes desde la posición hasta el final [cite: 367]

    return hijo


def mutacion(cromosoma: dict, prob_mutacion: float = 0.10) -> dict:
    """
    La probabilidad de mutación es por gen y no por cromosoma[cite: 442].
    Si el gen codifica números reales, el nuevo valor puede ser escogido al azar dentro del rango de valores efectivos[cite: 445].
    """
    cromosoma_mutado = cromosoma.copy()
    for llave in LLAVES_COSTOS:
        if random.random() < prob_mutacion:
            cromosoma_mutado[llave] = round(random.uniform(0.1, 15.0), 2)
    return cromosoma_mutado


# ═══════════════════════════════════════════════════════════════════════════════
# 4. ALGORITMO PRINCIPAL [cite: 20, 296]
# ═══════════════════════════════════════════════════════════════════════════════
def main_entrenamiento():
    TAMANO_POBLACION = 30
    GENERACIONES = 20
    PROB_CRUCE = 0.70  # Valores comunes se encuentran en el rango del 60% al 80% [cite: 357]
    PROB_MUTACION = 0.10  # [cite: 586]

    print("Iniciando Computación Evolutiva...")
    print("==================================")

    # Población Inicial Aleatoria [cite: 297]
    poblacion = [generar_cromosoma_aleatorio() for _ in range(TAMANO_POBLACION)]

    for generacion in range(GENERACIONES):
        # 1. Calcular la adaptación (Fitness) [cite: 292]
        fitnesses = [simular_partida(ind) for ind in poblacion]

        mejor_fitness = max(fitnesses)
        promedio_fitness = sum(fitnesses) / TAMANO_POBLACION

        print(
            f"Generación {generacion + 1}/{GENERACIONES} | Mejor Fitness: {mejor_fitness:.2f} | Promedio: {promedio_fitness:.2f}")

        nueva_poblacion = []

        # Elitismo opcional: Guardamos al mejor de la generación para que no se pierda (muy recomendado en la práctica)
        mejor_individuo = poblacion[fitnesses.index(mejor_fitness)]
        nueva_poblacion.append(mejor_individuo)

        # 2 y 3. Seleccionar padres y Crossover [cite: 293, 294]
        while len(nueva_poblacion) < TAMANO_POBLACION:
            padre1 = seleccion_ruleta(poblacion, fitnesses)
            padre2 = seleccion_ruleta(poblacion, fitnesses)

            # Crossover [cite: 353]
            if random.random() < PROB_CRUCE:
                hijo = cruce_punto_sencillo(padre1, padre2)
            else:
                hijo = padre1.copy()  # Copia directa si no hay cruce

            # Mutación [cite: 294, 436]
            hijo = mutacion(hijo, PROB_MUTACION)

            nueva_poblacion.append(hijo)

        poblacion = nueva_poblacion  # 4. Regresa al paso 1 [cite: 295]

    print("\nEntrenamiento finalizado.")
    print("El mejor ADN (Costos) encontrado para las Hormigas es:")
    mejor_absoluto = poblacion[0]

    # NUEVO: Imprime todos los costos con su nombre
    for llave in LLAVES_COSTOS:
        nombre = NOMBRES_TERRENOS.get(llave, "Desconocido")
        print(f"  • Costo {nombre} (Tipo {llave}): {mejor_absoluto[llave]}")

    return mejor_absoluto


if __name__ == "__main__":
    main_entrenamiento()