#!/usr/bin/env python3
"""Read-only Plan document validator (wopal-plan/v1).

Usage: python3 .wopal/skills/dev-flow/scripts/verify-plan.py <Plan path>
           [--project <id>] [--require-review-fields]

Validates a single Plan document with the same deterministic format contract as
the WopalSpace Plan query parser, reports authoring residue, and checks
Status/Verification and optional Review headers and detail sections. Missing
fields are accepted for legacy documents unless `--require-review-fields` is
passed (which requires Status and Verification while keeping Review optional);
fields that are present are always validated. Performs no writes, no Graph/CLI
queries, and no lifecycle transitions.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

sys.dont_write_bytecode = True

from plan_document import PlanDocumentError, validate_plan_file


def _parse_args(args: list[str]) -> tuple[str, str | None, bool] | None:
    path: str | None = None
    project: str | None = None
    require_review_fields = False
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--require-review-fields":
            if require_review_fields:
                return None
            require_review_fields = True
            index += 1
            continue
        if arg == "--project":
            if project is not None or index + 1 >= len(args) or not args[index + 1]:
                return None
            project = args[index + 1]
            index += 2
            continue
        if arg.startswith("-") or path is not None:
            return None
        path = arg
        index += 1
    if path is None:
        return None
    return path, project, require_review_fields


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    parsed_args = _parse_args(args)
    if parsed_args is None:
        print(
            "Usage: verify-plan.py <Plan path> [--project <id>] [--require-review-fields]",
            file=sys.stderr,
        )
        return 2
    path, project, require_review_fields = parsed_args

    try:
        parsed = validate_plan_file(path, project, require_review_fields)
    except PlanDocumentError as exc:
        print(f"{exc.code}: {exc.message}")
        return 1

    print(
        f"Plan valid: {parsed['title']} "
        f"({parsed['taskSummary']['completed']}/{parsed['taskSummary']['total']} tasks)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
