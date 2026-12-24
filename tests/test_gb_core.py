"""Unit tests for gb-core."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gb_core import (
    detect_project_profile,
    extract_generic_symbols,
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


if __name__ == "__main__":
    unittest.main()
