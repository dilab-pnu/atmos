"""Zero-extra-cost subscription AI copilot engine (Codex, Claude, Copilot, Gemini, Ollama)."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import glob
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import urllib.error
import urllib.request


_SKILL_CACHE: str | None = None


@dataclass
class AiProviderInfo:
    """Discovered local subscription CLI, free cloud key backend, or local Ollama backend."""

    id: str  # "copilot" | "ollama" | "codex" | "gemini" | "groq" | "claude"
    label: str
    executable: str = ""
    installed: bool = False
    supports_image: bool = False
    login_cmd: list[str] = field(default_factory=list)
    install_hint: str = ""
    default_model: str = ""
    authenticated: bool = False
    auth_detail: str = ""
    free_tier: bool = True
    auth_kind: str = "cli"  # "cli" | "api_key" | "hybrid" | "local"
    key_url: str = ""
    available_models: list[str] = field(default_factory=list)


def _ai_keys_file() -> Path:
    return Path.home() / ".atomic_blender" / "ai_keys.json"


def load_saved_ai_keys() -> dict[str, str]:
    """Load user-saved free-tier API keys from ``~/.atomic_blender/ai_keys.json``."""
    kf = _ai_keys_file()
    if not kf.is_file():
        return {}
    try:
        raw = json.loads(kf.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return {str(k).strip(): str(v).strip() for k, v in raw.items() if str(v or "").strip()}
    except Exception:
        pass
    return {}


def save_ai_key(provider_id: str, api_key: str) -> None:
    """Persist (or remove when blank) a provider's free API key locally under ``~/.atomic_blender``."""
    pid = str(provider_id or "").strip().lower()
    if not pid:
        return
    keys = load_saved_ai_keys()
    val = str(api_key or "").strip()
    if val:
        keys[pid] = val
    else:
        keys.pop(pid, None)
    kf = _ai_keys_file()
    kf.parent.mkdir(parents=True, exist_ok=True)
    kf.write_text(json.dumps(keys, indent=2), encoding="utf-8")


def _resolve_provider_api_key(provider_id: str) -> str:
    pid = str(provider_id or "").strip().lower()
    if pid == "gemini":
        env_key = os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip()
        return env_key or load_saved_ai_keys().get("gemini", "")
    if pid == "groq":
        return os.environ.get("GROQ_API_KEY", "").strip() or load_saved_ai_keys().get("groq", "")
    return load_saved_ai_keys().get(pid, "")


def _subprocess_no_window_kwargs() -> dict[str, int]:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return {"creationflags": flags} if flags else {}


def _latest_glob_match(patterns: list[str]) -> str:
    matches: list[Path] = []
    for pat in patterns:
        for raw in glob.glob(pat):
            p = Path(raw)
            if p.is_file():
                matches.append(p)
    if not matches:
        return ""
    matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return str(matches[0])


def _pick_fast_ollama_default(models: list[str]) -> str:
    if not models:
        return ""
    heavy_tokens = ("27b", "32b", "70b", "72b", "110b")
    for name in models:
        low = name.lower()
        if not any(tok in low for tok in heavy_tokens):
            return name
    return models[0]


def _probe_ollama_models(timeout_s: float = 0.45) -> tuple[bool, list[str]]:
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            if getattr(resp, "status", 200) != 200:
                return False, []
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        models = data.get("models", [])
        names: list[str] = []
        if isinstance(models, list):
            for item in models:
                if isinstance(item, dict):
                    nm = str(item.get("name", "")).strip()
                    if nm and nm not in names:
                        names.append(nm)
        return True, names
    except Exception:
        return False, []


def _probe_ollama_model(timeout_s: float = 0.35) -> tuple[bool, str]:
    live, names = _probe_ollama_models(timeout_s=timeout_s)
    return live, _pick_fast_ollama_default(names)


def check_provider_auth(provider: AiProviderInfo, timeout_s: float = 4.0) -> tuple[bool, str]:
    """Check whether a CLI subscription, free API key, or local Ollama backend is ready."""
    if not provider.installed:
        return False, ""

    pid = provider.id
    exe = provider.executable
    try:
        if pid == "codex":
            if exe:
                proc = subprocess.run(
                    [exe, "login", "status"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_s,
                    **_subprocess_no_window_kwargs(),
                )
                out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
                if proc.returncode == 0 and "not logged in" not in out.lower():
                    detail = out.splitlines()[0].strip() if out else "Signed in (ChatGPT)"
                    return True, detail
            auth_file = Path.home() / ".codex" / "auth.json"
            if auth_file.is_file() and auth_file.stat().st_size > 20:
                return True, "Signed in (ChatGPT)"
            return False, "Not signed in"

        if pid == "claude":
            if exe:
                proc = subprocess.run(
                    [exe, "auth", "status"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_s,
                    **_subprocess_no_window_kwargs(),
                )
                raw = (proc.stdout or "").strip()
                if raw:
                    obj = json.loads(raw)
                    if isinstance(obj, dict) and bool(obj.get("loggedIn")):
                        method = str(obj.get("authMethod") or "Claude").strip()
                        return True, f"Signed in ({method})"
            return False, "Not signed in"

        if pid == "copilot":
            if any(os.environ.get(k, "").strip() for k in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")):
                return True, "Signed in (token)"
            gh_exe = shutil.which("gh")
            if gh_exe:
                proc = subprocess.run(
                    [gh_exe, "auth", "status"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_s,
                    **_subprocess_no_window_kwargs(),
                )
                if proc.returncode == 0:
                    return True, "Signed in (GitHub)"
            cop_cfg = Path.home() / ".copilot" / "config.json"
            if cop_cfg.is_file() and cop_cfg.stat().st_size > 20:
                text = cop_cfg.read_text(encoding="utf-8", errors="ignore").lower()
                if any(tok in text for tok in ("oauth_token", "logged_in_users", "github_token", '"user"')):
                    return True, "Signed in (Copilot)"
            return False, "Sign in if prompted"

        if pid == "gemini":
            if _resolve_provider_api_key("gemini"):
                return True, "Free AI Studio Key active"
            if exe:
                for fname in ("oauth_creds.json", "google_accounts.json"):
                    fp = Path.home() / ".gemini" / fname
                    if fp.is_file() and fp.stat().st_size > 20:
                        return True, "Signed in (Google CLI)"
            return False, "Free ($0) — click 'Free Key' or Sign In"

        if pid == "groq":
            if _resolve_provider_api_key("groq"):
                return True, "Free Groq Key active"
            return False, "Free ($0) — click 'Free Key' (no card needed)"

        if pid == "ollama":
            live, models = _probe_ollama_models(timeout_s=min(1.2, timeout_s))
            if not models and exe and not exe.startswith("http"):
                try:
                    proc = subprocess.run(
                        [exe, "list"],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=min(3.0, timeout_s),
                        **_subprocess_no_window_kwargs(),
                    )
                    if proc.returncode == 0:
                        parsed = [
                            line.split()[0].strip()
                            for line in (proc.stdout or "").splitlines()[1:]
                            if line.strip() and not line.strip().startswith("NAME")
                        ]
                        if parsed:
                            live = True
                            models = parsed
                except Exception:
                    pass
            if models:
                provider.available_models = list(models)
                best = _pick_fast_ollama_default(models)
                if best and (not provider.default_model or provider.default_model not in models):
                    provider.default_model = best
                return True, f"Ready ({len(models)} local model{'s' if len(models) != 1 else ''})"
            if live:
                return False, "Pull a model (e.g. ollama pull qwen2.5:7b)"
            return False, "Ollama server offline"
    except Exception:
        return False, "Status unavailable"

    return False, ""


def probe_providers_auth(providers: list[AiProviderInfo], timeout_s: float = 4.0) -> dict[str, tuple[bool, str]]:
    """Probe authentication state across all installed providers in parallel."""
    installed_list = [p for p in providers if p.installed]
    if not installed_list:
        return {}
    out: dict[str, tuple[bool, str]] = {}
    with ThreadPoolExecutor(max_workers=min(6, len(installed_list))) as pool:
        futs = {pool.submit(check_provider_auth, p, timeout_s): p.id for p in installed_list}
        for fut, pid in futs.items():
            try:
                out[pid] = fut.result()
            except Exception:
                out[pid] = (False, "")
    return out


def discover_ai_providers(probe_ollama_http: bool = True, probe_auth: bool = False) -> list[AiProviderInfo]:
    """Detect free-tier, local GPU, and subscription AI backends without mandatory per-token billing."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    app_data = os.environ.get("APPDATA", "")
    home = str(Path.home())

    codex_exe = shutil.which("codex") or _latest_glob_match([
        os.path.join(local_app, "OpenAI", "Codex", "bin", "*", "codex.exe") if local_app else "",
        os.path.join(app_data, "npm", "codex.cmd") if app_data else "",
        os.path.join(home, ".local", "bin", "codex*"),
    ])
    claude_exe = shutil.which("claude") or _latest_glob_match([
        os.path.join(local_app, "Claude-Data", "*", "claude-code", "*", "*", "claude.exe") if local_app else "",
        os.path.join(local_app, "Programs", "claude", "claude.exe") if local_app else "",
        os.path.join(home, ".local", "bin", "claude*"),
        os.path.join(app_data, "npm", "claude.cmd") if app_data else "",
    ])
    copilot_exe = shutil.which("copilot") or _latest_glob_match([
        os.path.join(local_app, "Programs", "Microsoft VS Code", "bin", "copilot-shim", "copilot.exe") if local_app else "",
        os.path.join(app_data, "npm", "copilot.cmd") if app_data else "",
        os.path.join(home, ".local", "bin", "copilot*"),
    ])
    gemini_exe = shutil.which("gemini") or _latest_glob_match([
        os.path.join(app_data, "npm", "gemini.cmd") if app_data else "",
        os.path.join(home, ".local", "bin", "gemini*"),
    ])
    ollama_exe = shutil.which("ollama") or _latest_glob_match([
        os.path.join(local_app, "Programs", "Ollama", "ollama.exe") if local_app else "",
        os.path.join(home, ".local", "bin", "ollama*"),
    ])
    ollama_live, ollama_models = _probe_ollama_models() if probe_ollama_http else (False, [])
    ollama_default = _pick_fast_ollama_default(ollama_models) or "qwen3.5:9b"

    providers = [
        AiProviderInfo(
            id="copilot",
            label="GitHub Copilot · Free / Pro (CLI)",
            executable=copilot_exe,
            installed=bool(copilot_exe),
            supports_image=True,
            login_cmd=[copilot_exe or "copilot", "login"],
            install_hint="Install GitHub Copilot CLI (free monthly credits / GitHub Education Pro) and click Sign In.",
            default_model="auto",
            free_tier=True,
            auth_kind="cli",
            available_models=["auto", "gpt-4.1", "gpt-5-mini", "claude-sonnet-4.5"],
        ),
        AiProviderInfo(
            id="ollama",
            label="Ollama · Local GPU (100% Free)",
            executable=ollama_exe or ("http://127.0.0.1:11434" if ollama_live else ""),
            installed=bool(ollama_exe or ollama_live),
            supports_image=False,
            login_cmd=[ollama_exe or "ollama", "list"],
            install_hint="Install Ollama (ollama.com) and pull a model (e.g. ollama pull qwen2.5:7b).",
            default_model=ollama_default,
            free_tier=True,
            auth_kind="local",
            available_models=ollama_models or ["qwen3.5:9b", "llama3.2"],
        ),
        AiProviderInfo(
            id="codex",
            label="ChatGPT · Free / Plus / Pro (Codex)",
            executable=codex_exe,
            installed=bool(codex_exe),
            supports_image=True,
            login_cmd=[codex_exe or "codex", "login"],
            install_hint="Install ChatGPT Codex or npm i -g @openai/codex, then click Sign In.",
            default_model="auto",
            free_tier=True,
            auth_kind="cli",
            available_models=["auto", "gpt-5-codex-mini", "o4-mini"],
        ),
        AiProviderInfo(
            id="gemini",
            label="Google Gemini · Free Tier (Key / CLI)",
            executable=gemini_exe,
            installed=True,
            supports_image=True,
            login_cmd=[gemini_exe] if gemini_exe else [],
            install_hint="Create a free Google AI Studio key (no credit card needed) or install @google/gemini-cli.",
            default_model="gemini-2.5-flash",
            free_tier=True,
            auth_kind="hybrid",
            key_url="https://aistudio.google.com/apikey",
            available_models=["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro"],
        ),
        AiProviderInfo(
            id="groq",
            label="Groq · Free Cloud (Llama 3.3 / Qwen)",
            executable="https://api.groq.com",
            installed=True,
            supports_image=True,
            login_cmd=[],
            install_hint="Create a free Groq key at console.groq.com/keys (no credit card required).",
            default_model="llama-3.3-70b-versatile",
            free_tier=True,
            auth_kind="api_key",
            key_url="https://console.groq.com/keys",
            available_models=[
                "llama-3.3-70b-versatile",
                "meta-llama/llama-4-scout-17b-16e-instruct",
                "qwen/qwen3-32b",
            ],
        ),
        AiProviderInfo(
            id="claude",
            label="Claude · Pro / Max (CLI, Paid)",
            executable=claude_exe,
            installed=bool(claude_exe),
            supports_image=False,
            login_cmd=[claude_exe or "claude", "auth", "login"],
            install_hint="Install Claude Code CLI and run 'claude auth login' with a Claude Pro / Max account.",
            default_model="auto",
            free_tier=False,
            auth_kind="cli",
            available_models=["auto", "sonnet", "haiku"],
        ),
    ]
    if probe_auth:
        statuses = probe_providers_auth(providers)
        for p in providers:
            if p.id in statuses:
                p.authenticated, p.auth_detail = statuses[p.id]
    return providers


def launch_provider_login(provider: AiProviderInfo) -> bool:
    """Open an interactive visible terminal window so the user can sign in via official OAuth."""
    if not provider.installed or not provider.login_cmd:
        return False
    cmd_parts = provider.login_cmd
    home_dir = str(Path.home())
    if sys.platform.startswith("win") or os.name == "nt":
        quoted = subprocess.list2cmdline(cmd_parts)
        subprocess.Popen(["cmd.exe", "/c", f"{quoted} || pause"], cwd=home_dir)
        return True
    subprocess.Popen(cmd_parts, cwd=home_dir)
    return True


_FALLBACK_SKILL_TEXT = """You are the Studio Agent built inside Atomic Blender Studio.
Respond ONLY with a single JSON object (no extra text outside the JSON):
{"reply": "<concise helpful explanation in the user's language>", "actions": [<0 or more action objects>]}

Allowed action objects:
1. {"action": "set_display", "atom_style": "Van der Waals"|"Ball and Stick"|"Licorice", "texture": "Studio"|"Chalk"|"Flat"|"Metallic", "scale": 0.3..2.0, "bonds": "none"|"style"|"table"|"auto", "bond_color": "style"|"bicolor"|"single", "show_atoms": bool, "show_cell": bool, "show_axes": bool, "show_cell_vectors": bool, "show_polyhedra": bool, "show_scale_bar": bool, "show_hbonds": bool, "show_labels": bool, "backdrop": "Dark"|"White"|"Transparent", "save_bg": "Transparent"|"Dark"|"White"|"#RRGGBB"}
2. {"action": "set_element_colors", "colors": {"El": "#RRGGBB"}, "site_colors": {"SiteLabel": "#RRGGBB"}, "radii": {"El": float}, "site_radii": {"SiteLabel": float}, "reset": bool}
3. {"action": "set_polyhedra", "enabled": bool, "centers": ["Mn"], "ligands": ["O"], "cutoff": float, "min_vertices": int, "max_vertices": int, "color": "#RRGGBB", "alpha": 0.05..0.95, "roughness": float, "coat_weight": float, "coat_roughness": float, "ior": float, "edge_radius": float, "edge_color": "#RRGGBB", "show_center_bonds": bool, "center_bond_radius": float, "bevel_width": float, "inset_scale": float}
4. {"action": "set_bonds_style", "mode": "table"|"auto"|"none"|"style", "color_mode": "bicolor"|"single"|"style", "color": "#RRGGBB", "radius": float, "bicolor_split": "center"|"surface", "pair_radii": {"A-B": float}, "single_color_pairs": ["C-C"], "cutoffs": {"A-B": float}}
5. {"action": "select_atoms", "mode": "all"|"clear"|"invert"|"spotlight"|"elements"|"sites"|"indices"|"z_range", "elements": ["Co"], "sites": ["Li_4h"], "indices": [0], "z_min": float, "z_max": float, "additive": bool}
6. {"action": "set_opacity", "opacity": 0.05..1.0, "fade_selected": bool, "fade_unselected": bool, "show_selection_outline": bool}
7. {"action": "set_light_source", "clear": bool, "elements": ["Co"], "sites": ["Co_1"], "indices": [0], "use_selected": bool, "color": "#RRGGBB"|"auto", "power": 0.2..3.0, "halo": 0.0..2.5}
8. {"action": "set_dof", "enabled": bool, "focus_selected": bool, "focus_elements": ["Co"], "focus_offset": -30.0..30.0, "blur": 0.05..2.0}
9. {"action": "set_camera", "preset": "iso"|"side-oblique"|"a"|"b"|"c"|"a*"|"b*"|"c*", "orbit_deg": [yaw, pitch], "pan": [dx, dy], "zoom": float_factor, "fit": bool, "replicate": [nx, ny, nz], "crop_z": "none"|"auto"|"bot,top"}
10. {"action": "set_material", "roughness": float, "metallic": float, "specular": float, "coat_weight": float, "subsurface_weight": float, "ao_factor": float}
11. {"action": "set_lighting", "sun_energy": float, "fill_energy": float, "rim_energy": float, "background_strength": float, "background_color": [r,g,b], "extra_lights": list}
12. {"action": "set_render_settings", "style": "default"|"studio"|"matte"|"ball_and_stick", "resolution": "nature_1col"|"nature_2col"|"acs_1col"|"acs_2col"|"1400x1400"|"1920x1080", "samples": int, "view_transform": "AgX"|"Filmic", "look": str, "exposure": float}
13. {"action": "step_trajectory", "frame": "first"|"last"|"next"|"prev"|int}
14. {"action": "load_sample", "sample": "cu_bulk"|"water_box"|"co_pt111"}
15. {"action": "undo"} / {"action": "redo"} / {"action": "copy_image"} / {"action": "render_high_res"} / {"action": "render_top_side"}"""


def load_studio_agent_skill() -> str:
    """Load the bundled Studio Agent SKILL.md manual (cached after first read)."""
    global _SKILL_CACHE
    if _SKILL_CACHE is not None:
        return _SKILL_CACHE
    candidates = [
        Path(__file__).resolve().parent.parent / "skills" / "studio-agent" / "SKILL.md",
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.insert(0, Path(meipass) / "atomic_blender" / "skills" / "studio-agent" / "SKILL.md")
    for p in candidates:
        if p.is_file():
            try:
                txt = p.read_text(encoding="utf-8").strip()
                if txt:
                    _SKILL_CACHE = txt
                    return txt
            except Exception:
                pass
    _SKILL_CACHE = _FALLBACK_SKILL_TEXT
    return _SKILL_CACHE


def build_ai_prompt(
    user_message: str,
    scene_context: dict[str, Any],
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Assemble prompt containing the Studio Agent skill, live scene context, and conversation history."""
    skill_body = re.sub(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n*", "", load_studio_agent_skill()).strip()
    parts: list[str] = [skill_body, "", "CURRENT STUDIO STATE (JSON):", json.dumps(scene_context, ensure_ascii=False)]
    if history:
        parts.append("")
        parts.append("RECENT CONVERSATION:")
        for role, msg in history[-6:]:
            parts.append(f"{role.upper()}: {msg}")
    parts.append("")
    parts.append(f"USER REQUEST: {user_message}")
    parts.append("Return valid JSON {\"reply\": ..., \"actions\": [...]} only:")
    return "\n".join(parts)


def parse_ai_response(raw_text: str) -> tuple[str, list[dict[str, Any]]]:
    """Extract ``(reply, validated_actions)`` from fenced, reasoning-tagged, or plain JSON model output."""
    text = str(raw_text or "").strip()
    if not text:
        return "No response received from AI provider.", []

    # Strip <think>...</think> blocks emitted by reasoning models
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    if not cleaned:
        cleaned = text

    candidates: list[str] = []
    for m in re.finditer(r"```(?:json)?\s*([\s\S]*?)```", cleaned, flags=re.IGNORECASE):
        candidates.append(m.group(1).strip())

    # Balanced brace scan across all top-level JSON objects in cleaned text
    balanced: list[str] = []
    idx = 0
    n_len = len(cleaned)
    while idx < n_len:
        start_idx = cleaned.find("{", idx)
        if start_idx < 0:
            break
        depth = 0
        in_str = False
        esc = False
        found_end = -1
        for i in range(start_idx, n_len):
            ch = cleaned[i]
            if esc:
                esc = False
                continue
            if ch == "\\" and in_str:
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if not in_str:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        found_end = i
                        break
        if found_end >= 0:
            balanced.append(cleaned[start_idx : found_end + 1])
            idx = found_end + 1
        else:
            break

    # Prefer fenced matches first, then later balanced objects before earlier prose-braces
    all_cands = candidates + list(reversed(balanced))
    parsed_fallback: tuple[str, list[dict[str, Any]]] | None = None
    for cand in all_cands:
        obj: Any = None
        for attempt in (cand, re.sub(r",\s*([}\]])", r"\1", cand)):
            try:
                obj = json.loads(attempt)
                break
            except Exception:
                obj = None
        if not isinstance(obj, dict):
            continue
        reply = str(obj.get("reply") or obj.get("message") or "").strip()
        raw_actions = obj.get("actions", [])
        actions: list[dict[str, Any]] = []
        if isinstance(raw_actions, list):
            for item in raw_actions:
                if not isinstance(item, dict):
                    continue
                act_name = str(item.get("action") or item.get("type") or item.get("op") or "").strip()
                if not act_name:
                    continue
                clean = dict(item)
                clean["action"] = act_name
                actions.append(clean)
        if not reply and actions:
            reply = f"Applied {len(actions)} action(s)."
        if "reply" in obj or "actions" in obj or "message" in obj:
            return reply or cleaned, actions
        if parsed_fallback is None:
            parsed_fallback = (reply or cleaned, actions)

    if parsed_fallback is not None:
        return parsed_fallback
    return cleaned, []


def _looks_like_auth_error(text: str) -> bool:
    low = str(text or "").lower()
    markers = (
        "not logged in",
        "please run /login",
        "/login",
        "codex login",
        "copilot login",
        "claude login",
        "authentication required",
        "not authenticated",
        "unauthorized",
        "login required",
    )
    return any(m in low for m in markers)


def run_ai_copilot_turn(
    provider: AiProviderInfo,
    prompt: str,
    image_path: str | None = None,
    timeout_s: float = 90.0,
    cwd: str | None = None,
    model: str | None = None,
) -> tuple[str, list[dict[str, Any]], str]:
    """Execute one non-interactive AI turn via a free-tier, local GPU, or subscription backend.

    Returns ``(reply_text, actions_list, error_message)``.
    """
    if not provider.installed:
        return "", [], provider.install_hint or f"{provider.label} is not installed."

    eff_model = str(model or provider.default_model or "").strip()
    work_dir = cwd if (cwd and Path(cwd).is_dir()) else str(Path.home())
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")

    try:
        if provider.id == "ollama":
            model_name = eff_model or "llama3.2"
            msg_payload: dict[str, Any] = {"role": "user", "content": prompt}
            if image_path and Path(image_path).is_file():
                b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
                msg_payload["images"] = [b64]
            payload_dict: dict[str, Any] = {
                "model": model_name,
                "messages": [msg_payload],
                "stream": False,
                "think": False,
                "format": "json",
            }
            for attempt in range(2):
                body = json.dumps(payload_dict).encode("utf-8")
                req = urllib.request.Request(
                    "http://127.0.0.1:11434/api/chat",
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                        data = json.loads(resp.read().decode("utf-8", errors="replace"))
                    break
                except urllib.error.HTTPError as exc:
                    if attempt == 0 and exc.code == 400 and "think" in payload_dict:
                        payload_dict.pop("think", None)
                        continue
                    raise
            raw_reply = str(((data.get("message") or {}).get("content")) or data.get("response") or "")
            reply, actions = parse_ai_response(raw_reply)
            return reply, actions, ""

        if provider.id == "groq":
            api_key = _resolve_provider_api_key("groq")
            if not api_key:
                return "", [], "Click 'Free Key' to paste a free Groq key (console.groq.com/keys)."
            model_name = eff_model or "llama-3.3-70b-versatile"
            is_vision_model = any(tok in model_name.lower() for tok in ("scout", "maverick", "vision"))
            user_content: Any = prompt
            if is_vision_model and image_path and Path(image_path).is_file():
                b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
                user_content = [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ]
            body = json.dumps(
                {
                    "model": model_name,
                    "messages": [{"role": "user", "content": user_content}],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.2,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="replace"))
            except urllib.error.HTTPError as exc:
                err_txt = exc.read().decode("utf-8", errors="replace")[:300]
                if exc.code in (401, 403):
                    return "", [], "Invalid Groq API key. Click 'Key' to update your free Groq key."
                return "", [], f"Groq HTTP {exc.code}: {err_txt}"
            choices = data.get("choices") or []
            raw_reply = str((((choices[0] if choices else {}).get("message")) or {}).get("content") or "")
            reply, actions = parse_ai_response(raw_reply)
            return reply, actions, ""

        if provider.id == "gemini":
            api_key = _resolve_provider_api_key("gemini")
            if api_key:
                model_name = eff_model or "gemini-2.5-flash"
                parts: list[dict[str, Any]] = [{"text": prompt}]
                if image_path and Path(image_path).is_file():
                    b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
                    parts.append({"inline_data": {"mime_type": "image/png", "data": b64}})
                body = json.dumps(
                    {
                        "contents": [{"parts": parts}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                    }
                ).encode("utf-8")
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                try:
                    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                        data = json.loads(resp.read().decode("utf-8", errors="replace"))
                except urllib.error.HTTPError as exc:
                    err_txt = exc.read().decode("utf-8", errors="replace")[:300]
                    if exc.code in (400, 401, 403) and "api key" in err_txt.lower():
                        return "", [], "Invalid Google AI Studio key. Click 'Key' to update your free Gemini key."
                    return "", [], f"Gemini HTTP {exc.code}: {err_txt}"
                cands = data.get("candidates") or []
                c_parts = (((cands[0] if cands else {}).get("content")) or {}).get("parts") or []
                raw_reply = "".join(str(pt.get("text", "")) for pt in c_parts if isinstance(pt, dict))
                reply, actions = parse_ai_response(raw_reply)
                return reply, actions, ""

            exe = provider.executable
            if not exe:
                return "", [], "Click 'Free Key' to paste a free Google AI Studio key (aistudio.google.com/apikey)."
            proc = subprocess.run(
                [exe],
                input=prompt,
                cwd=work_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                env=env,
                **_subprocess_no_window_kwargs(),
            )
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            if _looks_like_auth_error(combined):
                return "", [], "Not signed in to Gemini CLI. Click 'Free Key' or Sign In with Google."
            if proc.returncode != 0 and not (proc.stdout or "").strip():
                return "", [], combined or f"Gemini exited with status {proc.returncode}"
            reply, actions = parse_ai_response(proc.stdout or combined)
            return reply, actions, ""

        exe = provider.executable
        if not exe:
            return "", [], provider.install_hint

        if provider.id == "codex":
            with tempfile.NamedTemporaryFile(prefix="atomic_codex_", suffix=".txt", delete=False) as tf:
                out_file = tf.name
            try:
                def _run_codex(model_override: str) -> tuple[subprocess.CompletedProcess[str], str]:
                    cmd = [
                        exe,
                        "exec",
                        "--skip-git-repo-check",
                        "--ephemeral",
                        "-s",
                        "read-only",
                        "-C",
                        work_dir,
                        "-o",
                        out_file,
                    ]
                    if model_override and model_override != "auto":
                        cmd.extend(["-c", f'model="{model_override}"'])
                    if image_path and Path(image_path).is_file():
                        cmd.extend(["-i", str(Path(image_path).resolve())])
                    cmd.append("-")
                    p_res = subprocess.run(
                        cmd,
                        input=prompt,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=timeout_s,
                        env=env,
                        **_subprocess_no_window_kwargs(),
                    )
                    m_txt = ""
                    if Path(out_file).is_file():
                        m_txt = Path(out_file).read_text(encoding="utf-8", errors="replace").strip()
                    return p_res, m_txt

                proc, msg = _run_codex(eff_model)
                combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
                low_comb = combined.lower()
                if (
                    proc.returncode != 0
                    and not msg
                    and eff_model in ("", "auto")
                    and any(tok in low_comb for tok in ("not supported", "does not have access", "model"))
                    and not _looks_like_auth_error(combined)
                ):
                    proc, msg = _run_codex("gpt-5-codex-mini")
                    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
                if proc.returncode != 0 and not msg:
                    if _looks_like_auth_error(combined):
                        return "", [], "Not signed in to Codex CLI. Click 'Sign In' to log in with your ChatGPT account."
                    return "", [], combined.strip() or f"Codex exited with status {proc.returncode}"
                if not msg:
                    msg = proc.stdout.strip() or combined.strip()
                if _looks_like_auth_error(msg) and not msg.lstrip().startswith("{"):
                    return "", [], "Not signed in to Codex CLI. Click 'Sign In' to log in with your ChatGPT account."
                reply, actions = parse_ai_response(msg)
                return reply, actions, ""
            finally:
                try:
                    Path(out_file).unlink(missing_ok=True)
                except Exception:
                    pass

        if provider.id == "claude":
            cmd = [exe, "-p"]
            if eff_model and eff_model != "auto":
                cmd.extend(["--model", eff_model])
            proc = subprocess.run(
                cmd,
                input=prompt,
                cwd=work_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                env=env,
                **_subprocess_no_window_kwargs(),
            )
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            if _looks_like_auth_error(combined):
                return "", [], "Not signed in to Claude CLI. Click 'Sign In' to run 'claude auth login' with your Claude Pro subscription."
            if proc.returncode != 0 and not (proc.stdout or "").strip():
                return "", [], combined or f"Claude exited with status {proc.returncode}"
            reply, actions = parse_ai_response(proc.stdout or combined)
            return reply, actions, ""

        if provider.id == "copilot":
            cmd = [
                exe,
                "--disable-builtin-mcps",
                "--no-custom-instructions",
                "--no-ask-user",
                "--available-tools",
                "",
                "--model",
                eff_model if (eff_model and eff_model != "auto") else "auto",
            ]
            if image_path and Path(image_path).is_file():
                cmd.extend(["--attachment", str(Path(image_path).resolve())])
            proc = subprocess.run(
                cmd,
                input=prompt,
                cwd=work_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                env=env,
                **_subprocess_no_window_kwargs(),
            )
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            if _looks_like_auth_error(combined):
                return "", [], "Not signed in to GitHub Copilot CLI. Click 'Sign In' to authenticate."
            if proc.returncode != 0 and not (proc.stdout or "").strip():
                return "", [], combined or f"Copilot exited with status {proc.returncode}"
            reply, actions = parse_ai_response(proc.stdout or combined)
            return reply, actions, ""

        return "", [], f"Unsupported AI provider: {provider.id}"
    except subprocess.TimeoutExpired:
        return "", [], f"{provider.label} timed out after {int(timeout_s)}s."
    except Exception as exc:
        return "", [], str(exc)
