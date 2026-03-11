import random
from mundo import Mundo, CESPED, HOJAS, PASTO, CAMINO
from agente import Agente
from grillo import Grillo
from entrenamiento import _posicion_separada  # Reutilizamos la función que moviste

LLAVES_GRILLO = ["reaccion", "vision", "error_p", "jump_cd_max"]


def generar_cromosoma_grillo() -> dict:
    """Crea un grillo con genes aleatorios dentro de límites biológicos razonables."""
    return {
        "reaccion": random.randint(1, 6),  # 1 (súper rápido) a 6 (muy lento)
        "vision": random.randint(5, 30),  # 5 (miope) a 30 (vista de águila)
        "error_p": round(random.uniform(0.0, 0.4), 2),  # 0% a 40% de probabilidad de error
        "jump_cd_max": random.randint(0, 5)  # 0 (salta siempre) a 5 (tarda en recargar)
    }


def simular_partida_grillo(cromosoma_grillo: dict, semilla_mapa: int = 42) -> float:
    """Simula una partida para evaluar qué tan letal es el grillo."""
    estado_previo = random.getstate()
    random.seed(semilla_mapa)

    mundo = Mundo()
    ocupadas = []
    pos_manzana = mundo.posicion_aleatoria([CESPED, HOJAS, PASTO])
    ocupadas.append(pos_manzana)

    # Generar 3 hormigas (usarán sus genes por defecto súper inteligentes)
    hormigas = []
    for _ in range(3):
        pos = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=3)
        ocupadas.append(pos)
        hormigas.append(Agente(pos[0], pos[1], meta=pos_manzana))

    pos_grillo = _posicion_separada(mundo, [CAMINO], ocupadas, min_dist=5)
    grillo = Grillo(pos_grillo[0], pos_grillo[1], cromosoma=cromosoma_grillo)

    pasos_maximos = 200
    pasos_dados = 0
    hormigas_comidas = 0

    while pasos_dados < pasos_maximos:
        pasos_dados += 1

        # 1. Mover hormigas
        for i, h in enumerate(hormigas):
            if h is not None:
                if h.paso(mundo):
                    hormigas[i] = None  # Llegó a la manzana a salvo

        hormigas_vivas = [h for h in hormigas if h is not None]
        if not hormigas_vivas:
            break  # Partida termina si no hay hormigas vivas

        # 2. Mover grillo
        if grillo.freeze_timer <= 0:
            # Buscar hormiga viva más cercana sin escudo
            candidatos = [h for h in hormigas_vivas if h.escudo_timer <= 0]
            if candidatos:
                objetivo = min(candidatos, key=lambda x: abs(x.col - grillo.col) + abs(x.fila - grillo.fila))
                grillo.paso(mundo, objetivo.pos)

                # Intentar comer
                for i, h in enumerate(hormigas):
                    if h is not None and h.escudo_timer <= 0:
                        if (h.col, h.fila) == (grillo.col, grillo.fila):
                            if h.vidas > 1:
                                h.vidas -= 1
                                grillo.freeze_timer = 3
                            else:
                                hormigas[i] = None  # Hormiga devorada
                                hormigas_comidas += 1
        else:
            grillo.freeze_timer -= 1

    random.setstate(estado_previo)

    # === CÁLCULO DE ADAPTACIÓN (FITNESS) ===
    # 500 puntos por cada hormiga comida.
    fitness = 1.0 + (hormigas_comidas * 500.0)

    # Bono si logró comerse a las 3 antes del tiempo límite
    if hormigas_comidas == 3:
        fitness += (pasos_maximos - pasos_dados)

    return fitness


# --- OPERADORES GENÉTICOS ---
def seleccion_ruleta(poblacion: list, fitnesses: list) -> dict:
    suma_total = sum(fitnesses)
    if suma_total == 0: return random.choice(poblacion)
    probabilidades = [f / suma_total for f in fitnesses]
    r = random.random()
    acumulado = 0.0
    for i, p in enumerate(probabilidades):
        acumulado += p
        if r <= acumulado:
            return poblacion[i]
    return poblacion[-1]


def cruce_punto_sencillo(padre1: dict, padre2: dict) -> dict:
    hijo = {}
    punto_corte = random.randint(1, len(LLAVES_GRILLO) - 2)
    for i, llave in enumerate(LLAVES_GRILLO):
        hijo[llave] = padre1[llave] if i < punto_corte else padre2[llave]
    return hijo


def mutacion(cromosoma: dict, prob_mutacion: float = 0.10) -> dict:
    c_mutado = cromosoma.copy()
    if random.random() < prob_mutacion: c_mutado["reaccion"] = random.randint(1, 6)
    if random.random() < prob_mutacion: c_mutado["vision"] = random.randint(5, 30)
    if random.random() < prob_mutacion: c_mutado["error_p"] = round(random.uniform(0.0, 0.4), 2)
    if random.random() < prob_mutacion: c_mutado["jump_cd_max"] = random.randint(0, 5)
    return c_mutado


# --- MOTOR PRINCIPAL ---
def main_entrenamiento_grillo():
    TAMANO_POBLACION = 30
    GENERACIONES = 20
    PROB_CRUCE = 0.70
    PROB_MUTACION = 0.15

    print("Iniciando Evolución del Depredador (Grillo)...")
    poblacion = [generar_cromosoma_grillo() for _ in range(TAMANO_POBLACION)]

    for gen in range(GENERACIONES):
        fitnesses = [simular_partida_grillo(ind) for ind in poblacion]
        mejor_fit = max(fitnesses)
        promedio_fit = sum(fitnesses) / TAMANO_POBLACION

        print(f"Gen {gen + 1}/{GENERACIONES} | Mejor: {mejor_fit:.2f} | Promedio: {promedio_fit:.2f}")

        nueva_poblacion = [poblacion[fitnesses.index(mejor_fit)]]  # Elitismo

        while len(nueva_poblacion) < TAMANO_POBLACION:
            p1 = seleccion_ruleta(poblacion, fitnesses)
            p2 = seleccion_ruleta(poblacion, fitnesses)
            hijo = cruce_punto_sencillo(p1, p2) if random.random() < PROB_CRUCE else p1.copy()
            nueva_poblacion.append(mutacion(hijo, PROB_MUTACION))

        poblacion = nueva_poblacion

    mejor_absoluto = poblacion[0]
    print("\nEvolución del Grillo finalizada. ADN más letal:")
    for k, v in mejor_absoluto.items():
        print(f"  • {k.capitalize()}: {v}")

    return mejor_absoluto


if __name__ == "__main__":
    main_entrenamiento_grillo()