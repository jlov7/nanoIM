"""CLI wrapper for validating published nanoIM Hugging Face URLs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nanoim.world_class import huggingface_public_validation_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate published nanoIM Hugging Face dataset/model/Space URLs.")
    parser.add_argument("--out", type=Path, default=Path("reports/huggingface_public_validation.json"))
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when public URLs are missing or fail validation.",
    )
    args = parser.parse_args()
    report = huggingface_public_validation_report(args.out)
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.strict and report.get("status") != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
