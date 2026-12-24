"""Renderer Pygame dan antarmuka HUD interaktif untuk Maze Tower Defense."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Dict, List, Optional, Tuple

import pygame

from config import (
    ALGO_COLORS,
    ALGORITHMS,
    BUILD_TOOLS,
    COLOR_ACID,
    COLOR_ACID_GLOW,
    COLOR_BASE,
    COLOR_BG,
    COLOR_CARD,
    COLOR_CARD_BORDER,
    COLOR_DANGER,
    COLOR_EMPTY,
    COLOR_GRID_LINE,
    COLOR_LASER,
    COLOR_MUD,
    COLOR_MUD_DETAIL,
    COLOR_PANEL,
    COLOR_SPAWN,
    COLOR_SUCCESS,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
    COLOR_TOP_BAR,
    COLOR_TOWER_BASE,
    COLOR_TOWER_TURRET,
    COLOR_WALL,
    COLOR_WALL_TOP,
    COLOR_WARNING,
    GRID_COLS,
    GRID_ROWS,
    MAP_HEIGHT,
    MAP_WIDTH,
    PANEL_WIDTH,
    TILE_ACID,
    TILE_BASE,
    TILE_MUD,
    TILE_SIZE,
    TILE_SPAWN,
    TILE_TOWER,
    TILE_WALL,
    TOP_BAR_HEIGHT,
    TOWER_RANGE_TILES,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from game_engine import GameEngine, cell_to_world


@dataclass
class UIButton:
    rect: pygame.Rect
    label: str
    action: Callable[[], None]
    active: bool = False
    accent: Tuple[int, int, int] = (56, 189, 248)
    sublabel: str = ""


class GameRenderer:
    """Menggambar kanvas peta, overlay X-Ray pathfinding, entitas, dan panel HUD."""

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.time_sec = 0.0
        self.buttons: List[UIButton] = []

        # Inisialisasi font sistem yang rapi
        self.font_title = pygame.font.SysFont("dejavusans", 18, bold=True)
        self.font_h2 = pygame.font.SysFont("dejavusans", 13, bold=True)
        self.font_body = pygame.font.SysFont("dejavusans", 12)
        self.font_small = pygame.font.SysFont("dejavusans", 11)
        self.font_mono = pygame.font.SysFont("dejavusansmono", 12)
        self.font_mono_bold = pygame.font.SysFont("dejavusansmono", 12, bold=True)
        self.font_big = pygame.font.SysFont("dejavusans", 34, bold=True)

        # Surface semi-transparan untuk X-Ray heatmap dan range tower
        self.overlay_surf = pygame.Surface((MAP_WIDTH, MAP_HEIGHT), pygame.SRCALPHA)

    def handle_panel_click(self, pos: Tuple[int, int]) -> bool:
        """Memproses klik pada tombol-tombol HUD. Return True jika kena tombol."""
        for btn in self.buttons:
            if btn.rect.collidepoint(pos):
                btn.action()
                return True
        return False

    def screen_to_grid(self, pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """Konversi koordinat mouse layar menjadi (row, col) jika berada di area peta."""
        mx, my = pos
        if 0 <= mx < MAP_WIDTH and TOP_BAR_HEIGHT <= my < TOP_BAR_HEIGHT + MAP_HEIGHT:
            col = mx // TILE_SIZE
            row = (my - TOP_BAR_HEIGHT) // TILE_SIZE
            return (row, col)
        return None

    def render(self, engine: GameEngine, dt: float, mouse_pos: Tuple[int, int]) -> None:
        self.time_sec += dt
        self.buttons.clear()

        self.screen.fill(COLOR_BG)
        self._draw_top_bar(engine)
        self._draw_map(engine, mouse_pos)
        self._draw_panel(engine, mouse_pos)

        if engine.game_over:
            self._draw_game_over_overlay(engine)

    # ------------------------------------------------------------------
    # Top Bar
    # ------------------------------------------------------------------
    def _draw_top_bar(self, engine: GameEngine) -> None:
        bar_rect = pygame.Rect(0, 0, WINDOW_WIDTH, TOP_BAR_HEIGHT)
        pygame.draw.rect(self.screen, COLOR_TOP_BAR, bar_rect)
        pygame.draw.line(
            self.screen, COLOR_CARD_BORDER, (0, TOP_BAR_HEIGHT - 1), (WINDOW_WIDTH, TOP_BAR_HEIGHT - 1)
        )

        title = self.font_title.render("AEGISGRID // MAZE TOWER DEFENSE", True, COLOR_TEXT)
        self.screen.blit(title, (14, 11))

        # Info peta aktif (diposisikan dinamis setelah judul agar tidak bertumpuk)
        map_lbl = self.font_body.render(
            f"Map: {engine.map_name}  —  {engine.map_desc}", True, COLOR_TEXT_DIM
        )
        self.screen.blit(map_lbl, (14 + title.get_width() + 24, 14))

        # Badge algoritma aktif di pojok kanan atas
        algo_color = ALGO_COLORS[engine.algorithm]
        badge_text = f"ACTIVE: {engine.algorithm}"
        if engine.algorithm in ("GBFS", "A*"):
            badge_text += f" ({engine.heuristic[:3].upper()})"
        badge_surf = self.font_mono_bold.render(badge_text, True, (13, 17, 23))
        badge_w = badge_surf.get_width() + 20
        badge_rect = pygame.Rect(WINDOW_WIDTH - badge_w - 14, 9, badge_w, 26)
        pygame.draw.rect(self.screen, algo_color, badge_rect, border_radius=6)
        self.screen.blit(
            badge_surf,
            (badge_rect.x + 10, badge_rect.y + (badge_rect.height - badge_surf.get_height()) // 2),
        )

        next_badge_x = badge_rect.x

        if engine.game_speed > 1.0:
            sp = self.font_mono_bold.render(f"SPEED {engine.game_speed:.0f}x", True, (56, 189, 248))
            sp_rect = pygame.Rect(next_badge_x - sp.get_width() - 22, 11, sp.get_width() + 14, 22)
            pygame.draw.rect(self.screen, (14, 42, 62), sp_rect, border_radius=5)
            pygame.draw.rect(self.screen, (56, 189, 248), sp_rect, width=1, border_radius=5)
            self.screen.blit(sp, (sp_rect.x + 7, sp_rect.y + 4))
            next_badge_x = sp_rect.x

        if engine.sandbox_mode:
            sb = self.font_small.render("SANDBOX", True, COLOR_WARNING)
            sb_rect = pygame.Rect(next_badge_x - sb.get_width() - 22, 11, sb.get_width() + 14, 22)
            pygame.draw.rect(self.screen, (55, 45, 16), sb_rect, border_radius=5)
            pygame.draw.rect(self.screen, COLOR_WARNING, sb_rect, width=1, border_radius=5)
            self.screen.blit(sb, (sb_rect.x + 7, sb_rect.y + 4))

    # ------------------------------------------------------------------
    # Map Canvas
    # ------------------------------------------------------------------
    def _draw_map(self, engine: GameEngine, mouse_pos: Tuple[int, int]) -> None:
        ox, oy = 0, TOP_BAR_HEIGHT
        self.overlay_surf.fill((0, 0, 0, 0))

        # 1. Gambar semua tile dasar
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                tile = engine.grid[r][c]
                rx = ox + c * TILE_SIZE
                ry = oy + r * TILE_SIZE
                rect = pygame.Rect(rx, ry, TILE_SIZE, TILE_SIZE)

                if tile == TILE_WALL:
                    pygame.draw.rect(self.screen, COLOR_WALL, rect)
                    inner = rect.inflate(-6, -6)
                    pygame.draw.rect(self.screen, COLOR_WALL_TOP, inner, border_radius=4)
                elif tile == TILE_MUD:
                    pygame.draw.rect(self.screen, COLOR_MUD, rect)
                    # Tekstur titik lumpur deterministik
                    pygame.draw.circle(self.screen, COLOR_MUD_DETAIL, (rx + 12, ry + 14), 5)
                    pygame.draw.circle(self.screen, COLOR_MUD_DETAIL, (rx + 27, ry + 26), 6)
                    pygame.draw.circle(self.screen, COLOR_MUD_DETAIL, (rx + 26, ry + 11), 3)
                elif tile == TILE_ACID:
                    pygame.draw.rect(self.screen, COLOR_ACID, rect)
                    pulse = 0.5 + 0.5 * math.sin(self.time_sec * 4.0 + r * 0.7 + c * 0.5)
                    rad1 = int(3 + pulse * 2.5)
                    rad2 = int(4 + (1.0 - pulse) * 2.0)
                    pygame.draw.circle(self.screen, COLOR_ACID_GLOW, (rx + 13, ry + 15), rad1, width=1)
                    pygame.draw.circle(self.screen, COLOR_ACID_GLOW, (rx + 27, ry + 25), rad2, width=1)
                elif tile == TILE_SPAWN:
                    pygame.draw.rect(self.screen, (12, 46, 58), rect)
                    pulse = int(12 + 3 * math.sin(self.time_sec * 4.5))
                    pygame.draw.circle(self.screen, COLOR_SPAWN, rect.center, pulse, width=2)
                    s_txt = self.font_mono_bold.render("S", True, COLOR_SPAWN)
                    self.screen.blit(
                        s_txt,
                        (rect.centerx - s_txt.get_width() // 2, rect.centery - s_txt.get_height() // 2),
                    )
                elif tile == TILE_BASE:
                    pygame.draw.rect(self.screen, (58, 38, 12), rect)
                    pulse = int(13 + 2.5 * math.sin(self.time_sec * 5.0))
                    pygame.draw.circle(self.screen, COLOR_BASE, rect.center, pulse, width=2)
                    b_txt = self.font_mono_bold.render("B", True, COLOR_BASE)
                    self.screen.blit(
                        b_txt,
                        (rect.centerx - b_txt.get_width() // 2, rect.centery - b_txt.get_height() // 2),
                    )
                elif tile == TILE_TOWER:
                    pygame.draw.rect(self.screen, COLOR_TOWER_BASE, rect)
                else:
                    pygame.draw.rect(self.screen, COLOR_EMPTY, rect)

                pygame.draw.rect(self.screen, COLOR_GRID_LINE, rect, width=1)

        # 2. X-Ray Overlay: Visited Nodes & Path Line
        if engine.show_xray and engine.preview_result.visited_order:
            self._draw_xray_overlay(engine)

        # 3. Hover preview (termasuk radius tower)
        hover_cell = self.screen_to_grid(mouse_pos)
        if hover_cell is not None:
            hr, hc = hover_cell
            hrect = pygame.Rect(hc * TILE_SIZE, hr * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            pygame.draw.rect(self.overlay_surf, (255, 255, 255, 38), hrect)
            pygame.draw.rect(self.overlay_surf, (255, 255, 255, 130), hrect, width=2)

            if engine.selected_tool == "tower" or (hr, hc) in engine.towers:
                cx, cy = cell_to_world(hover_cell)
                rad = int(TOWER_RANGE_TILES * TILE_SIZE)
                pygame.draw.circle(self.overlay_surf, (129, 140, 248, 28), (int(cx), int(cy)), rad)
                pygame.draw.circle(
                    self.overlay_surf, (129, 140, 248, 120), (int(cx), int(cy)), rad, width=1
                )

        self.screen.blit(self.overlay_surf, (ox, oy))

        # 4. Gambar Tower (turret + barrel berputar)
        for tower in engine.towers.values():
            tx, ty = tower.pos
            sx, sy = int(ox + tx), int(oy + ty)
            pygame.draw.circle(self.screen, (79, 70, 229), (sx, sy), 13)
            pygame.draw.circle(self.screen, COLOR_TOWER_TURRET, (sx, sy), 9)
            bx = sx + int(math.cos(tower.angle) * 16)
            by = sy + int(math.sin(tower.angle) * 16)
            pygame.draw.line(self.screen, (224, 231, 255), (sx, sy), (bx, by), 4)

        # 5. Gambar Laser Beams
        for beam in engine.beams:
            alpha_ratio = max(0.2, beam.ttl / beam.max_ttl)
            sx1, sy1 = int(ox + beam.start[0]), int(oy + beam.start[1])
            sx2, sy2 = int(ox + beam.end[0]), int(oy + beam.end[1])
            width = max(1, int(4 * alpha_ratio))
            pygame.draw.line(self.screen, COLOR_LASER, (sx1, sy1), (sx2, sy2), width)
            pygame.draw.circle(self.screen, (255, 255, 255), (sx2, sy2), 4)

        # 6. Gambar Musuh & HP Bar
        for enemy in engine.enemies:
            ex, ey = int(ox + enemy.x), int(oy + enemy.y)
            if enemy.hit_flash > 0:
                color = (255, 255, 255)
            elif enemy.acid_flash > 0:
                color = (74, 222, 128)
            elif enemy.enemy_type == "tank":
                color = (239, 68, 68)
            elif enemy.enemy_type == "swarm":
                color = (250, 204, 21)
            else:
                color = (249, 115, 22)

            r_int = int(enemy.radius)
            if enemy.enemy_type == "tank":
                pts = [
                    (ex + r_int * math.cos(a), ey + r_int * math.sin(a))
                    for a in (0, math.pi / 3, 2 * math.pi / 3, math.pi, 4 * math.pi / 3, 5 * math.pi / 3)
                ]
                pygame.draw.polygon(self.screen, color, pts)
                pygame.draw.polygon(self.screen, (255, 255, 255), pts, width=1)
            elif enemy.enemy_type == "swarm":
                pts = [(ex, ey - r_int), (ex + r_int, ey + r_int), (ex - r_int, ey + r_int)]
                pygame.draw.polygon(self.screen, color, pts)
            else:
                pygame.draw.circle(self.screen, color, (ex, ey), r_int)
                pygame.draw.circle(self.screen, (255, 255, 255), (ex, ey), r_int, width=1)

            # HP bar mini
            bar_w = 24
            bar_h = 4
            hp_ratio = max(0.0, enemy.hp / enemy.max_hp)
            bx = ex - bar_w // 2
            by = ey - r_int - 8
            pygame.draw.rect(self.screen, (15, 23, 42), (bx, by, bar_w, bar_h))
            hp_col = COLOR_SUCCESS if hp_ratio > 0.5 else (COLOR_WARNING if hp_ratio > 0.25 else COLOR_DANGER)
            pygame.draw.rect(self.screen, hp_col, (bx, by, int(bar_w * hp_ratio), bar_h))

        # 7. Partikel
        for p in engine.particles:
            px, py = int(ox + p.x), int(oy + p.y)
            rad = max(1, int(p.radius * (p.ttl / p.max_ttl)))
            pygame.draw.circle(self.screen, p.color, (px, py), rad)

        # 8. Toast Notification di bagian bawah peta
        if engine.toast_timer > 0 and engine.toast_text:
            t_surf = self.font_body.render(engine.toast_text, True, COLOR_TEXT)
            tw = t_surf.get_width() + 28
            th = 30
            tx = ox + (MAP_WIDTH - tw) // 2
            ty = oy + MAP_HEIGHT - th - 12
            t_rect = pygame.Rect(tx, ty, tw, th)
            pygame.draw.rect(self.screen, (15, 23, 42), t_rect, border_radius=8)
            pygame.draw.rect(self.screen, engine.toast_color, t_rect, width=2, border_radius=8)
            self.screen.blit(t_surf, (tx + 14, ty + 7))

        # 9. Badge indikator animasi jika sedang berjalan
        if engine.anim_active:
            shown = min(int(engine.anim_progress), len(engine.preview_result.visited_order))
            total = len(engine.preview_result.visited_order)
            a_txt = self.font_mono_bold.render(
                f"ANIMATING {engine.algorithm}: {shown}/{total} nodes", True, COLOR_TEXT
            )
            ar = pygame.Rect(ox + 12, oy + 10, a_txt.get_width() + 20, 26)
            pygame.draw.rect(self.screen, (15, 23, 42), ar, border_radius=6)
            pygame.draw.rect(self.screen, ALGO_COLORS[engine.algorithm], ar, width=2, border_radius=6)
            self.screen.blit(a_txt, (ar.x + 10, ar.y + 5))

    def _draw_xray_overlay(self, engine: GameEngine) -> None:
        res = engine.preview_result
        algo_rgb = ALGO_COLORS[engine.algorithm]
        visited = res.visited_order
        limit = int(engine.anim_progress) if engine.anim_active else len(visited)
        limit = max(0, min(limit, len(visited)))

        # Heatmap node yang dieksplorasi
        denom = max(1, len(visited))
        for idx in range(limit):
            r, c = visited[idx]
            if (r, c) in (engine.spawn, engine.base):
                continue
            # Gradasi alpha dari awal ke akhir pencarian
            progress = idx / denom
            alpha = int(32 + progress * 58)
            rect = pygame.Rect(c * TILE_SIZE + 3, r * TILE_SIZE + 3, TILE_SIZE - 6, TILE_SIZE - 6)
            pygame.draw.rect(self.overlay_surf, (*algo_rgb, alpha), rect, border_radius=4)

        # Highlight node frontier terdepan saat animasi berjalan
        if engine.anim_active and limit > 0:
            hr, hc = visited[limit - 1]
            hrect = pygame.Rect(hc * TILE_SIZE + 2, hr * TILE_SIZE + 2, TILE_SIZE - 4, TILE_SIZE - 4)
            pygame.draw.rect(self.overlay_surf, (255, 255, 255, 210), hrect, width=2, border_radius=4)

        # Gambar jalur final jika animasi tidak aktif (atau sudah selesai)
        if not engine.anim_active and res.found and len(res.path) >= 2:
            points = [cell_to_world(coord) for coord in res.path]
            pygame.draw.lines(self.overlay_surf, (*algo_rgb, 110), False, points, 9)
            pygame.draw.lines(self.overlay_surf, (*algo_rgb, 240), False, points, 3)

            # Titik bergerak sepanjang jalur agar arah rute terlihat jelas di video demo
            total_segs = len(points) - 1
            for offset in (0.0, 0.33, 0.66):
                t = ((self.time_sec * 0.35 + offset) % 1.0) * total_segs
                seg_i = min(total_segs - 1, int(t))
                frac = t - seg_i
                x1, y1 = points[seg_i]
                x2, y2 = points[seg_i + 1]
                px = x1 + (x2 - x1) * frac
                py = y1 + (y2 - y1) * frac
                pygame.draw.circle(self.overlay_surf, (255, 255, 255, 240), (int(px), int(py)), 4)

    # ------------------------------------------------------------------
    # Right HUD Panel
    # ------------------------------------------------------------------
    def _draw_panel(self, engine: GameEngine, mouse_pos: Tuple[int, int]) -> None:
        px = MAP_WIDTH
        py = TOP_BAR_HEIGHT
        panel_rect = pygame.Rect(px, py, PANEL_WIDTH, MAP_HEIGHT)
        pygame.draw.rect(self.screen, COLOR_PANEL, panel_rect)
        pygame.draw.line(self.screen, COLOR_CARD_BORDER, (px, py), (px, WINDOW_HEIGHT))

        pad = 12
        card_x = px + pad
        card_w = PANEL_WIDTH - pad * 2
        y = py + 8

        # ---- Card 1: Status Game ----
        y = self._draw_status_card(engine, card_x, y, card_w) + 6

        # ---- Card 2: Pilih Algoritma & Heuristik ----
        y = self._draw_algorithm_card(engine, card_x, y, card_w, mouse_pos) + 6

        # ---- Card 3: Live 4-Algorithm Metrics Table ----
        y = self._draw_comparison_card(engine, card_x, y, card_w) + 6

        # ---- Card 4: Build Tools ----
        y = self._draw_tools_card(engine, card_x, y, card_w, mouse_pos) + 6

        # ---- Card 5: Wave & Demo Controls ----
        y = self._draw_controls_card(engine, card_x, y, card_w, mouse_pos) + 4

        # ---- Legend Footer ----
        self._draw_legend(card_x, y, card_w)

    def _draw_card_bg(self, x: int, y: int, w: int, h: int, title: str) -> None:
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(self.screen, COLOR_CARD, rect, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_CARD_BORDER, rect, width=1, border_radius=8)
        lbl = self.font_h2.render(title, True, COLOR_TEXT_DIM)
        self.screen.blit(lbl, (x + 10, y + 7))

    def _draw_button(
        self,
        btn: UIButton,
        mouse_pos: Tuple[int, int],
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self.buttons.append(btn)
        hovered = btn.rect.collidepoint(mouse_pos)
        if btn.active:
            bg = (
                max(20, btn.accent[0] // 4),
                max(20, btn.accent[1] // 4),
                max(20, btn.accent[2] // 4),
            )
            border = btn.accent
            txt_col = COLOR_TEXT
        elif hovered:
            bg = (45, 58, 78)
            border = (100, 116, 139)
            txt_col = COLOR_TEXT
        else:
            bg = (22, 30, 42)
            border = COLOR_CARD_BORDER
            txt_col = COLOR_TEXT_DIM

        pygame.draw.rect(self.screen, bg, btn.rect, border_radius=6)
        pygame.draw.rect(self.screen, border, btn.rect, width=2 if btn.active else 1, border_radius=6)

        f = font or self.font_body
        surf = f.render(btn.label, True, txt_col)
        if btn.sublabel:
            sub = self.font_small.render(btn.sublabel, True, COLOR_TEXT_DIM)
            self.screen.blit(surf, (btn.rect.x + 8, btn.rect.y + 4))
            self.screen.blit(sub, (btn.rect.x + 8, btn.rect.y + 19))
        else:
            self.screen.blit(
                surf,
                (
                    btn.rect.centerx - surf.get_width() // 2,
                    btn.rect.centery - surf.get_height() // 2,
                ),
            )

    def _draw_status_card(self, engine: GameEngine, x: int, y: int, w: int) -> int:
        h = 60
        self._draw_card_bg(x, y, w, h, "GAME STATUS")

        gold_str = "INF" if engine.sandbox_mode else f"{engine.gold}G"
        items = [
            ("WAVE", str(engine.wave), (56, 189, 248)),
            ("HP", f"{engine.base_hp}/{engine.max_base_hp}", COLOR_SUCCESS if engine.base_hp > 8 else COLOR_DANGER),
            ("GOLD", gold_str, COLOR_WARNING),
            ("SCORE", str(engine.score), (192, 132, 252)),
        ]
        col_w = (w - 20) // 4
        for idx, (label, val, col) in enumerate(items):
            cx = x + 10 + idx * col_w
            l_surf = self.font_small.render(label, True, COLOR_TEXT_DIM)
            v_surf = self.font_mono_bold.render(val, True, col)
            self.screen.blit(l_surf, (cx, y + 24))
            self.screen.blit(v_surf, (cx, y + 39))
        return y + h

    def _draw_algorithm_card(
        self, engine: GameEngine, x: int, y: int, w: int, mouse_pos: Tuple[int, int]
    ) -> int:
        h = 108
        self._draw_card_bg(x, y, w, h, "PATHFINDING ALGORITHM (1-4)")

        btn_w = (w - 26) // 2
        btn_h = 24
        for idx, algo in enumerate(ALGORITHMS):
            row = idx // 2
            col = idx % 2
            bx = x + 10 + col * (btn_w + 6)
            by = y + 25 + row * (btn_h + 4)
            btn = UIButton(
                rect=pygame.Rect(bx, by, btn_w, btn_h),
                label=f"[{idx + 1}] {algo}",
                action=lambda a=algo: engine.set_algorithm(a),
                active=(engine.algorithm == algo),
                accent=ALGO_COLORS[algo],
            )
            self._draw_button(btn, mouse_pos, font=self.font_mono_bold)

        # Heuristic toggle button (di bawah baris 2 tombol algoritma)
        h_rect = pygame.Rect(x + 10, y + 81, w - 20, 21)
        h_btn = UIButton(
            rect=h_rect,
            label=f"[H] Heuristic: {engine.heuristic.capitalize()} (GBFS / A*)",
            action=engine.toggle_heuristic,
            active=(engine.algorithm in ("GBFS", "A*")),
            accent=(148, 163, 184),
        )
        self._draw_button(h_btn, mouse_pos, font=self.font_small)
        return y + h

    def _draw_comparison_card(self, engine: GameEngine, x: int, y: int, w: int) -> int:
        h = 132
        self._draw_card_bg(x, y, w, h, "LIVE COMPARISON (SPAWN -> BASE)")

        # Header kolom
        hy = y + 25
        headers = [("ALGO", 10), ("NODES", 68), ("STEPS", 132), ("COST", 192), ("TIME", 246)]
        for text, dx in headers:
            hs = self.font_small.render(text, True, COLOR_TEXT_DIM)
            self.screen.blit(hs, (x + dx, hy))
        pygame.draw.line(self.screen, COLOR_CARD_BORDER, (x + 8, hy + 15), (x + w - 8, hy + 15))

        # 4 baris hasil algoritma
        ry = hy + 20
        for algo in ALGORITHMS:
            res = engine.comparison_results.get(algo)
            is_active = algo == engine.algorithm
            row_rect = pygame.Rect(x + 6, ry - 2, w - 12, 19)
            if is_active:
                col = ALGO_COLORS[algo]
                pygame.draw.rect(
                    self.screen,
                    (max(18, col[0] // 5), max(18, col[1] // 5), max(18, col[2] // 5)),
                    row_rect,
                    border_radius=4,
                )
                pygame.draw.rect(self.screen, col, row_rect, width=1, border_radius=4)

            txt_col = ALGO_COLORS[algo] if is_active else COLOR_TEXT
            f = self.font_mono_bold if is_active else self.font_mono
            if res and res.found:
                vals = [
                    (algo, 10),
                    (str(res.nodes_explored), 68),
                    (str(res.path_length), 132),
                    (f"{res.path_cost:.0f}", 192),
                    (f"{res.compute_time_ms:.2f}ms", 244),
                ]
            else:
                vals = [(algo, 10), ("-", 68), ("-", 132), ("-", 192), ("N/A", 244)]

            for text, dx in vals:
                s = f.render(text, True, txt_col)
                self.screen.blit(s, (x + dx, ry))
            ry += 21

        return y + h

    def _draw_tools_card(
        self, engine: GameEngine, x: int, y: int, w: int, mouse_pos: Tuple[int, int]
    ) -> int:
        h = 108
        self._draw_card_bg(x, y, w, h, "BUILD TOOLS (L-CLICK / R-CLICK)")

        tool_keys = ["wall", "tower", "mud", "acid"]
        tool_accents: Dict[str, Tuple[int, int, int]] = {
            "wall": (148, 163, 184),
            "tower": (129, 140, 248),
            "mud": (180, 128, 92),
            "acid": (34, 197, 94),
        }
        btn_w = (w - 26) // 2
        btn_h = 34
        for idx, tkey in enumerate(tool_keys):
            info = BUILD_TOOLS[tkey]
            row = idx // 2
            col = idx % 2
            bx = x + 10 + col * (btn_w + 6)
            by = y + 25 + row * (btn_h + 6)
            btn = UIButton(
                rect=pygame.Rect(bx, by, btn_w, btn_h),
                label=f"[{info['key']}] {info['label']} ({info['cost']}G)",
                sublabel=info["desc"],
                action=lambda k=tkey: setattr(engine, "selected_tool", k),
                active=(engine.selected_tool == tkey),
                accent=tool_accents[tkey],
            )
            self._draw_button(btn, mouse_pos, font=self.font_small)

        return y + h

    def _draw_controls_card(
        self, engine: GameEngine, x: int, y: int, w: int, mouse_pos: Tuple[int, int]
    ) -> int:
        h = 128
        self._draw_card_bg(x, y, w, h, "WAVE & DEMO CONTROLS")

        # Baris atas: Tombol Start Wave + Tombol Speed (1x/2x/3x/4x)
        speed_w = 82
        wave_w = w - 20 - speed_w - 6
        wave_rect = pygame.Rect(x + 10, y + 25, wave_w, 26)
        wave_label = "[SPACE] RESTART" if engine.game_over else f"[SPACE] WAVE {engine.wave + 1}"
        wave_btn = UIButton(
            rect=wave_rect,
            label=wave_label,
            action=engine.start_next_wave,
            active=True,
            accent=COLOR_SUCCESS if not engine.game_over else COLOR_DANGER,
        )
        self._draw_button(wave_btn, mouse_pos, font=self.font_mono_bold)

        speed_rect = pygame.Rect(x + 10 + wave_w + 6, y + 25, speed_w, 26)
        speed_btn = UIButton(
            rect=speed_rect,
            label=f"[F] {engine.game_speed:.0f}x",
            action=engine.cycle_speed,
            active=(engine.game_speed > 1.0),
            accent=(56, 189, 248),
        )
        self._draw_button(speed_btn, mouse_pos, font=self.font_mono_bold)

        # Grid 3x2 tombol kontrol demo
        ctrl_specs = [
            ("[A] Animate", engine.start_search_animation, engine.anim_active, (56, 189, 248)),
            (
                f"[V] X-Ray: {'ON' if engine.show_xray else 'OFF'}",
                engine.toggle_xray,
                engine.show_xray,
                (52, 211, 153),
            ),
            ("[M] Next Map", engine.next_preset, False, (148, 163, 184)),
            (
                f"[G] Sandbox: {'ON' if engine.sandbox_mode else 'OFF'}",
                engine.toggle_sandbox,
                engine.sandbox_mode,
                COLOR_WARNING,
            ),
            (
                "[P] Resume" if engine.paused else "[P] Pause",
                engine.toggle_pause,
                engine.paused,
                (244, 114, 182),
            ),
            ("[C] Reset Map", engine.reset_current_map, False, COLOR_DANGER),
        ]

        btn_w = (w - 26) // 2
        btn_h = 21
        for idx, (label, action, active, accent) in enumerate(ctrl_specs):
            row = idx // 2
            col = idx % 2
            bx = x + 10 + col * (btn_w + 6)
            by = y + 56 + row * (btn_h + 4)
            btn = UIButton(
                rect=pygame.Rect(bx, by, btn_w, btn_h),
                label=label,
                action=action,
                active=active,
                accent=accent,
            )
            self._draw_button(btn, mouse_pos, font=self.font_small)

        return y + h

    def _draw_legend(self, x: int, y: int, w: int) -> None:
        items = [
            (COLOR_SPAWN, "Spawn"),
            (COLOR_BASE, "Base"),
            (COLOR_WALL_TOP, "Wall"),
            (COLOR_MUD_DETAIL, "Mud (4)"),
            (COLOR_ACID_GLOW, "Acid (8)"),
            (COLOR_TOWER_TURRET, "Tower"),
        ]
        col_w = w // 3
        for idx, (col, text) in enumerate(items):
            row = idx // 3
            col_i = idx % 3
            lx = x + 6 + col_i * col_w
            ly = y + 6 + row * 19
            pygame.draw.rect(self.screen, col, (lx, ly + 2, 10, 10), border_radius=2)
            s = self.font_small.render(text, True, COLOR_TEXT_DIM)
            self.screen.blit(s, (lx + 14, ly))

    def _draw_game_over_overlay(self, engine: GameEngine) -> None:
        overlay = pygame.Surface((MAP_WIDTH, MAP_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 14, 22, 185))
        self.screen.blit(overlay, (0, TOP_BAR_HEIGHT))

        cx = MAP_WIDTH // 2
        cy = TOP_BAR_HEIGHT + MAP_HEIGHT // 2

        title = self.font_big.render("BASE DESTROYED", True, COLOR_DANGER)
        sub = self.font_title.render(
            f"Wave: {engine.wave}  |  Kills: {engine.total_kills}  |  Score: {engine.score}",
            True,
            COLOR_TEXT,
        )
        hint = self.font_body.render("Tekan [SPACE] atau [C] untuk bermain lagi", True, COLOR_WARNING)

        self.screen.blit(title, (cx - title.get_width() // 2, cy - 52))
        self.screen.blit(sub, (cx - sub.get_width() // 2, cy + 2))
        self.screen.blit(hint, (cx - hint.get_width() // 2, cy + 38))
