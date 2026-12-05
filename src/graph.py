"""Build a dependency graph with recursive breadth-first traversal."""

import json
import re
from pathlib import Path


class GraphError(Exception):
    """Represent invalid test data or graph construction errors."""


def is_test_name(name):
    """Check whether a name is a single uppercase Latin letter."""
    return isinstance(name, str) and bool(re.fullmatch(r"[A-Z]", name))


def validate_test_graph(graph):
    """Check the graph structure and all referenced package names."""
    if not isinstance(graph, dict):
        raise GraphError("test repository must be a JSON object")
    for name, dependencies in graph.items():
        if not is_test_name(name) or not isinstance(dependencies, list):
            raise GraphError("invalid test package or dependency list")
        for dependency in dependencies:
            if not is_test_name(dependency) or dependency not in graph:
                raise GraphError(f"invalid or undefined dependency of {name}")
    return graph


def load_test_graph(filename):
    """Read and validate a local JSON test repository."""
    try:
        data = json.loads(Path(filename).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise GraphError(f"cannot read test repository: {error}") from error
    return validate_test_graph(data)


def test_dependencies(graph, package):
    """Read direct dependencies of a test package."""
    if package not in graph:
        raise GraphError(f"unknown test package: {package}")
    return graph[package]


def allowed_dependencies(dependencies, excluded):
    """Return unique sorted names that do not match the exclusion filter."""
    return sorted({name for name in dependencies
                   if not excluded or excluded not in name})


def visit_level(frontier, provider, excluded, graph, discovered):
    """Visit one BFS level and recursively visit the next level."""
    if not frontier:
        return
    next_level = []
    for package in frontier:
        names = allowed_dependencies(provider(package), excluded)
        graph[package] = names
        for name in names:
            if name not in discovered:
                discovered.add(name)
                next_level.append(name)
    visit_level(next_level, provider, excluded, graph, discovered)


def build_graph(package, provider, excluded=""):
    """Return an adjacency list in BFS order, visiting each package once."""
    if excluded and excluded in package:
        return {}
    graph = {}
    visit_level([package], provider, excluded, graph, {package})
    return graph
