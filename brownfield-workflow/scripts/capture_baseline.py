#!/usr/bin/env python3
"""Capture a structured, comparable engineering baseline.

Reads check commands from .brownfield/config.json. When no config exists,
probes common project manifests. Unavailable checks are recorded as "unknown"
rather than silently reported as passing.

Exit codes: 0 = captured (even with failing checks), 2 = usage/IO error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
DEFAULT_TIMEOUT = 300

# Generic patterns for concrete failure locations; overridden per check via
# config.json "failure_pattern" (a regex with one capturing group). Each group
# must capture a STABLE identifier (test name, file:line, error code), never a
# timestamp or duration, otherwise the baseline's own noise looks like a new
# failure on the next run.
DEFAULT_FAILURE_PATTERNS = [
    r"(?:FAILED|FAIL|✗|×)\s+([^\s].{0,200})",
    r"((?:[A-Za-z0-9_./\\-]+):\d+:\d+:\s*error[^\n]{0,200})",
    r"((?:[A-Za-z0-9_./\\-]+)\(\d+\):\s*error[^\n]{0,200})",
    r"(error\s+TS\d+:[^\n]{0,200})",
    r"(AssertionError[^\n]{0,200})",
    # Maven Surefire: "testFoo(com.example.AppTest)  Time elapsed: 0.01 s  <<< FAILURE!"
    r"([A-Za-z0-9_$.]+\([A-Za-z0-9_$.]+\))\s+Time elapsed:[^\n]*<<<\s*(?:FAILURE|ERROR)!",
    r"<<<\s*FAILURE!\s*-\s*in\s+([A-Za-z0-9_$.]+)",
    # Maven compile error: "[ERROR] /src/main/java/Foo.java:[12,34] cannot find symbol"
    r"(\[ERROR\][^\n]*\.java:\[\d+,\d+\][^\n]{0,180})",
    # Gradle: "com.example.AppTest > testFoo() FAILED"
    r"([A-Za-z0-9_$.]+ > [^\n]{1,160} FAILED)",
    # .NET: "Failed MyNamespace.MyTests.TestFoo [12 ms]" / xunit "[FAIL] TestFoo"
    r"Failed\s+([A-Za-z0-9_.]+(?:\([^)]*\))?)\s+\[\d+\s*[a-z]+\]",
    r"\[FAIL\]\s+([A-Za-z0-9_.]+)",
    # Go: "--- FAIL: TestFoo (0.00s)"
    r"--- FAIL:\s+([^\s]+)",
    # JUnit console runner: "1) testFoo(com.example.AppTest)"
    r"^\s*\d+\)\s+([A-Za-z0-9_$]+\.[A-Za-z0-9_$]+)",
]

# Tokens that legitimately differ between two runs of the same code (clock
# times, durations, pids, addresses, temp dirs, ANSI colours). They are
# replaced before hashing output so output_drift only fires on real changes.
VOLATILE_PATTERNS = [
    (r"\x1b\[[0-9;]*[A-Za-z]", ""),
    (r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?", "<ts>"),
    (r"\b\d{1,2}:\d{2}:\d{2}(?:[.,]\d+)?\b", "<time>"),
    (r"\b1\d{9}(?:\.\d+)?\b", "<epoch>"),
    (r"\b\d+(?:\.\d+)?\s+(?:ms|msec|s|sec|secs|seconds?|分钟|秒)\b", "<dur>"),
    (r"\b\d+(?:\.\d+)?(?:ms|msec|seconds?)\b", "<dur>"),
    (r"\[\s*\d+(?:\.\d+)?\s*(?:ms|s)\s*\]", "[<dur>]"),
    (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", "<uuid>"),
    (r"0x[0-9a-fA-F]+", "<addr>"),
    (r"(?i)\bpid[=: ]\d+", "<pid>"),
    (r"(?i)[A-Za-z]:\\[^\s:'\"]*?\\Temp\\[^\s:'\"]+", "<tmp>"),
    (r"(?:/tmp|/var/folders|/private/var/folders)/[^\s:'\"]+", "<tmp>"),
]


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text)


def stabilize(text: str) -> str:
    """Normalize volatile tokens so the output digest reflects substance only."""
    text = strip_ansi(text).replace("\r\n", "\n").replace("\r", "\n")
    for pat, repl in VOLATILE_PATTERNS:
        text = re.sub(pat, repl, text)
    return re.sub(r"[ \t]+", " ", text).strip()


def _gradle_task(task: str):
    def pick(root: Path) -> str:
        if platform.system() == "Windows":
            wrapper = root / "gradlew.bat"
            return f"gradlew.bat {task}" if wrapper.is_file() else f"gradle {task}"
        wrapper = root / "gradlew"
        return f"./gradlew {task}" if wrapper.is_file() else f"gradle {task}"
    return pick


# manifest glob -> checks; a callable command is resolved with root at probe time.
MANIFEST_PROBES = [
    ("package.json", {
        "build": "npm run build",
        "lint": "npm run lint",
        "typecheck": "npx tsc --noEmit",
        "test": "npm test",
    }),
    ("pyproject.toml", {"test": "python -m pytest -q", "lint": "python -m ruff check ."}),
    ("go.mod", {"build": "go build ./...", "test": "go test ./..."}),
    ("Cargo.toml", {"build": "cargo build", "test": "cargo test"}),
    ("Makefile", {"build": "make build", "test": "make test"}),
    ("pom.xml", {"build": "mvn -B -DskipTests compile", "test": "mvn -B test"}),
    ("build.gradle*", {"build": _gradle_task("assemble"), "test": _gradle_task("test")}),
    ("settings.gradle*", {"build": _gradle_task("assemble"), "test": _gradle_task("test")}),
    ("*.sln", {"build": "dotnet build --nologo", "test": "dotnet test --nologo"}),
    ("*.csproj", {"build": "dotnet build --nologo", "test": "dotnet test --nologo"}),
    ("manage.py", {"test": "python manage.py test"}),
    ("mix.exs", {"test": "mix test"}),
]


def load_config(root: Path) -> dict:
    path = root / ".brownfield" / "config.json"
    if not path.is_file():
        return {}
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError(f"{path}: top level must be an object")
    checks = config.get("checks", {})
    if not isinstance(checks, dict):
        raise ValueError(f"{path}: 'checks' must be an object")
    for name, spec in checks.items():
        if not isinstance(spec, (str, dict)):
            raise ValueError(f"{path}: check '{name}' must be a string or object")
    return config


def probe_checks(root: Path) -> dict:
    checks: dict[str, dict] = {}
    for manifest, commands in MANIFEST_PROBES:
        if not any(root.glob(manifest)):
            continue
        for name, command in commands.items():
            if callable(command):
                command = command(root)
            if command:
                checks.setdefault(name, {"command": command})
    return checks


def git_head(root: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=15
        )
        return out.stdout.strip() if out.returncode == 0 else "not-a-git-repo"
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()[:240]


def extract_failures(output: str, pattern: str | None) -> list[str]:
    patterns = [pattern] if pattern else DEFAULT_FAILURE_PATTERNS
    found: list[str] = []
    for raw in patterns:
        try:
            for match in re.finditer(raw, output, re.MULTILINE):
                value = (match.group(1) if match.lastindex else None) or match.group(0)
                value = normalize(value)
                if value and value not in found:
                    found.append(value)
        except re.error as exc:
            print(f"warning: invalid failure_pattern {raw!r}: {exc}", file=sys.stderr)
    return found


def extract_metrics(output: str, metric_patterns: dict) -> dict[str, float]:
    metrics: dict[str, float] = {}
    for name, raw in (metric_patterns or {}).items():
        try:
            match = re.search(raw, output, re.MULTILINE)
        except re.error as exc:
            print(f"warning: invalid metric_pattern for {name}: {exc}", file=sys.stderr)
            continue
        if match:
            try:
                metrics[name] = float(match.group(1) if match.lastindex else match.group(0))
            except (ValueError, IndexError):
                continue
    return metrics


def run_check(root: Path, name: str, spec: dict, timeout: int) -> dict:
    command = spec.get("command") if isinstance(spec, dict) else spec
    if not command:
        return {"status": "unknown", "command": None, "exit_code": None,
                "failures": [], "metrics": {}, "reason": "no command configured"}
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command, cwd=root, shell=True, capture_output=True,
            timeout=int(spec.get("timeout", timeout) if isinstance(spec, dict) else timeout),
        )
        # bytes -> explicit utf-8 with replacement: Windows GBK/cp936 output must
        # never crash the reader thread and silently discard the output. A second
        # cp936 decode is used only to detect localized "command not found" text.
        raw = (proc.stdout or b"") + b"\n" + (proc.stderr or b"")
        output = raw.decode("utf-8", errors="replace")
        localized = raw.decode("gbk", errors="replace")
        exit_code = proc.returncode
        reason = ""
    except subprocess.TimeoutExpired:
        output, exit_code, reason = "", None, "timeout"
    except OSError as exc:
        output, exit_code, reason = "", None, f"exec error: {exc}"
    marker_source = output + "\n" + localized
    unavailable = exit_code in (127, 9009) or any(
        marker in marker_source for marker in
        ("command not found", "不是内部或外部命令", "not recognized as an internal",
         "无法将", "无法识别")
    )
    clean = strip_ansi(output)
    failures = extract_failures(clean, spec.get("failure_pattern") if isinstance(spec, dict) else None)
    metrics = extract_metrics(clean, spec.get("metric_patterns", {}) if isinstance(spec, dict) else {})
    if reason or unavailable:
        status = "unknown"
        reason = reason or "command not available (probed check unavailable)"
    elif exit_code == 0:
        status = "pass"
    else:
        status = "fail"
    return {
        "status": status,
        "command": command,
        "exit_code": exit_code,
        "failures": failures,
        "metrics": metrics,
        "output_sha256": hashlib.sha256(stabilize(output).encode("utf-8")).hexdigest()[:16],
        "duration_ms": int((time.monotonic() - started) * 1000),
        "reason": reason,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture a Brownfield baseline")
    parser.add_argument("--out", "-o", required=True, help="output JSON path")
    parser.add_argument("--root", default=".", help="project root (default: cwd)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="per-check timeout in seconds")
    parser.add_argument("--checks", nargs="*", help="limit to these check names")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    out = Path(args.out)
    if not out.is_absolute():
        out = (root / out).resolve()

    try:
        config = load_config(root)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    configured = config.get("checks") or {}
    checks = configured or probe_checks(root)
    if args.checks:
        checks = {k: v for k, v in checks.items() if k in args.checks}
    if not checks:
        print("error: no checks configured or detected; refusing to write an empty baseline",
              file=sys.stderr)
        print('hint: create .brownfield/config.json, e.g. '
              '{"checks": {"test": {"command": "mvn -B test"}}, '
              '"regression": {"performance_tolerance_pct": 10}}', file=sys.stderr)
        return 2

    cfg_path = root / ".brownfield" / "config.json"
    config_sha = (hashlib.sha256(cfg_path.read_bytes()).hexdigest()[:16]
                  if cfg_path.is_file() else "auto-probe")
    signature = {
        name: [spec.get("command") if isinstance(spec, dict) else spec,
               spec.get("failure_pattern") if isinstance(spec, dict) else None]
        for name, spec in checks.items()
    }
    results = {name: run_check(root, name, spec, args.timeout) for name, spec in checks.items()}
    baseline = {
        "schema": SCHEMA,
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": {
            "root": str(root),
            "git_head": git_head(root),
            "os": platform.system(),
            "python": platform.python_version(),
            "config_source": "config.json" if configured else "auto-probe",
        },
        "config_sha256": config_sha,
        "checks_signature": signature,
        "partial": bool(args.checks),
        "check_count": len(results),
        "regression": config.get("regression", {}),
        "checks": results,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    counts = {s: sum(1 for c in results.values() if c["status"] == s)
              for s in ("pass", "fail", "unknown")}
    print(f"baseline written to {out}")
    print(f"checks: pass={counts['pass']} fail={counts['fail']} unknown={counts['unknown']}")
    for name, result in results.items():
        print(f"  {name:12s} {result['status']:7s} failures={len(result['failures']):3d}"
              + (f"  reason={result['reason']}" if result["reason"] else ""))
    if counts["unknown"]:
        print("note: unknown checks are NOT treated as passing; confirm them manually.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
