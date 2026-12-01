# ATMOS Reproducible Benchmarks

Quantitative benchmarks measuring scene preparation scaling, coordination polyhedra detection, and persistent Blender Cycles daemon acceleration.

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

**Reference Environment**: Windows 11 (`AMD64`, 16 logical cores), Python `3.10.0`, NumPy `2.2.6`, ASE `3.29.0`, Blender `5.2.3 LTS`.

### 1. Atomistic Pipeline Scaling (Cubic FCC Cu Supercells)

| Supercell | Atoms | Bonds | Convert (ms) | Spatial-Hash Bonds (ms) | `ViewportScene` Total (ms) |
|---|---:|---:|---:|---:|---:|
| 3×3×3 | 108 | 450 | 0.12 | 5.51 | 6.96 |
| 6×6×6 | 864 | 4,356 | 0.62 | 52.97 | 57.43 |
| 9×9×9 | 2,916 | 15,606 | 1.89 | 193.48 | 228.78 |
| 12×12×12 | 6,912 | 38,088 | 7.50 | 508.12 | 578.73 |
| 15×15×15 | 13,500 | 75,690 | 8.52 | 1,057.13 | 1,156.26 |

### 2. Coordination Polyhedra Detection Scaling (BaTiO₃)

| Repeat | Atoms | TiO₆ Polyhedra | Detection Time (ms) |
|---|---:|---:|---:|
| 1×1×1 | 40 | 8 | 6.05 |
| 2×2×2 | 320 | 64 | 52.98 |
| 3×3×3 | 1,080 | 216 | 221.11 |
| 4×4×4 | 2,560 | 512 | 735.32 |

### 3. Cold-Start CLI vs. Persistent Warm Cycles Daemon

Measured on `examples/fcc_cu_bulk.cif` (108 Cu atoms, `480 × 360`, 8 Cycles samples):

| Mode | Median Latency (ms) | Speedup vs. Cold CLI | Notes |
|---|---:|---:|---|
| Cold CLI subprocess (`--background --factory-startup`) | 2,445.9 | 1.00× | Fresh Blender boot + scene build + render per call |
| Warm daemon (`render_final`, persistent process) | 538.3 | 4.54× | Reuses warm Cycles runtime, identical final mesh settings |
| Warm daemon (1st preview + daemon boot) | 2,084.8 | 1.17× | One-time persistent worker startup + initial scene build |
| Warm daemon (cached-geometry camera orbit, 5 views) | 30.7 | 79.73× | Reuses `geom_key`, updates camera matrices in place |
