# ATMOS Reproducible Benchmarks

Quantitative benchmarks measuring scene preparation scaling, spatial-hash coordination polyhedra detection, and persistent Blender Cycles daemon acceleration.

## Reproduction Commands

Run the quick CI benchmark (no Blender required):

```bash
python benchmarks/benchmark_atmos.py --quick --no-blender
```

Run the full suite (writes `benchmarks/results.json`):

```bash
python benchmarks/benchmark_atmos.py --out benchmarks/results.json
```

Regenerate publication plots (`benchmarks/figures/benchmark_performance.pdf` and `.png`):

```bash
python benchmarks/plot_benchmarks.py --input benchmarks/results.json --out-dir benchmarks/figures
```

## Measured Results (`benchmarks/results.json`)

**Reference Environment**: Windows 11 (`AMD64`), `AMD Ryzen 7 7800X3D` (8 physical cores / 16 logical threads), `NVIDIA GeForce RTX 5070 Ti` (`OPTIX`), Python `3.10.0`, NumPy `2.2.6`, ASE `3.29.0`, Blender `5.2.3 LTS`.

### 1. Atomistic Pipeline Scaling (Cubic FCC Cu Supercells)

| Supercell | Atoms | Bonds | Convert (ms) | Spatial-Hash Bonds (ms) | `ViewportScene` Total (ms) |
|---|---:|---:|---:|---:|---:|
| 3×3×3 | 108 | 450 | 0.16 | 5.71 | 6.33 |
| 6×6×6 | 864 | 4,356 | 0.61 | 53.21 | 58.07 |
| 9×9×9 | 2,916 | 15,606 | 1.86 | 190.97 | 216.47 |
| 12×12×12 | 6,912 | 38,088 | 4.43 | 487.64 | 547.42 |
| 15×15×15 | 13,500 | 75,690 | 8.68 | 1,033.53 | 1,120.76 |

### 2. Coordination Polyhedra Detection Scaling (BaTiO₃, Spatial-Hash Grid)

| Repeat | Atoms | TiO₆ Polyhedra | Detection Time (ms) |
|---|---:|---:|---:|
| 1×1×1 | 40 | 8 | 6.32 |
| 2×2×2 | 320 | 64 | 50.92 |
| 3×3×3 | 1,080 | 216 | 173.29 |
| 4×4×4 | 2,560 | 512 | 418.38 |

### 3. Cold-Start CLI vs. Persistent Warm Cycles Daemon

Measured on `examples/fcc_cu_bulk.cif` (108 Cu atoms, `480 × 360`, 8 Cycles samples, `OPTIX`, `n = 5` repeats on matched `iso` view):

| Mode | Median ± SD (ms) | Speedup vs. Cold CLI | Notes |
|---|---:|---:|---|
| Cold CLI subprocess (`--background --factory-startup`) | 2,120.4 ± 46.5 | 1.00× | Fresh Blender boot + scene build + full render per call |
| Warm daemon (`render_final`, persistent process) | 273.8 ± 8.1 | 7.74× | Reuses warm Cycles runtime, identical final mesh and bounce settings |
| Warm daemon (1st preview + daemon boot) | 1,967.9 | 1.08× | One-time persistent worker startup + initial scene build |
| Warm daemon (cached preview orbit, 5 views) | 30.3 ± 1.3 | 69.92×* | Reuses `geom_key` BVH, updates camera in place with reduced-bounce preview (`max_bounces=2`, `adaptive_threshold=0.06`) |
