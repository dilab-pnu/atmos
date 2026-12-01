"""Unit tests for UI-agnostic atomic_blender.core modules."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

from atomic_blender import core, gui


class TestCoreModules(unittest.TestCase):
    def test_core_import_is_ui_and_ase_free(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, atomic_blender.core; "
                "assert not any(m == 'tkinter' or m.startswith('tkinter.') for m in sys.modules); "
                "assert not any(m == 'ase' or m.startswith('ase.') for m in sys.modules); "
                "print('CORE_CLEAN_OK')",
            ],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("CORE_CLEAN_OK", proc.stdout)

    def test_undo_history_lifecycle_and_dedup(self) -> None:
        h = core.UndoHistory(max_depth=3)
        self.assertFalse(h.can_undo)
        self.assertFalse(h.can_redo)
        self.assertIsNone(h.current())

        self.assertTrue(h.push({"step": 1, "nested": [10]}))
        # Consecutive duplicate ignored
        self.assertFalse(h.push({"step": 1, "nested": [10]}))
        # Mutating caller dict does not mutate stored snapshot
        d2 = {"step": 2, "nested": [20]}
        self.assertTrue(h.push(d2))
        d2["nested"].append(999)
        self.assertEqual(h.current(), {"step": 2, "nested": [20]})

        self.assertTrue(h.push({"step": 3}))
        self.assertTrue(h.push({"step": 4}))
        # Bounded at max_depth=3 (states 2, 3, 4 kept)
        self.assertEqual(len(h), 3)

        self.assertEqual(h.undo(), {"step": 3})
        self.assertEqual(h.undo(), {"step": 2, "nested": [20]})
        self.assertFalse(h.can_undo)
        self.assertTrue(h.can_redo)

        # Pushing after undo truncates forward redo branch
        self.assertTrue(h.push({"step": 99}))
        self.assertFalse(h.can_redo)
        self.assertEqual(h.current(), {"step": 99})
        self.assertEqual(h.undo(), {"step": 2, "nested": [20]})
        self.assertEqual(h.redo(), {"step": 99})

        h.clear()
        self.assertEqual(len(h), 0)
        self.assertIsNone(h.current())

    def test_journal_presets_and_embed_png_dpi(self) -> None:
        import tempfile
        from PIL import Image

        self.assertEqual(core.JOURNAL_PRESETS["Nature 1-Col (300 DPI)"], (1051, 1051, 300))
        self.assertEqual(core.JOURNAL_PRESETS["ACS 2-Col (600 DPI)"], (4205, 2400, 600))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "out.png"
            Image.new("RGBA", (32, 32), (20, 40, 60, 255)).save(p)
            self.assertTrue(core.embed_png_dpi(p, 600))
            with Image.open(p) as im:
                dpi_x, dpi_y = im.info.get("dpi", (0, 0))
                self.assertAlmostEqual(dpi_x, 600, places=0)
                self.assertAlmostEqual(dpi_y, 600, places=0)

    def test_gui_reexports_core_symbols_identically(self) -> None:
        for sym in (
            "BlenderPreviewWorker",
            "GuiRenderConfig",
            "MATERIAL_FINISH_PRESETS",
            "UndoHistory",
            "auto_detect_adsorbate_indices",
            "build_render_cli_args",
            "compute_adsorbate_spotlight_alphas",
            "compute_atom_alphas",
            "compute_atom_radius_scales",
            "compute_depth_fade_alphas",
            "compute_preview_resolution",
            "compute_selection_measurement",
            "copy_pil_image_to_clipboard",
            "extract_input_path",
            "find_neighbor_atoms",
            "format_input_display",
            "inspect_structure_summary",
            "resolve_batch_output_paths",
            "select_path_strip_indices",
            "validate_gui_config",
        ):
            self.assertIs(getattr(gui, sym), getattr(core, sym), msg=f"Re-export mismatch for {sym}")

    def test_ai_copilot_prompt_parser_and_provider_discovery(self) -> None:
        fenced = (
            "Sure, enabling polyhedra.\n"
            "```json\n"
            '{"reply": "Enabled Mn polyhedra.", "actions": [{"type": "set_polyhedra", "enabled": true, "centers": ["Mn"]}]}\n'
            "```\n"
        )
        reply1, acts1 = core.parse_ai_response(fenced)
        self.assertEqual(reply1, "Enabled Mn polyhedra.")
        self.assertEqual(len(acts1), 1)
        self.assertEqual(acts1[0]["action"], "set_polyhedra")
        self.assertTrue(acts1[0]["enabled"])

        wrapped = (
            'Here is the update {"reply": "Set {white} backdrop.", '
            '"actions": [{"action": "set_display", "backdrop": "White"}]} Done!'
        )
        reply2, acts2 = core.parse_ai_response(wrapped)
        self.assertEqual(reply2, "Set {white} backdrop.")
        self.assertEqual(acts2, [{"action": "set_display", "backdrop": "White"}])

        plain_reply, plain_acts = core.parse_ai_response("This structure has 12 atoms in C2/m symmetry.")
        self.assertEqual(plain_reply, "This structure has 12 atoms in C2/m symmetry.")
        self.assertEqual(plain_acts, [])

        skill_txt = core.load_studio_agent_skill()
        self.assertIn("set_polyhedra", skill_txt)
        self.assertIn("set_light_source", skill_txt)
        self.assertIn("set_material", skill_txt)
        self.assertIn("set_lighting", skill_txt)

        think_wrapped = (
            "<think>\nLet's reason with {internal} braces...\n</think>\n"
            'Prose {ignored}\n{"reply": "Cleaned!", "actions": [{"action": "set_material", "roughness": 0.2,},],}'
        )
        reply3, acts3 = core.parse_ai_response(think_wrapped)
        self.assertEqual(reply3, "Cleaned!")
        self.assertEqual(acts3, [{"action": "set_material", "roughness": 0.2}])

        prompt = core.build_ai_prompt(
            "Highlight Li_4h blue",
            {"atom_count": 4, "unique_site_labels": ["Li_4h"]},
            history=[("user", "Hello"), ("assistant", "Hi")],
        )
        self.assertIn("Highlight Li_4h blue", prompt)
        self.assertIn("Li_4h", prompt)
        self.assertIn("USER: Hello", prompt)
        self.assertIn("Domain Publication Recipes", prompt)
        self.assertFalse(prompt.startswith("---"))

        providers = core.discover_ai_providers(probe_ollama_http=False)
        self.assertEqual([p.id for p in providers], ["gemini", "groq", "ollama", "copilot", "codex", "claude"])
        free_map = {p.id: p.free_tier for p in providers}
        self.assertEqual(
            free_map,
            {"gemini": True, "groq": True, "ollama": True, "copilot": True, "codex": False, "claude": False},
        )
        self.assertTrue(all(p.quota_hint for p in providers))
        claude_p = next(p for p in providers if p.id == "claude")
        self.assertEqual(claude_p.login_cmd[1:], ["auth", "login"])

    def test_ai_provider_auth_status_checks(self) -> None:
        import tempfile
        from types import SimpleNamespace
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            with mock.patch("pathlib.Path.home", return_value=fake_home):
                self.assertEqual(core.load_saved_ai_keys(), {})
                core.save_ai_key("gemini", "AIzaFakeKey123")
                core.save_ai_key("groq", "gsk_FakeKey456")
                self.assertEqual(core.load_saved_ai_keys(), {"gemini": "AIzaFakeKey123", "groq": "gsk_FakeKey456"})
                with mock.patch.dict("os.environ", {}, clear=False):
                    gem_p = core.AiProviderInfo(id="gemini", label="Gemini", installed=True, auth_kind="hybrid")
                    groq_p = core.AiProviderInfo(id="groq", label="Groq", installed=True, auth_kind="api_key")
                    self.assertTrue(core.check_provider_auth(gem_p)[0])
                    self.assertTrue(core.check_provider_auth(groq_p)[0])
                core.save_ai_key("gemini", "")
                self.assertEqual(core.load_saved_ai_keys(), {"groq": "gsk_FakeKey456"})

        codex_p = core.AiProviderInfo(id="codex", label="Codex", executable="codex", installed=True)
        with mock.patch("atomic_blender.core.ai_copilot.subprocess.run") as m_run:
            m_run.return_value = SimpleNamespace(returncode=0, stdout="Logged in using ChatGPT\n", stderr="")
            ok, detail = core.check_provider_auth(codex_p)
            self.assertTrue(ok)
            self.assertEqual(detail, "Logged in using ChatGPT")

            m_run.return_value = SimpleNamespace(returncode=1, stdout="", stderr="Not logged in\n")
            with mock.patch("pathlib.Path.is_file", return_value=False):
                ok2, detail2 = core.check_provider_auth(codex_p)
                self.assertFalse(ok2)
                self.assertEqual(detail2, "Not signed in")

        claude_p = core.AiProviderInfo(id="claude", label="Claude", executable="claude", installed=True)
        with mock.patch("atomic_blender.core.ai_copilot.subprocess.run") as m_run:
            m_run.return_value = SimpleNamespace(
                returncode=0,
                stdout='{"loggedIn": true, "authMethod": "claude.ai"}',
                stderr="",
            )
            ok3, detail3 = core.check_provider_auth(claude_p)
            self.assertTrue(ok3)
            self.assertIn("claude.ai", detail3)

        cop_p = core.AiProviderInfo(id="copilot", label="Copilot", executable="copilot.exe", installed=True)
        with mock.patch("atomic_blender.core.ai_copilot.subprocess.run") as m_run:
            m_run.return_value = SimpleNamespace(returncode=0, stdout='{"reply":"ok","actions":[]}', stderr="")
            rep, acts, err = core.run_ai_copilot_turn(cop_p, "Test\n---multiline", model="gpt-4.1")
            self.assertEqual(rep, "ok")
            self.assertEqual(acts, [])
            self.assertEqual(err, "")
            cmd_used = m_run.call_args.args[0]
            self.assertNotIn("-p", cmd_used)
            self.assertIn("--silent", cmd_used)
            self.assertIn("--available-tools", cmd_used)
            self.assertEqual(m_run.call_args.kwargs.get("input"), "Test\n---multiline")

            # Unavailable model falls back automatically to --model auto
            m_run.side_effect = [
                SimpleNamespace(returncode=1, stdout="", stderr='Execution failed: Model "gpt-4.1" is not available.'),
                SimpleNamespace(returncode=0, stdout='{"reply":"fallback ok","actions":[]}', stderr=""),
            ]
            rep2, acts2, err2 = core.run_ai_copilot_turn(cop_p, "Test fallback", model="gpt-4.1")
            self.assertEqual(rep2, "fallback ok")
            self.assertEqual(err2, "")
            self.assertEqual(m_run.call_count, 3)
            self.assertEqual(m_run.call_args.args[0][-1], "auto")

        # Offline Ollama must report False even when executable is present, and filter sub-5B/embed models
        ollama_p = core.AiProviderInfo(id="ollama", label="Ollama", executable="ollama.exe", installed=True)
        with mock.patch("atomic_blender.core.ai_copilot._probe_ollama_models", return_value=(False, [])):
            ok_off, det_off = core.check_provider_auth(ollama_p)
            self.assertFalse(ok_off)
            self.assertIn("offline", det_off.lower())
        with mock.patch(
            "atomic_blender.core.ai_copilot._probe_ollama_models",
            return_value=(True, ["nomic-embed-text:latest", "llama3.2", "qwen3.5:9b"]),
        ):
            ok_on, det_on = core.check_provider_auth(ollama_p)
            self.assertTrue(ok_on)
            self.assertEqual(ollama_p.available_models, ["qwen3.5:9b"])
            self.assertEqual(ollama_p.default_model, "qwen3.5:9b")
            self.assertIn("1 local model", det_on)

    def test_translate_cli_to_actions_and_unified_response(self) -> None:
        import atmos_studio

        self.assertEqual(atmos_studio.__version__, "0.1.0")
        cli_actions = core.translate_cli_to_actions(
            "atmos render --atom-style ball-and-stick --radius-scale 1.35 "
            "--zoom 1.5 --orbit 15 -10 --focus-element O --dof-blur 0.75 "
            "--light-element O --light-power 1.4 --light-halo 1.25 --polyhedra auto"
        )
        kinds = [a["action"] for a in cli_actions]
        self.assertIn("set_display", kinds)
        self.assertIn("set_polyhedra", kinds)
        self.assertIn("set_camera", kinds)
        self.assertIn("set_light_source", kinds)
        self.assertIn("set_dof", kinds)
        cam_a = next(a for a in cli_actions if a["action"] == "set_camera")
        self.assertAlmostEqual(cam_a["zoom"], 1.5)
        self.assertEqual(cam_a["orbit_deg"], [15.0, -10.0])
        dof_a = next(a for a in cli_actions if a["action"] == "set_dof")
        self.assertTrue(dof_a["enabled"])
        self.assertEqual(dof_a["focus_elements"], ["O"])
        self.assertAlmostEqual(dof_a["blur"], 0.75)

        rep, acts = core.parse_ai_response(
            '{"reply": "Updated via CLI", '
            '"cli": ["atomic-blender render --zoom 1.4 --focus-element O --dof-blur 0.6"], '
            '"style": {"bonds": {"bicolor_split": "surface"}}, '
            '"actions": [{"action": "select_atoms", "mode": "elements", "elements": ["O"]}]}'
        )
        self.assertEqual(rep, "Updated via CLI")
        act_kinds = [a["action"] for a in acts]
        self.assertIn("set_camera", act_kinds)
        self.assertIn("set_dof", act_kinds)
        self.assertIn("apply_style_json", act_kinds)
        self.assertIn("select_atoms", act_kinds)

        bash_rep, bash_acts = core.parse_ai_response(
            "```bash\natomic-blender render --radius-scale 1.4 --focus-element O --dof-blur 0.8\n```"
        )
        self.assertTrue(any(a["action"] == "set_display" and a.get("scale") == 1.4 for a in bash_acts))
        self.assertTrue(any(a["action"] == "set_dof" and a.get("focus_elements") == ["O"] for a in bash_acts))
        self.assertIn("atomic-blender render", bash_rep)

    def test_dynamic_ai_model_discovery_and_per_atom_cli_translation(self) -> None:
        import json
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            codex_dir = fake_home / ".codex"
            codex_dir.mkdir(parents=True)
            (codex_dir / "config.toml").write_text('model = "gpt-6.2-astra"\n', encoding="utf-8")
            (codex_dir / "models_cache.json").write_text(
                json.dumps({
                    "models": [
                        {"slug": "gpt-6-luna", "visibility": "list", "priority": 3},
                        {"slug": "gpt-6.1-sol", "visibility": "list", "priority": 2},
                        {"slug": "gpt-6.2-sol", "visibility": "list", "priority": 1},
                        {"slug": "hidden-model", "visibility": "hide", "priority": 0},
                    ]
                }),
                encoding="utf-8",
            )
            claude_dir = fake_home / ".claude"
            claude_dir.mkdir(parents=True)
            (claude_dir / "settings.json").write_text(
                json.dumps({"model": "opus", "modelSettings": {"claude-sonnet-4-6": {}, "haiku": {}}}),
                encoding="utf-8",
            )
            from atomic_blender.core import ai_copilot as ai_cop

            with mock.patch("pathlib.Path.home", return_value=fake_home):
                codex_mods = ai_cop._discover_codex_models()
                claude_mods = ai_cop._discover_claude_models()

            self.assertEqual(codex_mods[0], "auto")
            self.assertIn("gpt-6.2-astra", codex_mods)
            self.assertIn("gpt-6.2-sol", codex_mods)
            self.assertIn("gpt-6-luna", codex_mods)
            self.assertNotIn("gpt-6.1-sol", codex_mods)
            self.assertNotIn("hidden-model", codex_mods)
            self.assertEqual(claude_mods[0], "auto")
            self.assertIn("opus", claude_mods)
            self.assertIn("claude-sonnet-4-6", claude_mods)
            self.assertNotIn("haiku", claude_mods)

        per_atom_acts = core.translate_cli_to_actions(
            "atomic-blender render --texture glossy --atom-color 0=#22AAFF Pt=#CCCCCC "
            "--atom-material 0=glossy C=chalk --atom-style-override 0,1=ball-and-stick"
        )
        self.assertTrue(any(a["action"] == "set_display" and a.get("texture") == "Glossy" for a in per_atom_acts))
        self.assertTrue(
            any(a["action"] == "set_element_colors" and a.get("atom_colors", {}).get("0") == "#22AAFF" for a in per_atom_acts)
        )
        self.assertTrue(
            any(a["action"] == "set_material" and a.get("atom_materials", {}).get("0") == "glossy" for a in per_atom_acts)
        )
        self.assertTrue(
            any(a["action"] == "set_display" and a.get("indices") == [0, 1] and a.get("atom_style") == "Ball and Stick" for a in per_atom_acts)
        )


if __name__ == "__main__":
    unittest.main()
