"""Engine inti Maze Tower Defense: state peta, musuh, tower, wave, dan dynamic re-pathing."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Dict, List, Optional, Tuple

from algorithms import PathResult, bfs, find_path
from config import (
    ALGORITHMS,
    BUILD_TOOLS,
    GRID_COLS,
    GRID_ROWS,
    HEURISTICS,
    STARTING_BASE_HP,
    STARTING_GOLD,
    TILE_ACID,
    TILE_BASE,
    TILE_DPS,
    TILE_EMPTY,
    TILE_MUD,
    TILE_SIZE,
    TILE_SPAWN,
    TILE_SPEED_MULT,
    TILE_TOWER,
    TILE_WALL,
    TOWER_DAMAGE,
    TOWER_FIRE_COOLDOWN,
    TOWER_RANGE_TILES,
    is_walkable,
)
from maps import MapPreset, build_random_maze, get_all_presets

Coord = Tuple[int, int]
SPEED_LEVELS: Tuple[float, ...] = (1.0, 2.0, 3.0, 4.0)


def cell_to_world(coord: Coord) -> Tuple[float, float]:
    """Konversi koordinat grid (row, col) ke titik tengah piksel (x, y) relatif ke kanvas peta."""
    r, c = coord
    return (c + 0.5) * TILE_SIZE, (r + 0.5) * TILE_SIZE


def world_to_cell(x: float, y: float) -> Coord:
    """Konversi posisi piksel (x, y) relatif ke kanvas peta menjadi koordinat grid (row, col)."""
    c = int(x // TILE_SIZE)
    r = int(y // TILE_SIZE)
    r = max(0, min(GRID_ROWS - 1, r))
    c = max(0, min(GRID_COLS - 1, c))
    return (r, c)


@dataclass
class Enemy:
    x: float
    y: float
    hp: float
    max_hp: float
    base_speed: float  # piksel per detik
    reward: int
    enemy_type: str
    path: List[Coord] = field(default_factory=list)
    path_index: int = 0
    hit_flash: float = 0.0
    acid_flash: float = 0.0
    alive: bool = True
    reached_base: bool = False
    radius: float = 11.0

    @property
    def cell(self) -> Coord:
        return world_to_cell(self.x, self.y)


@dataclass
class Tower:
    row: int
    col: int
    range_px: float = TOWER_RANGE_TILES * TILE_SIZE
    damage: float = TOWER_DAMAGE
    cooldown: float = TOWER_FIRE_COOLDOWN
    timer: float = 0.0
    angle: float = 0.0
    kills: int = 0

    @property
    def pos(self) -> Tuple[float, float]:
        return cell_to_world((self.row, self.col))


@dataclass
class LaserBeam:
    start: Tuple[float, float]
    end: Tuple[float, float]
    ttl: float = 0.12
    max_ttl: float = 0.12


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    ttl: float
    max_ttl: float
    radius: float = 3.0


class GameEngine:
    """Mengelola seluruh logika simulasi game dan sinkronisasi pathfinding."""

    def __init__(self) -> None:
        self.random_seed_counter = 42
        self.presets: List[MapPreset] = get_all_presets(self.random_seed_counter)
        self.preset_index = 0

        self.algorithm: str = "A*"
        self.heuristic: str = "manhattan"
        self.selected_tool: str = "wall"
        self.show_xray: bool = True
        self.sandbox_mode: bool = False
        self.paused: bool = False
        self.game_over: bool = False
        self.speed_index: int = 0

        # State peta & entitas
        self.grid: List[List[int]] = []
        self.spawn: Coord = (8, 1)
        self.base: Coord = (8, 22)
        self.map_name: str = ""
        self.map_desc: str = ""

        self.gold: int = STARTING_GOLD
        self.base_hp: int = STARTING_BASE_HP
        self.max_base_hp: int = STARTING_BASE_HP
        self.wave: int = 0
        self.score: int = 0
        self.total_kills: int = 0

        self.enemies: List[Enemy] = []
        self.towers: Dict[Coord, Tower] = {}
        self.beams: List[LaserBeam] = []
        self.particles: List[Particle] = []

        # Antrian spawn wave
        self.spawn_queue: List[str] = []
        self.spawn_timer: float = 0.0
        self.spawn_interval: float = 0.65

        # Hasil pathfinding & perbandingan 4 algoritma
        self.preview_result: PathResult = PathResult(
            algorithm=self.algorithm, heuristic=self.heuristic, found=False
        )
        self.comparison_results: Dict[str, PathResult] = {}

        # State animasi pencarian step-by-step
        self.anim_active: bool = False
        self.anim_progress: float = 0.0
        self.anim_nodes_per_sec: float = 160.0

        # Toast notifikasi
        self.toast_text: str = ""
        self.toast_color: Tuple[int, int, int] = (56, 189, 248)
        self.toast_timer: float = 0.0

        self.load_preset(0)

    def notify(self, text: str, color: Tuple[int, int, int] = (56, 189, 248), duration: float = 2.4) -> None:
        self.toast_text = text
        self.toast_color = color
        self.toast_timer = duration

    def load_preset(self, index: int) -> None:
        self.preset_index = index % len(self.presets)
        if self.preset_index == len(self.presets) - 1:
            # Regenerate random maze dengan seed baru setiap kali dipilih
            self.random_seed_counter += 1
            self.presets[self.preset_index] = build_random_maze(seed=self.random_seed_counter)

        preset = self.presets[self.preset_index]
        self.grid = [row[:] for row in preset.grid]
        self.spawn = preset.spawn
        self.base = preset.base
        self.map_name = preset.name
        self.map_desc = preset.description

        self.gold = STARTING_GOLD
        self.base_hp = STARTING_BASE_HP
        self.max_base_hp = STARTING_BASE_HP
        self.wave = 0
        self.score = 0
        self.total_kills = 0
        self.game_over = False
        self.paused = False

        self.enemies.clear()
        self.towers.clear()
        self.beams.clear()
        self.particles.clear()
        self.spawn_queue.clear()
        self.anim_active = False

        self.recompute_all_paths(repath_enemies=False)
        self.notify(f"Peta dimuat: {self.map_name}")

    def next_preset(self) -> None:
        self.load_preset(self.preset_index + 1)

    def reset_current_map(self) -> None:
        self.load_preset(self.preset_index)

    def set_algorithm(self, algo: str) -> None:
        if algo in ALGORITHMS and algo != self.algorithm:
            self.algorithm = algo
            self.anim_active = False
            self.recompute_all_paths(repath_enemies=True)
            h_note = f" ({self.heuristic})" if algo in ("GBFS", "A*") else ""
            self.notify(f"Algoritma aktif: {algo}{h_note}")

    def toggle_heuristic(self) -> None:
        idx = (HEURISTICS.index(self.heuristic) + 1) % len(HEURISTICS)
        self.heuristic = HEURISTICS[idx]
        self.recompute_all_paths(repath_enemies=True)
        self.notify(f"Heuristik: {self.heuristic.capitalize()}")

    def toggle_xray(self) -> None:
        self.show_xray = not self.show_xray
        self.notify(f"X-Ray Pathfinding: {'ON' if self.show_xray else 'OFF'}")

    def toggle_sandbox(self) -> None:
        self.sandbox_mode = not self.sandbox_mode
        self.notify(
            "Mode Sandbox Demo: ON (Gold Tak Terbatas)"
            if self.sandbox_mode
            else "Mode Sandbox Demo: OFF"
        )

    @property
    def game_speed(self) -> float:
        return SPEED_LEVELS[self.speed_index]

    def cycle_speed(self) -> None:
        self.speed_index = (self.speed_index + 1) % len(SPEED_LEVELS)
        spd = self.game_speed
        self.notify(f"Kecepatan Wave: {spd:.0f}x", (56, 189, 248))

    def adjust_speed(self, delta: int) -> None:
        new_idx = max(0, min(len(SPEED_LEVELS) - 1, self.speed_index + delta))
        if new_idx != self.speed_index:
            self.speed_index = new_idx
            self.notify(f"Kecepatan Wave: {self.game_speed:.0f}x", (56, 189, 248))

    def toggle_pause(self) -> None:
        if not self.game_over:
            self.paused = not self.paused
            self.notify("Simulasi Dijeda" if self.paused else "Simulasi Dilanjutkan")

    def start_search_animation(self) -> None:
        """Memulai animasi eksplorasi node demi node untuk algoritma aktif."""
        self.recompute_all_paths(repath_enemies=False)
        self.show_xray = True
        self.anim_active = True
        self.anim_progress = 1.0
        total_nodes = max(1, self.preview_result.nodes_explored)
        # Target durasi animasi ~1.8 detik agar nyaman ditonton di demo
        self.anim_nodes_per_sec = max(35.0, min(260.0, total_nodes / 1.8))
        self.notify(f"Animasi pencarian {self.algorithm} dimulai...")

    def recompute_all_paths(self, repath_enemies: bool = True) -> None:
        """Menghitung ulang perbandingan 4 algoritma dan jalur seluruh musuh aktif."""
        self.comparison_results.clear()
        for algo in ALGORITHMS:
            res = find_path(algo, self.grid, self.spawn, self.base, heuristic=self.heuristic)
            self.comparison_results[algo] = res

        self.preview_result = self.comparison_results[self.algorithm]

        if repath_enemies:
            for enemy in self.enemies:
                if not enemy.alive:
                    continue
                cur_cell = enemy.cell
                if not is_walkable(self.grid[cur_cell[0]][cur_cell[1]]):
                    continue
                res = find_path(
                    self.algorithm, self.grid, cur_cell, self.base, heuristic=self.heuristic
                )
                if res.found and res.path:
                    enemy.path = res.path
                    enemy.path_index = 1 if len(res.path) > 1 else 0

    def _has_enemy_at(self, coord: Coord) -> bool:
        return any(e.alive and e.cell == coord for e in self.enemies)

    def place_tile(self, coord: Coord, tool_key: Optional[str] = None) -> bool:
        """Memasang Wall, Tower, Mud, atau Acid dengan validasi anti-blokir & gold."""
        if self.game_over:
            return False

        tool_name = tool_key or self.selected_tool
        tool = BUILD_TOOLS[tool_name]
        target_tile = tool["tile"]
        cost = tool["cost"]
        r, c = coord

        if not (0 <= r < GRID_ROWS and 0 <= c < GRID_COLS):
            return False

        current_tile = self.grid[r][c]
        if current_tile in (TILE_SPAWN, TILE_BASE):
            self.notify("Tidak bisa membangun di Spawn atau Base!", (239, 68, 68))
            return False

        if current_tile == target_tile:
            return False

        if target_tile in (TILE_WALL, TILE_TOWER) and self._has_enemy_at(coord):
            self.notify("Ada musuh di petak tersebut!", (250, 204, 21))
            return False

        # Hitung biaya bersih (beri refund jika menimpa tile non-empty)
        refund = self._tile_refund(current_tile)
        net_cost = cost - refund
        if not self.sandbox_mode and self.gold < net_cost:
            self.notify(f"Gold tidak cukup! Butuh {net_cost}G", (239, 68, 68))
            return False

        # Uji anti-block jika tile bersifat penghalang
        old_tile = current_tile
        self.grid[r][c] = target_tile

        if target_tile in (TILE_WALL, TILE_TOWER):
            if not bfs(self.grid, self.spawn, self.base).found:
                self.grid[r][c] = old_tile
                self.notify("Ditolak: Jalur Spawn ke Base tidak boleh tertutup!", (239, 68, 68))
                return False

            # Pastikan tidak ada musuh aktif yang terkurung
            for enemy in self.enemies:
                if enemy.alive and not bfs(self.grid, enemy.cell, self.base).found:
                    self.grid[r][c] = old_tile
                    self.notify("Ditolak: Tidak boleh mengurung musuh!", (239, 68, 68))
                    return False

        # Commit perubahan
        if not self.sandbox_mode:
            self.gold -= net_cost

        if old_tile == TILE_TOWER and coord in self.towers:
            del self.towers[coord]
        if target_tile == TILE_TOWER:
            self.towers[coord] = Tower(row=r, col=c)

        self._spawn_particles(*cell_to_world(coord), (148, 163, 184), count=6)
        self.anim_active = False
        self.recompute_all_paths(repath_enemies=True)
        return True

    def remove_tile(self, coord: Coord) -> bool:
        """Menghapus tile dan mengembalikan sebagian gold."""
        if self.game_over:
            return False

        r, c = coord
        if not (0 <= r < GRID_ROWS and 0 <= c < GRID_COLS):
            return False

        current_tile = self.grid[r][c]
        if current_tile in (TILE_EMPTY, TILE_SPAWN, TILE_BASE):
            return False

        refund = self._tile_refund(current_tile)
        self.grid[r][c] = TILE_EMPTY
        if current_tile == TILE_TOWER and coord in self.towers:
            del self.towers[coord]

        if not self.sandbox_mode:
            self.gold += refund

        self._spawn_particles(*cell_to_world(coord), (250, 204, 21), count=5)
        self.anim_active = False
        self.recompute_all_paths(repath_enemies=True)
        return True

    @staticmethod
    def _tile_refund(tile: int) -> int:
        for tool in BUILD_TOOLS.values():
            if tool["tile"] == tile:
                return int(tool["refund"])
        return 0

    def start_next_wave(self) -> None:
        """Memulai gelombang musuh berikutnya."""
        if self.game_over:
            self.reset_current_map()
            return

        self.paused = False
        self.wave += 1
        base_count = 6 + self.wave * 2
        queue: List[str] = []
        for i in range(base_count):
            if self.wave >= 3 and i % 4 == 3:
                queue.append("tank")
            elif self.wave >= 2 and i % 3 == 2:
                queue.append("swarm")
            else:
                queue.append("scout")
        self.spawn_queue.extend(queue)
        self.spawn_timer = 0.05
        self.notify(f"Wave {self.wave} dimulai! ({len(queue)} musuh)", (52, 211, 153))

    def _spawn_enemy(self, enemy_type: str) -> None:
        sx, sy = cell_to_world(self.spawn)
        scale = 1.0 + (self.wave - 1) * 0.18
        if enemy_type == "tank":
            hp = 145.0 * scale
            speed = 62.0
            reward = 22
            radius = 13.5
        elif enemy_type == "swarm":
            hp = 52.0 * scale
            speed = 115.0
            reward = 10
            radius = 9.0
        else:  # scout
            hp = 82.0 * scale
            speed = 88.0
            reward = 14
            radius = 11.0

        path = list(self.preview_result.path)
        enemy = Enemy(
            x=sx,
            y=sy,
            hp=hp,
            max_hp=hp,
            base_speed=speed,
            reward=reward,
            enemy_type=enemy_type,
            path=path,
            path_index=1 if len(path) > 1 else 0,
            radius=radius,
        )
        self.enemies.append(enemy)

    def _spawn_particles(
        self, x: float, y: float, color: Tuple[int, int, int], count: int = 8
    ) -> None:
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(25.0, 95.0)
            ttl = random.uniform(0.18, 0.42)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    color=color,
                    ttl=ttl,
                    max_ttl=ttl,
                    radius=random.uniform(2.0, 4.0),
                )
            )

    def update(self, dt: float) -> None:
        """Memperbarui seluruh simulasi per frame."""
        dt = min(dt, 0.05)

        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        # Animasi pencarian tetap jalan meskipun game sedang tidak ada wave
        if self.anim_active:
            total_nodes = len(self.preview_result.visited_order)
            self.anim_progress += self.anim_nodes_per_sec * dt
            if self.anim_progress >= total_nodes:
                self.anim_progress = float(total_nodes)
                self.anim_active = False
                self.notify(
                    f"Animasi selesai: {self.preview_result.nodes_explored} node dieksplorasi",
                    (52, 211, 153),
                )

        if self.paused or self.game_over:
            return

        # Sub-stepping sesuai game_speed agar simulasi 2x-4x tetap presisi
        steps = max(1, int(round(self.game_speed)))
        for _ in range(steps):
            if self.game_over:
                break
            self._step_simulation(dt)

    def _step_simulation(self, dt: float) -> None:
        """Satu langkah simulasi wave, musuh, menara, dan efek."""
        # 1. Spawn musuh dari antrian wave
        if self.spawn_queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0.0:
                enemy_type = self.spawn_queue.pop(0)
                self._spawn_enemy(enemy_type)
                self.spawn_timer = self.spawn_interval

        # 2. Gerakkan musuh mengikuti jalur algoritma aktif
        for enemy in self.enemies:
            if not enemy.alive:
                continue

            enemy.hit_flash = max(0.0, enemy.hit_flash - dt)
            enemy.acid_flash = max(0.0, enemy.acid_flash - dt)

            cur_r, cur_c = enemy.cell
            cur_tile = self.grid[cur_r][cur_c]
            speed_mult = TILE_SPEED_MULT.get(cur_tile, 1.0)

            # Efek damage dari Acid
            dps = TILE_DPS.get(cur_tile, 0.0)
            if dps > 0.0:
                enemy.hp -= dps * dt
                enemy.acid_flash = 0.15
                if enemy.hp <= 0:
                    enemy.alive = False
                    self.total_kills += 1
                    self.score += enemy.reward * 5
                    if not self.sandbox_mode:
                        self.gold += enemy.reward
                    self._spawn_particles(enemy.x, enemy.y, (34, 197, 94), count=10)
                    continue

            move_dist = enemy.base_speed * speed_mult * dt
            while move_dist > 0 and enemy.path_index < len(enemy.path):
                tx, ty = cell_to_world(enemy.path[enemy.path_index])
                dx = tx - enemy.x
                dy = ty - enemy.y
                dist = math.hypot(dx, dy)
                if dist <= move_dist:
                    enemy.x, enemy.y = tx, ty
                    move_dist -= dist
                    enemy.path_index += 1
                else:
                    enemy.x += (dx / dist) * move_dist
                    enemy.y += (dy / dist) * move_dist
                    move_dist = 0.0

            # Cek apakah mencapai Base
            if enemy.path_index >= len(enemy.path):
                enemy.alive = False
                enemy.reached_base = True
                dmg = 2 if enemy.enemy_type == "tank" else 1
                self.base_hp = max(0, self.base_hp - dmg)
                self._spawn_particles(enemy.x, enemy.y, (239, 68, 68), count=14)
                if self.base_hp <= 0:
                    self.game_over = True
                    self.notify("BASE HANCUR! Tekan Space atau C untuk ulang.", (239, 68, 68), 5.0)

        # 3. Logika menara menembak musuh terdekat di jangkauan
        for tower in self.towers.values():
            tower.timer = max(0.0, tower.timer - dt)
            tx, ty = tower.pos

            target: Optional[Enemy] = None
            best_progress = -1.0
            for enemy in self.enemies:
                if not enemy.alive:
                    continue
                dist = math.hypot(enemy.x - tx, enemy.y - ty)
                if dist <= tower.range_px:
                    # Prioritaskan musuh yang paling dekat ke Base (path_index tertinggi)
                    progress = enemy.path_index / max(1, len(enemy.path))
                    if progress > best_progress:
                        best_progress = progress
                        target = enemy

            if target is not None:
                tower.angle = math.atan2(target.y - ty, target.x - tx)
                if tower.timer <= 0.0:
                    tower.timer = tower.cooldown
                    target.hp -= tower.damage
                    target.hit_flash = 0.12
                    self.beams.append(LaserBeam(start=(tx, ty), end=(target.x, target.y)))
                    self._spawn_particles(target.x, target.y, (165, 180, 252), count=4)

                    if target.hp <= 0:
                        target.alive = False
                        tower.kills += 1
                        self.total_kills += 1
                        self.score += target.reward * 5
                        if not self.sandbox_mode:
                            self.gold += target.reward
                        self._spawn_particles(target.x, target.y, (245, 158, 11), count=12)

        # Bersihkan entitas selesai
        self.enemies = [e for e in self.enemies if e.alive]

        for beam in self.beams:
            beam.ttl -= dt
        self.beams = [b for b in self.beams if b.ttl > 0]

        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.ttl -= dt
        self.particles = [p for p in self.particles if p.ttl > 0]
