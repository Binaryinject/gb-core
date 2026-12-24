"""Unit tests for gb-core."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gb_core import (
    DEFAULT_PREFILL_TEXT,
    AutoPrefillPolicy,
    detect_project_profile,
    extract_generic_symbols,
    format_initial_binding,
    hidden_startupinfo,
    ignore_globs_for_profile,
    win_creationflags,
)
from gb_core.mcp_client import is_transport_error


class TestGbCore(unittest.TestCase):
    def test_win_proc_helpers(self):
        if os.name == "nt":
            si = hidden_startupinfo()
            self.assertIsNotNone(si)
            self.assertEqual(si.wShowWindow, 0)
            self.assertNotEqual(win_creationflags(), 0)
        else:
            self.assertIsNone(hidden_startupinfo())
            self.assertEqual(win_creationflags(), 0)

    def test_profile_and_ignores(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / "package.json").write_text("{}", encoding="utf-8")
            (root / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
            (root / "Cargo.toml").write_text("[package]\nname='x'\n", encoding="utf-8")
            (root / "go.mod").write_text("module example.com/x\n", encoding="utf-8")
            profiles = detect_project_profile(root)
            self.assertEqual(profiles, {"git", "node", "python", "rust", "go"})
            globs = ignore_globs_for_profile(profiles)
            self.assertIn("!dist/**", globs)
            self.assertIn("!.next/**", globs)
            self.assertIn("!.venv/**", globs)
            self.assertIn("!target/**", globs)
            self.assertIn("!vendor/**", globs)

    def test_outline_langs(self):
        py_syms = extract_generic_symbols(".py", [
            "class Greeter:",
            "    async def hello(self, name):",
            "        return name",
        ])
        self.assertEqual([(s["kind"], s["name"]) for s in py_syms], [("class", "Greeter"), ("def", "hello")])

        ts_syms = extract_generic_symbols(".ts", [
            "export interface User { id: string }",
            "export type Role = 'admin' | 'user'",
            "export const formatUser = (u: User) => u.id",
            "export function greet(u: User) {}",
        ])
        self.assertEqual(
            [(s["kind"], s["name"]) for s in ts_syms],
            [("interface", "User"), ("type", "Role"), ("function", "formatUser"), ("function", "greet")],
        )

        go_syms = extract_generic_symbols(".go", [
            "package main",
            "type Server struct{}",
            "func (s *Server) Start() error { return nil }",
            "func main() {}",
        ])
        self.assertEqual(
            [(s["kind"], s["name"]) for s in go_syms],
            [("package", "main"), ("type", "Server"), ("method", "Start"), ("func", "main")],
        )

        rs_syms = extract_generic_symbols(".rs", [
            "pub struct Engine {}",
            "pub trait Runner {}",
            "impl Runner for Engine {",
            "    pub async fn run(&self) {}",
        ])
        self.assertEqual(
            [(s["kind"], s["name"]) for s in rs_syms],
            [("struct", "Engine"), ("trait", "Runner"), ("impl", "Runner for Engine"), ("fn", "run")],
        )

    def test_transport_error_detection(self):
        self.assertTrue(is_transport_error(BrokenPipeError("pipe")))
        self.assertTrue(is_transport_error(RuntimeError("MCP server 'x' closed stdout.")))
        self.assertFalse(is_transport_error(ValueError("bad args")))

    def test_autoprefill_policy_lifecycle(self):
        policy = AutoPrefillPolicy()

        # Unbound conversation is untouched.
        d = policy.observe("chat-daily", "")
        self.assertFalse(d.should_prefill)
        self.assertEqual(d.reason, "unbound")

        # Bind conversation -> empty input triggers compact @Gemini Bridge prefill.
        policy.bind_chat("chat-dev", session_id="GB-8890-CBAD-A12B")
        d1 = policy.observe("chat-dev", "")
        self.assertTrue(d1.should_prefill)
        self.assertEqual(d1.text, DEFAULT_PREFILL_TEXT)

        # Never overwrite user text.
        d2 = policy.observe("chat-dev", "@Gemini Bridge 再帮我测一下")
        self.assertFalse(d2.should_prefill)
        self.assertEqual(d2.reason, "non_empty")

        # If user manually deletes/clears the prefilled tag, do NOT fight them.
        d3 = policy.observe("chat-dev", "")
        self.assertFalse(d3.should_prefill)
        self.assertEqual(d3.reason, "user_cleared")
        d4 = policy.observe("chat-dev", "")
        self.assertFalse(d4.should_prefill)
        self.assertEqual(d4.reason, "suppressed")

        # After sending a message, suppression resets for the next turn.
        policy.mark_sent("chat-dev")
        d5 = policy.observe("chat-dev", "")
        self.assertTrue(d5.should_prefill)
        self.assertEqual(d5.text, "@Gemini Bridge ")

        # Disabled policy never prefills.
        policy.set_enabled(False)
        self.assertFalse(policy.observe("chat-dev", "").should_prefill)

        self.assertIn("GB-8890-CBAD-A12B", format_initial_binding("GB-8890-CBAD-A12B"))
        self.assertEqual(policy.snapshot()["bound_count"], 1)


if __name__ == "__main__":
    unittest.main()
