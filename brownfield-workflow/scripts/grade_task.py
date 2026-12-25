#!/usr/bin/env python3
"""Compute the Brownfield engineering constraint level for a task.

Level = max(Complexity, Risk), where both are independent C0-C4 / R0-R4 scales.
With --rules-report (load_rules.py output), risk is raised to at least R2 when
no project-level rules exist, so missing specs never lower the constraints.
Exit codes: 0 = ok, 2 = invalid input.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Same directory (SSOT): reuse the discovery logic from load_rules.py
from load_rules import build_report, conflicts_signature, project_file_hashes

# Human acknowledgement of structural rule conflicts, persisted in the repo so
# each task does not have to re-confirm the same (unchanged) conflict set.
ACK_RELPATH = Path(".brownfield") / "rule-priority.json"

COMPLEXITY = {
    "C0": "文案、样式等微小修改",
    "C1": "简单功能或局部 Bug",
    "C2": "独立功能模块",
    "C3": "跨模块复杂开发",
    "C4": "系统级架构改造",
}

RISK = {
    "R0": "不影响核心业务",
    "R1": "影响局部功能",
    "R2": "影响公共接口或核心业务",
    "R3": "涉及权限、数据或生产稳定性",
    "R4": "高影响、难以恢复的变更",
}

ROUTES = {
    0: {
        "level": "L0",
        "flow": "直接修改 + 基础验证",
        "stage_docs": [],
        "artifacts": ["基础验证记录"],
    },
    1: {
        "level": "L1",
        "flow": "专项 Skill + 局部测试 + 提交",
        "stage_docs": ["references/stage-implement.md"],
        "artifacts": ["局部测试", "原子提交"],
    },
    2: {
        "level": "L2",
        "flow": "OpenSpec + Plan + TDD + Review",
        "stage_docs": ["references/stage-change.md", "references/stage-implement.md",
                       "references/stage-deliver.md"],
        "artifacts": ["增量规格", "实施计划", "独立代码审查"],
    },
    3: {
        "level": "L3",
        "flow": "影响分析 + 方案审批 + 分阶段验证",
        "stage_docs": ["references/stage-change.md", "references/stage-implement.md",
                       "references/stage-deliver.md"],
        "artifacts": [
            "change-impact.md",
            "technical-design.md",
            "regression-plan.md",
            "rollback-plan.md",
            "Checkpoint 链",
        ],
    },
    4: {
        "level": "L4",
        "flow": "完整技术方案 + 项目级调度 + 迁移与回退计划",
        "stage_docs": ["references/stage-change.md", "references/stage-implement.md",
                       "references/stage-deliver.md"],
        "artifacts": [
            "L3 全部产物",
            "迁移与兼容性方案",
            "灰度发布与回退预案",
        ],
    },
}

NOTES = {
    3: "需 /plan-eng-review 完整技术评审；必须明确回归测试与回退方案。",
    4: "需项目级调度、迁移与回退计划；参考 grading-and-routing.md 的 Workflow E。",
}


def grade(complexity: str, risk: str) -> dict:
    c = complexity.upper()
    r = risk.upper()
    if c not in COMPLEXITY:
        raise ValueError(f"invalid complexity {complexity!r}; expected one of {list(COMPLEXITY)}")
    if r not in RISK:
        raise ValueError(f"invalid risk {risk!r}; expected one of {list(RISK)}")
    level = max(int(c[1]), int(r[1]))
    route = dict(ROUTES[level])
    route.update(
        {
            "complexity": c,
            "complexity_desc": COMPLEXITY[c],
            "risk": r,
            "risk_desc": RISK[r],
            "driven_by": "risk" if int(r[1]) > int(c[1]) else "complexity",
            "note": NOTES.get(level, ""),
            "rule": "Level = max(Complexity, Risk)",
        }
    )
    return route


def validate_report(report: object, root: Path) -> str | None:
    """Fail-closed: a report must be fresh, bound to this project and well-formed."""
    if not isinstance(report, dict):
        return "rules report must be a JSON object"
    if report.get("schema") != 1:
        return f"unsupported rules report schema: {report.get('schema')!r} (expected 1)"
    if report.get("root") != str(root):
        return f"report.root mismatch: {report.get('root')!r} != {str(root)!r}; rerun load_rules.py --root {root}"
    hashes = project_file_hashes(root)
    if report.get("project_files") != hashes:
        return "project rule files changed since the report was generated; rerun load_rules.py"
    # Re-run discovery: grading must never trust verdict fields in the report.
    expected = build_report(root, report.get("paths") or [], False, False, 20000)
    if report.get("fingerprint") != expected["fingerprint"]:
        return "report fingerprint mismatch; report may be forged or from different --paths"
    if report.get("rule_files") != expected["rule_files"]:
        return "directory-level rules changed since the report was generated; rerun load_rules.py"
    if report.get("risk", {}).get("bump") != expected["risk"]["bump"]:
        return "report.risk.bump does not match the current project state; rerun load_rules.py"
    if sorted(report.get("unconfirmed") or []) != sorted(expected["unconfirmed"]):
        return "report.unconfirmed does not match the current project state; rerun load_rules.py"
    if sorted(report.get("conflicts") or []) != sorted(expected["conflicts"]):
        return "report.conflicts does not match the current project state; rerun load_rules.py"
    if not report.get("generated_at"):
        return "report.generated_at missing; rerun load_rules.py"
    if not isinstance(report.get("risk"), dict):
        return "report.risk must be an object"
    floor = report["risk"].get("suggested_min_risk")
    if floor is not None and floor not in ("R2", "R3", "R4"):
        return f"report.risk.suggested_min_risk must be R2..R4, got {floor!r}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute Brownfield constraint level")
    parser.add_argument("--complexity", "-c", required=True, help="C0..C4")
    parser.add_argument("--risk", "-r", required=True, help="R0..R4")
    parser.add_argument("--rules-report", required=True,
                        help="load_rules.py JSON report (required, fail-closed)")
    parser.add_argument("--root", default=".", help="project root used to re-validate the report")
    parser.add_argument("--ack-conflicts", action="store_true",
                        help="acknowledge structural conflicts reported by load_rules.py")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()
    if args.complexity.upper() not in COMPLEXITY or args.risk.upper() not in RISK:
        print("error: --complexity must be C0..C4 and --risk must be R0..R4", file=sys.stderr)
        return 2

    root = Path(args.root).resolve()
    try:
        report = json.loads(Path(args.rules_report).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read rules report: {exc}", file=sys.stderr)
        return 2
    error = validate_report(report, root)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    conflicts = report.get("conflicts") or []
    ack_state = None
    if conflicts:
        signature = conflicts_signature(report)
        ack_path = root / ACK_RELPATH
        existing = None
        if ack_path.is_file():
            try:
                existing = json.loads(ack_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                existing = "invalid"
        if args.ack_conflicts:
            doc = {
                "schema": 1,
                "conflicts_signature": signature,
                "conflicts": conflicts,
                "priority_order": [x.get("path") for x in (report.get("loaded") or [])
                                   if x.get("scope") == "project"],
                "acknowledged_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "acknowledged_by": getpass.getuser(),
            }
            try:
                ack_path.parent.mkdir(parents=True, exist_ok=True)
                ack_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                ack_state = "acknowledged-now (persisted to .brownfield/rule-priority.json; expires when rule files change)"
            except OSError as exc:
                print(f"warning: cannot persist acknowledgement to {ack_path}: {exc}; "
                      "acknowledgement applies to this run only", file=sys.stderr)
                ack_state = "acknowledged-now (not persisted)"
        elif isinstance(existing, dict) and existing.get("schema") == 1 \
                and existing.get("conflicts_signature") == signature:
            ack_state = "persisted-in-.brownfield/rule-priority.json"
        else:
            print("error: unresolved rule conflicts; confirm priority with a human, then rerun with "
                  "--ack-conflicts (the confirmation is saved to .brownfield/rule-priority.json and "
                  "stays valid until the rule files change):", file=sys.stderr)
            for item in conflicts:
                print(f"  ! {item}", file=sys.stderr)
            if existing is not None:
                print("note: an existing rule-priority.json no longer matches the current rule files "
                      "(stale or invalid); re-confirm with the human.", file=sys.stderr)
            return 2

    adjustment = None
    risk = args.risk
    rule_risk = report["risk"]
    bump = bool(rule_risk.get("bump")) or bool(report.get("unconfirmed"))
    if bump:
        floor = str(rule_risk.get("suggested_min_risk") or "R2")
        min_r = int(floor[1]) if floor.startswith("R") and floor[1:].isdigit() else 2
        if risk.upper().startswith("R") and int(risk.upper()[1]) < min_r:
            adjustment = {
                "original_risk": risk.upper(),
                "adjusted_risk": f"R{min_r}",
                "reasons": rule_risk.get("reasons", []),
            }
            risk = f"R{min_r}"
    try:
        result = grade(args.complexity, risk)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["rules_report"] = {
        "fingerprint": report["fingerprint"],
        "generated_at": report["generated_at"],
        "root": report["root"],
    }
    if conflicts:
        result["conflicts_acknowledged"] = ack_state
    if adjustment:
        result["rules_adjustment"] = adjustment
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"{result['complexity']} ({result['complexity_desc']}) x "
          f"{result['risk']} ({result['risk_desc']})")
    print(f"Level = max(C, R) = {result['level']}  [driven by {result['driven_by']}]")
    print(f"Flow    : {result['flow']}")
    print(f"Stages  : {', '.join(result['stage_docs']) or '(none)'}")
    print(f"Artifacts: {', '.join(result['artifacts'])}")
    print(f"Rules   : report {result['rules_report']['fingerprint']} validated against {root}")
    if adjustment:
        print(f"Rules   : no project rules -> risk {adjustment['original_risk']} "
              f"raised to {adjustment['adjusted_risk']}")
        for reason in adjustment["reasons"]:
            print(f"           {reason}")
    if conflicts:
        print(f"Conflicts: {ack_state}")
    if result["note"]:
        print(f"Note    : {result['note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
