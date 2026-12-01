# Contributing to ATMOS

Thank you for contributing to **ATMOS (`atmos-studio`)**!

## Development Setup

```bash
git clone https://github.com/polar2251/atmos-studio.git
cd atmos-studio
python -m pip install --upgrade pip
pip install -e .
```

Blender 4.x or 5.x is optional for unit tests and the OpenGL 3.3 viewport, and required for headless Cycles path-tracing and `.blend` export.

## Running the Test Suite

ATMOS tests use Python's standard-library `unittest` runner:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

To test the PySide6 GUI headlessly (matching Linux CI runners):

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_*.py" -v
```

## Synchronized Mirrored Assets

ATMOS bundles self-contained copies of its built-in styles, Blender addon, and agent skill inside `atomic_blender/` so `pip install` works standalone:

- Root `styles/*.json` <-> `atomic_blender/styles/*.json`
- Root `addon/atomic_blender_studio/*` <-> `atomic_blender/addon/atomic_blender_studio/*`
- Root `skills/atmos/*` <-> `atomic_blender/skills/atmos/*`

Always update both copies together; `tests/test_convert_and_styles.py::TestAtomicBlender::test_packaged_styles_and_addon_match_root` enforces byte-level parity.

## Reproducible Benchmarks

Run the quick CI benchmark check (no Blender required):

```bash
python benchmarks/benchmark_atmos.py --quick --no-blender
```

Run the full suite (including cold CLI vs. persistent warm Cycles daemon timings when Blender is installed):

```bash
python benchmarks/benchmark_atmos.py --out benchmarks/results.json
```

## Branches and Pull Requests

- Target the `develop` branch with concise topic branches (`feat/<topic>`, `fix/<topic>`, `perf/<topic>`, `docs/<topic>`).
- Keep pull requests focused, ensure all `unittest` checks pass, and do not commit large `.png`/`.blend`/trajectory binaries outside curated example assets.
