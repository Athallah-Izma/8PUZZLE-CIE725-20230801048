# 8PUZZLE-CIE725-20230801048

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![GUI](https://img.shields.io/badge/GUI-Tkinter%20Built--in-lightgrey)
![Course](https://img.shields.io/badge/Course-CIE725%20Game%20Development-orange)
![Algorithms](https://img.shields.io/badge/Algorithms-A*%20%C2%B7%20GBFS%20%C2%B7%20Dijkstra-green)

Aplikasi permainan **8-Puzzle** berbasis **Python + Tkinter** dengan implementasi algoritma pencarian **Kecerdasan Buatan (AI)** secara murni menggunakan pustaka standar Python (`heapq`, tanpa library AI eksternal), dilengkapi visualisasi **AI Path Log** (mode `Terminal` & `GUI`), **Search Tree Visualizer**, perbandingan algoritma (**Compare**), dan pengujian massal (**Batch Test**).

Disusun untuk memenuhi **Tugas Besar Mata Kuliah Game Development (CIE725)**.

---

## Identitas Mahasiswa

| Informasi | Detail |
| --- | --- |
| **Nama** | Muhammad Athallah Izma |
| **NIM** | `20230801048` |
| **Mata Kuliah** | CIE725 — Game Development |
| **Dosen Pengampu** | Taufik Rendi Anggara, S.Si, M.T. |
| **Repositori** | `8PUZZLE-CIE725-20230801048` |

---

## Pemenuhan Spesifikasi Tugas Besar

| Kriteria | Implementasi pada Proyek |
| --- | --- |
| **A. Algoritma dari Materi Kelas** | Pemodelan *State Space Graph* $G = (V, E)$, **A\* (A-Star)**, **Greedy Best-First Search (GBFS)**, **Dijkstra (Uniform Cost Search)**, dan **Finite State Machine (FSM)** `GameState`. |
| **B. Jumlah Problem Solving yang Dapat Diselesaikan** | Pembuktian matematis ruang keadaan $9! = 362.880$ permutasi dengan tepat **$181.440$ konfigurasi *solvable* (50%)** berdasarkan *parity* inversi genap, dilengkapi *Solvability Checker* real-time dan fitur **Batch Test** (10 / 25 / 50 / 100 kasus acak). |
| **C. Nilai Lebih Algoritma Kecerdasan Buatan** | *Informed Search* (**A\*** dan **GBFS**) dengan 3 pilihan fungsi heuristik (**Manhattan Distance**, **Euclidean Distance**, **Misplaced Tiles**), ditulis mandiri dari nol menggunakan `heapq` tanpa pustaka AI eksternal. |

---

## Fitur Aplikasi

### 1. Permainan 8-Puzzle 3×3 Interaktif
* Gerakan petak melalui **klik mouse** maupun tombol keyboard (**Arrow Keys** / **WASD**).
* Indikator titik hijau pada pojok kanan atas tile yang sudah berada di posisi akhirnya (*goal position*).
* **Shuffle** (acak terjamin *solvable*), **Reset** (kembali ke kondisi awal), dan **Custom Board 3×3** dengan validasi digit `0–8` serta pengecekan *solvability* langsung (mendukung pengujian papan *unsolvable*).
* 4 **Preset Kesulitan**: `Easy` (5 langkah), `Medium` (8 langkah), `Hard` (20 langkah), dan `Max (31)` (konfigurasi antipode tersulit 31 langkah).

### 2. AI Solver, Animasi, & Hint
* Pilihan algoritma: **A\***, **GBFS**, dan **Dijkstra** (heuristik otomatis nonaktif saat Dijkstra dipilih).
* Pilihan heuristik: **Manhattan**, **Misplaced**, dan **Euclidean**.
* Eksekusi pencarian berjalan di *background thread* sehingga jendela GUI tetap responsif.
* Animasi solusi *step-by-step* dengan kecepatan **`Slow`** (`420 ms`), **`Normal`** (`200 ms`), **`Fast`** (`70 ms`), serta tombol **`Stop`**.
* **`Hint`**: menjalankan A\* (Manhattan) dan menerapkan tepat 1 langkah optimal berikutnya.

### 3. Analisis & Pengujian Performa
* **`Compare`**: menjalankan 5 konfigurasi solver sekaligus pada papan aktif (`A* Manhattan`, `A* Euclidean`, `A* Misplaced`, `GBFS Manhattan`, `Dijkstra`) lalu menampilkan perbandingan `Steps`, `Nodes`, `Time (ms)`, dan `Result`.
* **`Batch Test`**: menguji solver terhadap `10`, `25`, `50`, atau `100` puzzle acak *solvable* dan menampilkan tingkat keberhasilan, rata-rata langkah, min/max langkah, rata-rata node dieksplorasi, dan waktu komputasi.

### 4. AI Path Log (`Log`)
* Jendela *non-modal* terpisah di samping kiri bawah papan untuk meninjau riwayat langkah AI.
* Switch mode tampilan: **`Terminal`** (konsol gelap dengan papan 3×3 ASCII & nilai `g/h/f`) ↔ **`GUI`** (kartu langkah visual putih terang dengan mini papan 3×3).
* Switch *scope*: **`Solution Path`** ↔ **`Exploration`** (urutan seluruh node yang dieksplorasi).
* Dilengkapi *live highlight* saat animasi berjalan dan tombol **`Copy`** ke clipboard.

### 5. Search Tree Visualizer (`Tree`)
* Jendela GUI *non-modal* yang menampilkan diagram pohon pencarian *top-down* dengan node oval, garis lurus, dan label aksi (`U`, `D`, `L`, `R`).
* Filter tampilan: **`Solution + Branches`** (jalur solusi beserta cabang langsungnya) vs **`First N Expanded`**, dengan batas tampilan **`40` / `80` / `150`** node.
* Kontrol **Zoom** (`-` / `100%` / `+`), *click-and-drag panning*, serta **Node Inspector** di bagian bawah dengan preview papan mini 3×3.

---

## Pemodelan Matematis & Algoritma

### 1. State Space Graph $G = (V, E)$
Setiap konfigurasi papan 3×3 direpresentasikan sebagai *tuple* 9 elemen yang bersifat *immutable* dan *hashable* (`0` = petak kosong):

$$\text{GOAL\_STATE} = (1, 2, 3, 4, 5, 6, 7, 8, 0)$$

* **Vertex ($V$):** seluruh permutasi valid 9 angka `0..8` ($9! = 362.880$ state).
* **Edge ($E$):** perpindahan valid satu tile secara ortogonal 4-arah (`Up`, `Down`, `Left`, `Right`) menuju petak kosong.

### 2. Inversion Count & Solvability
Inversi adalah pasangan indeks $(i, j)$ dengan $i < j$, $state[i] \neq 0$, $state[j] \neq 0$, dan $state[i] > state[j]$.

Untuk grid ganjil berukuran $3 \times 3$, suatu papan dapat diselesaikan menuju `GOAL_STATE` jika dan hanya jika jumlah inversinya **genap**:

$$\text{Solvable}(s) \iff \text{Inversions}(s) \bmod 2 = 0$$

Dari $362.880$ total permutasi, tepat setengahnya (**$181.440$ konfigurasi**) memiliki jumlah inversi genap dan dapat diselesaikan dengan panjang jalur optimal maksimum **31 langkah**.

### 3. Fungsi Evaluasi Algoritma Pencarian

| Algoritma | Fungsi Evaluasi | Optimal? | Karakteristik |
| --- | --- | :---: | --- |
| **A\* (A-Star)** | $f(n) = g(n) + h(n)$ | Ya (dengan heuristik *admissible*) | Seimbang, sangat cepat, dan menjamin langkah terpendek. |
| **GBFS** | $f(n) = h(n)$ | Tidak | Sangat agresif mengejar heuristik; cepat namun jalur bisa jauh lebih panjang. |
| **Dijkstra** | $f(n) = g(n)$ | Ya | Menyebar merata tanpa heuristik; mengeksplorasi paling banyak node. |

### 4. Fungsi Heuristik $h(n)$
* **Manhattan Distance:** $h(n) = \sum_{k=1}^{8} (|r_k - r_k^*| + |c_k - c_k^*|)$ — paling efisien dan *admissible* untuk gerak 4-arah.
* **Euclidean Distance:** $h(n) = \sum_{k=1}^{8} \sqrt{(r_k - r_k^*)^2 + (c_k - c_k^*)^2}$ — *admissible*, namun estimasinya lebih longgar daripada Manhattan.
* **Misplaced Tiles:** jumlah tile non-nol yang posisinya belum sesuai dengan `GOAL_STATE`.

### 5. Finite State Machine (FSM) Permainan
Alur status permainan dikelola melalui enum `GameState`:

```text
IDLE ──(move)──► PLAYING ──(goal)──► SOLVED
  │                 │
  └──(Solve)──► SOLVING ──► ANIMATING ──(goal)──► SOLVED
                                │
                             (Stop)
                                ▼
                         IDLE / PLAYING
```

---

## Struktur Berkas Modular

```text
8PUZZLE-CIE725-20230801048/
├── main.py                 # Entry point aplikasi & DPI awareness Windows
├── puzzle.py               # Logika inti 8-Puzzle, inversi, solvability, preset, & graph neighbor
├── theme.py                # Token warna, spasi, ukuran panel, & tipografi (Light + Dark Terminal)
├── gui.py                  # Jendela utama Tkinter, FSM GameState, modal Custom/Compare/Batch
├── log_window.py           # Jendela AI Path Log (switch mode Terminal ↔ GUI & scope)
├── tree_window.py          # Jendela Search Tree Visualizer & Node Inspector
├── algorithms/
│   ├── __init__.py         # Ekspor paket & dispatcher terpadu run_solver()
│   ├── result.py           # Dataclass SearchResult, TreeNodeRecord, & rekonstruksi path
│   ├── heuristics.py       # Fungsi Manhattan, Misplaced Tiles, & Euclidean
│   ├── astar.py            # Implementasi algoritma A* (Min-Heap heapq)
│   ├── gbfs.py             # Implementasi Greedy Best-First Search (GBFS)
│   ├── dijkstra.py         # Implementasi Dijkstra / Uniform Cost Search
│   └── benchmark.py        # Utilitas compare_algorithms() & run_batch_test()
├── test_puzzle.py          # Unit test untuk modul puzzle.py
├── test_algorithms.py      # Unit test untuk heuristik, solver, tree recording, & benchmark
├── .gitignore              # Daftar pengecualian file cache/environment Git
└── README.md               # Dokumentasi utama repositori
```

---

## Panduan Menjalankan Program

### Prasyarat
* **Python 3.10** atau lebih baru.
* **Tidak memerlukan library pihak ketiga** — seluruh modul GUI (`tkinter`) dan algoritma (`heapq`, `math`, `threading`, `unittest`) menggunakan pustaka standar Python.

### Langkah Eksekusi

1. **Clone repositori:**
   ```bash
   git clone https://github.com/Athallah-Izma/8PUZZLE-CIE725-20230801048.git
   cd 8PUZZLE-CIE725-20230801048
   ```

2. **Jalankan aplikasi GUI:**
   ```bash
   python main.py
   ```

3. **Jalankan seluruh unit test:**
   ```bash
   python -m unittest discover -v
   ```
   Seluruh pengujian (**16/16 test**) mencakup validasi state, *inversion count*, preset, optimalitas A\*/Dijkstra, validitas path GBFS, *unsolvable handling*, `record_tree`, `Compare`, dan `Batch Test`.

---

## Hasil Benchmark Nyata

### 1. Perbandingan pada 4 Preset Kesulitan

| Preset (Inversi) | Algoritma | Heuristik | Steps | Node Dieksplorasi | Waktu (ms) |
| --- | --- | --- | :---: | :---: | :---: |
| **Easy** (Inv 4) | A\* | Manhattan | 5 | 7 | 0.09 |
| **Easy** (Inv 4) | A\* | Euclidean | 5 | 7 | 0.06 |
| **Easy** (Inv 4) | A\* | Misplaced | 5 | 8 | 0.05 |
| **Easy** (Inv 4) | GBFS | Manhattan | 5 | 7 | 0.05 |
| **Easy** (Inv 4) | Dijkstra | None | 5 | 56 | 0.16 |
| **Medium** (Inv 8) | A\* | Manhattan | 8 | 9 | 0.08 |
| **Medium** (Inv 8) | A\* | Euclidean | 8 | 9 | 0.06 |
| **Medium** (Inv 8) | A\* | Misplaced | 8 | 9 | 0.04 |
| **Medium** (Inv 8) | GBFS | Manhattan | 8 | 9 | 0.05 |
| **Medium** (Inv 8) | Dijkstra | None | 8 | 166 | 0.51 |
| **Hard** (Inv 16) | A\* | Manhattan | 20 | 90 | 0.51 |
| **Hard** (Inv 16) | A\* | Euclidean | 20 | 416 | 2.74 |
| **Hard** (Inv 16) | A\* | Misplaced | 20 | 2,341 | 10.54 |
| **Hard** (Inv 16) | GBFS | Manhattan | 62 | 546 | 2.86 |
| **Hard** (Inv 16) | Dijkstra | None | 20 | 47,876 | 202.50 |
| **Max (31)** (Inv 24) | A\* | Manhattan | 31 | 6,755 | 40.33 |
| **Max (31)** (Inv 24) | A\* | Euclidean | 31 | 38,436 | 290.49 |
| **Max (31)** (Inv 24) | A\* | Misplaced | 31 | 121,529 | 822.36 |
| **Max (31)** (Inv 24) | GBFS | Manhattan | 47 | 98 | 0.62 |
| **Max (31)** (Inv 24) | Dijkstra | None | 31 | 181,440 | 888.47 |

### 2. Hasil Batch Test (50 Puzzle Acak Solvable — A\* Manhattan)

| Metrik | Hasil |
| --- | :---: |
| **Kasus Terselesaikan** | `50 / 50 (100%)` |
| **Rata-rata Langkah** | `22.3` langkah |
| **Min / Max Langkah** | `14 / 28` langkah |
| **Rata-rata Node Dieksplorasi** | `806.0` node |
| **Rata-rata Waktu Eksekusi** | `5.51 ms` |
| **Total Waktu (50 Kasus)** | `275.75 ms` |

### Kesimpulan Analisis
* Pada kasus tersulit **`Max (31)`**, **Dijkstra** menelusuri tepat seluruh **$181.440$ konfigurasi *solvable*** di ruang keadaan 8-Puzzle untuk menemukan solusi 31 langkah.
* **A\* (Manhattan)** menemukan **solusi optimal 31 langkah yang sama** dengan hanya mengeksplorasi **$6.755$ node** (**96,3% lebih sedikit** dibanding Dijkstra) dalam waktu **40,33 ms**.
* **GBFS (Manhattan)** sangat cepat pada `Max (31)` (**98 node, 0,62 ms**), tetapi menghasilkan jalur non-optimal (**47 langkah** pada `Max (31)` dan **62 langkah** pada `Hard`).
