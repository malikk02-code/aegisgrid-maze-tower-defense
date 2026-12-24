"""Preset peta dan generator labirin acak untuk game dan benchmark."""

from __future__ import annotations

from dataclasses import dataclass
import random
from typing import List, Tuple

from algorithms import bfs
from config import (
    GRID_COLS,
    GRID_ROWS,
    TILE_ACID,
    TILE_BASE,
    TILE_EMPTY,
    TILE_MUD,
    TILE_SPAWN,
    TILE_WALL,
)

Coord = Tuple[int, int]


@dataclass
class MapPreset:
    name: str
    description: str
    grid: List[List[int]]
    spawn: Coord
    base: Coord


def _empty_grid(rows: int = GRID_ROWS, cols: int = GRID_COLS) -> List[List[int]]:
    return [[TILE_EMPTY for _ in range(cols)] for _ in range(rows)]


def _set_rect(
    grid: List[List[int]], r1: int, c1: int, r2: int, c2: int, tile: int
) -> None:
    rows = len(grid)
    cols = len(grid[0])
    for r in range(max(0, r1), min(rows, r2 + 1)):
        for c in range(max(0, c1), min(cols, c2 + 1)):
            grid[r][c] = tile


def build_swamp_shortcut() -> MapPreset:
    """Jalur tengah singkat penuh Acid & Mud; jalur atas/bawah lebih jauh tapi aman."""
    grid = _empty_grid()
    spawn = (8, 1)
    base = (8, 22)

    # Sekat horizontal membentuk 3 koridor (atas, tengah hazard, bawah)
    _set_rect(grid, 5, 5, 5, 18, TILE_WALL)
    _set_rect(grid, 11, 5, 11, 18, TILE_WALL)

    # Beberapa pilar penambah variasi di koridor atas & bawah
    _set_rect(grid, 1, 9, 3, 9, TILE_WALL)
    _set_rect(grid, 2, 14, 4, 14, TILE_WALL)
    _set_rect(grid, 12, 11, 14, 11, TILE_WALL)
    _set_rect(grid, 13, 16, 15, 16, TILE_WALL)

    # Koridor tengah diisi Acid & Mud (BFS/GBFS tetap menerobos, A* memutar!)
    _set_rect(grid, 6, 7, 10, 16, TILE_ACID)
    _set_rect(grid, 6, 5, 10, 6, TILE_MUD)
    _set_rect(grid, 6, 17, 10, 18, TILE_MUD)

    # Sedikit lumpur di koridor bawah agar koridor atas jadi rute termurah
    _set_rect(grid, 12, 13, 14, 14, TILE_MUD)

    grid[spawn[0]][spawn[1]] = TILE_SPAWN
    grid[base[0]][base[1]] = TILE_BASE
    return MapPreset(
        name="1. Swamp Shortcut",
        description="Koridor tengah penuh Acid (cost 8): uji A* vs BFS/GBFS",
        grid=grid,
        spawn=spawn,
        base=base,
    )


def build_spiral_trap() -> MapPreset:
    """Rintangan cekung berbentuk U yang menjebak algoritma greedy (GBFS)."""
    grid = _empty_grid()
    spawn = (8, 1)
    base = (8, 22)

    # Kantong jebakan U menghadap ke Spawn (kiri)
    _set_rect(grid, 3, 7, 3, 16, TILE_WALL)
    _set_rect(grid, 12, 7, 12, 16, TILE_WALL)
    _set_rect(grid, 3, 16, 12, 16, TILE_WALL)

    # Sekat dalam agar GBFS terpancing masuk lebih dalam
    _set_rect(grid, 6, 10, 6, 14, TILE_WALL)
    _set_rect(grid, 9, 10, 9, 14, TILE_WALL)
    _set_rect(grid, 6, 14, 9, 14, TILE_WALL)

    # Rintangan kedua di sisi kanan
    _set_rect(grid, 0, 19, 6, 19, TILE_WALL)
    _set_rect(grid, 10, 19, 15, 19, TILE_WALL)

    # Hazard di celah atas agar A* mempertimbangkan jalur bawah
    _set_rect(grid, 1, 13, 2, 16, TILE_ACID)
    _set_rect(grid, 13, 11, 14, 13, TILE_MUD)

    grid[spawn[0]][spawn[1]] = TILE_SPAWN
    grid[base[0]][base[1]] = TILE_BASE
    return MapPreset(
        name="2. Concave Trap",
        description="Rintangan cekung U: menguji heuristik GBFS vs A*",
        grid=grid,
        spawn=spawn,
        base=base,
    )


def build_twin_corridors() -> MapPreset:
    """Peta strategis Tower Defense dengan banyak ruang untuk mazing."""
    grid = _empty_grid()
    spawn = (2, 1)
    base = (13, 22)

    # Sekat zig-zag terbuka (cocok dipasangi tower & wall)
    _set_rect(grid, 0, 6, 10, 6, TILE_WALL)
    _set_rect(grid, 5, 12, 15, 12, TILE_WALL)
    _set_rect(grid, 0, 18, 9, 18, TILE_WALL)

    # Celah pintas berisiko tinggi (Acid)
    grid[4][6] = TILE_ACID
    grid[5][6] = TILE_ACID
    grid[10][12] = TILE_ACID
    grid[11][12] = TILE_ACID
    grid[4][18] = TILE_MUD
    grid[5][18] = TILE_MUD

    # Tambahan lumpur di belokan
    _set_rect(grid, 11, 7, 13, 9, TILE_MUD)
    _set_rect(grid, 2, 13, 4, 15, TILE_MUD)

    grid[spawn[0]][spawn[1]] = TILE_SPAWN
    grid[base[0]][base[1]] = TILE_BASE
    return MapPreset(
        name="3. Zig-Zag Fortress",
        description="Peta strategis dengan jalur pintas Acid dan ruang mazing",
        grid=grid,
        spawn=spawn,
        base=base,
    )


def build_open_field() -> MapPreset:
    """Medan terbuka kosong untuk demo membangun labirin dari nol secara live."""
    grid = _empty_grid()
    spawn = (8, 1)
    base = (8, 22)
    grid[spawn[0]][spawn[1]] = TILE_SPAWN
    grid[base[0]][base[1]] = TILE_BASE
    return MapPreset(
        name="4. Open Field",
        description="Medan terbuka kosong — bebas bangun labirin dari nol",
        grid=grid,
        spawn=spawn,
        base=base,
    )


def build_random_maze(
    rows: int = GRID_ROWS,
    cols: int = GRID_COLS,
    seed: int | None = None,
    wall_ratio: float = 0.28,
    mud_ratio: float = 0.12,
    acid_ratio: float = 0.08,
) -> MapPreset:
    """Menghasilkan labirin acak yang dijamin solvable dan memiliki variasi bobot."""
    rng = random.Random(seed)
    spawn = (1, 1)
    base = (rows - 2, cols - 2)

    for _ in range(100):
        grid = _empty_grid(rows, cols)
        # Buat pola sekat acak + sel acak
        for r in range(rows):
            for c in range(cols):
                if (r, c) in (spawn, base):
                    continue
                # Biarkan area kecil di sekitar spawn & base lega
                if abs(r - spawn[0]) + abs(c - spawn[1]) <= 1:
                    continue
                if abs(r - base[0]) + abs(c - base[1]) <= 1:
                    continue
                roll = rng.random()
                if roll < wall_ratio:
                    grid[r][c] = TILE_WALL
                elif roll < wall_ratio + mud_ratio:
                    grid[r][c] = TILE_MUD
                elif roll < wall_ratio + mud_ratio + acid_ratio:
                    grid[r][c] = TILE_ACID

        grid[spawn[0]][spawn[1]] = TILE_SPAWN
        grid[base[0]][base[1]] = TILE_BASE

        # Verifikasi konektivitas dengan BFS
        if bfs(grid, spawn, base).found:
            return MapPreset(
                name="5. Random Maze",
                description="Labirin prosedural acak dengan Mud & Acid",
                grid=grid,
                spawn=spawn,
                base=base,
            )

    # Fallback pasti solvable
    return build_open_field()


def get_all_presets(random_seed: int = 42) -> List[MapPreset]:
    """Mengembalikan seluruh daftar preset peta untuk game."""
    return [
        build_swamp_shortcut(),
        build_spiral_trap(),
        build_twin_corridors(),
        build_open_field(),
        build_random_maze(seed=random_seed),
    ]
