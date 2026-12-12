"""Tests for the command line: flags, output files, exit codes."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from kloise.cli import build_parser, main  # noqa: E402


class TestParser(unittest.TestCase):
    def test_every_machine_has_a_subcommand(self):
        from kloise.machines import machine_names

        parser = build_parser()
        # argparse stores subparsers on the parser; recover their names.
        actions = [a for a in parser._actions if hasattr(a, "choices") and a.dest == "command"]
        self.assertEqual(len(actions), 1)
        self.assertEqual(sorted(actions[0].choices), sorted(["list"] + machine_names()))

    def test_shared_flags_exist(self):
        parser = build_parser()
        for name in ("press", "rain", "water", "decay", "swarm"):
            namespace = parser.parse_args([name, "text", "--seed", "3", "--size", "40", "--ink", "0.8"])
            self.assertEqual(namespace.seed, 3)
            self.assertEqual(namespace.size, 40.0)
            self.assertEqual(namespace.ink, 0.8)

    def test_defaults_are_documented(self):
        parser = build_parser()
        namespace = parser.parse_args(["press", "text"])
        self.assertEqual(namespace.width, 900)
        self.assertEqual(namespace.seed, 0)
        self.assertFalse(namespace.quiet)


class TestMain(unittest.TestCase):
    def test_no_arguments_prints_help(self):
        self.assertEqual(main([]), 0)

    def test_list(self):
        self.assertEqual(main(["list"]), 0)

    def test_press_writes_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "out.png")
            code = main(["press", "grace", "--size", "60", "--out", path, "--quiet"])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(path))
            self.assertGreater(os.path.getsize(path), 100)

    def test_describe_goes_to_stdout(self):
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            main(["press", "grace", "--size", "60"])
        self.assertIn("press", buffer.getvalue())
        self.assertIn("ink=", buffer.getvalue())

    def test_quiet_silences_the_frame_description(self):
        """--quiet drops the description but keeps the confirmation of the file."""
        import io
        from contextlib import redirect_stdout

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "q.png")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                main(["press", "grace", "--size", "60", "--quiet", "--out", path])
            printed = buffer.getvalue()
            self.assertNotIn("ink=", printed)
            self.assertIn("wrote", printed)
            self.assertTrue(os.path.exists(path))

    def test_seed_reproduces_a_frame(self):
        import numpy as np

        from kloise.paper import load_surface

        with tempfile.TemporaryDirectory() as directory:
            a = os.path.join(directory, "a.png")
            b = os.path.join(directory, "b.png")
            main(["water", "still", "--size", "48", "--seed", "11", "--out", a, "--quiet"])
            main(["water", "still", "--size", "48", "--seed", "11", "--out", b, "--quiet"])
            self.assertTrue(np.array_equal(load_surface(a), load_surface(b)))

    def test_colour_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "c.png")
            code = main(
                ["press", "blue", "--size", "48", "--colour", "0.1", "0.2", "0.8", "--out", path, "--quiet"]
            )
            self.assertEqual(code, 0)
            from kloise.paper import load_surface

            surface = load_surface(path)
            self.assertEqual(surface.ndim, 3)

    def test_machine_flags_are_accepted(self):
        cases = [
            ["rain", "fall", "--spread", "1.2", "--drift", "0.5", "--thinning", "0.6"],
            ["water", "pool", "--waterline", "0.6", "--squash", "0.7", "--wobble", "9", "--fade", "0.5"],
            ["decay", "loss", "--amount", "0.5", "--direction", "diag", "--grain", "3"],
            ["swarm", "orbit", "--curve", "circle", "--amplitude", "0.2", "--repeat", "2"],
            ["press", "type", "--align", "left", "--double-strike", "--bleed", "0.5", "--vignette", "0.2"],
        ]
        for argv in cases:
            with tempfile.TemporaryDirectory() as directory:
                path = os.path.join(directory, "f.png")
                code = main(argv + ["--size", "40", "--out", path, "--quiet"])
                self.assertEqual(code, 0, argv[0])
                self.assertTrue(os.path.exists(path), argv[0])

    def test_unknown_machine_exits_nonzero(self):
        with self.assertRaises(SystemExit):
            main(["nonsense", "text"])

    def test_no_rotate_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "n.png")
            code = main(["swarm", "orbit", "--no-rotate", "--out", path, "--quiet"])
            self.assertEqual(code, 0)


class TestEntryPoint(unittest.TestCase):
    def test_module_entry_point(self):
        result = subprocess.run(
            [sys.executable, "-m", "kloise", "list"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("press", result.stdout)

    def test_script_entry_point(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "kloise.py"), "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("kloise", result.stdout)

    def test_script_renders_a_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "s.png")
            result = subprocess.run(
                [sys.executable, os.path.join(ROOT, "kloise.py"), "press", "grace", "--size", "60", "--out", path],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()


class TestExampleScript(unittest.TestCase):
    def test_example_runs_and_writes_files(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "example.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ink vs strike", result.stdout)
        self.assertIn("darker: True", result.stdout)

    def test_example_reports_the_ink_strike_difference(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "example.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertIn("two coats", result.stdout)
        self.assertIn("blue ink keeps its hue", result.stdout)
