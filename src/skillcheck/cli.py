"""Command-line interface."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .validator import validate_skill, validate_tree


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skillcheck",
        description="Validate Agent Skills directories and SKILL.md metadata.",
    )
    parser.add_argument("path", help="A skill directory or a parent directory of skills.")
    parser.add_argument("--recursive", action="store_true", help="Find and validate skills below PATH.")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path)
    if args.recursive:
        results = validate_tree(path)
    else:
        results = {str(path): validate_skill(path)}

    errors = warnings = 0
    payload = {}
    for skill_path, issues in results.items():
        payload[skill_path] = [issue.to_dict() for issue in issues]
        errors += sum(issue.level == "error" for issue in issues)
        warnings += sum(issue.level == "warning" for issue in issues)

    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        for skill_path, issues in results.items():
            print(f"\n{skill_path}")
            if not issues:
                print("  OK: no issues found")
            for issue in issues:
                print(f"  {issue.level.upper():7} [{issue.code}] {issue.message}")
        print(f"\nSummary: {errors} error(s), {warnings} warning(s).")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
