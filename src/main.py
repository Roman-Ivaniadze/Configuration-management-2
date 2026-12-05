"""Entry point for the dependency visualizer."""

import sys
from functools import partial

from src.config import parse_config
from src.graph import GraphError, build_graph, load_test_graph
from src.graph import test_dependencies
from src.npm import RegistryError, direct_dependencies
from src.order import loading_order
from src.visual import VisualError, ascii_tree, render_graph


def dependency_provider(config):
    """Select the local or npm dependency source."""
    if config.test_mode:
        graph = load_test_graph(config.repository)
        return partial(test_dependencies, graph)
    return partial(direct_dependencies, config.repository)


def print_graph(package, graph):
    """Display all vertices and their outgoing edges in BFS order."""
    print(f"Dependency graph of {package} (BFS):")
    if not graph:
        print("(none)")
    for name, dependencies in graph.items():
        children = ", ".join(dependencies) or "(none)"
        print(f"{name}: {children}")


def print_order(graph):
    """Display a dependency-first topological order."""
    order = loading_order(graph)
    print("Loading order (dependencies first):")
    print(" -> ".join(order) or "(none)")


def main(argv=None):
    """Build and display a filtered dependency graph."""
    config = parse_config(argv)
    try:
        provider = dependency_provider(config)
        graph = build_graph(config.package, provider, config.filter)
        if config.load_order:
            print_order(graph)
        else:
            render_graph(graph, config.output)
            if config.ascii:
                print(ascii_tree(config.package, graph))
            else:
                print_graph(config.package, graph)
            print(f"SVG: {config.output}")
    except (RegistryError, GraphError, VisualError, RecursionError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
