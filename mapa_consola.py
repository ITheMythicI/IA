from __future__ import annotations

import time
import random
from dataclasses import dataclass
from heapq import heappush, heappop
from itertools import count
from typing import Dict, List, Tuple, Set, Optional
import curses
from collections import deque

Pos = Tuple[int, int]

# =========================
# AJUSTES DE DIFICULTAD
# =========================
ANT_PERIOD = 2           # Hormiga se mueve cada N ciclos (más grande = más lenta)
HOP_PERIOD = 4           # Saltamontes se mueve cada N ciclos (más grande = más lento)
DANGER_RADIUS = 1        # Zona que evita la hormiga alrededor del hop (0,1,2...)
HOP_CHASE_DIST = 9       # Distancia de persecución del hop
HOP_CHASE_PROB = 0.90    # (reservado)
TICK_SLEEP = 0.08        # Velocidad del juego (segundos por ciclo)

# =========================
# MANZANAS RANDOM
# =========================
APPLE_COUNT = 5
APPLE_SEED = None        # None = distinto cada ejecución (forzamos seed con time_ns)

# =========================
# MAPA
# =========================
MAP_ASCII = [
    "############################",
    "#T....#.............A.....##",
    "#.##..#..######..#####.#####",
    "#..#..#..#....#..#....s....#",
    "##.#..#..#....#..#..A..m...#",
    "#..#..#..#....#..#####.#####",
    "#..#..#..######......#.....#",
    "#..#.....s..............A..#",
    "#..#..############.###.....#",
    "#...........m......#.......#",
    "###########.#########.######",
    "#..........................#",
    "#..A.................#..G..#",
    "############################",
]

# =========================
# COSTOS
# =========================
TERRAIN_COST = {".": 1, "s": 2, "m": 4}
MIN_STEP_COST = min(TERRAIN_COST.values())

# =========================
# UTILS
# =========================
def in_bounds(cells, p: Pos) -> bool:
    r, c = p
    return 0 <= r < len(cells) and 0 <= c < len(cells[0])

def passable(cells, p: Pos) -> bool:
    r, c = p
    return cells[r][c] != "#"

def terrain_cost(cells, p: Pos) -> int:
    r, c = p
    return TERRAIN_COST.get(cells[r][c], 1)

def neighbors_4(cells, p: Pos) -> List[Pos]:
    r, c = p
    cand = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
    return [q for q in cand if in_bounds(cells, q) and passable(cells, q)]

def build_graph(cells) -> Dict[Pos, List[Pos]]:
    g: Dict[Pos, List[Pos]] = {}
    for r in range(len(cells)):
        for c in range(len(cells[0])):
            if passable(cells, (r, c)):
                g[(r, c)] = neighbors_4(cells, (r, c))
    return g

def manhattan(a: Pos, b: Pos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def danger_zone(cells, center: Pos, radius: int) -> Set[Pos]:
    if radius <= 0:
        return {center}
    rr, cc = center
    blocked: Set[Pos] = set()
    for r in range(rr - radius, rr + radius + 1):
        for c in range(cc - radius, cc + radius + 1):
            p = (r, c)
            if in_bounds(cells, p) and passable(cells, p) and manhattan(p, center) <= radius:
                blocked.add(p)
    return blocked

def parse_map(grid: List[str], apple_count: int, apple_seed: Optional[int]):
    """
    - Lee T y G del mapa.
    - Ignora A fijas en el ASCII.
    - Genera manzanas aleatorias en '.' (no en T ni G).
    """
    cells = [list(r) for r in grid]
    start = goal = None

    for r in range(len(cells)):
        for c in range(len(cells[0])):
            ch = cells[r][c]
            if ch == "T":
                start = (r, c)
                cells[r][c] = "."
            elif ch == "G":
                goal = (r, c)
                cells[r][c] = "."
            elif ch == "A":
                cells[r][c] = "."  # borramos A fijas

    if start is None or goal is None:
        raise ValueError("Falta T o G en el mapa.")

    # Si APPLE_SEED=None, forzamos un seed distinto cada ejecución.
    if apple_seed is None:
        rng = random.Random(time.time_ns())
    else:
        rng = random.Random(apple_seed)

    free_cells = [
        (r, c)
        for r in range(len(cells))
        for c in range(len(cells[0]))
        if cells[r][c] == "." and (r, c) not in (start, goal)
    ]

    if apple_count > len(free_cells):
        raise ValueError("No hay suficientes celdas libres para colocar las manzanas.")

    apples = rng.sample(free_cells, apple_count)
    return cells, start, goal, apples

# =========================
# A* EN ESPACIO DE ESTADOS
# =========================
@dataclass(frozen=True)
class State:
    pos: Pos
    mask: int

def astar_costs(
    cells,
    graph: Dict[Pos, List[Pos]],
    start_pos: Pos,
    start_mask: int,
    goal: Pos,
    apples: List[Pos],
    blocked: Set[Pos],
) -> Optional[List[State]]:
    apple_index = {p: i for i, p in enumerate(apples)}
    full_mask = (1 << len(apples)) - 1

    def h(st: State) -> int:
        if st.mask == full_mask:
            return manhattan(st.pos, goal) * MIN_STEP_COST
        missing = [apples[i] for i in range(len(apples)) if not (st.mask & (1 << i))]
        d1 = min(manhattan(st.pos, m) for m in missing)
        d2 = min(manhattan(m, goal) for m in missing)
        return (d1 + d2) * MIN_STEP_COST

    start = State(start_pos, start_mask)

    tie = count()
    pq: List[Tuple[int, int, int, State]] = []
    heappush(pq, (h(start), 0, next(tie), start))

    came: Dict[State, Optional[State]] = {start: None}
    gscore: Dict[State, int] = {start: 0}

    while pq:
        _, gcur, _, cur = heappop(pq)

        if cur.pos in blocked:
            continue

        if cur.mask == full_mask and cur.pos == goal:
            path: List[State] = []
            x: Optional[State] = cur
            while x is not None:
                path.append(x)
                x = came[x]
            path.reverse()
            return path

        for nxt_pos in graph.get(cur.pos, []):
            if nxt_pos in blocked:
                continue

            nxt_mask = cur.mask
            if nxt_pos in apple_index:
                nxt_mask |= (1 << apple_index[nxt_pos])

            nxt = State(nxt_pos, nxt_mask)
            step_cost = terrain_cost(cells, nxt_pos)
            tentative = gscore[cur] + step_cost

            if tentative < gscore.get(nxt, 10**18):
                gscore[nxt] = tentative
                came[nxt] = cur
                heappush(pq, (tentative + h(nxt), tentative, next(tie), nxt))

    return None

# =========================
# AGENTES
# =========================
class AntT0:
    def __init__(self, start: Pos):
        self.pos = start
        self.mask = 0
        self.cost = 0
        self.cached_plan: List[State] = []
        self.plan_i = 0

    def step(self, cells, graph, goal, apples, blocked: Set[Pos]) -> None:
        if not self.cached_plan or self.plan_i >= len(self.cached_plan) - 1:
            self.cached_plan = astar_costs(cells, graph, self.pos, self.mask, goal, apples, blocked) or []
            self.plan_i = 0

        if not self.cached_plan or len(self.cached_plan) < 2:
            return

        nxt = self.cached_plan[self.plan_i + 1]
        if nxt.pos in blocked:
            self.cached_plan = []
            self.plan_i = 0
            return

        self.cost += terrain_cost(cells, nxt.pos)
        self.pos, self.mask = nxt.pos, nxt.mask
        self.plan_i += 1

def bfs_next_step(
    graph: Dict[Pos, List[Pos]],
    start: Pos,
    goal: Pos,
    forbidden: Set[Pos] = set()
) -> Optional[Pos]:
    if start == goal:
        return start

    q = deque([start])
    parent: Dict[Pos, Optional[Pos]] = {start: None}

    while q:
        cur = q.popleft()
        for nxt in graph.get(cur, []):
            if nxt in forbidden or nxt in parent:
                continue
            parent[nxt] = cur
            if nxt == goal:
                x = goal
                while parent[x] != start:
                    x = parent[x]
                    if x is None:
                        break
                return x
            q.append(nxt)
    return None

def predict_ant_position(ant: "AntT0", k: int = 3) -> Pos:
    if ant.cached_plan and ant.plan_i < len(ant.cached_plan):
        idx = min(ant.plan_i + k, len(ant.cached_plan) - 1)
        return ant.cached_plan[idx].pos
    return ant.pos

class Grasshopper:
    def __init__(self, start: Pos, seed: int = 7):
        self.pos = start
        self.rng = random.Random(seed)
        self.sprint_cd = 0

    def step(self, graph: Dict[Pos, List[Pos]], ant: "AntT0") -> None:
        ant_pos = ant.pos
        dist = manhattan(self.pos, ant_pos)

        if dist <= HOP_CHASE_DIST:
            target = predict_ant_position(ant, k=3) if self.rng.random() < 0.55 else ant_pos
        else:
            neigh = graph.get(self.pos, [])
            if neigh:
                self.pos = self.rng.choice(neigh)
            return

        nxt = bfs_next_step(graph, self.pos, target) or bfs_next_step(graph, self.pos, ant_pos)
        if nxt is not None and nxt != self.pos:
            self.pos = nxt

        if self.sprint_cd > 0:
            self.sprint_cd -= 1
            return

        if dist <= HOP_CHASE_DIST and self.rng.random() < 0.25:
            nxt2 = bfs_next_step(graph, self.pos, ant_pos)
            if nxt2 is not None and nxt2 != self.pos:
                self.pos = nxt2
                self.sprint_cd = 3

# =========================
# RENDER
# =========================
def render(cells, ant: AntT0, hop: Grasshopper, goal: Pos, apples: List[Pos]) -> str:
    out = [row[:] for row in cells]

    for i, p in enumerate(apples):
        if not (ant.mask & (1 << i)):
            r, c = p
            out[r][c] = "A"

    gr, gc = goal
    out[gr][gc] = "G"

    ar, ac = ant.pos
    hr, hc = hop.pos
    out[ar][ac] = "T"
    out[hr][hc] = "X" if hop.pos == ant.pos else "H"

    return "\n".join("".join(r) for r in out)

# =========================
# UI helpers
# =========================
def wait_key(stdscr, msg: str) -> int:
    # Espera a que el usuario presione una tecla (modo bloqueante temporal)
    stdscr.nodelay(False)
    stdscr.timeout(-1)
    stdscr.addstr(23, 0, msg)
    stdscr.refresh()
    k = stdscr.getch()
    stdscr.nodelay(True)
    stdscr.timeout(50)
    return k

def run_one_game(stdscr) -> str:
    cells, ant_start, goal, apples = parse_map(MAP_ASCII, APPLE_COUNT, APPLE_SEED)
    graph = build_graph(cells)

    hop_start = (1, 5)
    if hop_start not in graph:
        hop_start = next(iter(graph.keys()))

    if hop_start in apples:
        rng = random.Random(time.time_ns()) if APPLE_SEED is None else random.Random(APPLE_SEED)
        free_cells = [p for p in graph.keys() if p not in apples and p not in (ant_start, goal, hop_start)]
        idx = apples.index(hop_start)
        apples[idx] = rng.choice(free_cells)

    ant = AntT0(ant_start)
    hop = Grasshopper(hop_start)

    full_mask = (1 << len(apples)) - 1
    t = 0

    while True:
        stdscr.clear()

        got = bin(ant.mask).count("1")
        stdscr.addstr(0, 0, f"Step={t}  Manzanas={got}/{len(apples)}  Costo={ant.cost}  Ant={ant.pos}  Hop={hop.pos}")
        stdscr.addstr(1, 0, f"AUTO | Q salir | R reiniciar | ANT_PERIOD={ANT_PERIOD}  DANGER_RADIUS={DANGER_RADIUS}  HOP_PERIOD={HOP_PERIOD}")
        stdscr.addstr(2, 0, "Costos: .=1  s=2  m=4   (T=hormiga, H=saltamontes, X=choque)")
        stdscr.addstr(4, 0, render(cells, ant, hop, goal, apples))
        stdscr.refresh()

        if ant.pos == hop.pos:
            k = wait_key(stdscr, "CHOQUE: la hormiga fue atrapada. (R=reintentar, Q=salir)")
            if k in (ord('r'), ord('R')):
                return "restart"
            return "quit"

        if ant.mask == full_mask and ant.pos == goal:
            k = wait_key(stdscr, "META LOGRADA: juntó todas las manzanas y llegó a G. (R=reintentar, Q=salir)")
            if k in (ord('r'), ord('R')):
                return "restart"
            return "quit"

        key = stdscr.getch()
        if key in (ord('q'), ord('Q')):
            return "quit"
        if key in (ord('r'), ord('R')):
            return "restart"

        blocked = danger_zone(cells, hop.pos, DANGER_RADIUS)

        if t % ANT_PERIOD == 0:
            ant.step(cells, graph, goal, apples, blocked)

        if t % HOP_PERIOD == 0:
            hop.step(graph, ant)

        t += 1
        time.sleep(TICK_SLEEP)

def main(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.nodelay(True)
    stdscr.timeout(50)

    while True:
        outcome = run_one_game(stdscr)
        if outcome == "quit":
            break

if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        # Salir limpio si presionas Ctrl+C en cualquier momento
        pass
