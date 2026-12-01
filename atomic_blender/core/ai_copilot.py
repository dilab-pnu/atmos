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
import urllib.request


@dataclass
class AiProviderInfo:
    """Discovered local subscription CLI or local Ollama AI backend."""

    id: str  # "codex" | "claude" | "copilot" | "gemini" | "ollama"
    label: str
    executable: str = ""
    installed: bool = False
    supports_image: bool = False
    login_cmd: list[str] = field(default_factory=list)
    install_hint: str = ""
    default_model: str = ""
    authenticated: bool = False
    auth_detail: str = ""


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


def _probe_ollama_model(timeout_s: float = 0.35) -> tuple[bool, str]:
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            if getattr(resp, "status", 200) != 200:
                return False, ""
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        models = data.get("models", [])
        if isinstance(models, list) and models:
            first_name = str(models[0].get("name", "")).strip()
            return True, first_name
        return True, ""
    except Exception:
        return False, ""


def check_provider_auth(provider: AiProviderInfo, timeout_s: float = 4.0) -> tuple[bool, str]:
    """Check whether an installed subscription CLI or local Ollama backend is signed in / ready."""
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
            if os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip():
                return True, "Signed in (API key)"
            for fname in ("oauth_creds.json", "google_accounts.json"):
                fp = Path.home() / ".gemini" / fname
                if fp.is_file() and fp.stat().st_size > 20:
                    return True, "Signed in (Google)"
            return False, "Not signed in"

        if pid == "ollama":
            live, model = _probe_ollama_model(timeout_s=min(1.2, timeout_s))
            if live and model:
                return True, f"Ready ({model})"
            if live:
                return False, "Pull a model (e.g. ollama pull llama3.2)"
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
    with ThreadPoolExecutor(max_workers=min(5, len(installed_list))) as pool:
        futs = {pool.submit(check_provider_auth, p, timeout_s): p.id for p in installed_list}
        for fut, pid in futs.items():
            try:
                out[pid] = fut.result()
            except Exception:
                out[pid] = (False, "")
    return out


def discover_ai_providers(probe_ollama_http: bool = True, probe_auth: bool = False) -> list[AiProviderInfo]:
    """Detect user-installed subscription AI CLIs and local Ollama without network API keys."""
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
    ollama_live, ollama_model = _probe_ollama_model() if probe_ollama_http else (False, "")

    providers = [
        AiProviderInfo(
            id="codex",
            label="ChatGPT Plus / Pro (Codex)",
            executable=codex_exe,
            installed=bool(codex_exe),
            supports_image=True,
            login_cmd=[codex_exe or "codex", "login"],
            install_hint="Install ChatGPT Codex or npm i -g @openai/codex, then click Sign In.",
        ),
        AiProviderInfo(
            id="claude",
            label="Claude Pro / Max (Claude)",
            executable=claude_exe,
            installed=bool(claude_exe),
            supports_image=False,
            login_cmd=[claude_exe or "claude", "auth", "login"],
            install_hint="Install Claude Code CLI and run 'claude auth login' with your Claude Pro account.",
        ),
        AiProviderInfo(
            id="copilot",
            label="GitHub Copilot (CLI)",
            executable=copilot_exe,
            installed=bool(copilot_exe),
            supports_image=False,
            login_cmd=[copilot_exe or "copilot", "login"],
            install_hint="Install GitHub Copilot CLI (free with GitHub Education) and click Sign In.",
        ),
        AiProviderInfo(
            id="gemini",
            label="Google Gemini (CLI)",
            executable=gemini_exe,
            installed=bool(gemini_exe),
            supports_image=False,
            login_cmd=[gemini_exe or "gemini"],
            install_hint="Install npm i -g @google/gemini-cli and sign in with a Google account.",
        ),
        AiProviderInfo(
            id="ollama",
            label="Ollama (Local GPU)",
            executable=ollama_exe or ("http://127.0.0.1:11434" if ollama_live else ""),
            installed=bool(ollama_exe or ollama_live),
            supports_image=False,
            login_cmd=[ollama_exe or "ollama", "list"],
            install_hint="Install Ollama (ollama.com) and pull a model (e.g. ollama pull qwen2.5:7b).",
            default_model=ollama_model or "llama3.2",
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


_ACTION_SCHEMA_TEXT = """You are the AI Studio Assistant built inside Atomic Blender Studio.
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
10. {"action": "set_render_settings", "style": "default"|"studio"|"matte"|"ball_and_stick", "resolution": "nature_1col"|"nature_2col"|"acs_1col"|"acs_2col"|"1400x1400"|"1920x1080", "samples": int, "view_transform": "AgX"|"Filmic", "look": str, "exposure": float}
11. {"action": "load_sample", "sample": "cu_bulk"|"water_box"|"co_pt111"}
12. {"action": "undo"} / {"action": "redo"} / {"action": "render_high_res"}

Only include keys relevant to the user's request. If the user is only asking a question, return "actions": []."""


def build_ai_prompt(
    user_message: str,
    scene_context: dict[str, Any],
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Assemble prompt containing safe action schema, live scene context, and conversation history."""
    parts: list[str] = [_ACTION_SCHEMA_TEXT, "", "CURRENT STUDIO STATE (JSON):", json.dumps(scene_context, ensure_ascii=False)]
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
    """Extract ``(reply, validated_actions)`` from fenced or plain JSON model output."""
    text = str(raw_text or "").strip()
    if not text:
        return "No response received from AI provider.", []

    candidates: list[str] = []
    for m in re.finditer(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE):
        candidates.append(m.group(1).strip())

    # Balanced brace scan for top-level JSON object containing "reply" or "actions"
    start_idx = text.find("{")
    if start_idx >= 0:
        depth = 0
        in_str = False
        esc = False
        for i in range(start_idx, len(text)):
            ch = text[i]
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
                        candidates.append(text[start_idx : i + 1])
                        break

    for cand in candidates:
        try:
            obj = json.loads(cand)
        except Exception:
            continue
        if isinstance(obj, dict):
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
            return reply or text, actions

    return text, []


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
) -> tuple[str, list[dict[str, Any]], str]:
    """Execute one non-interactive AI turn via the user's subscription backend.

    Returns ``(reply_text, actions_list, error_message)``.
    """
    if not provider.installed:
        return "", [], provider.install_hint or f"{provider.label} is not installed."

    work_dir = cwd if (cwd and Path(cwd).is_dir()) else str(Path.home())
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")

    try:
        if provider.id == "ollama":
            model_name = provider.default_model or "llama3.2"
            msg_payload: dict[str, Any] = {"role": "user", "content": prompt}
            if image_path and Path(image_path).is_file():
                b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
                msg_payload["images"] = [b64]
            body = json.dumps({"model": model_name, "messages": [msg_payload], "stream": False}).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/chat",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            raw_reply = str(((data.get("message") or {}).get("content")) or data.get("response") or "")
            reply, actions = parse_ai_response(raw_reply)
            return reply, actions, ""

        exe = provider.executable
        if not exe:
            return "", [], provider.install_hint

        if provider.id == "codex":
            with tempfile.NamedTemporaryFile(prefix="atomic_codex_", suffix=".txt", delete=False) as tf:
                out_file = tf.name
            try:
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
                if image_path and Path(image_path).is_file():
                    cmd.extend(["-i", str(Path(image_path).resolve())])
                cmd.append("-")
                proc = subprocess.run(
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
                msg = ""
                if Path(out_file).is_file():
                    msg = Path(out_file).read_text(encoding="utf-8", errors="replace").strip()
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
            proc = subprocess.run(
                [exe, "-p"],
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
                return "", [], "Not signed in to Claude CLI. Click 'Sign In' to run 'claude login' with your Claude Pro subscription."
            if proc.returncode != 0 and not (proc.stdout or "").strip():
                return "", [], combined or f"Claude exited with status {proc.returncode}"
            reply, actions = parse_ai_response(proc.stdout or combined)
            return reply, actions, ""

        if provider.id == "copilot":
            cmd = [exe, "-p", prompt]
            if len(prompt) > 6500:
                cmd = [exe, "-p", prompt[:6500]]
            proc = subprocess.run(
                cmd,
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

        if provider.id == "gemini":
            proc = subprocess.run(
                [exe, "-p", prompt],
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
                return "", [], "Not signed in to Gemini CLI. Click 'Sign In' to authenticate with your Google account."
            if proc.returncode != 0 and not (proc.stdout or "").strip():
                return "", [], combined or f"Gemini exited with status {proc.returncode}"
            reply, actions = parse_ai_response(proc.stdout or combined)
            return reply, actions, ""

        return "", [], f"Unsupported AI provider: {provider.id}"
    except subprocess.TimeoutExpired:
        return "", [], f"{provider.label} timed out after {int(timeout_s)}s."
    except Exception as exc:
        return "", [], str(exc)
