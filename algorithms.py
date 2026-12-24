"""Implementasi algoritma pencarian jalur (BFS, DFS, GBFS, dan A*) untuk grid 2D."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import heapq
import math
import time
from typing import Dict, List, Optional, Sequence, Set, Tuple

from config import get_tile_cost, is_walkable

Coord = Tuple[int, int]  # (row, col)
Grid = Sequence[Sequence[int]]

# Urutan arah 4-tetangga yang konsisten: Kanan, Bawah, Kiri, Atas
DIRECTIONS: Tuple[Coord, ...] = ((0, 1), (1, 0), (0, -1), (-1, 0))


@dataclass
class PathResult:
    """Hasil eksekusi satu kali pencarian jalur beserta metrik performanya."""

    algorithm: str
    heuristic: str
    found: bool
    path: List[Coord] = field(default_factory=list)
    visited_order: List[Coord] = field(default_factory=list)
    frontier_final: Set[Coord] = field(default_factory=set)
    nodes_explored: int = 0
    path_length: int = 0
    path_cost: float = 0.0
    compute_time_ms: float = 0.0


def get_neighbors(grid: Grid, node: Coord) -> List[Coord]:
    """Mengembalikan daftar tetangga 4-arah yang valid dan dapat dilewati."""
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    r, c = node
    neighbors: List[Coord] = []
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and is_walkable(grid[nr][nc]):
            neighbors.append((nr, nc))
    return neighbors


def heuristic_distance(a: Coord, b: Coord, method: str = "manhattan") -> float:
    """Menghitung estimasi jarak heuristik h(n) antara dua koordinat grid."""
    dr = abs(a[0] - b[0])
    dc = abs(a[1] - b[1])
    if method == "euclidean":
        return math.hypot(dr, dc)
    return float(dr + dc)


def reconstruct_path(came_from: Dict[Coord, Optional[Coord]], goal: Coord) -> List[Coord]:
    """Merekonstruksi jalur dari start ke goal menggunakan peta parent."""
    path: List[Coord] = []
    current: Optional[Coord] = goal
    while current is not None:
        path.append(current)
        current = came_from.get(current)
    path.reverse()
    return path


def calculate_path_cost(grid: Grid, path: List[Coord]) -> float:
    """Menghitung total bobot medan dari jalur (tidak termasuk tile awal)."""
    if len(path) <= 1:
        return 0.0
    return sum(get_tile_cost(grid[r][c]) for r, c in path[1:])


def bfs(grid: Grid, start: Coord, goal: Coord) -> PathResult:
    """Breadth-First Search (Unweighted Shortest Path berdasarkan jumlah langkah)."""
    t0 = time.perf_counter()
    if start == goal:
        return PathResult(
            algorithm="BFS",
            heuristic="none",
            found=True,
            path=[start],
            visited_order=[start],
            nodes_explored=1,
            path_length=0,
            path_cost=0.0,
            compute_time_ms=(time.perf_counter() - t0) * 1000.0,
        )

    queue: deque[Coord] = deque([start])
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    visited_order: List[Coord] = []

    found = False
    while queue:
        current = queue.popleft()
        visited_order.append(current)

        if current == goal:
            found = True
            break

        for neighbor in get_neighbors(grid, current):
            if neighbor not in came_from:
                came_from[neighbor] = current
                queue.append(neighbor)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    path = reconstruct_path(came_from, goal) if found else []
    return PathResult(
        algorithm="BFS",
        heuristic="none",
        found=found,
        path=path,
        visited_order=visited_order,
        frontier_final=set(queue),
        nodes_explored=len(visited_order),
        path_length=max(0, len(path) - 1),
        path_cost=calculate_path_cost(grid, path) if found else 0.0,
        compute_time_ms=elapsed_ms,
    )


def dfs(grid: Grid, start: Coord, goal: Coord) -> PathResult:
    """Depth-First Search iteratif (tidak menjamin jalur terpendek/optimal)."""
    t0 = time.perf_counter()
    if start == goal:
        return PathResult(
            algorithm="DFS",
            heuristic="none",
            found=True,
            path=[start],
            visited_order=[start],
            nodes_explored=1,
            path_length=0,
            path_cost=0.0,
            compute_time_ms=(time.perf_counter() - t0) * 1000.0,
        )

    stack: List[Coord] = [start]
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    visited: Set[Coord] = set()
    visited_order: List[Coord] = []

    found = False
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        visited_order.append(current)

        if current == goal:
            found = True
            break

        # Balik urutan tetangga agar prioritas eksplorasi mengikuti DIRECTIONS
        for neighbor in reversed(get_neighbors(grid, current)):
            if neighbor not in visited:
                if neighbor not in came_from:
                    came_from[neighbor] = current
                stack.append(neighbor)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    path = reconstruct_path(came_from, goal) if found else []
    return PathResult(
        algorithm="DFS",
        heuristic="none",
        found=found,
        path=path,
        visited_order=visited_order,
        frontier_final={n for n in stack if n not in visited},
        nodes_explored=len(visited_order),
        path_length=max(0, len(path) - 1),
        path_cost=calculate_path_cost(grid, path) if found else 0.0,
        compute_time_ms=elapsed_ms,
    )


def gbfs(grid: Grid, start: Coord, goal: Coord, heuristic: str = "manhattan") -> PathResult:
    """Greedy Best-First Search menggunakan f(n) = h(n) (cepat, tidak selalu optimal)."""
    t0 = time.perf_counter()
    if start == goal:
        return PathResult(
            algorithm="GBFS",
            heuristic=heuristic,
            found=True,
            path=[start],
            visited_order=[start],
            nodes_explored=1,
            path_length=0,
            path_cost=0.0,
            compute_time_ms=(time.perf_counter() - t0) * 1000.0,
        )

    counter = 0
    open_heap: List[Tuple[float, int, Coord]] = [
        (heuristic_distance(start, goal, heuristic), counter, start)
    ]
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    visited_order: List[Coord] = []

    found = False
    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        visited_order.append(current)

        if current == goal:
            found = True
            break

        for neighbor in get_neighbors(grid, current):
            if neighbor not in came_from:
                came_from[neighbor] = current
                counter += 1
                priority = heuristic_distance(neighbor, goal, heuristic)
                heapq.heappush(open_heap, (priority, counter, neighbor))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    path = reconstruct_path(came_from, goal) if found else []
    return PathResult(
        algorithm="GBFS",
        heuristic=heuristic,
        found=found,
        path=path,
        visited_order=visited_order,
        frontier_final={item[2] for item in open_heap},
        nodes_explored=len(visited_order),
        path_length=max(0, len(path) - 1),
        path_cost=calculate_path_cost(grid, path) if found else 0.0,
        compute_time_ms=elapsed_ms,
    )


def astar(grid: Grid, start: Coord, goal: Coord, heuristic: str = "manhattan") -> PathResult:
    """A* Search menggunakan f(n) = g(n) + h(n) yang memperhitungkan bobot medan."""
    t0 = time.perf_counter()
    if start == goal:
        return PathResult(
            algorithm="A*",
            heuristic=heuristic,
            found=True,
            path=[start],
            visited_order=[start],
            nodes_explored=1,
            path_length=0,
            path_cost=0.0,
            compute_time_ms=(time.perf_counter() - t0) * 1000.0,
        )

    counter = 0
    start_h = heuristic_distance(start, goal, heuristic)
    # Priority tuple: (f_score, h_score, tie_breaker, coord)
    open_heap: List[Tuple[float, float, int, Coord]] = [(start_h, start_h, counter, start)]
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    g_score: Dict[Coord, float] = {start: 0.0}
    closed_set: Set[Coord] = set()
    visited_order: List[Coord] = []

    found = False
    while open_heap:
        _, _, _, current = heapq.heappop(open_heap)
        if current in closed_set:
            continue

        closed_set.add(current)
        visited_order.append(current)

        if current == goal:
            found = True
            break

        current_g = g_score[current]
        for neighbor in get_neighbors(grid, current):
            if neighbor in closed_set:
                continue
            step_cost = get_tile_cost(grid[neighbor[0]][neighbor[1]])
            tentative_g = current_g + step_cost

            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                h_val = heuristic_distance(neighbor, goal, heuristic)
                f_val = tentative_g + h_val
                counter += 1
                heapq.heappush(open_heap, (f_val, h_val, counter, neighbor))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    path = reconstruct_path(came_from, goal) if found else []
    return PathResult(
        algorithm="A*",
        heuristic=heuristic,
        found=found,
        path=path,
        visited_order=visited_order,
        frontier_final={item[3] for item in open_heap if item[3] not in closed_set},
        nodes_explored=len(visited_order),
        path_length=max(0, len(path) - 1),
        path_cost=calculate_path_cost(grid, path) if found else 0.0,
        compute_time_ms=elapsed_ms,
    )


def find_path(
    algorithm: str,
    grid: Grid,
    start: Coord,
    goal: Coord,
    heuristic: str = "manhattan",
) -> PathResult:
    """Dispatcher utama untuk menjalankan algoritma pathfinding berdasarkan nama."""
    algo = algorithm.upper().strip()
    if algo == "BFS":
        return bfs(grid, start, goal)
    if algo == "DFS":
        return dfs(grid, start, goal)
    if algo == "GBFS":
        return gbfs(grid, start, goal, heuristic=heuristic)
    if algo in ("A*", "ASTAR", "A-STAR"):
        return astar(grid, start, goal, heuristic=heuristic)
    raise ValueError(f"Algoritma tidak dikenal: {algorithm}")
