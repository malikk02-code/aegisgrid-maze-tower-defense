# AegisGrid — Maze Tower Defense (Pathfinding Arena)

Proyek Tugas Besar individu yang mengimplementasikan dan membandingkan empat algoritma pencarian jalur (**BFS**, **DFS**, **GBFS**, dan **A\***) secara *real-time* di dalam game **Maze Tower Defense** berlabirin dengan dukungan **Dynamic Re-Pathing** dan **Weighted Terrain** (*Mud* & *Acid*).

![Gameplay Preview](results/preview_gameplay.png)

---

## Fitur Utama

1. **Empat Algoritma Pathfinding Modular (`algorithms.py`)**
   - **BFS (Breadth-First Search):** Menjamin jumlah langkah (*steps*) minimum pada graf tak berbobot, tetapi mengeksplorasi merata ke segala arah dan mengabaikan bobot medan.
   - **DFS (Depth-First Search):** Pencarian mendalam berbasis stack; cepat dalam kasus tertentu namun menghasilkan jalur yang sering tidak optimal.
   - **GBFS (Greedy Best-First Search):** Menggunakan heuristik $f(n) = h(n)$ sehingga cepat menuju target, tetapi rentan terjebak rintangan cekung dan mengabaikan bobot medan.
   - **A\* (A-Star Search):** Menggunakan $f(n) = g(n) + h(n)$ dengan bobot medan (*Empty = 1, Mud = 4, Acid = 8*) dan pilihan heuristik **Manhattan** atau **Euclidean** untuk menemukan jalur berbiaya total paling optimal.
2. **Dynamic Re-Pathing & Anti-Block Validation**
   - Pemain dapat membangun atau menghapus **Wall**, **Laser Tower**, **Mud**, dan **Acid** kapan saja — seluruh musuh aktif langsung menghitung ulang jalurnya secara *real-time*.
   - Sistem validasi otomatis mencegah penutupan total jalur *Spawn → Base* maupun pengurungan musuh.
3. **Alat Visualisasi Khusus Demo**
   - **Live 4-Algorithm Comparison Table** di panel HUD (*Nodes Explored*, *Path Steps*, *Total Cost*, *Compute Time ms*).
   - **X-Ray Overlay (`V`)** untuk menampilkan *visited nodes* dan proyeksi jalur aktif.
   - **Step-by-Step Search Animation (`A`)** untuk memutar proses eksplorasi node sel demi sel.
   - **5 Preset Peta (`M`)**: *Swamp Shortcut*, *Concave Trap*, *Zig-Zag Fortress*, *Open Field*, dan *Random Maze*.
4. **Skrip Benchmark Otomatis (`benchmark.py`)**
   - Menghasilkan tabel CSV serta grafik perbandingan performa & visualisasi 4 panel berdampingan di folder `results/` untuk kebutuhan analisis laporan.

---

## Struktur Proyek

```text
.
├── main.py                # Entry point game Pygame & event loop
├── config.py              # Konstanta grid, bobot tile, warna, parameter game
├── algorithms.py          # Implementasi BFS, DFS, GBFS, dan A*
├── maps.py                # 5 preset peta + generator labirin acak
├── game_engine.py         # Logika game, musuh, tower, wave, anti-block, re-pathing
├── ui.py                  # Renderer Pygame, X-Ray overlay, dan panel HUD interaktif
├── benchmark.py           # Benchmark otomatis + generator grafik & CSV laporan
├── test_pathfinding.py    # Unit test algoritma dan mekanik anti-blokir
├── requirements.txt       # Daftar pustaka Python
├── results/               # Output CSV, grafik benchmark, dan preview visual
└── README.md
```

---

## Cara Menjalankan

### 1. Siapkan Virtual Environment & Instalasi Dependensi
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Jalankan Game
```bash
python main.py
```

### 3. Jalankan Benchmark & Generate Grafik Laporan
```bash
python benchmark.py
```
File CSV dan grafik PNG akan otomatis tersimpan di direktori `results/`.

### 4. Jalankan Unit Test
```bash
python -m unittest -v test_pathfinding.py
```

---

## Kontrol Game & Shortcut Demo

| Tombol / Aksi | Fungsi |
| :--- | :--- |
| **Klik Kiri (di peta)** | Pasang tile aktif (*Wall*, *Tower*, *Mud*, atau *Acid*) |
| **Klik Kanan (di peta)** | Hapus tile dan dapatkan *refund* Gold |
| **`1` / `2` / `3` / `4`** | Ganti algoritma aktif: **BFS / DFS / GBFS / A\*** |
| **`H`** | Ganti heuristik **Manhattan** ↔ **Euclidean** (untuk GBFS & A\*) |
| **`Q` / `W` / `E` / `R`** | Pilih tool: **Wall / Tower / Mud / Acid** |
| **`Space`** | Kirim *Wave* musuh berikutnya (atau ulang saat *Game Over*) |
| **`F` / `+` / `-`** | Ubah kecepatan wave / simulasi (**1x, 2x, 3x, 4x**) |
| **`A`** | Putar animasi pencarian *step-by-step* pada peta saat ini |
| **`V`** | Aktif/nonaktifkan *X-Ray Overlay* (*visited nodes* & jalur) |
| **`M`** | Pindah ke preset peta berikutnya |
| **`G`** | Mode **Sandbox Demo** (Gold tak terbatas untuk demo) |
| **`P`** | Jeda / lanjutkan simulasi |
| **`C`** | Reset peta saat ini |
| **`Esc`** | Keluar dari game |

---

## Ringkasan Hasil Benchmark

Pengujian dijalankan pada 4 preset peta (`24×16`) dengan rata-rata 20 kali eksekusi per konfigurasi:

| Peta | Algoritma | Nodes Explored | Path Steps | Total Cost | Avg Time (ms) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **1. Swamp Shortcut** | BFS | 234 | 21 | 103.0 | 1.0860 |
| | DFS | 22 | 21 | 103.0 | 0.0909 |
| | GBFS | 22 | 21 | 103.0 | 0.1449 |
| | **A\* (Manhattan)** | **134** | **35** | **35.0** | 1.1495 |
| | A\* (Euclidean) | 236 | 35 | 35.0 | 1.5366 |
| **2. Concave Trap** | BFS | 279 | 31 | 40.0 | 0.8049 |
| | DFS | 173 | 37 | 46.0 | 0.7468 |
| | GBFS | 116 | 31 | 40.0 | 0.6104 |
| | **A\* (Manhattan)** | **186** | **35** | **35.0** | 1.1265 |
| | A\* (Euclidean) | 253 | 35 | 35.0 | 1.5061 |
| **5. Random Maze** | BFS | 272 | 34 | 72.0 | 1.0304 |
| | DFS | 48 | 42 | 96.0 | 0.2086 |
| | GBFS | 44 | 38 | 83.0 | 0.2632 |
| | **A\* (Manhattan)** | **46** | **34** | **34.0** | 0.3916 |
| | A\* (Euclidean) | 104 | 34 | 34.0 | 0.6662 |

> Data lengkap preset dan uji skalabilitas (`15×15`, `25×25`, `40×40`) tersedia pada `results/benchmark_presets.csv`, `results/benchmark_scalability.csv`, serta grafik `results/chart_presets_comparison.png`, `results/chart_scalability.png`, `results/visual_comparison_swamp.png`, dan `results/visual_comparison_concave.png`.

---

## Sumber Kode, Referensi, & Deklarasi Bantuan AI

### Pustaka (*Libraries*) yang Digunakan
- **Pygame Community Edition (`pygame-ce`)** — Rendering 2D, manajemen input, dan loop game ([pyga.me](https://pyga.me/)).
- **Matplotlib** & **NumPy** — Pembuatan grafik perbandingan performa dan visualisasi grid pada skrip benchmark ([matplotlib.org](https://matplotlib.org/)).
- **Python Standard Library** (`collections.deque`, `heapq`, `dataclasses`, `time`, `csv`, `unittest`).

### Referensi Akademik & Teknis
1. Russell, S., & Norvig, P. (2021). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson. (Bab 3: *Solving Problems by Searching* — BFS, DFS, Greedy Best-First Search, dan A\* Search).
2. Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. IEEE Transactions on Systems Science and Cybernetics, 4(2), 100–107.
3. Patel, A. (Red Blob Games). *Introduction to the A\* Algorithm*. Diakses dari [redblobgames.com/pathfinding/a-star/introduction.html](https://www.redblobgames.com/pathfinding/a-star/introduction.html).

### Deklarasi Penggunaan Bantuan AI
- Seluruh kode sumber proyek ini ditulis dari awal (tidak menyalin repositori eksternal secara utuh) dengan bantuan asisten AI (**Google Antigravity / Gemini**) untuk *brainstorming* konsep game, perancangan arsitektur modular, penulisan kode Python/Pygame, penyusunan skrip benchmark, dan pengujian otomatis.
- Penulis memahami, menguji, dan memverifikasi seluruh logika algoritma (`BFS`, `DFS`, `GBFS`, `A*`) serta hasil eksperimen yang dihasilkan.
