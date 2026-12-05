"""Verify visualization and graph rendering behavior."""

import contextlib
import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from src.main import main
from src.visual import VisualError, ascii_tree, dot_text, render_graph

DIAMOND = {'A': ['B', 'C'], 'B': ['D'], 'C': ['D'], 'D': []}


class VisualTests(unittest.TestCase):
    """Test DOT, ASCII, SVG and error handling."""

    def test_dot(self):
        """Preserve vertices, shared dependencies and directed edges."""
        source = dot_text(DIAMOND)
        self.assertIn('"D";', source)
        self.assertIn('"B" -> "D";', source)
        self.assertIn('"C" -> "D";', source)
        self.assertIn('digraph dependencies', source)

    def test_dot_escape(self):
        """Quote unusual package labels as DOT string literals."""
        source = dot_text({'a"b': []})
        self.assertIn(r'"a\"b";', source)

    def test_ascii(self):
        """Display ASCII connectors and mark repeated vertices."""
        self.assertEqual(ascii_tree('A', DIAMOND).splitlines(), [
            'A', '|-- B', '|   `-- D', '`-- C', '    `-- D [seen]',
        ])

    def test_ascii_cycle(self):
        """Terminate tree expansion when an ancestor is reached."""
        graph = {'A': ['B'], 'B': ['A']}
        self.assertEqual(ascii_tree('A', graph).splitlines(), [
            'A', '`-- B', '    `-- A [cycle]',
        ])

    def test_empty(self):
        """Represent a filtered-out root or an isolated package."""
        self.assertEqual(ascii_tree('A', {}), '(none)')
        self.assertEqual(ascii_tree('A', {'A': []}), 'A')

    @patch('src.visual.shutil.which', return_value=None)
    def test_missing_dot(self, _which):
        """Report missing Graphviz without writing output."""
        with self.assertRaisesRegex(VisualError, 'not found'):
            render_graph(DIAMOND, 'graph.svg')

    @patch('src.visual.shutil.which', return_value='dot')
    @patch('src.visual.subprocess.run')
    def test_render_error(self, run, _which):
        """Translate subprocess failures into visualization errors."""
        run.side_effect = subprocess.CalledProcessError(1, 'dot')
        with self.assertRaises(VisualError):
            render_graph(DIAMOND, 'graph.svg')

    @unittest.skipUnless(shutil.which('dot'), 'Graphviz not installed')
    def test_real_svg(self):
        """Generate real SVG and parse the XML produced by Graphviz."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'graph.svg'
            render_graph(DIAMOND, output)
            self.assertEqual(output.with_suffix('.dot').read_text(),
                             dot_text(DIAMOND))
            self.assertTrue(ElementTree.parse(output).getroot().tag
                            .endswith('svg'))

    @patch('src.main.render_graph')
    def test_cli_ascii(self, render):
        """Render the selected output and display the ASCII tree."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = main([
                '--package', 'A', '--test-mode', '--repository',
                'examples/repository.json', '--ascii', '--output', 'a.svg',
            ])
        self.assertEqual(result, 0)
        render.assert_called_once_with(DIAMOND, 'a.svg')
        self.assertIn('D [seen]', stream.getvalue())
        self.assertIn('SVG: a.svg', stream.getvalue())

    @patch('src.main.render_graph', side_effect=VisualError('offline'))
    def test_cli_error(self, _render):
        """Report rendering errors without a traceback."""
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            result = main([
                '--package', 'A', '--test-mode', '--repository',
                'examples/repository.json',
            ])
        self.assertEqual(result, 1)
        self.assertIn('error: offline', stream.getvalue())


if __name__ == '__main__':
    unittest.main()
