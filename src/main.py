"""Entry point for the dependency visualizer."""

import sys

from src.config import parse_config
from src.npm import RegistryError, direct_dependencies


def print_dependencies(package, dependencies):
    """Print all direct dependencies and their version constraints."""
    print(f"Direct dependencies of {package}:")
    if not dependencies:
        print("(none)")
    for name, version in sorted(dependencies.items()):
        print(f"{name}: {version}")


def main(argv=None):
    """Read registry metadata and display direct dependencies."""
    config = parse_config(argv)
    if config.test_mode:
        print("error: test repository is supported in stage 3", file=sys.stderr)
        return 1
    try:
        dependencies = direct_dependencies(config.repository, config.package)
    except RegistryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print_dependencies(config.package, dependencies)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
