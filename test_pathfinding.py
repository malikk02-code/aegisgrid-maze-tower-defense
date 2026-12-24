"""Pengujian otomatis untuk algoritma pathfinding dan mekanik anti-blokir Maze Tower Defense."""

from __future__ import annotations

import unittest

from algorithms import astar, bfs, dfs, find_path, gbfs
from config import TILE_ACID, TILE_BASE, TILE_EMPTY, TILE_MUD, TILE_SPAWN, TILE_WALL
from game_engine import GameEngine
from maps import build_spiral_trap, build_swamp_shortcut


class TestPathfindingAlgorithms(unittest.TestCase):
    def test_swamp_shortcut_astar_beats_bfs_cost(self) -> None:
        preset = build_swamp_shortcut()
        res_bfs = bfs(preset.grid, preset.spawn, preset.base)
        res_dfs = dfs(preset.grid, preset.spawn, preset.base)
        res_gbfs = gbfs(preset.grid, preset.spawn, preset.base)
        res_astar = astar(preset.grid, preset.spawn, preset.base)

        for res in (res_bfs, res_dfs, res_gbfs, res_astar):
            self.assertTrue(res.found)
            self.assertEqual(res.path[0], preset.spawn)
            self.assertEqual(res.path[-1], preset.base)

        # BFS minimum steps, A* minimum terrain cost
        self.assertLessEqual(res_bfs.path_length, res_astar.path_length)
        self.assertLess(res_astar.path_cost, res_bfs.path_cost)
        self.assertLess(res_astar.path_cost, res_gbfs.path_cost)

    def test_concave_trap_astar_optimal_and_valid(self) -> None:
        preset = build_spiral_trap()
        res_bfs = bfs(preset.grid, preset.spawn, preset.base)
        res_astar_man = astar(preset.grid, preset.spawn, preset.base, heuristic="manhattan")
        res_astar_euc = astar(preset.grid, preset.spawn, preset.base, heuristic="euclidean")

        self.assertTrue(res_bfs.found)
        self.assertTrue(res_astar_man.found)
        self.assertTrue(res_astar_euc.found)
        # Kedua heuristik admissible wajib menghasilkan optimal cost yang sama
        self.assertAlmostEqual(res_astar_man.path_cost, res_astar_euc.path_cost)
        self.assertLessEqual(res_astar_man.path_cost, res_bfs.path_cost)

    def test_unsolvable_grid_returns_not_found(self) -> None:
        grid = [
            [TILE_SPAWN, TILE_WALL, TILE_BASE],
            [TILE_EMPTY, TILE_WALL, TILE_EMPTY],
            [TILE_EMPTY, TILE_WALL, TILE_EMPTY],
        ]
        for algo in ("BFS", "DFS", "GBFS", "A*"):
            res = find_path(algo, grid, (0, 0), (0, 2))
            self.assertFalse(res.found)
            self.assertEqual(res.path, [])

    def test_weighted_detour_small_grid(self) -> None:
        # Baris 0 lewat Acid (cost 8+1=9), baris 1-2 lewat Empty (cost 1+1+1+1=4)
        grid = [
            [TILE_SPAWN, TILE_ACID, TILE_BASE],
            [TILE_EMPTY, TILE_MUD, TILE_EMPTY],
            [TILE_EMPTY, TILE_EMPTY, TILE_EMPTY],
        ]
        res_bfs = bfs(grid, (0, 0), (0, 2))
        res_astar = astar(grid, (0, 0), (0, 2))
        self.assertEqual(res_bfs.path_length, 2)
        self.assertEqual(res_bfs.path_cost, 9.0)
        self.assertEqual(res_astar.path_cost, 6.0)

    def test_anti_block_prevents_sealing_base(self) -> None:
        engine = GameEngine()
        engine.sandbox_mode = True
        engine.load_preset(3)  # Open Field: base di (8, 22)
        r, c = engine.base
        # Tutup 3 sisi Base, lalu coba tutup sisi terakhir -> harus ditolak
        self.assertTrue(engine.place_tile((r - 1, c), "wall"))
        self.assertTrue(engine.place_tile((r + 1, c), "wall"))
        self.assertTrue(engine.place_tile((r, c + 1), "wall"))
        self.assertFalse(engine.place_tile((r, c - 1), "wall"))

    def test_wave_speed_multiplier_accelerates_simulation(self) -> None:
        e_slow = GameEngine()
        e_fast = GameEngine()
        e_fast.cycle_speed()  # 2x
        e_fast.cycle_speed()  # 3x
        self.assertEqual(e_fast.game_speed, 3.0)

        e_slow.start_next_wave()
        e_fast.start_next_wave()
        for _ in range(60):  # 1 detik real-time
            e_slow.update(1 / 60)
            e_fast.update(1 / 60)

        # Pada kecepatan 3x, musuh yang sudah spawn harus lebih banyak & melaju lebih jauh
        self.assertGreater(len(e_fast.enemies), len(e_slow.enemies))


if __name__ == "__main__":
    unittest.main()
