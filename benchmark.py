"""Skrip benchmark otomatis untuk menghasilkan data CSV dan grafik laporan (5-8 halaman)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")  # Headless rendering tanpa butuh display
import matplotlib.pyplot as plt
import numpy as np

from algorithms import PathResult, find_path
from config import (
    TILE_ACID,
    TILE_BASE,
    TILE_EMPTY,
    TILE_MUD,
    TILE_SPAWN,
    TILE_WALL,
)
from maps import (
    MapPreset,
    build_random_maze,
    build_spiral_trap,
    build_swamp_shortcut,
    build_twin_corridors,
)

RESULTS_DIR = Path(__file__).parent / "results"

ALGO_CONFIGS: List[Tuple[str, str, str]] = [
    ("BFS", "BFS", "manhattan"),
    ("DFS", "DFS", "manhattan"),
    ("GBFS", "GBFS", "manhattan"),
    ("A* (Manhattan)", "A*", "manhattan"),
    ("A* (Euclidean)", "A*", "euclidean"),
]

ALGO_HEX: Dict[str, str] = {
    "BFS": "#38BDF8",
    "DFS": "#F472B6",
    "GBFS": "#FACC15",
    "A* (Manhattan)": "#34D399",
    "A* (Euclidean)": "#A78BFA",
    "A*": "#34D399",
}


def run_preset_benchmarks() -> List[Dict]:
    """Menguji 4 preset peta utama untuk semua konfigurasi algoritma."""
    presets: List[MapPreset] = [
        build_swamp_shortcut(),
        build_spiral_trap(),
        build_twin_corridors(),
        build_random_maze(seed=42),
    ]
    rows: List[Dict] = []

    for preset in presets:
        for label, algo, heur in ALGO_CONFIGS:
            # Ulangi 20x agar rata-rata waktu eksekusi stabil
            times: List[float] = []
            last_res: PathResult | None = None
            for _ in range(20):
                res = find_path(algo, preset.grid, preset.spawn, preset.base, heuristic=heur)
                times.append(res.compute_time_ms)
                last_res = res

            assert last_res is not None
            rows.append(
                {
                    "map": preset.name,
                    "algorithm": label,
                    "found": last_res.found,
                    "nodes_explored": last_res.nodes_explored,
                    "path_length": last_res.path_length,
                    "path_cost": round(last_res.path_cost, 2),
                    "avg_time_ms": round(float(np.mean(times)), 4),
                }
            )

    csv_path = RESULTS_DIR / "benchmark_presets.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


def run_scalability_benchmarks() -> List[Dict]:
    """Menguji skalabilitas algoritma pada grid 15x15, 25x25, dan 40x40 (rata-rata 10 seed)."""
    sizes = [15, 25, 40]
    seeds = list(range(100, 110))
    rows: List[Dict] = []

    for size in sizes:
        maps = [build_random_maze(rows=size, cols=size, seed=s) for s in seeds]
        for label, algo, heur in ALGO_CONFIGS:
            nodes_list = []
            steps_list = []
            costs_list = []
            times_list = []
            for m in maps:
                res = find_path(algo, m.grid, m.spawn, m.base, heuristic=heur)
                if res.found:
                    nodes_list.append(res.nodes_explored)
                    steps_list.append(res.path_length)
                    costs_list.append(res.path_cost)
                    times_list.append(res.compute_time_ms)

            rows.append(
                {
                    "grid_size": f"{size}x{size}",
                    "cells": size * size,
                    "algorithm": label,
                    "avg_nodes_explored": round(float(np.mean(nodes_list)), 2),
                    "avg_path_length": round(float(np.mean(steps_list)), 2),
                    "avg_path_cost": round(float(np.mean(costs_list)), 2),
                    "avg_time_ms": round(float(np.mean(times_list)), 4),
                }
            )

    csv_path = RESULTS_DIR / "benchmark_scalability.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


def plot_preset_charts(rows: List[Dict]) -> None:
    """Membuat grafik perbandingan Nodes Explored, Total Path Cost, dan Compute Time."""
    maps = list(dict.fromkeys(r["map"] for r in rows))
    algos = [cfg[0] for cfg in ALGO_CONFIGS]
    x = np.arange(len(maps))
    width = 0.15

    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), dpi=150)
    fig.patch.set_facecolor("#0D1117")

    metrics = [
        ("nodes_explored", "Jumlah Node Dieksplorasi", "Nodes"),
        ("path_cost", "Total Biaya Medan (Path Cost)", "Cost"),
        ("avg_time_ms", "Waktu Komputasi Rata-Rata (ms)", "Time (ms)"),
    ]

    for ax, (field, title, ylabel) in zip(axes, metrics):
        ax.set_facecolor("#161B22")
        for idx, algo in enumerate(algos):
            vals = [
                next(r[field] for r in rows if r["map"] == m and r["algorithm"] == algo)
                for m in maps
            ]
            offset = (idx - (len(algos) - 1) / 2) * width
            ax.bar(x + offset, vals, width, label=algo, color=ALGO_HEX[algo], edgecolor="#0D1117")

        ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#F1F5F9")
        ax.set_ylabel(ylabel, color="#CBD5E1")
        ax.set_xticks(x)
        ax.set_xticklabels([m.split(". ", 1)[-1] for m in maps], rotation=18, ha="right", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=len(algos),
        frameon=False,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(RESULTS_DIR / "chart_presets_comparison.png", dpi=160)
    plt.close(fig)


def plot_scalability_charts(rows: List[Dict]) -> None:
    """Membuat grafik skalabilitas ukuran grid (15x15, 25x25, 40x40)."""
    sizes = list(dict.fromkeys(r["grid_size"] for r in rows))
    algos = [cfg[0] for cfg in ALGO_CONFIGS]

    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    fig.patch.set_facecolor("#0D1117")

    metrics = [
        ("avg_nodes_explored", "Skalabilitas: Nodes Dieksplorasi", "Rata-rata Nodes"),
        ("avg_path_cost", "Skalabilitas: Total Path Cost", "Rata-rata Cost"),
        ("avg_time_ms", "Skalabilitas: Waktu Komputasi", "Rata-rata Waktu (ms)"),
    ]

    for ax, (field, title, ylabel) in zip(axes, metrics):
        ax.set_facecolor("#161B22")
        for algo in algos:
            vals = [
                next(r[field] for r in rows if r["grid_size"] == s and r["algorithm"] == algo)
                for s in sizes
            ]
            ax.plot(
                sizes,
                vals,
                marker="o",
                linewidth=2.2,
                markersize=6,
                label=algo,
                color=ALGO_HEX[algo],
            )
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_xlabel("Ukuran Grid", color="#CBD5E1")
        ax.set_ylabel(ylabel, color="#CBD5E1")
        ax.grid(True, linestyle="--", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=len(algos),
        frameon=False,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(RESULTS_DIR / "chart_scalability.png", dpi=160)
    plt.close(fig)


def plot_side_by_side_map(preset: MapPreset, filename: str) -> None:
    """Membuat gambar 4 panel (BFS, DFS, GBFS, A*) berdampingan pada peta yang sama."""
    algos = ["BFS", "DFS", "GBFS", "A*"]
    rows_n = len(preset.grid)
    cols_n = len(preset.grid[0])

    # Warna RGB dasar untuk peta
    palette = {
        TILE_EMPTY: (17, 24, 39),
        TILE_WALL: (71, 85, 105),
        TILE_MUD: (110, 76, 52),
        TILE_ACID: (22, 101, 52),
        TILE_SPAWN: (6, 182, 212),
        TILE_BASE: (245, 158, 11),
    }

    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.8), dpi=150)
    fig.patch.set_facecolor("#0D1117")
    fig.suptitle(
        f"Perbandingan Visual Jalur & Eksplorasi — {preset.name}",
        fontsize=14,
        fontweight="bold",
        color="#F8FAFC",
        y=0.97,
    )

    for ax, algo in zip(axes.flat, algos):
        res = find_path(algo, preset.grid, preset.spawn, preset.base, heuristic="manhattan")
        img = np.zeros((rows_n, cols_n, 3), dtype=np.float32)

        for r in range(rows_n):
            for c in range(cols_n):
                img[r, c] = np.array(palette.get(preset.grid[r][c], (17, 24, 39))) / 255.0

        # Blend visited nodes dengan warna algoritma
        hex_c = ALGO_HEX[algo].lstrip("#")
        algo_rgb = np.array([int(hex_c[i : i + 2], 16) for i in (0, 2, 4)]) / 255.0
        for r, c in res.visited_order:
            if (r, c) not in (preset.spawn, preset.base):
                img[r, c] = img[r, c] * 0.58 + algo_rgb * 0.42

        ax.imshow(img, interpolation="nearest")

        # Gambar garis jalur
        if res.found and len(res.path) >= 2:
            ys = [p[0] for p in res.path]
            xs = [p[1] for p in res.path]
            ax.plot(xs, ys, color=ALGO_HEX[algo], linewidth=3.0, alpha=0.95)
            ax.scatter([preset.spawn[1]], [preset.spawn[0]], color="#06B6D4", s=95, zorder=5, edgecolors="white")
            ax.scatter([preset.base[1]], [preset.base[0]], color="#F59E0B", s=95, zorder=5, edgecolors="white")

        ax.set_title(
            f"{algo}  |  Nodes: {res.nodes_explored}  |  Steps: {res.path_length}  |  Cost: {res.path_cost:.0f}",
            fontsize=10.5,
            fontweight="bold",
            color=ALGO_HEX[algo],
            pad=6,
        )
        ax.set_xticks(np.arange(-0.5, cols_n, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, rows_n, 1), minor=True)
        ax.grid(which="minor", color="#1E293B", linewidth=0.5)
        ax.tick_params(which="both", bottom=False, left=False, labelbottom=False, labelleft=False)

    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(RESULTS_DIR / filename, dpi=160)
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Menjalankan benchmark preset peta...")
    preset_rows = run_preset_benchmarks()
    plot_preset_charts(preset_rows)

    print("Menjalankan benchmark skalabilitas (15x15, 25x25, 40x40)...")
    scale_rows = run_scalability_benchmarks()
    plot_scalability_charts(scale_rows)

    print("Membuat perbandingan visual 4 panel (Swamp Shortcut & Concave Trap)...")
    plot_side_by_side_map(build_swamp_shortcut(), "visual_comparison_swamp.png")
    plot_side_by_side_map(build_spiral_trap(), "visual_comparison_concave.png")

    print("\n=== Ringkasan Hasil Preset ===")
    for r in preset_rows:
        print(
            f"{r['map']:20s} | {r['algorithm']:14s} | "
            f"Nodes={r['nodes_explored']:3d} | Steps={r['path_length']:2d} | "
            f"Cost={r['path_cost']:5.1f} | Time={r['avg_time_ms']:.4f} ms"
        )
    print(f"\nSeluruh CSV dan grafik berhasil disimpan di: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
