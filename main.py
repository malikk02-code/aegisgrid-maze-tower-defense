"""Entry point utama game AegisGrid: Maze Tower Defense (Pathfinding Arena)."""

from __future__ import annotations

import sys
import pygame

from config import FPS, WINDOW_HEIGHT, WINDOW_WIDTH
from game_engine import GameEngine
from ui import GameRenderer


def main() -> None:
    pygame.init()
    pygame.display.set_caption("AegisGrid — Maze Tower Defense (BFS / DFS / GBFS / A*)")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    engine = GameEngine()
    renderer = GameRenderer(screen)

    dragging_left = False
    dragging_right = False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key == pygame.K_ESCAPE:
                    running = False
                    break
                elif key == pygame.K_1:
                    engine.set_algorithm("BFS")
                elif key == pygame.K_2:
                    engine.set_algorithm("DFS")
                elif key == pygame.K_3:
                    engine.set_algorithm("GBFS")
                elif key == pygame.K_4:
                    engine.set_algorithm("A*")
                elif key == pygame.K_h:
                    engine.toggle_heuristic()
                elif key == pygame.K_q:
                    engine.selected_tool = "wall"
                elif key == pygame.K_w:
                    engine.selected_tool = "tower"
                elif key == pygame.K_e:
                    engine.selected_tool = "mud"
                elif key == pygame.K_r:
                    engine.selected_tool = "acid"
                elif key == pygame.K_v:
                    engine.toggle_xray()
                elif key == pygame.K_a:
                    engine.start_search_animation()
                elif key == pygame.K_m:
                    engine.next_preset()
                elif key == pygame.K_g:
                    engine.toggle_sandbox()
                elif key == pygame.K_p:
                    engine.toggle_pause()
                elif key == pygame.K_c:
                    engine.reset_current_map()
                elif key == pygame.K_SPACE:
                    engine.start_next_wave()
                elif key == pygame.K_f:
                    engine.cycle_speed()
                elif key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    engine.adjust_speed(1)
                elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    engine.adjust_speed(-1)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    # Cek tombol HUD dulu, baru kanvas peta
                    if not renderer.handle_panel_click(event.pos):
                        cell = renderer.screen_to_grid(event.pos)
                        if cell is not None:
                            engine.place_tile(cell)
                            # Drag-to-paint hanya untuk wall/mud/acid agar tower tidak boros gold
                            if engine.selected_tool != "tower":
                                dragging_left = True
                elif event.button == 3:
                    cell = renderer.screen_to_grid(event.pos)
                    if cell is not None:
                        engine.remove_tile(cell)
                        dragging_right = True

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    dragging_left = False
                elif event.button == 3:
                    dragging_right = False

            elif event.type == pygame.MOUSEMOTION:
                if dragging_left:
                    cell = renderer.screen_to_grid(event.pos)
                    if cell is not None:
                        engine.place_tile(cell)
                elif dragging_right:
                    cell = renderer.screen_to_grid(event.pos)
                    if cell is not None:
                        engine.remove_tile(cell)

        engine.update(dt)
        renderer.render(engine, dt, mouse_pos)
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
