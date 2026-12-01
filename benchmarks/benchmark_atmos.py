"""Reproducible performance benchmarks for ATMOS (atmos-studio).

Measures:
  1. Atomistic pipeline scaling (ASE conversion, O(N) spatial-hash bond
     detection, and ViewportScene instanced buffer preparation) on FCC Cu
     supercells from 108 to 13,500 atoms.
  2. Coordination polyhedra detection scaling on periodic BaTiO3 supercells
     (40 to 2,560 atoms; 8 to 512 TiO6 octahedra).
  3. Blender Cycles cold-start CLI vs. warm persistent daemon
     (BlenderPreviewWorker) final render and cached-geometry camera orbit.

Usage:
  python benchmarks/benchmark_atmos.py --out benchmarks/results.json
  python benchmarks/benchmark_atmos.py --quick --no-blender
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

import ase
from ase.build import bulk
import ase.io
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from atmos_studio.cli import find_blender_executable, package_dir, resolve_style_path
from atmos_studio.convert import atoms_to_neutral_dict, convert_file
from atmos_studio.core.preview_worker import BlenderPreviewWorker
from atmos_studio.viewport3d import ViewportScene, _find_bonds, find_coordination_polyhedra


def _median_ms(fn: Any, repeats: int = 5, warmup: int = 1) -> tuple[float, Any]:
    last_val: Any = None
    for _ in range(warmup):
        last_val = fn()
    times_ms: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        last_val = fn()
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    return float(statistics.median(times_ms)), last_val


def _collect_environment(blender_path: Path | None) -> dict[str, Any]:
    blender_version = None
    if blender_path is not None and blender_path.is_file():
        try:
            proc = subprocess.run(
                [str(blender_path), "--version"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            first_line = (proc.stdout or "").strip().splitlines()
            if first_line:
                blender_version = first_line[0].strip()
        except Exception:
            blender_version = None

    cpu_model = platform.processor() or platform.machine()
    physical_cores: int | None = None
    gpus: list[str] = []
    if sys.platform.startswith("win"):
        try:
            ps_q = (
                "Get-CimInstance Win32_Processor | ForEach-Object { \"CPU:$($_.Name)|$($_.NumberOfCores)|$($_.NumberOfLogicalProcessors)\" }; "
                "Get-CimInstance Win32_VideoController | ForEach-Object { \"GPU:$($_.Name)\" }"
            )
            hw = subprocess.run(["powershell", "-NoProfile", "-Command", ps_q], capture_output=True, text=True, timeout=10, check=False)
            for ln in (hw.stdout or "").splitlines():
                ln = ln.strip()
                if ln.startswith("CPU:"):
                    parts = ln[4:].split("|")
                    if parts[0].strip():
                        cpu_model = parts[0].strip()
                    if len(parts) > 1 and parts[1].strip().isdigit():
                        physical_cores = int(parts[1].strip())
                elif ln.startswith("GPU:"):
                    gname = ln[4:].strip()
                    if gname and gname not in gpus:
                        gpus.append(gname)
        except Exception:
            pass

    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": cpu_model,
        "physical_cores": physical_cores,
        "logical_threads": os.cpu_count(),
        "gpus": gpus,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "ase": ase.__version__,
        "blender_executable": str(blender_path) if blender_path else None,
        "blender_version": blender_version,
    }


def _benchmark_atomistic_scaling(default_style: dict[str, Any], quick: bool) -> list[dict[str, Any]]:
    ks = (2, 4) if quick else (3, 6, 9, 12, 15)
    repeats = 2 if quick else 5
    warmup = 0 if quick else 1

    bond_cfg = dict(default_style.get("bonds", {}))
    bond_cfg["mode"] = "auto"
    bond_cfg["enabled"] = True

    rows: list[dict[str, Any]] = []
    for k in ks:
        atoms = bulk("Cu", "fcc", a=3.615, cubic=True).repeat((k, k, k))
        convert_ms, neutral = _median_ms(lambda a=atoms: atoms_to_neutral_dict(a), repeats=repeats, warmup=warmup)
        pos_arr = np.asarray(neutral["positions"], dtype=np.float64).reshape(-1, 3)
        syms = list(neutral["symbols"])

        bonds_ms, bond_pairs = _median_ms(
            lambda s=syms, p=pos_arr, bc=bond_cfg: _find_bonds(s, p, bc),
            repeats=repeats,
            warmup=warmup,
        )
        n_bonds = int(len(bond_pairs[0]))

        vp_ms, _ = _median_ms(
            lambda nd=neutral, st=default_style: ViewportScene.from_neutral_dict(nd, st, bonds_mode="auto"),
            repeats=repeats,
            warmup=warmup,
        )

        rows.append(
            {
                "supercell": f"{k}x{k}x{k}",
                "n_atoms": int(len(atoms)),
                "n_bonds": n_bonds,
                "convert_ms": round(convert_ms, 3),
                "bonds_ms": round(bonds_ms, 3),
                "viewport_scene_ms": round(vp_ms, 3),
            }
        )
    return rows


def _benchmark_polyhedra_scaling(default_style: dict[str, Any], quick: bool) -> list[dict[str, Any]]:
    batio3_cif = REPO_ROOT / "examples" / "04_perovskite_BaTiO3_2x2x2.cif"
    base_atoms = ase.io.read(str(batio3_cif))
    reps = (1,) if quick else (1, 2, 3, 4)
    repeats = 2 if quick else 5
    warmup = 0 if quick else 1

    rows: list[dict[str, Any]] = []
    for r in reps:
        atoms = base_atoms.repeat((r, r, r))
        syms = atoms.get_chemical_symbols()
        pos = atoms.get_positions()
        cell = atoms.get_cell().array
        pbc = list(atoms.get_pbc())

        poly_ms, polys = _median_ms(
            lambda s=syms, p=pos, st=default_style, c=cell, pb=pbc: find_coordination_polyhedra(
                s, p, style=st, cell_vecs=c, pbc=pb
            ),
            repeats=repeats,
            warmup=warmup,
        )
        rows.append(
            {
                "repeat": f"{r}x{r}x{r}",
                "n_atoms": int(len(atoms)),
                "n_polyhedra": int(len(polys)),
                "polyhedra_ms": round(poly_ms, 3),
            }
        )
    return rows


def _benchmark_blender_cycles(blender_exe: Path, style_path: Path, resolution: tuple[int, int] = (480, 360), samples: int = 8) -> dict[str, Any]:
    cu_cif = REPO_ROOT / "examples" / "fcc_cu_bulk.cif"
    scene_script = package_dir() / "scene_builder.py"
    views = ("iso", "a", "b", "c", "side-oblique")

    env = os.environ.copy()
    pkg_parent = str(package_dir().parent)
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{pkg_parent}{os.pathsep}{existing_pp}" if existing_pp else pkg_parent

    with tempfile.TemporaryDirectory(prefix="atmos_bench_") as tmpdir:
        tmp = Path(tmpdir)
        neutral_json = tmp / "cu.json"
        convert_file(cu_cif, neutral_json)

        # 1. Cold CLI renders (5 independent subprocess invocations on matched "iso" view)
        cold_times_ms: list[float] = []
        cycles_backend: str | None = None
        for idx in range(5):
            out_png = tmp / f"cold_{idx}.png"
            t0 = time.perf_counter()
            proc = subprocess.run(
                [
                    str(blender_exe),
                    "--background",
                    "--factory-startup",
                    "--python",
                    str(scene_script),
                    "--",
                    "--structure",
                    str(neutral_json),
                    "--style",
                    str(style_path),
                    "--view",
                    "iso",
                    "--resolution",
                    str(resolution[0]),
                    str(resolution[1]),
                    "--samples",
                    str(samples),
                    "--out",
                    str(out_png),
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if proc.returncode != 0 or not out_png.is_file():
                raise RuntimeError(
                    f"Cold Blender render failed (rc={proc.returncode}): {(proc.stderr or proc.stdout)[-400:]}"
                )
            if cycles_backend is None:
                for line in (proc.stdout or "").splitlines():
                    if "Using Cycles backend:" in line:
                        cycles_backend = line.split("Using Cycles backend:", 1)[1].strip()
                        break
            cold_times_ms.append(elapsed_ms)

        # 2. Persistent warm daemon (BlenderPreviewWorker)
        done_lock = threading.Lock()
        events: dict[int, tuple[threading.Event, float, str | None]] = {}

        def _on_done(seq: int, _out_path: str) -> None:
            t_done = time.perf_counter()
            with done_lock:
                ev, _, _ = events[seq]
                events[seq] = (ev, t_done, None)
                ev.set()

        def _on_err(seq: int, msg: str) -> None:
            t_done = time.perf_counter()
            with done_lock:
                if seq in events:
                    ev, _, _ = events[seq]
                    events[seq] = (ev, t_done, msg)
                    ev.set()

        worker = BlenderPreviewWorker(on_done=_on_done, on_error=_on_err)
        try:
            # Measure first frame including daemon process spawn, then steady-state preview & final
            def _run_preview(seq: int, view: str) -> float:
                ev = threading.Event()
                out_png = tmp / f"warm_prev_{seq}.png"
                t_start = time.perf_counter()
                with done_lock:
                    events[seq] = (ev, 0.0, None)
                worker.request(
                    {
                        "action": "render",
                        "seq": seq,
                        "scene_key": "bench_preview",
                        "geom_key": "bench_cu_108",
                        "blender_exe": str(blender_exe),
                        "structure": str(neutral_json),
                        "style": str(style_path),
                        "view": view,
                        "resolution": [resolution[0], resolution[1]],
                        "samples": samples,
                        "out": str(out_png),
                    }
                )
                if not ev.wait(timeout=120):
                    raise TimeoutError(f"Warm daemon preview timed out on seq={seq}")
                with done_lock:
                    _, t_done, err = events[seq]
                if err is not None or not out_png.is_file():
                    raise RuntimeError(f"Warm daemon preview failed on seq={seq}: {err}")
                return (t_done - t_start) * 1000.0

            warm_first_build_ms = _run_preview(1, "iso")
            orbit_times_ms: list[float] = []
            for seq_offset, view in enumerate(views, start=2):
                orbit_times_ms.append(_run_preview(seq_offset, view))

            final_times_ms: list[float] = []
            for idx in range(5):
                out_png = tmp / f"warm_final_{idx}.png"
                t0 = time.perf_counter()
                rc = worker.render_final(
                    {
                        "seq": 100 + idx,
                        "blender_exe": str(blender_exe),
                        "structure": str(neutral_json),
                        "style": str(style_path),
                        "view": "iso",
                        "resolution": [resolution[0], resolution[1]],
                        "samples": samples,
                        "out": str(out_png),
                    }
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                if rc != 0 or not out_png.is_file():
                    raise RuntimeError(f"Warm daemon render_final failed on iter={idx}")
                final_times_ms.append(elapsed_ms)
        finally:
            worker.stop()

    cold_med = float(statistics.median(cold_times_ms))
    cold_sd = float(statistics.stdev(cold_times_ms))
    warm_final_med = float(statistics.median(final_times_ms))
    warm_final_sd = float(statistics.stdev(final_times_ms))
    warm_orbit_med = float(statistics.median(orbit_times_ms))
    warm_orbit_sd = float(statistics.stdev(orbit_times_ms))
    return {
        "structure": "examples/fcc_cu_bulk.cif",
        "n_atoms": 108,
        "resolution": list(resolution),
        "samples": samples,
        "cycles_backend": cycles_backend,
        "preview_settings": "max_bounces=2, adaptive_threshold=0.06, geom_key cached",
        "cold_cli_runs_ms": [round(x, 2) for x in cold_times_ms],
        "cold_cli_median_ms": round(cold_med, 2),
        "cold_cli_sd_ms": round(cold_sd, 2),
        "warm_final_runs_ms": [round(x, 2) for x in final_times_ms],
        "warm_final_median_ms": round(warm_final_med, 2),
        "warm_final_sd_ms": round(warm_final_sd, 2),
        "warm_final_speedup": round(cold_med / max(1e-6, warm_final_med), 2),
        "warm_preview_first_build_ms": round(warm_first_build_ms, 2),
        "warm_preview_orbit_runs_ms": [round(x, 2) for x in orbit_times_ms],
        "warm_preview_orbit_median_ms": round(warm_orbit_med, 2),
        "warm_preview_orbit_sd_ms": round(warm_orbit_sd, 2),
        "warm_preview_orbit_speedup_vs_cold": round(cold_med / max(1e-6, warm_orbit_med), 2),
        "warm_preview_orbit_speedup_vs_warm_final": round(warm_final_med / max(1e-6, warm_orbit_med), 2),
    }


def run_benchmarks(
    *,
    quick: bool = False,
    include_blender: bool = True,
    blender_override: str | None = None,
) -> dict[str, Any]:
    """Run all ATMOS benchmark suites and return structured results."""
    style_path = resolve_style_path("default")
    default_style = json.loads(style_path.read_text(encoding="utf-8"))

    blender_path: Path | None = None
    if include_blender:
        try:
            blender_path = find_blender_executable(blender_override)
        except FileNotFoundError:
            blender_path = None

    atomistic = _benchmark_atomistic_scaling(default_style, quick=quick)
    polyhedra = _benchmark_polyhedra_scaling(default_style, quick=quick)

    cycles: dict[str, Any] | None = None
    if include_blender and blender_path is not None:
        cycles = _benchmark_blender_cycles(blender_path, style_path)

    return {
        "mode": "quick" if quick else "full",
        "environment": _collect_environment(blender_path),
        "atomistic_scaling": atomistic,
        "polyhedra_scaling": polyhedra,
        "blender_cycles": cycles,
    }


def _print_summary(results: dict[str, Any]) -> None:
    print("=== ATMOS Benchmark Summary ===")
    env = results["environment"]
    print(f"OS: {env['platform']} | Python {env['python']} | NumPy {env['numpy']} | ASE {env['ase']}")
    if env.get("blender_version"):
        print(f"Blender: {env['blender_version']}")
    print("\n[A] Atomistic Pipeline Scaling (FCC Cu):")
    print("| Supercell | Atoms | Bonds | Convert (ms) | Spatial-Hash Bonds (ms) | ViewportScene Total (ms) |")
    print("|---|---:|---:|---:|---:|---:|")
    for row in results["atomistic_scaling"]:
        print(
            f"| {row['supercell']} | {row['n_atoms']} | {row['n_bonds']} | "
            f"{row['convert_ms']:.2f} | {row['bonds_ms']:.2f} | {row['viewport_scene_ms']:.2f} |"
        )

    print("\n[B] Coordination Polyhedra Scaling (BaTiO3):")
    print("| Repeat | Atoms | Polyhedra | Detection (ms) |")
    print("|---|---:|---:|---:|")
    for row in results["polyhedra_scaling"]:
        print(f"| {row['repeat']} | {row['n_atoms']} | {row['n_polyhedra']} | {row['polyhedra_ms']:.2f} |")

    cyc = results.get("blender_cycles")
    if cyc:
        print(f"\n[C] Blender Cycles ({cyc.get('cycles_backend') or 'Cycles'}, 108 Cu atoms, 480x360, 8 samples):")
        print(f"- Cold CLI median:                 {cyc['cold_cli_median_ms']:.1f} ± {cyc['cold_cli_sd_ms']:.1f} ms")
        print(f"- Warm daemon final median:        {cyc['warm_final_median_ms']:.1f} ± {cyc['warm_final_sd_ms']:.1f} ms ({cyc['warm_final_speedup']:.2f}x faster)")
        print(f"- Warm daemon first preview+boot:  {cyc['warm_preview_first_build_ms']:.1f} ms")
        print(f"- Warm daemon cached preview orbit:{cyc['warm_preview_orbit_median_ms']:.1f} ± {cyc['warm_preview_orbit_sd_ms']:.1f} ms ({cyc['warm_preview_orbit_speedup_vs_cold']:.2f}x vs cold)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run reproducible ATMOS benchmarks.")
    parser.add_argument("--quick", action="store_true", help="Run reduced sizes suitable for CI smoke tests")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender Cycles subprocess benchmarks")
    parser.add_argument("--blender", default=None, help="Explicit path to Blender executable")
    parser.add_argument("--out", type=Path, default=None, help="Write JSON results to path")
    args = parser.parse_args(argv)

    results = run_benchmarks(
        quick=args.quick,
        include_blender=not args.no_blender,
        blender_override=args.blender,
    )
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote benchmark results -> {args.out}")
    _print_summary(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
