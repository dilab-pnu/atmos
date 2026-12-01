<p align="center">
  <img src="atomic_blender/assets/logo.png" width="112" alt="Atomic Blender Studio Icon">
</p>

<h1 align="center">Atomic Blender Studio</h1>

<p align="center">
  Publication-grade atomic &amp; crystal structure studio combining a <strong>60fps PySide6 + OpenGL 3.3</strong> interactive viewport, a <strong>warm headless Blender Cycles</strong> raytracing engine, an embedded natural-language <strong>Studio Agent</strong>, and reproducible JSON style/camera pipelines.
</p>

<p align="center">
  <img src="examples/renders/fcc_cu_bulk.png" width="30%" alt="FCC Cu bulk">
  <img src="examples/renders/water_box.png" width="30%" alt="Periodic water box">
  <img src="examples/renders/co_on_pt111.png" width="30%" alt="CO on Pt(111) slab">
</p>

## Featured Journal Specimens ([DI Lab @ PNU](https://dilab-pnu.github.io/))

All three homepage specimen figures from the [Data Intelligence Lab website](https://dilab-pnu.github.io/#software) can be reproduced 100% identically from [`examples/dilab_specimens/`](examples/dilab_specimens/):

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://dilab-pnu.github.io/assets/home_q3.webp" width="100%" alt="Monoclinic Li2MnO3 (C2/m)"><br>
      <strong>01 · Li<sub>2</sub>MnO<sub>3</sub> (C2/m)</strong><br>
      <sub>Wyckoff <code>site_colors</code>, beveled <code>MnO<sub>6</sub></code> octahedra + edges, grazing rim strips, <code>PERSP</code> DoF</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://dilab-pnu.github.io/assets/home_argyrodite.webp" width="100%" alt="Li2S + PxSy Reactive Melt Synthesis MD"><br>
      <strong>02 · Li<sub>2</sub>S + P<sub>x</sub>S<sub>y</sub> MD</strong><br>
      <sub>Site-differentiated S (<code>S_cryst</code>/<code>S_melt</code>), selective P–S bonds, shallow <code>PERSP</code> bokeh</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://dilab-pnu.github.io/assets/home_sac.webp" width="100%" alt="Planar Co-N4 Single-Atom Catalyst on Graphene"><br>
      <strong>03 · Co–N<sub>4</sub> / Graphene SAC</strong><br>
      <sub>Co point light + radial glow halo, <code>bicolor_split: "surface"</code>, <code>pair_radii</code>, pinpoint spot</sub>
    </td>
  </tr>
</table>

```bash
# Launch any homepage specimen interactively in the Desktop GUI (companion .style.json & .view.json auto-load)
atomic-blender gui examples/dilab_specimens/01_li2mno3_c2m/01_li2mno3_c2m.extxyz

# Or reproduce the exact Cycles figure headlessly
atomic-blender render examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.extxyz \
  --style examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.style.json \
  --view examples/dilab_specimens/03_con4_graphene_sac/03_con4_graphene_sac.view.json \
  --no-cell -o con4_sac.png
```

---

## Core Capabilities

- **60fps OpenGL 3.3 Viewport + Live Cycles Preview**: Instanced shaded sphere impostors with crisp Hydrogen outlines, surface-balanced cylinders, draggable `Ref Axes` gizmo, scale bar (Å), H-bonds, and a warm headless Blender Cycles preview server that updates whenever camera movement settles.
- **Physical Van der Waals (`Bondi/ASE`) & Publication Display Modes**: Switch smoothly between true space-filling **Van der Waals** (`VDW_RADII` for Z = 1–109), **Ball and Stick**, and **Licorice** representations across both OpenGL and Blender Cycles, alongside `Dark` (default), `White`, and `Transparent` backdrops and independent PNG `Save BG` compositing.
- **Coordination Polyhedra (`--polyhedra`)**: Automatic transition-metal polyhedra detection (excluding Group 1/2 alkali/alkaline-earth ions by default) with beveled faces, clearcoat/IOR gloss, dark edge cylinders, and internal metal–ligand bonds.
- **Site-Label Overrides & Surface-Split Bonds**: Per-site coloring and sizing (`site_label` -> `site_colors` / `site_radii`), surface-split bicolor bonds (`bicolor_split: "surface"`), bond-pair radii (`pair_radii`), and monochrome pair overrides (`single_color_pairs`).
- **Atom Light Sources, Radial Halo & Bokeh DOF**: Turn selected atoms or elements into colored Cycles point lights with projected optical glow halos, adjust aperture f-stop / focus atom planes in `PERSP` or `ORTHO` cameras, and render with `AgX` tone mapping.
- **Embedded Studio Agent (`Agent` Tab)**: Control rendering styles, selection, lighting, Bokeh, cameras, trajectory frames, and exports in natural language — at **$0 extra cost** via free tiers (`GitHub Copilot`, local `Ollama`, `Google Gemini` free key/CLI, `Groq` free key, `ChatGPT Codex`) or existing CLI subscriptions (`Claude Code`, `Codex`, `Copilot`). Includes a `/` slash-command picker, `Up`/`Down` prompt history, viewport vision snapshots, and single-step Studio `Ctrl+Z` undo/redo.
- **Companion Auto-Load & Multi-Drop**: Dropping or opening `<name>.<ext>` automatically detects and loads sibling `<name>.style.json` and `<name>.view.json`, or drop structure + style + view files together.
- **Universal Format Support (`ASE -> JSON`)**: Reads `POSCAR`/`CONTCAR`/`.vasp`, `.cif`, `.xyz`/`.extxyz` (including multi-frame NEB/MD trajectories and `site_label`/`color` columns), LAMMPS `.data`/`.lmp` (`--type-map`), and `.json` without needing `ase` inside Blender's Python.

---

## Requirements

- **Python** `>= 3.10` with `ase >= 3.22`, `numpy`, `pillow`, and for the desktop GUI: `PySide6 >= 6.6` and `PyOpenGL >= 3.1.7` (`pip install -e ".[qt]"` or `pip install .[qt]`).
- **Blender** `4.x` or `5.x` (tested on Blender 4.x / 5.x LTS with Cycles OptiX/CUDA/CPU) — optional if you only need the 60fps OpenGL viewport, required for Cycles raytracing and `.blend` export.

## Installation

Install with desktop GUI dependencies (`PySide6` + `PyOpenGL`):

```bash
pip install "git+https://github.com/polar2251/atomic-blender-studio.git#egg=atomic-blender[qt]"
```

Or clone and install locally:

```bash
git clone https://github.com/polar2251/atomic-blender-studio.git
cd atomic-blender-studio
pip install ".[qt]"          # standard self-contained install
# or: pip install -e ".[qt]" # editable development install
```

Blender is auto-detected across **Windows** (`Program Files\Blender Foundation\Blender*` and `%LOCALAPPDATA%`), **macOS** (`/Applications/Blender.app`), **Linux** (`/usr/bin/blender`, `/usr/local/bin/blender`, `/snap/bin/blender`, `/opt/blender*`), and `PATH`. If Blender is installed in a custom path, set `BLENDER_EXE` or pass `--blender`:

```powershell
$env:BLENDER_EXE = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
```

### Standalone Windows `.exe` & Desktop Shortcuts

Build a self-contained windowless Windows desktop bundle (`dist\AtomicBlenderStudio\AtomicBlenderStudio.exe`) and register Desktop + Start Menu shortcuts:

```bash
atomic-blender install-desktop --build-exe
```

*(Requires PyInstaller in your active environment: `pip install pyinstaller`.)*

### Installing the Blender GUI Addon

Install and enable the N-panel addon (`View3D > Sidebar (N) > Atomic Studio`) directly into Blender:

```bash
atomic-blender install-addon
```

To export a standalone `.zip` archive for **Edit > Preferences > Add-ons > Install from Disk**:

```bash
atomic-blender install-addon --zip atomic_blender_studio.zip
```

> **Note on Blender built-in addon naming**: Blender ships with a built-in `"Atomic Blender (PDB/XYZ)"` addon (`io_mesh_atomic`). This project registers under **`atomic_blender_studio`**, display name **`Atomic Blender Studio (Publication Renderer)`**, N-panel tab **`Atomic Studio`**, and operator namespace **`atomic_studio.*`** so both addons coexist without conflicts.

---

## Desktop Studio (`atomic-blender gui`)

Launch the PySide6 + OpenGL 3.3 desktop studio:

```bash
atomic-blender gui [optional_structure] [--style <name|style.json>] [--view <view.json>]
# or:
atomic-blender-gui [optional_structure]
```

<p align="center">
  <img src="examples/renders/gui_welcome_screen.png" width="92%" alt="Atomic Blender Studio Startup Welcome Screen">
</p>

### Studio Tabs & Workflow

| Tab | Controls & Tools |
|---|---|
| **View** | Display mode (**Van der Waals**, **Ball and Stick**, **Licorice**), **Crystal Lattice**, **Ref Axes**, **Lattice (a,b,c)** vectors, **Polyhedra**, **Scale Bar (Å)**, **H-Bonds**, **Atom Labels**, surface **Texture** (**Studio**, **Chalk**, **Flat**, **Metallic**), atom **Scale**, **Bond** mode & color (**style**, **bicolor**, **single**), and **Auto Blender Preview**. |
| **Select** | Filterable atom list (`All`, `Invert`, `Clear`, **Spotlight**), real-time distance / angle / dihedral measurements, **Fade Selected / Unselected** opacity slider, and **Atom Light Source** (`Set Selected as Light`, custom emission color, `Power`, optical `Halo`). |
| **Scene** | Camera presets (`ISO`, `Side`, `a/b/c`, `a*/b*/c*`), **Depth of Field (Bokeh)** (`Focus Selected`, focal plane offset, blur), supercell **Replicate**, **Wrap PBC**, **Crop Z**, built-in/custom **Style**, journal DPI **Resolution** presets (`Nature`/`ACS` 300–600 DPI), **Samples**, output & Blender paths. |
| **Agent** | Provider selector (free-tier & subscription backends), model picker, one-click `Sign In` / `Free Key`, `Skill` manual viewer, `/` slash-command picker, `Up`/`Down` command history, `Ctrl+C` transcript copy, and `Ctrl+Z` / `Ctrl+Y` single-step scene undo/redo. |

### Mouse & Keyboard Shortcuts

- **Orbit / Pan / Zoom**: `Left-Drag` orbit, `Right-Drag` / `Middle-Drag` / `Shift + Left-Drag` pan, `Scroll` zoom, `Click` atom to toggle selection.
- **Shortcuts**: `Ctrl+O` Open, `Ctrl+R` Render High-Res PNG, `Ctrl+C` Copy image (or selected text in `Agent`/`Log`), `Ctrl+Z` / `Ctrl+Y` Undo / Redo, `R` Fit view, `Esc` Clear selection, `F1` / `?` Shortcuts dialog.
- **Exports**: **Render High-Res PNG**, **Top+Side** dual-view stitched panel, **Batch...** multi-file render, **Save View** (`view.json`), and **Blender** (`.blend` export).

---

## Headless CLI Usage

### Render & Convert

```bash
# Quick sample CIF in any empty directory
python -c "from ase.build import bulk; import ase.io; ase.io.write('fcc_cu_bulk.cif', bulk('Cu', 'fcc', a=3.615, cubic=True).repeat((3, 3, 3)))"

# Default isometric view (azimuth 35°, elevation 20°)
atomic-blender render fcc_cu_bulk.cif --style default --view iso --out cu.png

# Slab with large vacuum: side-oblique preset + automatic Z-range cropping
atomic-blender render examples/co_on_pt111.vasp --style default --view side-oblique --crop-z auto --resolution 1400 1200 --out slab.png

# Oxide crystal with automatic transition-metal polyhedra and dark composite background
atomic-blender render examples/04_perovskite_BaTiO3_2x2x2.cif --polyhedra auto --background "#0F172A" --out batio3.png

# Supercell replication + saving an editable .blend file
atomic-blender render examples/water_box.xyz --replicate 2 2 1 --view iso --out water_221.png --save-blend water_221.blend

# LAMMPS data file with explicit type mapping
atomic-blender render structure.data --type-map "1:Al,2:C,3:H" --view side-oblique --crop-z auto --out slab.png
```

### View Presets & Flags

| Option | Values / Effect |
|---|---|
| `--view` | `iso` (`35°/20°`), `side-oblique` (`25°/10°`), `a`, `b`, `c`, `a*`, `b*`, `c*`, or `<path/to/view.json>` (with optional `--fit-view`) |
| `--polyhedra` | `style` (follow JSON), `auto` (detect coordination polyhedra excluding Group 1/2), `none` |
| `--bonds` | `table`, `auto`, `none` (`--bond-color`: `style`, `single`, `bicolor`) |
| `--background` | `transparent`, `white`, `dark`, or `#RRGGBB` final PNG background compositing |
| `--atom-style` / `--texture` | `vdw` \| `ball-and-stick` \| `licorice` and `studio` \| `chalk` \| `flat` \| `metallic` |
| `--zoom` / `--orbit` / `--center-element` | Magnify camera, orbit `[yaw, pitch]` deg, or center camera on element(s) |
| `--focus-element` / `--dof-blur` / `--dof-fstop` | Lock Bokeh DOF onto element(s) with controllable blur (`0.05..2.0`) or f-stop |
| `--light-element` / `--light-color` / `--light-power` / `--light-halo` | Turn element(s) into colored point lights with optical glow halo |
| `--radius-scale` | Continuous sphere radius multiplier (e.g., `0.78`) |
| `--crop-z` | `auto` or `bot,top` Å margin around slab atoms |
| `--no-cell` / `--no-wrap` | Hide periodic cell wireframe / keep coordinates unwrapped |
| `atomic-blender inspect` | Print formula, element counts, `site_label` values, cell parameters, and companion files (`--json`) |
| `atomic-blender convert` | Export structure directly to neutral JSON via ASE (`-o structure.json`) |
| `atomic-blender styles` | List built-in styles (`default`, `studio`, `matte`, `ball_and_stick`) |

---

## External AI Agents & Unified Skill (`Antigravity` · `Claude Code` · `Codex` · In-App `Agent`)

**One unified skill and one CLI drive everything**: both external AI agents (**Google Antigravity**, **Claude Code**, **OpenAI Codex**) and the Studio's embedded **Agent** tab share [`skills/atomic-blender/SKILL.md`](skills/atomic-blender/SKILL.md) and the same `atomic-blender` CLI flags (`inspect`, `render --atom-style --zoom --focus-element --dof-blur --light-element`, `.style.json`/`.view.json`). Inside the Desktop GUI, CLI responses from the embedded Agent apply live to the OpenGL 3D + Cycles preview as a single undoable (`Ctrl+Z`) step.

Install the third-party skill/plugin into all detected agent runtimes with one command:

```bash
# Install into Antigravity (~/.gemini/config/plugins/atomic-blender-studio),
# Claude Code (~/.claude/skills/atomic-blender), and Codex (~/.codex/skills/atomic-blender)
atomic-blender install-skill

# Or install selectively (--target antigravity | claude | codex) or directly from GitHub:
npx skills add polar2251/atomic-blender-studio
# Codex: python ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo polar2251/atomic-blender-studio --path skills/atomic-blender
```

---

## Customizing Styles

Built-in styles live in `styles/*.json` (`default`, `studio`, `matte`, `ball_and_stick`) and mirror into `atomic_blender/styles/`:

- `elements`: `colors`, `site_colors`, `radii`, `site_radii`, `radius_mode` (`"vdw"` optional), `radius_scale`, and `radius_fallback`.
- `material`: Principled BSDF controls plus `metal` / `nonmetal` sub-profiles (`roughness`, `metallic`, `specular`, `coat_weight`, `subsurface_weight`, `ao_factor`).
- `bonds`: `mode`, `color_mode`, `bicolor_split` (`"center"` / `"surface"`), `radius`, `pair_radii`, `single_color_pairs`, `cutoffs`, `skip_pbc`.
- `polyhedra`: `enabled`, `centers`, `ligands`, `cutoff`, `min_vertices`/`max_vertices`, `alpha`, `ior`, `coat_weight`, `bevel_width`, `inset_scale`, `edge_radius`, `show_center_bonds`.
- `light_sources`: Element/site/index emitters with emission `color`, `intensity`, and projected `halo`.
- `camera`, `lighting`, `world`, `render`: `ORTHO` or `PERSP` lens/DOF fields, `sun`/`fill`/`rim` + `extra_lights`, `view_transform` (`"AgX"`), `samples`, and `background`.

---

## Examples Directory

- **Core Showcase Structures** (also available on the Welcome screen):
  - [`examples/fcc_cu_bulk.cif`](examples/fcc_cu_bulk.cif) — 3×3×3 FCC Cu supercell
  - [`examples/water_box.xyz`](examples/water_box.xyz) — Periodic box of 12 water molecules (`extxyz`)
  - [`examples/co_on_pt111.vasp`](examples/co_on_pt111.vasp) — CO adsorbate on a 4-layer Pt(111) slab
  - Additional tutorials (`01`–`06`): CH₃OH/Cu(111), H-bond water-ammonia ring, CO/Pt(111) initial/final relaxation, BaTiO₃ perovskite, 5-frame NEB trajectory, and tilted hexagonal MoS₂ (`python examples/generate_examples.py`)
- **DI Lab Homepage Specimen Packs** ([`examples/dilab_specimens/`](examples/dilab_specimens/)):
  - [`01_li2mno3_c2m/`](examples/dilab_specimens/01_li2mno3_c2m/README.md) — Monoclinic Li₂MnO₃ (*Chem. Mater.* 2024)
  - [`02_lips_synthesis_md/`](examples/dilab_specimens/02_lips_synthesis_md/README.md) — Li₂S + PₓSᵧ MLIP synthesis snapshot (*Chem. Eng. J.* 2026)
  - [`03_con4_graphene_sac/`](examples/dilab_specimens/03_con4_graphene_sac/README.md) — Planar Co–N₄ graphene SAC (*Nanoscale* 2026)

---

## License

Released under the [MIT License](LICENSE).

- **ASE** (external Python dependency) is licensed under GNU LGPL-2.1-or-later.
- **Blender** (`bpy`, external user installation) is licensed under GNU GPL-3.0-or-later.
