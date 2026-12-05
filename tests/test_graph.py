"""Tests for recursive BFS and local repositories."""

import contextlib
import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from src.graph import GraphError, build_graph, load_test_graph
from src.graph import test_dependencies, validate_test_graph
from src.main import main


class GraphTests(unittest.TestCase):
    """Verify graph traversal, filtering and CLI behavior."""

    def test_breadth_first(self):
        """Visit all siblings before deeper vertices and avoid repeats."""
        source = {"A": ["C", "B"], "B": ["D"], "C": ["D"], "D": []}
        visited = []

        def provider(name):
            """Record every provider call."""
            visited.append(name)
            return source[name]

        graph = build_graph("A", provider)
        self.assertEqual(visited, ["A", "B", "C", "D"])
        self.assertEqual(graph["A"], ["B", "C"])
        self.assertEqual(graph["C"], ["D"])

    def test_cycle(self):
        """Keep cyclic edges without visiting a vertex repeatedly."""
        source = {"A": ["B"], "B": ["A", "B"]}
        self.assertEqual(build_graph("A", source.__getitem__), source)

    def test_filter(self):
        """Remove a matching node and its otherwise unreachable children."""
        source = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
        graph = build_graph("A", source.__getitem__, "B")
        self.assertEqual(graph, {"A": ["C"], "C": []})
        self.assertEqual(build_graph("A", source.__getitem__, "A"), {})

    def test_empty_and_duplicate(self):
        """Support isolated packages and deduplicate repeated edges."""
        source = {"A": ["B", "B"], "B": []}
        self.assertEqual(build_graph("A", source.__getitem__)["A"], ["B"])
        self.assertEqual(build_graph("B", source.__getitem__), {"B": []})

    def test_invalid_graph(self):
        """Reject malformed test repositories and undefined references."""
        cases = [[], {"a": []}, {"A": "B"}, {"A": ["B"]}, {"A": [1]}]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(GraphError):
                    validate_test_graph(source)

    def test_load_error(self):
        """Convert malformed JSON into a readable graph error."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text("not json", encoding="utf-8")
            with self.assertRaises(GraphError):
                load_test_graph(path)

    def test_unknown_package(self):
        """Report a missing root package."""
        with self.assertRaises(GraphError):
            test_dependencies({"A": []}, "B")

    @patch("src.main.render_graph")
    def test_cli_cycle(self, _render):
        """Run the CLI with the cyclic example and check the output."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = main([
                "--package", "A", "--test-mode", "--repository",
                "examples/cycle.json",
            ])
        self.assertEqual(result, 0)
        self.assertEqual(stream.getvalue().splitlines(), [
            "Dependency graph of A (BFS):", "A: B", "B: C",
            "C: A, D", "D: (none)", "SVG: graph.svg",
        ])

    def test_cli_missing_package(self):
        """Report unknown test packages without a traceback."""
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            result = main([
                "--package", "Z", "--test-mode", "--repository",
                "examples/repository.json",
            ])
        self.assertEqual(result, 1)
        self.assertIn("unknown test package", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
