---
name: atomic-blender
description: >-
  Use this skill when the user wants to render publication-quality atomic, crystal,
  surface/slab, catalyst, MOF, or NEB/MD trajectory figures headlessly via
  `atomic-blender`, write `.style.json` / `.view.json` presets (polyhedra, glow
  halos, surface-split bonds, Bokeh depth-of-field), convert structures, or launch
  Atomic Blender Studio.
---

# Atomic Blender — Headless Publication Renderer & Style Runbook

`atomic-blender` combines **ASE** (universal structure parsing, supercell replication, periodic wrapping) with **Blender Cycles** (consistent Principled BSDF materials, `AgX` tone mapping, GPU/OptiX acceleration, coordination polyhedra, emissive glow halos, and optical Bokeh depth of field) and a **60fps PySide6 + OpenGL 3.3** interactive desktop studio.

Always prefer driving `atomic-blender` via its CLI and JSON files rather than writing raw Blender `bpy` boilerplate from scratch.

---

## 1. CLI Quick Reference

### Render Headlessly to High-Res PNG (or `.blend`)
```bash
atomic-blender render <input_file> \
  --style <default|studio|matte|ball_and_stick|path/to/style.json> \
  --view <iso|side-oblique|a|b|c|a*|b*|c*|path/to/view.json> \
  --out <output.png>
```

| Flag | Values / Notes |
|---|---|
| `--style` | Built-in (`default`, `studio`, `matte`, `ball_and_stick`) or path to custom `.style.json`. |
| `--view` | `iso` (`35°/20°`), `side-oblique` (`25°/10°`), lattice vectors `a|b|c|a*|b*|c*`, or saved `.view.json`. |
| `--fit-view` | Keep orientation from `.view.json` while auto-fitting `target` and `ortho_scale` to a different/replicated cell. |
| `--polyhedra` | `style` (follow JSON), `auto` (detect transition-metal polyhedra automatically, excluding Group 1/2), `none`. |
| `--bonds` / `--bond-color` | Bonds: `table` \| `auto` \| `none`. Color: `style` \| `single` \| `bicolor`. |
| `--radius-scale` | Float multiplier for atomic sphere radii (e.g. `0.78`). |
| `--replicate NX NY NZ` | Supercell replication along lattice vectors. |
| `--crop-z auto \| BOT,TOP` | Crop tall vacuum layers on slab models to `Z` margin (Å). |
| `--no-cell` / `--no-wrap` | Hide 12-edge unit cell wireframe / keep raw unwrapped coordinates. |
| `--background` | Final PNG background compositing: `transparent`, `white`, `dark`, or `#RRGGBB`. |
| `--resolution W H` / `--samples N` | Override pixel dimensions (e.g. `1400 1200`) and Cycles samples (e.g. `64` or `128`). |
| `--type-map` / `--format` / `--index` | LAMMPS type mapping (`"1:Al,2:C,3:H"`), ASE format override, or trajectory frame index (`-1` default). |
| `--save-blend FILE.blend` | Save editable Blender scene after setup/render. |
| `--blender PATH` | Explicit Blender executable (auto-detected or `$BLENDER_EXE` otherwise). |

### Utility & Studio Commands
- **Convert only (ASE -> neutral JSON)**: `atomic-blender convert <input> -o structure.json [--replicate NX NY NZ]`
- **List built-in styles**: `atomic-blender styles`
- **Launch Desktop Studio (companion auto-load)**: `atomic-blender gui [structure] [--style ...] [--view ...]`
- **Install Blender N-panel addon**: `atomic-blender install-addon` (or `--zip atomic_blender_studio.zip`)
- **Build standalone Windows `.exe` + shortcuts**: `atomic-blender install-desktop --build-exe`
- **Install/update agent skill into Antigravity, Claude Code, Codex**: `atomic-blender install-skill [--target all|antigravity|claude|codex]`

---

## 2. Companion File Convention (1-Drag Studio + Reproducible CLI)

When `<stem>.style.json` and/or `<stem>.view.json` sit beside `<stem>.<ext>` (e.g. `li2mno3.extxyz` + `li2mno3.style.json` + `li2mno3.view.json`), opening `<stem>.<ext>` in `atomic-blender gui` or dragging it onto the Studio window automatically loads both companion files.

---

## 3. Complete `.style.json` Schema

Only specify fields you want to customize (minimal custom style files merge cleanly with sensible defaults in `scene_builder.py` and `ViewportScene`):

### `elements` (Colors, Sizes, Site-Label Overrides, Space-Filling VdW)
- `colors`: `{"Co": "#243AC5", "O": "#EA555D"}` (fallback: Jmol CPK)
- `site_colors`: `{"Li_4h": "#4BA8EA", "Li_2c": "#F7AD45", "S_cryst": "#F3DF38"}` — matches `.extxyz` `site_label` column with priority over `colors`.
- `radii` / `site_radii`: Per-element or per-site sphere radii in Å.
- `radius_mode`: `"vdw"` enables true Bondi/ASE Van der Waals radii (`VDW_RADII`, e.g. `H: 1.20`, `O: 1.52`, `C: 1.70`) for authentic space-filling molecules/crystals (optionally tuned via `vdw_radii` / `site_vdw_radii`).
- `radius_scale`: Global scalar multiplier (`1.0` default).

### `material` (Principled BSDF + Metal / Non-Metal Profiles)
- Top-level keys: `roughness`, `metallic`, `specular`, `coat_weight`, `coat_roughness`, `subsurface_weight`, `ao_factor`, `ao_distance`.
- Optional element-class overrides: `"metal": {...}` and `"nonmetal": {...}`.

### `bonds` (Cutoffs, Pair Radii, Surface-Balanced Bicolor Split)
- `enabled` (`bool`), `mode` (`"table"|"auto"|"none"`), `color_mode` (`"bicolor"|"single"`), `color` (`"#9CA3AF"`).
- `bicolor_split`: `"center"` (50/50) or `"surface"` (splits half-cylinders proportional to endpoint sphere surface exposure so large metal cations never drown out ligand bond colors).
- `radius`: Default bond cylinder radius (Å), plus per-pair overrides `pair_radii: {"Co-N": 0.098, "C-H": 0.068}`.
- `single_color_pairs`: e.g. `["C-C"]` renders monochrome bond cylinders within a bicolor bond style.
- `cutoffs`: e.g. `{"Co-N": 2.15, "C-C": 1.75, "C-H": 1.18}`, plus `skip_pbc` (`true` ignores bonds wrapping across cell boundaries).

### `polyhedra` (Publication Coordination Polyhedra)
- `enabled` (`true`), `centers` (`["Mn"]`), `ligands` (`["O"]`), `cutoff` (`2.35`), `min_vertices` (`6`), `max_vertices` (`6`).
- Refractive/clearcoat look: `color`, `alpha` (`0.42–0.55`), `roughness` (`0.055`), `ior` (`1.64`), `coat_weight` (`0.78`), `bevel_width` (`0.032`), `inset_scale` (`0.997`), `edge_radius` (`0.04`), `edge_color`, `show_center_bonds` (`true`), `center_bond_radius` (`0.035`).
- Group 1/2 metals (`Li`, `Na`, `Mg`, etc.) are automatically excluded unless explicitly named in `centers`.

### `light_sources` & `lighting` & `render`
- `light_sources`: `[{"element": "Co", "color": "#245CFF", "intensity": 0.92, "halo": 1.12}]` — turns matching atoms (`element`, `site_label`, or `index`) into Cycles point lights and composites a soft radial glow halo in final PNGs composite.
- `lighting`: `sun` (`enabled`, `energy`, `angle_deg`, `color`, `offset`), `fill` / `rim` (`type: "AREA"`, `energy`, `size`, `size_y`, `color`, `target`, `offset`/`location`), and `extra_lights` (list of additional `AREA`, `SPOT`, or `POINT` lights).
- `render`: `samples`, `view_transform` (`"AgX"`), `look` (`"AgX - Medium High Contrast"`), `exposure`, `background` (`"transparent"|"white"|"dark"|"#RRGGBB"`).

---

## 4. Camera Framing & Headless `.view.json` Generation

To generate a custom `.view.json` headlessly (auto-framed to any structure or focused on a specific active site with Bokeh depth of field):

```python
import json
from atomic_blender.convert import convert_file
from atomic_blender.viewport3d import ViewportScene, preset_to_quat

neutral = convert_file("structure.extxyz", "structure.json")
style = json.loads(open("style.json", encoding="utf-8").read())
vp = ViewportScene.from_neutral_dict(neutral, style=style, show_cell=False)
vp.fit_camera(quat=preset_to_quat("iso", vp.cell_vecs if vp.has_cell else None), aspect=1.0)
# Optional: fine-tune orbit (yaw_rad, pitch_rad), zoom (<1.0 zooms IN for ortho_scale!), and Bokeh DOF:
# vp.orbit(0.25, -0.10)
# vp.zoom(0.80)
# vp.camera_type = "PERSP"
# vp.dof_enabled = True
# vp.set_dof_focus_atom(0)  # lock focal plane on atom #0
# vp.dof_fstop = 2.8
open("view.json", "w", encoding="utf-8").write(json.dumps(vp.to_view_dict(1400, 1400), indent=2))
```

Then render with `atomic-blender render structure.json --style style.json --view view.json --no-cell -o out.png`.

---

## 5. High-Impact Publication Recipes

1. **Layered Oxide / Perovskite Crystal**: Disable sticks (`bonds.enabled = false`), enable glossy beveled `polyhedra` around TM centers (`Mn`, `Ti`, `Fe`), differentiate Wyckoff sites via `.extxyz` `site_label` + `site_colors`, add an off-axis `AREA` rim strip light, use `AgX - Medium High Contrast`.
2. **Single-Atom Catalyst (`M–N4` on Graphene)**: Set `bonds.bicolor_split = "surface"`, keep `C–C` bonds uniform via `single_color_pairs: ["C-C"]`, add `light_sources` + spotlight (`SPOT`) on the metal center so its glowing active site stands out clearly.
3. **Adsorbate on Metal Slab**: Render with `--view side-oblique --crop-z auto`, metallic finish on substrate (`material.metal.metallic = 0.25`), optional `--background white` or `#0F172A`.
4. **Molecular Packing / Liquid Box**: Use `elements.radius_mode = "vdw"` (`scale = 1.0`) for true space-filling van der Waals overlap, or `"Ball and Stick"` (`H = 0.30 Å`, `O = 0.55 Å`) with `bonds.mode = "table"`.
