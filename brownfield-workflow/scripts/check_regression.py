#!/usr/bin/env python3
"""Non-regression gate: compare two baselines by concrete failures, not counts.

A change is a regression when:
  * a check goes pass -> fail, or becomes unknown unexpectedly;
  * a NEW concrete failure (normalized test case / error location) appears;
  * a numeric metric degrades beyond the configured tolerance.

Exit codes: 0 = no regression, 1 = regression detected, 2 = input/schema error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def load(path: str) -> dict:
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"baseline not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read baseline {p}: {exc}") from exc
    if not isinstance(data.get("checks"), dict):
        raise ValueError(f"invalid baseline {p}: missing 'checks' object")
    if data.get("schema") != 1:
        raise ValueError(f"unsupported baseline schema in {p}: {data.get('schema')!r}")
    if not isinstance(data.get("config_sha256"), str) or not isinstance(data.get("checks_signature"), dict):
        raise ValueError(f"invalid baseline {p}: missing config_sha256/checks_signature; "
                         "regenerate with capture_baseline.py")
    if data.get("check_count") != len(data["checks"]):
        raise ValueError(f"invalid baseline {p}: check_count does not match checks")
    for name, item in data["checks"].items():
        if not isinstance(item, dict):
            raise ValueError(f"invalid baseline {p}: check '{name}' must be an object")
        if item.get("status") not in ("pass", "fail", "unknown"):
            raise ValueError(f"invalid baseline {p}: check '{name}' has invalid status")
        if not isinstance(item.get("failures") or [], list) or \
                not all(isinstance(x, str) for x in (item.get("failures") or [])):
            raise ValueError(f"invalid baseline {p}: check '{name}' failures must be a list of strings")
        if not isinstance(item.get("metrics") or {}, dict):
            raise ValueError(f"invalid baseline {p}: check '{name}' metrics must be an object")
    return data


def compare(before: dict, after: dict, tolerance_pct: float) -> dict:
    b_checks, a_checks = before.get("checks", {}), after.get("checks", {})
    regressions: list[dict] = []
    improvements: list[str] = []
    warnings: list[str] = []

    b_env = before.get("environment", {})
    a_env = after.get("environment", {})
    for key in ("os", "python", "root"):
        if b_env.get(key) and a_env.get(key) and b_env[key] != a_env[key]:
            warnings.append(f"environment drift: {key}: {b_env[key]} -> {a_env[key]}")
    if b_env.get("config_source") != a_env.get("config_source"):
        warnings.append("config source changed; results may not be comparable")
    if before.get("config_sha256") and after.get("config_sha256") \
            and before["config_sha256"] != after["config_sha256"]:
        regressions.append({"check": "*", "kind": "check_config_drift",
                            "detail": f"config.json changed: {before['config_sha256']} -> "
                                      f"{after['config_sha256']}; baselines are not comparable"})
    if before.get("checks_signature") and after.get("checks_signature") \
            and before["checks_signature"] != after["checks_signature"]:
        regressions.append({"check": "*", "kind": "check_command_drift",
                            "detail": "check commands or failure_pattern changed between baselines"})

    for name in sorted(set(b_checks) | set(a_checks)):
        b = b_checks.get(name)
        a = a_checks.get(name)
        if b is None:
            warnings.append(f"new check '{name}' has no baseline; cannot judge regression")
            continue
        if a is None:
            regressions.append({"check": name, "kind": "missing_check",
                                "detail": "check disappeared from the new baseline"})
            continue

        b_status, a_status = b.get("status"), a.get("status")
        if a_status == "unknown":
            if b_status != "unknown":
                regressions.append({"check": name, "kind": "status_unknown",
                                    "detail": f"status {b_status} -> unknown "
                                              f"(reason: {a.get('reason', 'n/a')}); fail-closed"})
            else:
                warnings.append(f"'{name}' is unknown in both baselines (reason: {a.get('reason', 'n/a')})")
        if a_status == "fail" and not a.get("failures") and b.get("output_sha256") \
                and a.get("output_sha256") != b.get("output_sha256"):
            regressions.append({"check": name, "kind": "output_drift",
                                "detail": "failed check has no parsed failure cases but its "
                                          "(stabilized) output changed; cannot prove non-regression. "
                                          "If the check works, add a failure_pattern in "
                                          ".brownfield/config.json so failures are parsed concretely"})
        if b_status == "pass" and a_status == "fail":
            regressions.append({"check": name, "kind": "status",
                                "detail": "status pass -> fail"})

        b_fail = set(b.get("failures") or [])
        a_fail = set(a.get("failures") or [])
        for item in sorted(a_fail - b_fail):
            regressions.append({"check": name, "kind": "new_failure", "detail": item})
        for item in sorted(b_fail - a_fail):
            improvements.append(f"{name}: resolved failure: {item}")

        b_metrics = b.get("metrics") or {}
        a_metrics = a.get("metrics") or {}
        for metric in sorted(set(b_metrics) & set(a_metrics)):
            bv, av = b_metrics[metric], a_metrics[metric]
            try:
                bv, av = float(bv), float(av)
            except (TypeError, ValueError):
                continue
            if bv <= 0:
                if av > bv:
                    regressions.append({
                        "check": name, "kind": "metric",
                        "detail": f"{metric}: {bv} -> {av} (baseline zero, absolute increase)",
                    })
                continue
            delta_pct = (av - bv) / bv * 100.0
            if delta_pct > tolerance_pct:
                regressions.append({
                    "check": name, "kind": "metric",
                    "detail": f"{metric}: {bv} -> {av} (+{delta_pct:.1f}%, tolerance {tolerance_pct}%)",
                })
            elif delta_pct < -tolerance_pct:
                improvements.append(f"{name}: {metric} improved {bv} -> {av}")
        for metric in sorted(set(b_metrics) - set(a_metrics)):
            warnings.append(f"'{name}' metric '{metric}' missing in the new baseline")

    statuses = [c.get("status") for c in a_checks.values()]
    if a_checks and "unknown" in statuses and "pass" not in statuses:
        regressions.append({"check": "*", "kind": "no_verified_checks",
                            "detail": "no check in the new baseline passed while some are unknown; "
                                      "the gate cannot prove non-regression"})

    return {
        "regressions": regressions,
        "improvements": improvements,
        "warnings": warnings,
        "tolerance_pct": tolerance_pct,
        "checks_compared": len(set(b_checks) | set(a_checks)),
        "verdict": "REGRESSION" if regressions else "PASS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Non-regression gate")
    parser.add_argument("--before", "-b", required=True)
    parser.add_argument("--after", "-a", required=True)
    parser.add_argument("--tolerance-pct", type=float, default=None,
                        help="allowed metric degradation percent (0..50; default from BEFORE baseline)")
    parser.add_argument("--out", default=None, help="write gate evidence JSON for checkpoint.py")
    parser.add_argument("--root", default=None,
                        help="project root used to re-check current config.json (default: parent of .brownfield)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        before, after = load(args.before), load(args.after)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.root:
        root = Path(args.root).resolve()
    else:
        # Prefer the project root recorded in the baseline: --out may live in a
        # gates/ subdirectory and the baseline may be stored outside .brownfield/.
        recorded = (before.get("environment") or {}).get("root")
        if isinstance(recorded, str) and Path(recorded).is_dir():
            root = Path(recorded).resolve()
        else:
            root = Path(args.before).resolve().parent.parent
    cfg_path = root / ".brownfield" / "config.json"
    current_sha = (hashlib.sha256(cfg_path.read_bytes()).hexdigest()[:16]
                   if cfg_path.is_file() else "auto-probe")
    if current_sha != before.get("config_sha256"):
        print("error: current .brownfield/config.json differs from the before baseline; "
              "recapture the before baseline after the config change", file=sys.stderr)
        return 2
    if before.get("partial") or after.get("partial"):
        print("error: partial baseline (captured with --checks subset) cannot be used as a gate",
              file=sys.stderr)
        return 2
    if not before["checks"] or not after["checks"]:
        print("error: empty baseline cannot prove non-regression", file=sys.stderr)
        return 2

    tolerance = args.tolerance_pct
    if tolerance is None:
        try:
            tolerance = float((before.get("regression") or {}).get("performance_tolerance_pct", 10))
        except (TypeError, ValueError):
            print("error: invalid performance_tolerance_pct in before baseline", file=sys.stderr)
            return 2
    if not (0 <= tolerance <= 50):
        print("error: tolerance must be between 0 and 50 (cannot be widened to hide regressions)",
              file=sys.stderr)
        return 2
    report = compare(before, after, tolerance)
    if args.out:
        def digest(path: str) -> str:
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
        evidence = {
            "verdict": report["verdict"],
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "before": {"path": str(Path(args.before).resolve()), "sha256": digest(args.before)},
            "after": {"path": str(Path(args.after).resolve()), "sha256": digest(args.after)},
            "git_head": after.get("environment", {}).get("git_head"),
            "checks_compared": report["checks_compared"],
            "regressions": report["regressions"],
        }
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"verdict: {report['verdict']}  (checks={report['checks_compared']}, "
              f"tolerance={report['tolerance_pct']}%)")
        for item in report["regressions"]:
            print(f"  [REGRESSION] {item['check']} / {item['kind']}: {item['detail']}")
        for item in report["improvements"]:
            print(f"  [improved] {item}")
        for item in report["warnings"]:
            print(f"  [warning] {item}")
        if report["regressions"]:
            print("STOP: do not advance; fix or restore to the last passing checkpoint.")
    return 1 if report["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
