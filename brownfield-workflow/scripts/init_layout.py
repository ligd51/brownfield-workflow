#!/usr/bin/env python3
"""Idempotently scaffold the Brownfield artifact layout from assets templates.

Never overwrites existing files. Templates are copied from ../assets by default
and {{PLACEHOLDERS}} are substituted.

Exit codes: 0 = ok, 2 = input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

DIRS = [
    "docs/onboarding",
    "docs/architecture/api-contracts",
    "docs/architecture/adr",
    "docs/engineering",
    "docs/change",
    "docs/solutions/architecture",
    "docs/solutions/debugging",
    "docs/solutions/performance",
    "docs/solutions/security",
    "docs/solutions/best-practices",
    "tests/characterization",
    "tests/unit",
    "tests/integration",
    "tests/e2e",
    ".github/workflows",
    ".claude/rules",
    ".brownfield",
    "openspec/specs",
    "openspec/changes/archive",
]

FILES = {
    "AGENTS.md": "AGENTS.md.tpl",
    "CLAUDE.md": "CLAUDE.md.tpl",
    ".brownfield/config.json": "config.example.json",
    ".claude/rules/frontend.md": "rules/frontend.md.tpl",
    ".claude/rules/backend.md": "rules/backend.md.tpl",
    ".claude/rules/database.md": "rules/database.md.tpl",
    ".claude/rules/agent-runtime.md": "rules/agent-runtime.md.tpl",
    ".claude/rules/security.md": "rules/security.md.tpl",
    ".claude/rules/testing.md": "rules/testing.md.tpl",
    "docs/onboarding/project-overview.md": "docs/onboarding/project-overview.md.tpl",
    "docs/onboarding/codebase-map.md": "docs/onboarding/codebase-map.md.tpl",
    "docs/onboarding/tech-stack.md": "docs/onboarding/tech-stack.md.tpl",
    "docs/onboarding/development-environment.md": "docs/onboarding/development-environment.md.tpl",
    "docs/onboarding/unknowns.md": "docs/onboarding/unknowns.md.tpl",
    "docs/architecture/system-overview.md": "docs/architecture/system-overview.md.tpl",
    "docs/architecture/module-map.md": "docs/architecture/module-map.md.tpl",
    "docs/architecture/technical-debt.md": "docs/architecture/technical-debt.md.tpl",
    "docs/engineering/testing-baseline.md": "docs/engineering/testing-baseline.md.tpl",
    "docs/engineering/known-failures.md": "docs/engineering/known-failures.md.tpl",
    "docs/engineering/performance-baseline.md": "docs/engineering/performance-baseline.md.tpl",
    "docs/engineering/quality-gates.md": "docs/engineering/quality-gates.md.tpl",
    "docs/change/change-impact.md": "docs/change/change-impact.md.tpl",
    "docs/change/technical-design.md": "docs/change/technical-design.md.tpl",
    "docs/change/regression-plan.md": "docs/change/regression-plan.md.tpl",
    "docs/change/rollback-plan.md": "docs/change/rollback-plan.md.tpl",
    "docs/change/db-change-plan.md": "docs/change/db-change-plan.md.tpl",
    "docs/change/review-loop-log.md": "docs/change/review-loop-log.md.tpl",
    ".github/workflows/ci.yml": "ci/ci.yml.tpl",
    ".github/workflows/regression.yml": "ci/regression.yml.tpl",
}


def render(text: str, values: dict) -> str:
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold Brownfield layout")
    parser.add_argument("--root", default=".", help="project root (default: cwd)")
    parser.add_argument("--assets", default=None, help="assets dir (default: ../assets of this script)")
    parser.add_argument("--project", default=None, help="project name used in placeholders")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    assets = Path(args.assets).resolve() if args.assets else Path(__file__).resolve().parent.parent / "assets"
    if not assets.is_dir():
        print(f"error: assets directory not found: {assets}", file=sys.stderr)
        return 2

    project = args.project or root.name
    values = {"PROJECT": project, "DATE": date.today().isoformat()}
    created, skipped, missing = [], [], []

    for rel in DIRS:
        target = root / rel
        if target.is_dir():
            continue
        if not args.dry_run:
            target.mkdir(parents=True, exist_ok=True)
        created.append(f"{rel}/")

    for rel, template in FILES.items():
        target = root / rel
        if target.exists():
            skipped.append(rel)
            continue
        src = assets / template
        if not src.is_file():
            missing.append(template)
            continue
        content = render(src.read_text(encoding="utf-8"), values)
        if rel.endswith(".json"):
            try:
                json.loads(content)
            except json.JSONDecodeError as exc:
                print(f"error: rendered {rel} is not valid JSON: {exc}", file=sys.stderr)
                return 2
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        created.append(rel)

    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}created {len(created)} entries, skipped {len(skipped)} existing files")
    for rel in created:
        print(f"  + {rel}")
    if missing:
        print(f"warning: {len(missing)} templates missing in {assets}: {', '.join(missing)}", file=sys.stderr)
    print("note: existing files were never overwritten; fill placeholders and verify with capture_baseline.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
