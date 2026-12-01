<p align="center">
  <img src="atmos_studio/assets/logo.png" width="112" alt="ATMOS Icon">
</p>

<h1 align="center">ATMOS</h1>

<p align="center">
  <strong>Atomic Modeling Studio</strong> (<code>atmos-studio</code>) &mdash; scriptable atomic &amp; crystal structure studio combining a <strong>60 Hz-targeted PySide6 + OpenGL 3.3</strong> interactive viewport, a <strong>warm headless Blender Cycles</strong> raytracing engine, an embedded natural-language <strong>Studio Agent</strong>, and reproducible JSON style/camera pipelines.<br>
  <sub>Maintained at <a href="https://github.com/polar2251/atmos-studio">polar2251/atmos-studio</a> &middot; DI Lab Organization Mirror: <a href="https://github.com/dilab-pnu/atmos">dilab-pnu/atmos</a></sub>
</p>

<p align="center">
  <a href="https://github.com/polar2251/atmos-studio/actions/workflows/ci.yml"><img src="https://github.com/polar2251/atmos-studio/actions/workflows/ci.yml/badge.svg" alt="CI Status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-1E7A56.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-356996.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Blender-4.x%20%7C%205.x-2B8C9E.svg" alt="Blender 4.x | 5.x">
</p>

<p align="center">
  <img src="examples/renders/fcc_cu_bulk.png" width="30%" alt="FCC Cu bulk">
  <img src="examples/renders/water_box.png" width="30%" alt="Periodic water box">
  <img src="examples/renders/co_on_pt111.png" width="30%" alt="CO on Pt(111) slab">
</p>

## Featured Journal Specimens ([DI Lab @ PNU](https://dilab-pnu.github.io/))

The showcase presets in [`examples/dilab_specimens/`](examples/dilab_specimens/) generate deterministic Cycles renders from raw atomic coordinates reported in published Data Intelligence Lab studies:

<table>
  <tr>
    <td align="center" width="33%">
      <img src="examples/renders/specimen_01_li2mno3.png" width="100%" alt="Monoclinic Li2MnO3 (C2/m)"><br>
      <strong>01 · Li<sub>2</sub>MnO<sub>3</sub> (C2/m)</strong><br>
      <sub>Wyckoff <code>site_colors</code>, beveled <code>MnO<sub>6</sub></code> octahedra + edges, grazing rim strips, <code>PERSP</code> DoF</sub>
    </td>
    <td align="center" width="33%">
      <img src="examples/renders/specimen_02_lips_md.png" width="100%" alt="Li2S + PxSy Reactive Melt Synthesis MD"><br>
      <strong>02 · Li<sub>2</sub>S + P<sub>x</sub>S<sub>y</sub> MD</strong><br>
      <sub>Site-differentiated S (<code>S_cryst</code>/<code>S_melt</code>), selective P–S bonds, shallow <code>PERSP</code> bokeh</sub>
    </td>
    <td align="center" width="33%">
      <img src="examples/renders/specimen_03_con4_sac.png" width="100%" alt="Planar Co-N4 Single-Atom Catalyst on Graphene"><br>
      <strong>03 · Co–N<sub>4</sub> / Graphene SAC</strong><br>
      <sub>Co point light + radial glow halo, <code>bicolor_split: "surface"</code>, <code>pair_radii</code>, pinpoint spot</sub>
    </td>
  </tr>
</table>

```bash
# Launch any homepage specimen interactively in the Desktop GUI (companion .style.json & .view.json auto-load)
atmos gui examples/dilab_specimens/01_li2mno3_c2m/01_li2mno3_c2m.extxyz

# Or reproduce the exact Cycles figure headlessly
atmos render examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.extxyz \
  --style examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.style.json \
  --view examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.view.json \
  --no-cell -o con4_sac.png
```

---

## Core Capabilities

- **60 Hz-Targeted OpenGL 3.3 Viewport + Live Cycles Preview**: Instanced shaded sphere impostors with crisp Hydrogen outlines, surface-balanced cylinders, draggable `Ref Axes` gizmo, scale bar (Å), H-bonds, and a warm headless Blender Cycles preview server that updates whenever camera movement settles.
- **Physical Van der Waals (`Bondi/Mantina/Alvarez`) & Display Modes**: Switch globally or per selected atom (`ATOM APPEARANCE`) between true space-filling **Van der Waals** (`VDW_RADII` for Z = 1–109), **Ball and Stick**, and **Licorice** representations, plus per-atom surface finishes (**Studio**, **Chalk**, **Flat**, **Metallic**, **Glossy**) and custom colors across both OpenGL and Blender Cycles. Default export `Save BG` stays `Transparent` RGBA.
- **Coordination Polyhedra (`--polyhedra`)**: Automatic transition-metal polyhedra detection (excluding Group 1/2 alkali/alkaline-earth ions by default) with beveled faces, clearcoat/IOR gloss, dark edge cylinders, and internal metal–ligand bonds.
- **Site-Label Overrides & Surface-Split Bonds**: Per-site coloring and sizing (`site_label` -> `site_colors` / `site_radii`), surface-split bicolor bonds (`bicolor_split: "surface"`), bond-pair radii (`pair_radii`), and monochrome pair overrides (`single_color_pairs`).
- **Atom Light Sources, Radial Halo & Bokeh DOF**: Turn selected atoms or elements into colored Cycles point lights with screen-space radial glow halos, adjust aperture f-stop / focus atom planes in `PERSP` or `ORTHO` cameras, and render with `AgX` tone mapping.
- **Embedded Studio Agent (`Agent` Tab)**: Control rendering styles, selection, per-atom overrides, lighting, Bokeh, cameras, trajectory frames, and exports in natural language — via **Google Gemini** (Recommended Free `$0` via AI Studio key or Gemini CLI) or local CLI tools (**ChatGPT Codex CLI**, **Claude Code CLI**) with dynamic model discovery + custom model entry, `/` slash-command picker, `Up`/`Down` prompt history, viewport vision snapshots, and single-step `Ctrl+Z` undo/redo. Note: invoking cloud/CLI agents sends your prompt, active style summary, and optional viewport snapshots to the chosen external provider.
- **Companion Auto-Load & Multi-Drop**: Dropping or opening `<name>.<ext>` automatically detects and loads sibling `<name>.style.json` and `<name>.view.json`, or drop structure + style + view files together.
- **Universal Format Support (`ASE -> JSON`)**: Reads `POSCAR`/`CONTCAR`/`.vasp`, `.cif`, `.xyz`/`.extxyz` (including multi-frame NEB/MD trajectories and `site_label`/`color` columns), LAMMPS `.data`/`.lmp` (`--type-map`), and `.json` without needing `ase` inside Blender's Python.

---

## Requirements

- **Python** `>= 3.10` (tested through Python 3.13/3.14 & `pip >= 25/26`) with `ase >= 3.22`, `numpy`, `pillow`, `PySide6 >= 6.6` (bundled by default), and `PyOpenGL >= 3.1.7`.
- **Blender** `4.x` or `5.x` (tested on Blender 4.x / 5.x LTS with Cycles OptiX / CUDA / Apple Metal / CPU) — optional if you only need the 60 Hz-targeted OpenGL viewport, required for Cycles raytracing and `.blend` export.

## Installation

Install directly via `pip` (modern `pip >= 25/26` compatible; desktop GUI included by default):

```bash
pip install git+https://github.com/polar2251/atmos-studio.git
# or from the DI Lab organization mirror:
pip install git+https://github.com/dilab-pnu/atmos.git
# or PEP 508 explicit extra syntax:
pip install "atmos-studio[qt] @ git+https://github.com/dilab-pnu/atmos.git"
```

Or clone and install locally:

```bash
git clone https://github.com/polar2251/atmos-studio.git
# (or: git clone https://github.com/dilab-pnu/atmos.git)
cd atmos-studio
pip install .                # standard self-contained install (includes Qt + OpenGL GUI)
# or: pip install -e ".[qt]" # editable development install
```

> CLI entry points `atmos`, `atmos-studio`, `atmos-gui`, and `import atmos_studio` are installed automatically (ensure `atmos` / `atmos-studio` is on `PATH`).

Blender is auto-detected across **Windows** (`Program Files\Blender Foundation\Blender*` and `%LOCALAPPDATA%`), **macOS** (`/Applications/Blender.app`), **Linux** (`/usr/bin/blender`, `/usr/local/bin/blender`, `/snap/bin/blender`, `/opt/blender*`), and `PATH`. If Blender is installed in a custom path, set `BLENDER_EXE` or pass `--blender`:

```powershell
$env:BLENDER_EXE = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
```

### Standalone Windows `.exe` & Desktop Shortcuts

Build a self-contained windowless Windows desktop bundle (`dist\AtmosStudio\AtmosStudio.exe`) and register Desktop + Start Menu shortcuts (`ATMOS.lnk`):

```bash
atmos install-desktop --build-exe
```

*(Requires PyInstaller in your active environment: `pip install pyinstaller`.)*

### Installing the Blender GUI Addon

Install and enable the N-panel addon (`View3D > Sidebar (N) > Atomic Studio`) directly into Blender:

```bash
atmos install-addon
```

To export a standalone `.zip` archive for **Edit > Preferences > Add-ons > Install from Disk**:

```bash
atmos install-addon --zip atmos_studio.zip
```

> **Note on Blender addon naming**: ATMOS registers its addon module under **`atmos_studio`**, display name **`ATMOS — Atomic Modeling Studio (for Blender)`**, N-panel tab **`Atomic Studio`**, and operator namespace **`atmos_studio.*`** so it coexists cleanly with Blender's built-in `io_mesh_atomic` importer.

---

## Desktop Studio (`atmos gui`)

Launch the PySide6 + OpenGL 3.3 desktop studio:

```bash
atmos gui [optional_structure] [--style <name|style.json>] [--view <view.json>]
# or:
atmos-gui [optional_structure]
```

<p align="center">
  <img src="examples/renders/gui_welcome_screen.png" width="92%" alt="ATMOS Startup Welcome Screen">
</p>

### Studio Tabs & Workflow

| Tab | Controls & Tools |
|---|---|
| **View** | Display mode (**Van der Waals**, **Ball and Stick**, **Licorice**), **Crystal Lattice**, **Ref Axes**, **Lattice (a,b,c)** vectors, **Polyhedra**, **Scale Bar (Å)**, **H-Bonds**, **Atom Labels**, surface **Texture** (**Studio**, **Chalk**, **Flat**, **Metallic**, **Glossy**), atom **Scale**, **Bond** mode & color (**style**, **bicolor**, **single**), and **Auto Blender Preview**. |
| **Select** | Filterable atom list (`All`, `Invert`, `Clear`, **Spotlight**), real-time distance / angle / dihedral measurements, **Fade Selected / Unselected** opacity slider, per-atom **ATOM APPEARANCE** overrides (`Style`, `Material`, custom `Color`), and **Atom Light Source** (`Set Selected as Light`, custom emission color, `Power`, optical `Halo`). |
| **Scene** | Camera presets (`ISO`, `Side`, `a/b/c`, `a*/b*/c*`), **Depth of Field (Bokeh)** (`Focus Selected`, focal plane offset, blur), supercell **Replicate**, **Wrap PBC**, **Crop Z**, built-in/custom **Style**, journal DPI **Resolution** presets (`Nature`/`ACS` 300–600 DPI), **Samples**, output & Blender paths. |
| **Agent** | Provider selector (**Google Gemini** Recommended Free `$0`, **ChatGPT Codex CLI**, **Claude Code CLI**), dynamically discovered model picker (`Custom model...` option), `Sign In` / `Free Key`, `Skill` manual viewer, `/` slash-command picker, `Up`/`Down` command history, `Ctrl+C` transcript copy, and `Ctrl+Z` / `Ctrl+Y` single-step scene undo/redo. |

### Mouse & Keyboard Shortcuts

- **Orbit / Pan / Zoom**: `Left-Drag` orbit, `Right-Drag` / `Middle-Drag` / `Shift+Left-Drag` pan, `Scroll` zoom, `Click` atom to toggle selection.
- **Shortcuts**: `Ctrl+O` Open, `Ctrl+R` Render High-Res PNG, `Ctrl+C` Copy image (or selected text in `Agent`/`Log`), `Ctrl+Z` / `Ctrl+Y` Undo / Redo, `R` Fit view, `Esc` Clear selection, `F1` / `?` Shortcuts dialog.
- **Exports**: **Render High-Res PNG** (default `Save BG`: `Transparent`), **Top+Side** dual-view stitched panel, **Batch...** multi-file render, **Save View** (`view.json`), and **Blender** (`.blend` export).

---

## Headless CLI Usage

### Render & Convert

```bash
# Quick sample CIF in any empty directory
python -c "from ase.build import bulk; import ase.io; ase.io.write('fcc_cu_bulk.cif', bulk('Cu', 'fcc', a=3.615, cubic=True).repeat((3, 3, 3)))"

# Default isometric view (azimuth 35°, elevation 20°)
atmos render fcc_cu_bulk.cif --style default --view iso --out cu.png

# Slab with large vacuum: side-oblique preset + automatic Z-range cropping
atmos render examples/co_on_pt111.vasp --style default --view side-oblique --crop-z auto --resolution 1400 1200 --out slab.png

# Highlight adsorbate atoms (indices 100,101) in Ball-and-Stick + Glossy over a VdW Pt(111) slab
atmos render examples/co_on_pt111.vasp --atom-style vdw --atom-style-override 100,101=ball-and-stick --atom-material 100,101=glossy --out co_hybrid.png

# Oxide crystal with automatic transition-metal polyhedra and dark composite background
atmos render examples/04_perovskite_BaTiO3_2x2x2.cif --polyhedra auto --background "#0F172A" --out batio3.png

# Supercell replication + saving an editable .blend file
atmos render examples/water_box.xyz --replicate 2 2 1 --view iso --out water_221.png --save-blend water_221.blend

# LAMMPS data file with explicit type mapping
atmos render structure.data --type-map "1:Al,2:C,3:H" --view side-oblique --crop-z auto --out slab.png
```

### View Presets & Flags

| Option | Values / Effect |
|---|---|
| `--view` | `iso` (`35°/20°`), `side-oblique` (`25°/10°`), `a`, `b`, `c`, `a*`, `b*`, `c*`, or `<path/to/view.json>` (with optional `--fit-view`) |
| `--polyhedra` | `style` (follow JSON), `auto` (detect coordination polyhedra excluding Group 1/2), `none` |
| `--bonds` | `table`, `auto`, `none` (`--bond-color`: `style`, `single`, `bicolor`) |
| `--background` | `transparent`, `white`, `dark`, or `#RRGGBB` final PNG background compositing |
| `--atom-style` / `--texture` | `vdw` \| `ball-and-stick` \| `licorice` and `studio` \| `chalk` \| `flat` \| `metallic` \| `glossy` |
| `--atom-color` / `--atom-material` / `--atom-style-override` | Per-element (`Pt=#D0D0E0`) or per-index (`0,1=glossy`, `100-101=ball-and-stick`) overrides |
| `--zoom` / `--orbit` / `--center-element` | Magnify camera, orbit `[yaw, pitch]` deg, or center camera on element(s) |
| `--focus-element` / `--dof-blur` / `--dof-fstop` | Lock Bokeh DOF onto element(s) with controllable blur (`0.05..2.0`) or f-stop |
| `--light-element` / `--light-color` / `--light-power` / `--light-halo` | Turn element(s) into colored point lights with optical glow halo |
| `--radius-scale` | Continuous sphere radius multiplier (e.g., `0.78`) |
| `--crop-z` | `auto` or `bot,top` Å margin around slab atoms |
| `--no-cell` / `--no-wrap` | Hide periodic cell wireframe / keep coordinates unwrapped |
| `atmos inspect` | Print formula, element counts, `site_label` values, cell parameters, and companion files (`--json`) |
| `atmos convert` | Export structure directly to neutral JSON via ASE (`-o structure.json`) |
| `atmos styles` | List built-in styles (`default`, `studio`, `matte`, `ball_and_stick`) |

---

## External AI Agents & Unified Skill (`Antigravity` · `Claude Code` · `Codex` · In-App `Agent`)

**One unified skill and one CLI drive everything**: both external AI agents (**Google Antigravity**, **Claude Code**, **OpenAI Codex**) and the Studio's embedded **Agent** tab share [`skills/atmos/SKILL.md`](skills/atmos/SKILL.md) and the same `atmos` CLI flags (`inspect`, `render --atom-style --atom-material --atom-color --zoom --focus-element --dof-blur --light-element`, `.style.json`/`.view.json`). Inside the Desktop GUI, CLI responses from the embedded Agent apply live to the OpenGL 3D + Cycles preview as a single undoable (`Ctrl+Z`) step.

Install the third-party skill/plugin into all detected agent runtimes with one command:

```bash
# Install into Antigravity (~/.gemini/config/plugins/atmos-studio),
# Claude Code (~/.claude/skills/atmos), and Codex (~/.codex/skills/atmos)
atmos install-skill

# Or install selectively (--target antigravity | claude | codex) or directly from GitHub:
npx skills add polar2251/atmos-studio
# Codex: python ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo polar2251/atmos-studio --path skills/atmos
```

---

## Customizing Styles

Built-in styles live in `styles/*.json` (`default`, `studio`, `matte`, `ball_and_stick`) and mirror into `atmos_studio/styles/`:

- `elements`: `colors`, `site_colors`, `radii`, `site_radii`, `radius_mode` (`"vdw"` optional), `radius_scale`, and `radius_fallback`.
- `material`: Principled BSDF controls plus `metal` / `nonmetal` / `by_element` / `by_site` profiles (`roughness`, `metallic`, `specular`, `coat_weight`, `subsurface_weight`, `ao_factor`, or preset names including `"glossy"`).
- `bonds`: `mode`, `color_mode`, `bicolor_split` (`"center"` / `"surface"`), `radius`, `pair_radii`, `single_color_pairs`, `cutoffs`, `skip_pbc`.
- `polyhedra`: `enabled`, `centers`, `ligands`, `cutoff`, `min_vertices`/`max_vertices`, `alpha`, `ior`, `coat_weight`, `bevel_width`, `inset_scale`, `edge_radius`, `show_center_bonds`.
- `light_sources`: Element/site/index emitters with emission `color`, `intensity`, and screen-space radial `halo`.
- `camera`, `lighting`, `world`, `render`: `ORTHO` or `PERSP` lens/DOF fields, `sun`/`fill`/`rim` + `extra_lights`, `view_transform` (`"AgX"`), `samples`, and `background`.

---

## Examples Directory

- **Core Showcase Structures** (also available on the Welcome screen):
  - [`examples/fcc_cu_bulk.cif`](examples/fcc_cu_bulk.cif) — 3×3×3 FCC Cu supercell
  - [`examples/water_box.xyz`](examples/water_box.xyz) — Periodic box of 12 water molecules (`extxyz`)
  - [`examples/co_on_pt111.vasp`](examples/co_on_pt111.vasp) — CO adsorbate centered on a 5×5×4 Pt(111) slab
  - Additional tutorials (`01`–`06`): CH₃OH/Cu(111), H-bond water-ammonia ring, CO/Pt(111) initial/final relaxation, BaTiO₃ perovskite, 5-frame NEB trajectory, and tilted hexagonal MoS₂ (`python examples/generate_examples.py`)
- **DI Lab Homepage Specimen Packs** ([`examples/dilab_specimens/`](examples/dilab_specimens/)):
  - [`01_li2mno3_c2m/`](examples/dilab_specimens/01_li2mno3_c2m/README.md) — Monoclinic Li₂MnO₃ (*Chem. Mater.* 2024)
  - [`02_lips_synthesis_md/`](examples/dilab_specimens/02_lips_synthesis_md/README.md) — Li₂S + PₓSᵧ MLIP synthesis snapshot (*Chem. Eng. J.* 2026)
  - [`03_con4_graphene_sac/`](examples/dilab_specimens/03_con4_graphene_sac/README.md) — Planar Co–N₄ graphene SAC (*Nanoscale* 2026)

---

## Comparison with Related Visualization Packages

| Capability | **ATMOS** | **VESTA** | **OVITO** | **PyMOL** | **`batoms` (Beautiful Atoms)** | **MolecularNodes** |
|---|---|---|---|---|---|---|
| Standalone 60 Hz-targeted viewport (no Blender UI required) | **Yes** (PySide6 + OpenGL 3.3) | Yes (native) | Yes (native) | Yes (native) | No (inside Blender) | No (inside Blender) |
| Raytracing / path tracing | **Yes** (persistent Cycles daemon) | No (OpenGL) | Yes (OSPRay / VisRTX) | Yes (ray / Tachyon) | Yes (Blender Cycles) | Yes (Blender Cycles) |
| Coordination polyhedra & crystallographic axes/vectors | **Yes** (automated + beveled) | Yes (native) | Yes (modifiers / vectors) | No | Yes | Biomolecular focus |
| Declarative JSON / scriptable state | **Yes** (`.style.json` + `.view.json`) | Partial (`.vesta` text) | Python/state scripts | `.pml` / `.pse` scripts | Python scripts | `.blend` / Geometry Nodes |
| Headless CLI batch rendering (`POSCAR`/`CIF`/`XYZ`/LAMMPS) | **Yes** (`atmos render`) | Limited (`-nogui`) | Yes (`ovitos` Python) | Yes (`-c` / `.pml`) | Yes (Blender `--python`) | Yes (Blender `--python`) |
| Per-atom light emitters, radial glow & Bokeh DOF | **Yes** (built-in JSON/CLI/GUI) | No | Camera DOF (OSPRay/VisRTX) | Camera DOF (`focal_blur`) | Manual Blender setup | Manual Blender setup |
| Unified natural-language Agent + CLI skill (`SKILL.md`) | **Yes** (Gemini / Codex / Claude) | No | No | No | No | No |

---

## Performance Benchmarks

Measured via [`benchmarks/benchmark_atmos.py`](benchmarks/benchmark_atmos.py) (see [`benchmarks/README.md`](benchmarks/README.md) and [`benchmarks/results.json`](benchmarks/results.json)) on Windows 11 (`AMD Ryzen 7 7800X3D`, 8 physical cores / 16 logical threads, `NVIDIA GeForce RTX 5070 Ti`, Python `3.10.0`, NumPy `2.2.6`, ASE `3.29.0`, Blender `5.2.3 LTS` `OPTIX`):

- **O(N) Scene Preparation**: Cubic FCC Cu supercells scale cleanly from **6.33 ms** (108 atoms, 450 bonds) to **58.07 ms** (864 atoms), **216.47 ms** (2,916 atoms), **547.42 ms** (6,912 atoms), and **1,120.76 ms** (13,500 atoms, 75,690 bonds).
- **O(N) Coordination Polyhedra Detection (BaTiO₃)**: Spatial-hash grid detection scales from **6.32 ms** (40 atoms, 8 octahedra) to **50.92 ms** (320 atoms, 64 octahedra), **173.29 ms** (1,080 atoms, 216 octahedra), and **418.38 ms** (2,560 atoms, 512 octahedra).
- **Warm Cycles Daemon vs. Cold CLI** (108 Cu atoms, `480 × 360`, 8 samples, `OPTIX`, *n* = 5 repeats on matched `iso` view): Cold headless CLI takes **2,120.4 ± 46.5 ms** median; persistent daemon final-quality rendering drops to **273.8 ± 8.1 ms** (**7.74× faster** at identical mesh/bounce quality), and reduced-bounce cached-BVH fast preview orbit (`max_bounces=2`) completes in **30.3 ± 1.3 ms** (**69.92× faster** than cold CLI).

---

## Citation

If you use **ATMOS** in a scientific publication, presentation, or figure preparation, please cite:

> H. Lee and J. Kang, *ATMOS: Atomic Modeling Studio for Scriptable Crystal and Atomistic Visualization*, Data Intelligence Lab, Pusan National University (2026), https://github.com/polar2251/atmos-studio (DI Lab mirror: https://github.com/dilab-pnu/atmos).

```bibtex
@software{lee2026atmos,
  author       = {Lee, Huiyeol and Kang, Joonhee},
  title        = {{ATMOS}: Atomic Modeling Studio for Scriptable Crystal and Atomistic Visualization},
  year         = {2026},
  organization = {Data Intelligence Lab, Pusan National University},
  url          = {https://github.com/polar2251/atmos-studio},
  note         = {Organization mirror: https://github.com/dilab-pnu/atmos}
}
```

Machine-readable metadata is also provided in [`CITATION.cff`](CITATION.cff) (supported directly by GitHub's *"Cite this repository"* sidebar).

---

## License

Released under the [MIT License](LICENSE).

- **Blender-runtime modules** (`atmos_studio/scene_builder.py` and `addon/atmos_studio/__init__.py`) are dual-licensed under **`MIT OR GPL-3.0-or-later`** to remain compatible with both MIT source reuse and external GPL Blender (`bpy`) execution.
- **Third-party runtime dependencies**: **PySide6** / **shiboken6** (GNU LGPL-3.0-only), **ASE** (GNU LGPL-2.1-or-later), **NumPy** & **PyOpenGL** (BSD-3-Clause), and **Pillow** (HPND / MIT-CMU). See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for complete notices, source offer links, and LGPL relinking instructions.
- **Blender trademark notice**: *Blender* and the Blender logo are registered trademarks of the Blender Foundation; **ATMOS** is an independent project and is not affiliated with or endorsed by the Blender Foundation. Blender itself is invoked as a separate external user installation licensed under GNU GPL-3.0-or-later.
