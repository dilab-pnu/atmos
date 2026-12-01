"""Pure-Python element tables (Jmol CPK colors, covalent radii) and style resolvers.

Designed with zero external dependencies so it runs identically in both system
Python and Blender's embedded Python interpreter.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VIEW_PRESETS: tuple[str, ...] = ("iso", "side-oblique", "a", "b", "c", "a*", "b*", "c*")

# Jmol CPK color palette (Z = 1..109) matching ase.data.colors.jmol_colors
JMOL_COLORS: dict[str, str] = {
    "H": "#FFFFFF", "He": "#D9FFFF", "Li": "#CC80FF", "Be": "#C2FF00",
    "B": "#FFB5B5", "C": "#909090", "N": "#3050F8", "O": "#FF0D0D",
    "F": "#90E050", "Ne": "#B3E3F5", "Na": "#AB5CF2", "Mg": "#8AFF00",
    "Al": "#BFA6A6", "Si": "#F0C8A0", "P": "#FF8000", "S": "#FFFF30",
    "Cl": "#1FF01F", "Ar": "#80D1E3", "K": "#8F40D4", "Ca": "#3DFF00",
    "Sc": "#E6E6E6", "Ti": "#BFC2C7", "V": "#A6A6AB", "Cr": "#8A99C7",
    "Mn": "#9C7AC7", "Fe": "#E06633", "Co": "#F090A0", "Ni": "#50D050",
    "Cu": "#C88033", "Zn": "#7D80B0", "Ga": "#C28F8F", "Ge": "#668F8F",
    "As": "#BD80E3", "Se": "#FFA100", "Br": "#A62929", "Kr": "#5CB8D1",
    "Rb": "#702EB0", "Sr": "#00FF00", "Y": "#94FFFF", "Zr": "#94E0E0",
    "Nb": "#73C2C9", "Mo": "#54B5B5", "Tc": "#3B9E9E", "Ru": "#248F8F",
    "Rh": "#0A7D8C", "Pd": "#006985", "Ag": "#C0C0C0", "Cd": "#FFD98F",
    "In": "#A67573", "Sn": "#668080", "Sb": "#9E63B5", "Te": "#D47A00",
    "I": "#940094", "Xe": "#429EB0", "Cs": "#57178F", "Ba": "#00C900",
    "La": "#70D4FF", "Ce": "#FFFFC7", "Pr": "#D9FFC7", "Nd": "#C7FFC7",
    "Pm": "#A3FFC7", "Sm": "#8FFFC7", "Eu": "#61FFC7", "Gd": "#45FFC7",
    "Tb": "#30FFC7", "Dy": "#1FFFC7", "Ho": "#00FF9C", "Er": "#00E675",
    "Tm": "#00D452", "Yb": "#00BF38", "Lu": "#00AB24", "Hf": "#4DC2FF",
    "Ta": "#4DA6FF", "W": "#2194D6", "Re": "#267DAB", "Os": "#266696",
    "Ir": "#175487", "Pt": "#D0D0E0", "Au": "#FFD123", "Hg": "#B8B8D0",
    "Tl": "#A6544D", "Pb": "#575961", "Bi": "#9E4FB5", "Po": "#AB5C00",
    "At": "#754F45", "Rn": "#428296", "Fr": "#420066", "Ra": "#007D00",
    "Ac": "#70ABFA", "Th": "#00BAFF", "Pa": "#00A1FF", "U": "#008FFF",
    "Np": "#0080FF", "Pu": "#006BFF", "Am": "#545CF2", "Cm": "#785CE3",
    "Bk": "#8A4FE3", "Cf": "#A136D4", "Es": "#B31FD4", "Fm": "#B31FBA",
    "Md": "#B30DA6", "No": "#BD0D87", "Lr": "#C70066", "Rf": "#CC0059",
    "Db": "#D1004F", "Sg": "#D90045", "Bh": "#E00038", "Hs": "#E6002E",
    "Mt": "#EB0026",
}

# Covalent radii in Angstroms (Z = 1..109) matching ase.data.covalent_radii
COVALENT_RADII: dict[str, float] = {
    "H": 0.31, "He": 0.28, "Li": 1.28, "Be": 0.96, "B": 0.84, "C": 0.76,
    "N": 0.71, "O": 0.66, "F": 0.57, "Ne": 0.58, "Na": 1.66, "Mg": 1.41,
    "Al": 1.21, "Si": 1.11, "P": 1.07, "S": 1.05, "Cl": 1.02, "Ar": 1.06,
    "K": 2.03, "Ca": 1.76, "Sc": 1.70, "Ti": 1.60, "V": 1.53, "Cr": 1.39,
    "Mn": 1.39, "Fe": 1.32, "Co": 1.26, "Ni": 1.24, "Cu": 1.32, "Zn": 1.22,
    "Ga": 1.22, "Ge": 1.20, "As": 1.19, "Se": 1.20, "Br": 1.20, "Kr": 1.16,
    "Rb": 2.20, "Sr": 1.95, "Y": 1.90, "Zr": 1.75, "Nb": 1.64, "Mo": 1.54,
    "Tc": 1.47, "Ru": 1.46, "Rh": 1.42, "Pd": 1.39, "Ag": 1.45, "Cd": 1.44,
    "In": 1.42, "Sn": 1.39, "Sb": 1.39, "Te": 1.38, "I": 1.39, "Xe": 1.40,
    "Cs": 2.44, "Ba": 2.15, "La": 2.07, "Ce": 2.04, "Pr": 2.03, "Nd": 2.01,
    "Pm": 1.99, "Sm": 1.98, "Eu": 1.98, "Gd": 1.96, "Tb": 1.94, "Dy": 1.92,
    "Ho": 1.92, "Er": 1.89, "Tm": 1.90, "Yb": 1.87, "Lu": 1.87, "Hf": 1.75,
    "Ta": 1.70, "W": 1.62, "Re": 1.51, "Os": 1.44, "Ir": 1.41, "Pt": 1.36,
    "Au": 1.36, "Hg": 1.32, "Tl": 1.45, "Pb": 1.46, "Bi": 1.48, "Po": 1.40,
    "At": 1.50, "Rn": 1.50, "Fr": 2.60, "Ra": 2.21, "Ac": 2.15, "Th": 2.06,
    "Pa": 2.00, "U": 1.96, "Np": 1.90, "Pu": 1.87, "Am": 1.80, "Cm": 1.69,
    "Bk": 2.00, "Cf": 2.00, "Es": 2.00, "Fm": 2.00, "Md": 2.00, "No": 2.00,
    "Lr": 2.00, "Rf": 2.00, "Db": 2.00, "Sg": 2.00, "Bh": 2.00, "Hs": 2.00,
    "Mt": 2.00,
}

# Van der Waals radii in Angstroms (Z = 1..109) matching ase.data.vdw_radii (Bondi / Alvarez)
VDW_RADII: dict[str, float] = {
    "H": 1.20, "He": 1.40, "Li": 1.82, "Be": 1.53, "B": 1.92, "C": 1.70,
    "N": 1.55, "O": 1.52, "F": 1.47, "Ne": 1.54, "Na": 2.27, "Mg": 1.73,
    "Al": 1.84, "Si": 2.10, "P": 1.80, "S": 1.80, "Cl": 1.75, "Ar": 1.88,
    "K": 2.75, "Ca": 2.31, "Sc": 2.50, "Ti": 2.40, "V": 2.33, "Cr": 2.19,
    "Mn": 2.19, "Fe": 2.12, "Co": 2.06, "Ni": 1.63, "Cu": 1.40, "Zn": 1.39,
    "Ga": 1.87, "Ge": 2.11, "As": 1.85, "Se": 1.90, "Br": 1.85, "Kr": 2.02,
    "Rb": 3.03, "Sr": 2.49, "Y": 2.70, "Zr": 2.55, "Nb": 2.44, "Mo": 2.34,
    "Tc": 2.27, "Ru": 2.26, "Rh": 2.22, "Pd": 1.63, "Ag": 1.72, "Cd": 1.58,
    "In": 1.93, "Sn": 2.17, "Sb": 2.06, "Te": 2.06, "I": 1.98, "Xe": 2.16,
    "Cs": 3.43, "Ba": 2.49, "La": 2.87, "Ce": 2.84, "Pr": 2.83, "Nd": 2.81,
    "Pm": 2.79, "Sm": 2.78, "Eu": 2.78, "Gd": 2.76, "Tb": 2.74, "Dy": 2.72,
    "Ho": 2.72, "Er": 2.69, "Tm": 2.70, "Yb": 2.67, "Lu": 2.67, "Hf": 2.55,
    "Ta": 2.50, "W": 2.42, "Re": 2.31, "Os": 2.24, "Ir": 2.21, "Pt": 1.75,
    "Au": 1.66, "Hg": 1.55, "Tl": 1.96, "Pb": 2.02, "Bi": 2.07, "Po": 1.97,
    "At": 2.02, "Rn": 2.20, "Fr": 3.48, "Ra": 2.83, "Ac": 2.95, "Th": 2.86,
    "Pa": 2.80, "U": 1.86, "Np": 2.70, "Pu": 2.67, "Am": 2.60, "Cm": 2.49,
    "Bk": 2.80, "Cf": 2.80, "Es": 2.80, "Fm": 2.80, "Md": 2.80, "No": 2.80,
    "Lr": 2.80, "Rf": 2.80, "Db": 2.80, "Sg": 2.80, "Bh": 2.80, "Hs": 2.80,
    "Mt": 2.80,
}

TRANSITION_METALS: frozenset[str] = frozenset({
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "La", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Ac", "Rf", "Db", "Sg", "Bh", "Hs", "Mt",
})

ALKALI_ALKALINE_METALS: frozenset[str] = frozenset({
    "Li", "Na", "K", "Rb", "Cs", "Fr",
    "Be", "Mg", "Ca", "Sr", "Ba", "Ra",
})

METAL_ELEMENTS: frozenset[str] = TRANSITION_METALS | ALKALI_ALKALINE_METALS | frozenset({
    # Post-transition metals
    "Al", "Ga", "In", "Sn", "Tl", "Pb", "Bi", "Po",
    # Lanthanides & actinides
    "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu",
    "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr",
})


def resolve_element_color(symbol: str, style: dict[str, Any], site_label: str | None = None) -> str:
    """Return hex RGB color string with optional ``site_colors`` priority over ``colors`` and Jmol."""
    elem_cfg = style.get("elements", {})
    if site_label:
        site_colors = elem_cfg.get("site_colors", {})
        if isinstance(site_colors, dict) and site_label in site_colors:
            return str(site_colors[site_label])
    colors = elem_cfg.get("colors", {})
    if symbol in colors:
        return str(colors[symbol])
    return JMOL_COLORS.get(symbol, "#CCCCCC")


def resolve_element_radius(symbol: str, style: dict[str, Any], site_label: str | None = None) -> float:
    """Return display sphere radius (Angstrom), supporting ``radius_mode='vdw'`` or style/covalent radii."""
    elem_cfg = style.get("elements", {})
    radius_mode = str(elem_cfg.get("radius_mode", "") or "").strip().lower()
    if radius_mode == "vdw":
        if site_label:
            site_vdw = elem_cfg.get("site_vdw_radii", {})
            if isinstance(site_vdw, dict) and site_label in site_vdw:
                return float(site_vdw[site_label])
        vdw_cfg = elem_cfg.get("vdw_radii", {})
        if isinstance(vdw_cfg, dict) and symbol in vdw_cfg:
            return float(vdw_cfg[symbol])
        if symbol in VDW_RADII:
            return float(VDW_RADII[symbol])
        fb = elem_cfg.get("radius_fallback", {})
        cov = COVALENT_RADII.get(symbol)
        if cov is not None:
            return max(1.20, cov + 0.80)
        return float(fb.get("default", 1.80))

    if site_label:
        site_radii = elem_cfg.get("site_radii", {})
        if isinstance(site_radii, dict) and site_label in site_radii:
            return float(site_radii[site_label])
    radii = elem_cfg.get("radii", {})
    if symbol in radii:
        return float(radii[symbol])
    fb = elem_cfg.get("radius_fallback", {})
    if symbol in TRANSITION_METALS and "transition_metal" in fb:
        return float(fb["transition_metal"])
    cov = COVALENT_RADII.get(symbol)
    if cov is not None:
        scale = float(fb.get("covalent_scale", 0.75))
        return max(0.25, cov * scale)
    return float(fb.get("default", 0.80))


def resolve_style_light_sources(
    symbols: list[str],
    style: dict[str, Any],
    existing_lights: Any = None,
    site_labels: list[str] | None = None,
    atom_colors: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Expand ``style['light_sources']`` & ``structure['light_sources']`` rules into indexed emitter entries."""
    n = len(symbols)
    by_idx: dict[int, dict[str, Any]] = {}

    def _consume(raw_entries: Any) -> None:
        if not isinstance(raw_entries, list):
            return
        for entry in raw_entries:
            if not isinstance(entry, dict):
                continue
            targets: list[int] = []
            if "index" in entry and entry["index"] is not None:
                raw_i = entry["index"]
                cand_i = raw_i if isinstance(raw_i, (list, tuple)) else [raw_i]
                for v in cand_i:
                    try:
                        idx = int(v)
                        if 0 <= idx < n:
                            targets.append(idx)
                    except Exception:
                        pass
            if not targets and entry.get("site_label") and site_labels and len(site_labels) == n:
                raw_sl = entry["site_label"]
                want_sl = {str(x) for x in raw_sl} if isinstance(raw_sl, (list, tuple, set)) else {str(raw_sl)}
                targets = [i for i, sl in enumerate(site_labels) if sl in want_sl]
            if not targets and entry.get("element"):
                raw_el = entry["element"]
                want_el = {str(x) for x in raw_el} if isinstance(raw_el, (list, tuple, set)) else {str(raw_el)}
                targets = [i for i, sym in enumerate(symbols) if sym in want_el]

            for idx in targets:
                sl = site_labels[idx] if (site_labels and idx < len(site_labels) and site_labels[idx]) else None
                col = str(entry.get("color") or "").strip()
                if not col or col.lower() == "auto":
                    if atom_colors and idx < len(atom_colors) and atom_colors[idx]:
                        col = str(atom_colors[idx])
                    else:
                        col = resolve_element_color(symbols[idx], style, sl)
                by_idx[idx] = {
                    "index": int(idx),
                    "color": col,
                    "intensity": max(0.05, float(entry.get("intensity", 1.0))),
                    "halo": max(0.0, float(entry.get("halo", 1.0))),
                }

    _consume(style.get("light_sources"))
    _consume(existing_lights)
    return [by_idx[k] for k in sorted(by_idx.keys())]


def classify_dropped_file(path: Path) -> str:
    """Classify a dropped file as ``'view'``, ``'style'``, ``'recipe'``, or ``'structure'``."""
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return "structure"
        if isinstance(data, dict):
            if "recipe_version" in data:
                return "recipe"
            if "symbols" not in data and "positions" not in data:
                if any(k in data for k in ("rotation_quaternion", "ortho_scale", "camera_type")):
                    return "view"
                if any(k in data for k in ("elements", "material", "lighting", "render", "polyhedra", "bonds", "light_sources")):
                    return "style"
    return "structure"
