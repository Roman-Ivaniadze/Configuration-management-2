"""Tests for the first stage of the command-line application."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from src.config import DEFAULT_REPOSITORY, parse_config
from src.main import main


class ConfigTests(unittest.TestCase):
    """Validate the supported CLI options and error cases."""

    def assert_invalid(self, args):
        """Check that invalid arguments cause a CLI error."""
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                parse_config(args)
        self.assertEqual(error.exception.code, 2)

    def test_defaults(self):
        """Check default repository and display modes."""
        config = parse_config(["--package", "express"])
        self.assertEqual(config.repository, DEFAULT_REPOSITORY)
        self.assertEqual(config.output, "graph.svg")
        self.assertFalse(config.test_mode)
        self.assertFalse(config.ascii)
        self.assertEqual(config.filter, "")

    def test_options(self):
        """Check all real-repository options."""
        config = parse_config([
            "--package", "@types/node", "--repository",
            "https://registry.npmjs.org", "--output", "demo.svg",
            "--ascii", "--filter", "types",
        ])
        self.assertEqual(config.package, "@types/node")
        self.assertEqual(config.output, "demo.svg")
        self.assertTrue(config.ascii)
        self.assertEqual(config.filter, "types")

    def test_test_mode(self):
        """Check local test-repository mode."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "repo.json"
            path.write_text('{"A": ["B"], "B": []}', encoding="utf-8")
            config = parse_config([
                "--package", "A", "--repository", str(path), "--test-mode",
            ])
            self.assertTrue(config.test_mode)
            self.assertEqual(config.repository, str(path))

    def test_invalid_options(self):
        """Reject bad values and missing required arguments."""
        cases = [
            [], ["--package", "bad name"],
            ["--package", "a", "--repository", "bad-url"],
            ["--package", "a", "--output", "graph.png"],
            ["--package", "a", "--ascii", "false"],
            ["--package", "a", "--filter", " "],
            ["--package", "a", "--test-mode", "false"],
            ["--package", "A", "--test-mode"],
            ["--package", "a", "--unknown"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_invalid(args)

    def test_config_dump(self):
        """Check that all six settings are printed."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            main(["--package", "express"])
        expected = {
            "package=express", f"repository={DEFAULT_REPOSITORY}",
            "test_mode=False", "output=graph.svg", "ascii=False", "filter=",
        }
        self.assertEqual(set(stream.getvalue().splitlines()), expected)


if __name__ == "__main__":
    unittest.main()
