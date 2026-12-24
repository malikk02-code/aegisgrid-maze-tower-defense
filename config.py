"""Konfigurasi global, konstanta tile, warna, dan parameter game Maze Tower Defense."""

from __future__ import annotations

# Dimensi Grid & Layar
GRID_COLS = 24
GRID_ROWS = 16
TILE_SIZE = 40

TOP_BAR_HEIGHT = 44
PANEL_WIDTH = 340
MAP_WIDTH = GRID_COLS * TILE_SIZE      # 960
MAP_HEIGHT = GRID_ROWS * TILE_SIZE     # 640
WINDOW_WIDTH = MAP_WIDTH + PANEL_WIDTH # 1300
WINDOW_HEIGHT = MAP_HEIGHT + TOP_BAR_HEIGHT  # 684
FPS = 60

# Tipe Tile
TILE_EMPTY = 0
TILE_WALL = 1
TILE_MUD = 2
TILE_ACID = 3
TILE_TOWER = 4
TILE_SPAWN = 5
TILE_BASE = 6

# Bobot (cost) perpindahan untuk pathfinding berbobot (A*)
TILE_COSTS: dict[int, float] = {
    TILE_EMPTY: 1.0,
    TILE_MUD: 4.0,
    TILE_ACID: 8.0,
    TILE_SPAWN: 1.0,
    TILE_BASE: 1.0,
}

# Pengali kecepatan musuh pada tiap jenis tile
TILE_SPEED_MULT: dict[int, float] = {
    TILE_EMPTY: 1.0,
    TILE_MUD: 0.50,
    TILE_ACID: 0.40,
    TILE_SPAWN: 1.0,
    TILE_BASE: 1.0,
}

# Damage per detik pada tile hazard
TILE_DPS: dict[int, float] = {
    TILE_ACID: 10.0,
}

# Biaya pembangunan & refund
BUILD_TOOLS: dict[str, dict] = {
    "wall": {
        "label": "Wall",
        "key": "Q",
        "tile": TILE_WALL,
        "cost": 10,
        "refund": 8,
        "desc": "Blokir jalur musuh",
    },
    "tower": {
        "label": "Tower",
        "key": "W",
        "tile": TILE_TOWER,
        "cost": 50,
        "refund": 35,
        "desc": "Blokir + tembak laser",
    },
    "mud": {
        "label": "Mud",
        "key": "E",
        "tile": TILE_MUD,
        "cost": 15,
        "refund": 10,
        "desc": "Cost 4 | Slow 50%",
    },
    "acid": {
        "label": "Acid",
        "key": "R",
        "tile": TILE_ACID,
        "cost": 25,
        "refund": 18,
        "desc": "Cost 8 | Slow + Burn",
    },
}

# Parameter gameplay awal
STARTING_GOLD = 260
STARTING_BASE_HP = 20
TOWER_RANGE_TILES = 3.3
TOWER_DAMAGE = 28.0
TOWER_FIRE_COOLDOWN = 0.55

# Algoritma yang didukung
ALGORITHMS = ["BFS", "DFS", "GBFS", "A*"]
HEURISTICS = ["manhattan", "euclidean"]

# Palet Warna (Dark Tactical Neon)
COLOR_BG = (13, 17, 23)
COLOR_TOP_BAR = (18, 24, 34)
COLOR_PANEL = (20, 26, 36)
COLOR_CARD = (28, 36, 50)
COLOR_CARD_BORDER = (48, 60, 82)
COLOR_GRID_LINE = (28, 37, 52)

COLOR_EMPTY = (17, 24, 39)
COLOR_WALL = (58, 72, 94)
COLOR_WALL_TOP = (86, 104, 132)
COLOR_MUD = (92, 64, 46)
COLOR_MUD_DETAIL = (120, 86, 62)
COLOR_ACID = (20, 83, 45)
COLOR_ACID_GLOW = (34, 197, 94)
COLOR_SPAWN = (6, 182, 212)
COLOR_BASE = (245, 158, 11)
COLOR_TOWER_BASE = (49, 46, 129)
COLOR_TOWER_TURRET = (129, 140, 248)
COLOR_LASER = (165, 180, 252)

COLOR_TEXT = (241, 245, 249)
COLOR_TEXT_DIM = (148, 163, 184)
COLOR_DANGER = (239, 68, 68)
COLOR_SUCCESS = (34, 197, 94)
COLOR_WARNING = (250, 204, 21)

ALGO_COLORS: dict[str, tuple[int, int, int]] = {
    "BFS": (56, 189, 248),   # Sky blue
    "DFS": (244, 114, 182),  # Pink
    "GBFS": (250, 204, 21),  # Yellow
    "A*": (52, 211, 153),    # Emerald
}


def is_walkable(tile_value: int) -> bool:
    """Mengembalikan True jika musuh dapat melewati tile tersebut."""
    return tile_value not in (TILE_WALL, TILE_TOWER)


def get_tile_cost(tile_value: int) -> float:
    """Mengembalikan bobot (cost) perpindahan untuk tile."""
    return TILE_COSTS.get(tile_value, 1.0)
