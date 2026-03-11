"""
genetico.py — Algoritmo Genético para la población de hormigas.

Cromosoma: [a, b, c, d]  (4 genes, floats en [0, 10])
    a → Velocidad / Color rojo
    b → Tamaño   / Tipo Reina si dominante (b ≥ 6)
    c → Visión   → radio de detección de la manzana
    d → Resistencia → probabilidad de sobrevivir al grillo

Función de aptitud:
    F(X)      = (a + 2b + 3c + 4d) - 30
    fitness_i = 1 / (1 + |F(X) + bono_rendimiento|)
    → menor denominador = hormiga mejor adaptada y con mejor desempeño.

Selección: P[i] = score[i] / total   (proporcional al puntaje ajustado)
Crossover: GCut point aleatorio entre 1 y len(cromosoma)-1
           Solo entran al pool de cruce individuos con P[i] < 0.25
Mutación:  5 % de probabilidad por gen → valor completamente nuevo en [0, 10]
"""
import random


# ═══════════════════════════════════════════════════════════════════════════════
# ADN
# ═══════════════════════════════════════════════════════════════════════════════
class ADN:
    """
    Cromosoma de una hormiga: genes = [a, b, c, d].
    Todos los valores son floats en [0, 10].
    """
    TAM = 4   # largo del cromosoma

    def __init__(self, genes=None):
        if genes is None:
            self.genes = [round(random.uniform(0, 10), 2) for _ in range(self.TAM)]
        else:
            self.genes = [max(0.0, min(10.0, round(float(g), 2))) for g in genes]

    # accesos por nombre
    @property
    def a(self) -> float:   return self.genes[0]   # velocidad / color

    @property
    def b(self) -> float:   return self.genes[1]   # tamaño / tipo

    @property
    def c(self) -> float:   return self.genes[2]   # visión

    @property
    def d(self) -> float:   return self.genes[3]   # resistencia

    @property
    def es_reina(self) -> bool:
        """Gen b dominante (≥ 6) → tipo Reina."""
        return self.b >= 6.0

    @property
    def radio_vision(self) -> int:
        """Radio de percepción en celdas (1 – 6) según gen c."""
        return max(1, min(6, int(1 + self.c * 0.5)))

    @property
    def prob_resistencia(self) -> float:
        """[0, 1] probabilidad de sobrevivir al encuentro con el grillo."""
        return self.d / 10.0

    def __repr__(self):
        return (f"ADN(a={self.a:.1f}, b={self.b:.1f}, "
                f"c={self.c:.1f}, d={self.d:.1f})")


# ═══════════════════════════════════════════════════════════════════════════════
# FUNCIÓN DE APTITUD
# ═══════════════════════════════════════════════════════════════════════════════
def calcular_f(adn: ADN, bono: float = 0.0) -> float:
    """
    F(X) = (a + 2b + 3c + 4d) - 30  + bono de rendimiento.
    Rango sin bono: [-30, 70].
    """
    a, b, c, d = adn.genes
    return (a + 2*b + 3*c + 4*d) - 30.0 + bono


def calcular_fitness(adn: ADN, bono: float = 0.0) -> float:
    """
    Fitness[I] = 1 / (1 + |F(X)|)
    Rango: (0, 1].  Mejor cuanto más cercano a 1.
    El valor absoluto garantiza valores siempre positivos.
    El bono de rendimiento (llegar a la manzana, sobrevivir) empuja F hacia 0
    o más allá, aumentando el fitness.
    Bonos sugeridos en main.py:
        llegó a la manzana → +30
        sobrevivió sin llegar → +10
        comida por el grillo → 0
    """
    f = calcular_f(adn, bono)
    return 1.0 / (1.0 + abs(f))


# ═══════════════════════════════════════════════════════════════════════════════
# OPERADORES GENÉTICOS
# ═══════════════════════════════════════════════════════════════════════════════
def seleccion_ruleta(adns: list, fitnesses: list) -> list:
    """
    Devuelve la lista de probabilidades de selección P[i] = f[i] / total.
    """
    total = sum(fitnesses)
    if total == 0:
        n = len(fitnesses)
        return [1.0 / n] * n
    return [f / total for f in fitnesses]


def crossover(padre1: ADN, padre2: ADN) -> ADN:
    """
    Punto de corte aleatorio (GCut) en [1, TAM-1].
    hijo = padre1[:cut] + padre2[cut:]
    """
    cut = random.randint(1, ADN.TAM - 1)
    nuevos_genes = padre1.genes[:cut] + padre2.genes[cut:]
    return ADN(nuevos_genes)


def mutacion(adn: ADN, prob: float = 0.05) -> ADN:
    """
    Cada gen tiene `prob` de ser reemplazado drásticamente por un valor
    completamente nuevo en [0, 10].  (Mutación drástica, no pequeña perturbación.)
    """
    genes = list(adn.genes)
    for i in range(len(genes)):
        if random.random() < prob:
            genes[i] = round(random.uniform(0, 10), 2)
    return ADN(genes)


# ═══════════════════════════════════════════════════════════════════════════════
# EVOLUCIÓN DE LA POBLACIÓN
# ═══════════════════════════════════════════════════════════════════════════════
def evolucionar(adns: list, bonos: list) -> list:
    """
    Evoluciona una generación completa.

    Parámetros
    ----------
    adns  : list[ADN]   — población actual
    bonos : list[float] — bono de rendimiento por individuo

    Retorna
    -------
    list[ADN] — nueva población del mismo tamaño

    Flujo
    -----
    1. Calcular fitness individual con bono.
    2. Calcular P[i] por ruleta.
    3. Pool de cruce = individuos con P[i] < 0.25  (los "débiles" evolucionan).
    4. Cada nuevo individuo:
         Si hay ≥ 2 en el pool → crossover entre 2 aleatorios del pool.
         Si no → clonar al mejor de la generación.
       Luego aplicar mutación con prob 5 %.
    5. El mejor individuo (elitismo mínimo) pasa directo sin mutación.
    """
    n = len(adns)
    if n == 0:
        return []

    fitnesses = [calcular_fitness(adn, b) for adn, b in zip(adns, bonos)]

    probs = seleccion_ruleta(adns, fitnesses)

    # Índice del mejor (mayor fitness)
    idx_mejor = fitnesses.index(max(fitnesses))

    # Pool de cruce: individuos con P[i] < 0.25
    pool_cruce = [adn for adn, p in zip(adns, probs) if p < 0.25]

    nueva_poblacion: list = []

    for i in range(n):
        if i == idx_mejor:
            # Elitismo: el mejor pasa sin cambios
            nueva_poblacion.append(ADN(adns[idx_mejor].genes))
            continue

        if len(pool_cruce) >= 2:
            p1, p2 = random.sample(pool_cruce, 2)
            hijo = crossover(p1, p2)
        else:
            # Pool insuficiente → clonar al mejor y mutar
            hijo = ADN(adns[idx_mejor].genes)

        hijo = mutacion(hijo, prob=0.05)
        nueva_poblacion.append(hijo)

    return nueva_poblacion


# ═══════════════════════════════════════════════════════════════════════════════
# UTILIDADES DE VISUALIZACIÓN DE TEXTO
# ═══════════════════════════════════════════════════════════════════════════════
def resumen_poblacion(adns: list, fitnesses: list) -> str:
    """Cadena corta con genes y fitness de cada individuo (para HUD o consola)."""
    partes = []
    for i, (adn, fit) in enumerate(zip(adns, fitnesses)):
        partes.append(
            f"H{i+1}[a={adn.a:.1f} b={adn.b:.1f} c={adn.c:.1f} d={adn.d:.1f}|fit={fit:.3f}]"
        )
    return "  ".join(partes)
