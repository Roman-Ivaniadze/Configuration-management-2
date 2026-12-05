"""Calculate a dependency-first loading order for an acyclic graph."""

from src.graph import GraphError


def visit_package(package, graph, active, completed, order):
    """Visit dependencies before appending a package to the order."""
    if package in completed:
        return
    if package in active:
        raise GraphError(f"cyclic dependency: {package}; no loading order")
    active.add(package)
    for dependency in graph[package]:
        visit_package(dependency, graph, active, completed, order)
    active.remove(package)
    completed.add(package)
    order.append(package)


def loading_order(graph):
    """Return a topological order with dependencies before dependents."""
    active = set()
    completed = set()
    order = []
    for package in graph:
        visit_package(package, graph, active, completed, order)
    return order
