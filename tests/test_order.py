"""Tests for the dependency-first loading order."""

import contextlib
import io
import unittest

from src.graph import GraphError
from src.main import main
from src.order import loading_order


class OrderTests(unittest.TestCase):
    """Verify loading order and cycle detection."""

    def test_diamond(self):
        """Place shared dependencies before their dependents once."""
        graph = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
        self.assertEqual(loading_order(graph), ["D", "B", "C", "A"])

    def test_chain(self):
        """Reverse a linear dependency chain."""
        graph = {"A": ["B"], "B": ["C"], "C": []}
        self.assertEqual(loading_order(graph), ["C", "B", "A"])

    def test_isolated_and_empty(self):
        """Support an isolated package and an empty graph."""
        self.assertEqual(loading_order({"A": []}), ["A"])
        self.assertEqual(loading_order({}), [])

    def test_cycle(self):
        """Reject cycles and self-dependencies."""
        for graph in ({"A": ["B"], "B": ["A"]}, {"A": ["A"]}):
            with self.subTest(graph=graph):
                with self.assertRaises(GraphError):
                    loading_order(graph)

    def test_cli_order(self):
        """Show the loading order in the dedicated CLI mode."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = main([
                "--package", "A", "--test-mode", "--repository",
                "examples/repository.json", "--load-order",
            ])
        self.assertEqual(result, 0)
        self.assertEqual(stream.getvalue().splitlines(), [
            "Loading order (dependencies first):", "D -> B -> C -> A",
        ])

    def test_cli_cycle(self):
        """Report why cyclic graphs have no strict loading order."""
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            result = main([
                "--package", "A", "--test-mode", "--repository",
                "examples/cycle.json", "--load-order",
            ])
        self.assertEqual(result, 1)
        self.assertIn("no loading order", stream.getvalue())

    def test_cli_filter(self):
        """Exclude filtered dependencies from the loading order."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = main([
                "--package", "A", "--test-mode", "--repository",
                "examples/filter.json", "--filter", "B", "--load-order",
            ])
        self.assertEqual(result, 0)
        self.assertIn("E -> C -> A", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
