"""Tests for npm registry access and graph CLI output."""

import contextlib
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from src.main import main
from src.npm import RegistryError, direct_dependencies, package_url

REPOSITORY = "https://registry.npmjs.org"
PACKAGE = "example"


def metadata(dependencies):
    """Create representative npm package metadata for offline tests."""
    return {
        "dist-tags": {"latest": "2.0.0"},
        "versions": {
            "1.0.0": {"dependencies": {"old": "1.0.0"}},
            "2.0.0": {"dependencies": dependencies},
        },
    }


class NpmTests(unittest.TestCase):
    """Verify dependency extraction and registry errors."""

    def test_package_url(self):
        """Encode scoped names and remove a trailing slash."""
        self.assertEqual(
            package_url(REPOSITORY + "/", "@types/node"),
            REPOSITORY + "/%40types%2Fnode",
        )

    @patch("src.npm.urlopen")
    def test_direct_dependencies(self, urlopen):
        """Select the latest manifest and request the expected URL."""
        expected = {"alpha": "^1.0.0", "beta": "~2.0.0"}
        payload = json.dumps(metadata(expected)).encode()
        urlopen.return_value = io.BytesIO(payload)
        self.assertEqual(direct_dependencies(REPOSITORY, PACKAGE), expected)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, REPOSITORY + "/" + PACKAGE)

    @patch("src.npm.fetch_metadata")
    def test_no_dependencies(self, fetch):
        """Accept packages with no dependencies field."""
        fetch.return_value = metadata({})
        del fetch.return_value["versions"]["2.0.0"]["dependencies"]
        self.assertEqual(direct_dependencies(REPOSITORY, PACKAGE), {})

    @patch("src.npm.fetch_metadata")
    def test_invalid_metadata(self, fetch):
        """Reject malformed package metadata."""
        for value in ({}, metadata([]), metadata({"a": 1})):
            with self.subTest(value=value):
                fetch.return_value = value
                with self.assertRaises(RegistryError):
                    direct_dependencies(REPOSITORY, PACKAGE)

    @patch("src.npm.urlopen", side_effect=URLError("offline"))
    def test_network_error(self, _urlopen):
        """Convert failed requests into readable registry errors."""
        with self.assertRaises(RegistryError):
            direct_dependencies(REPOSITORY, PACKAGE)

    @patch("src.npm.urlopen")
    def test_invalid_json(self, urlopen):
        """Reject a non-JSON response from the registry."""
        urlopen.return_value = io.BytesIO(b"not json")
        with self.assertRaises(RegistryError):
            direct_dependencies(REPOSITORY, PACKAGE)

    @patch("src.main.render_graph")
    @patch(
        "src.main.direct_dependencies", side_effect=[{"alpha": "^1.0.0"}, {}]
    )
    def test_cli_output(self, _dependencies, _render):
        """Print the root and its transitive dependency graph."""
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = main(["--package", PACKAGE])
        self.assertEqual(result, 0)
        self.assertEqual(stream.getvalue().splitlines(), [
            "Dependency graph of example (BFS):", "example: alpha",
            "alpha: (none)", "SVG: graph.svg",
        ])

    @patch("src.main.direct_dependencies", side_effect=RegistryError("offline"))
    def test_cli_error(self, _dependencies):
        """Report request failures without an uncaught traceback."""
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            result = main(["--package", PACKAGE])
        self.assertEqual(result, 1)
        self.assertIn("error: offline", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
