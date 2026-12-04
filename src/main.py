"""Entry point for the dependency visualizer."""

from src.config import parse_config


def main(argv=None):
    """Display validated configuration in key-value format."""
    config = parse_config(argv)
    for key, value in vars(config).items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
