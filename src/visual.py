"""Generate DOT, SVG and an ASCII dependency tree."""

import json
import shutil
import subprocess
from pathlib import Path

RENDER_TIMEOUT = 30


class VisualError(Exception):
    """Represent a graph rendering or output error."""


def dot_text(graph):
    """Describe all vertices and directed edges in Graphviz DOT."""
    lines = ['digraph dependencies {', '  rankdir=LR;']
    for package, dependencies in graph.items():
        source = json.dumps(package)
        lines.append(f'  {source};')
        for dependency in dependencies:
            target = json.dumps(dependency)
            lines.append(f'  {source} -> {target};')
    lines.append('}')
    return '\n'.join(lines) + '\n'


def render_graph(graph, filename):
    """Render a DOT graph with the local Graphviz executable."""
    executable = shutil.which('dot')
    if executable is None:
        raise VisualError('Graphviz dot not found in PATH')
    output = Path(filename)
    source = dot_text(graph)
    try:
        result = subprocess.run(
            [executable, '-Tsvg'], input=source.encode('utf-8'),
            capture_output=True, check=True, timeout=RENDER_TIMEOUT,
        )
        output.with_suffix('.dot').write_text(source, encoding='utf-8')
        output.write_bytes(result.stdout)
    except (OSError, subprocess.SubprocessError) as error:
        raise VisualError(f'cannot render graph: {error}') from error


def append_branch(graph, package, prefix, active, seen, lines):
    """Expand a tree branch without revisiting cycles or shared nodes."""
    active.add(package)
    seen.add(package)
    children = graph[package]
    for index, child in enumerate(children, start=1):
        last = index == len(children)
        connector = '`-- ' if last else '|-- '
        line = prefix + connector + child
        if child in active:
            lines.append(line + ' [cycle]')
        elif child in seen:
            lines.append(line + ' [seen]')
        else:
            lines.append(line)
            padding = '    ' if last else '|   '
            append_branch(graph, child, prefix + padding,
                          active, seen, lines)
    active.remove(package)


def ascii_tree(package, graph):
    """Return an ASCII tree with explicit cycle and shared-node markers."""
    if package not in graph:
        return '(none)'
    lines = [package]
    append_branch(graph, package, '', set(), set(), lines)
    return '\n'.join(lines)
