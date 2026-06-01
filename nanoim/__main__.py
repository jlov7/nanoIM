"""Top-level nanoIM command help."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m nanoim",
        description="nanoIM: a tiny symbolic interaction-model lab.",
    )
    parser.add_argument("--version", action="store_true", help="Print package version.")
    args = parser.parse_args()
    if args.version:
        from nanoim import __version__

        print(__version__)
        return
    parser.print_help()


if __name__ == "__main__":
    main()
