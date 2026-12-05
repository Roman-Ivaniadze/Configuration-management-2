"""Command-line configuration and validation."""

import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_REPOSITORY = "https://registry.npmjs.org"
DEFAULT_OUTPUT = "graph.svg"
PACKAGE_PATTERN = r"(?:@[a-zA-Z0-9._~-]+/)?[a-zA-Z0-9._~-]+"


def create_parser():
    """Define the command-line options."""
    parser = argparse.ArgumentParser(description="npm dependency visualizer")
    parser.add_argument("--package", required=True, help="Package name")
    parser.add_argument("--repository", default=DEFAULT_REPOSITORY)
    parser.add_argument("--test-mode", action="store_true")
    parser.add_argument("--output", default=DEFAULT_OUTPUT)
    parser.add_argument("--ascii", action="store_true")
    parser.add_argument("--filter", default="", help="Excluded name fragment")
    parser.add_argument("--load-order", action="store_true")
    return parser


def validate_package(parser, config):
    """Validate package names, including scoped npm packages."""
    if config.test_mode:
        valid = re.fullmatch(r"[A-Z]", config.package)
    else:
        valid = re.fullmatch(PACKAGE_PATTERN, config.package)
    if not valid or config.package in {".", ".."}:
        parser.error("invalid package name")


def validate_repository(parser, config):
    """Check the repository URL or local test file."""
    if config.test_mode:
        if not Path(config.repository).is_file():
            parser.error("test repository must be an existing file")
        return
    try:
        url = urlsplit(config.repository)
        valid = url.scheme in {"http", "https"} and bool(url.hostname)
        valid = valid and not any(c.isspace() for c in config.repository)
        valid = valid and url.username is None and url.password is None
        _ = url.port
    except ValueError:
        valid = False
    if not valid:
        parser.error("repository must be a valid HTTP(S) URL")


def validate_output(parser, config):
    """Check the requested SVG output filename."""
    output = Path(config.output)
    if output.suffix.lower() != ".svg" or output.is_dir():
        parser.error("output must be an SVG file")
    if not output.parent.is_dir():
        parser.error("output directory must exist")


def parse_config(argv=None):
    """Parse and validate options without accessing the network."""
    parser = create_parser()
    config = parser.parse_args(argv)
    validate_package(parser, config)
    validate_repository(parser, config)
    validate_output(parser, config)
    if config.filter and not config.filter.strip():
        parser.error("filter cannot contain only whitespace")
    return config
