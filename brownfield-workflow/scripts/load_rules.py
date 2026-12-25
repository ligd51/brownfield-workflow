#!/usr/bin/env python3
"""Discover project-level and directory-level engineering rules.

Read-only by default: enforce iron law #3 (rules that can be checked by a
program must not depend on a prompt) while keeping progressive disclosure
(discover first, read content only for what is relevant).

When no project-level rules exist, the report raises the task risk instead of
inventing rules. grade_task.py consumes this report via --rules-report.

Exit codes: 0 = ok, 2 = input error.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

# (relative path, layer, scope)
PROJECT_FILES = [
    ("AGENTS.md", "L3", "project"),
    ("CLAUDE.md", "L3", "project"),
    (".claude/CLAUDE.md", "L3", "project"),
    (".github/copilot-instructions.md", "L3", "project"),
    (".cursorrules", "L3", "project"),
    (".windsurfrules", "L3", "project"),
]

# Priority ranks (smaller = more general, larger = more specific, wins on conflict).
RANK_PROJECT = 0            # project-level rules at --root
RANK_USER = 5               # ~/.claude/CLAUDE.md (opt-in)
RANK_ANCESTOR_PROJECT = 10  # repository-root AGENTS.md/CLAUDE.md inherited by a sub-package
RANK_ALWAYS = 20            # rule files without path filter
RANK_PATH_SCOPED = 30       # rule files with paths/globs
RANK_NESTED = 40            # nested AGENTS.md/CLAUDE.md on --paths chain (40 + depth)
RANK_ANCESTOR_DIR = 60      # nested rules in ancestor dirs (60 + levels up)

# (relative dir, glob, layer)
RULE_DIRS = [
    (".claude/rules", "**/*.md", "L2"),
    (".cursor/rules", "**/*.mdc", "L2"),
]

NESTED_NAMES = ("AGENTS.md", "CLAUDE.md")

# Fact sources, not rules: existence only, never interpreted into constraints.
FACT_SOURCES = {
    "build_and_scripts": ["package.json", "pyproject.toml", "Makefile", "pom.xml",
                          "build.gradle", "build.gradle.kts", "Cargo.toml", "go.mod"],
    "lint_and_format": ["eslint.config.js", "eslint.config.mjs", ".eslintrc",
                        ".eslintrc.json", ".prettierrc", "ruff.toml", ".editorconfig"],
    "test_config": ["jest.config.js", "vitest.config.ts", "pytest.ini", "tox.ini",
                    "playwright.config.ts", "phpunit.xml"],
    "ci": [".github/workflows", ".gitlab-ci.yml", "Jenkinsfile"],
    "rules_dirs": [".claude/rules", ".cursor/rules"],
    "vcs": [".git"],
}

# Immediately effective floor when the project declares no rules at all.
MINIMUM_BASELINE = [
    "不得擅自修改公共 API",
    "不得未经确认改变核心架构",
    "不得在功能开发中引入无关重构",
    "不得通过删除/跳过测试掩盖问题",
    "不得降低现有安全约束",
    "每个独立开发阶段必须进行验证",
    "出现未经批准的功能退化时，必须停止推进",
]

FALLBACK_ACTIONS = [
    "立即生效：brownfield-workflow 铁律 + 本报告的 minimum_baseline（无需任何文件，不得以「没有规范」为由放宽）",
    "留证：--out .brownfield/rules-report.json，并把缺失项记入 docs/onboarding/unknowns.md",
    "加载 references/stage-onboarding.md 的 P02；先用 init_layout.py --dry-run 预览骨架，人工确认后再生成",
    "生成的 AGENTS.md / CLAUDE.md / .claude/rules/*.md 一律标注 [待确认]，不得当作已批准规范执行",
    "用 grade_task.py --rules-report <报告> 自动抬高风险等级，至少走 L2 影响分析",
    "只从 fact_sources 读取可核查事实（CI/Lint/测试配置），不凭 README 或目录名臆造约束",
    "门禁不降级：基线、非退化判定、Checkpoint、回归验证照常执行",
]


SCHEMA = 1


def repo_toplevel(root: Path) -> Path | None:
    """Git repository root when root is a sub-directory of a repo; otherwise None."""
    try:
        proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root,
                              capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    top = Path(proc.stdout.strip()).resolve()
    if top == root or top in root.parents:
        return top
    return None


def ancestor_rule_files(root: Path) -> list[tuple[Path, str, int]]:
    """AGENTS.md/CLAUDE.md between root's parent and the git repository root.

    Monorepos keep repository-wide rules at the repo root; a package-level --root
    must still see them (as inherited rules, lower priority than local ones).
    """
    top = repo_toplevel(root)
    if top is None or top == root:
        return []
    found: list[tuple[Path, str, int]] = []
    d = root.parent
    while True:
        distance = len(PurePosixPath(os.path.relpath(d, root).replace("\\", "/")).parts)
        for name in NESTED_NAMES:
            p = d / name
            if p.is_file():
                kind = "project" if d == top else "dir"
                found.append((p, kind, distance))
        if d == top:
            break
        d = d.parent
    return found


def project_file_hashes(root: Path) -> dict[str, str]:
    """Single source of truth for grading self-validation (mirrored in grade_task.py)."""
    out = {}
    for name, _, _ in PROJECT_FILES:
        p = root / name
        out[name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.is_file() else "missing"
    for p, _, _ in ancestor_rule_files(root):
        out[rel(root, p)] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return out


def rule_file_hashes(root: Path) -> dict[str, str]:
    out = {}
    for dirname, pattern, _ in RULE_DIRS:
        d = root / dirname
        if d.is_dir():
            for p in sorted(d.glob(pattern)):
                out[rel(root, p)] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return out


def fingerprint(root: Path, hashes: dict[str, str], paths: list[str],
                rule_hashes: dict[str, str] | None = None) -> str:
    payload = json.dumps({"root": str(root.resolve()), "project_files": hashes,
                          "rule_files": rule_hashes or {}, "paths": sorted(paths)},
                         sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def rel(root: Path, path: Path) -> str:
    """POSIX path relative to root; files outside root keep a ../ prefix so (root / path) still resolves."""
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        try:
            return PurePosixPath(os.path.relpath(path.resolve(), root).replace("\\", "/")).as_posix()
        except ValueError:
            return path.as_posix().replace("\\", "/")


def frontmatter(text: str) -> dict:
    """Minimal YAML-frontmatter reader: paths/globs lists + alwaysApply flag."""
    lines = text.splitlines()
    if not lines or lines[0].lstrip("﻿").strip() != "---":
        return {}
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {"frontmatter_invalid": "missing closing ---"}
    result: dict = {}
    key = None
    for raw in lines[1:end]:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).strip()
            if key in ("paths", "globs", "description"):
                result[key] = [] if not value or value in ("[]", "null") else parse_inline_list(value)
            elif key == "alwaysApply":
                result[key] = value.lower() in ("true", "yes", "1")
            continue
        if line.startswith("- ") and key in ("paths", "globs"):
            result.setdefault(key, []).append(line[2:].strip().strip("'\""))
    return result


def parse_inline_list(value: str) -> list[str]:
    """Split an inline YAML list; commas inside {...} glob groups are not separators."""
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1].strip()
    if not value:
        return []
    items: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in value:
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            items.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    items.append("".join(buf))
    return [v.strip().strip("'\"") for v in items if v.strip()]


def expand_braces(pattern: str) -> list[str]:
    """Expand the first {a,b} group (recursively); unmatched braces are kept literally."""
    m = re.search(r"\{([^{}]*)\}", pattern)
    if not m or "," not in m.group(1):
        return [pattern]
    out: list[str] = []
    for part in m.group(1).split(","):
        out.extend(expand_braces(pattern[:m.start()] + part + pattern[m.end():]))
    return out


def glob_match(rel_path: str, pattern: str) -> bool:
    """Match a posix relative path against a glob with ** and {a,b} support."""
    pattern = pattern.strip().lstrip("/").replace("\\", "/")
    while pattern.startswith("./"):
        pattern = pattern[2:]
    if not pattern:
        return False
    for alt in expand_braces(pattern):
        regex = re.escape(alt)
        regex = regex.replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*")
        regex = regex.replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
        try:
            compiled = re.compile("^" + regex + "$")
        except re.error:
            if fnmatch.fnmatch(rel_path, alt):
                return True
            continue
        if compiled.match(rel_path):
            return True
        if "/" not in alt and compiled.match(PurePosixPath(rel_path).name):
            return True
    return False


def glob_dir_may_match(dir_rel: str, pattern: str) -> bool:
    """True when a directory target may contain files matched by pattern (conservative)."""
    dir_rel = dir_rel.strip("/")
    if not dir_rel:
        return True
    for alt in expand_braces(pattern.strip().lstrip("/").replace("\\", "/")):
        while alt.startswith("./"):
            alt = alt[2:]
        literal = re.split(r"[*?\[\]]", alt, 1)[0].rstrip("/")
        if not literal:
            return True
        if literal == dir_rel or literal.startswith(dir_rel + "/") \
                or dir_rel.startswith(literal + "/"):
            return True
    return False


def describe(path: Path, root: Path, layer: str, scope: str,
             applies_to: str, reason: str, specificity: int,
             patterns: list[str] | None = None) -> dict:
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    item = {
        "path": rel(root, path),
        "layer": layer,
        "scope": scope,
        "applies_to": applies_to,
        "reason": reason,
        "specificity": specificity,
        "lines": len(text.splitlines()),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest()[:12],
    }
    if patterns:
        item["paths_patterns"] = patterns
    return item


def collect(root: Path, paths: list[str], include_user: bool) -> tuple[list[dict], list[str], dict, list[str]]:
    loaded: list[dict] = []
    missing: list[str] = []
    unconfirmed: list[str] = []
    seen_physical: set[str] = set()

    # L3 project level; generated skeletons ([待确认]) do NOT count as approved rules
    for name, layer, scope in PROJECT_FILES:
        p = root / name
        if p.is_file():
            physical = str(p.resolve())
            if physical in seen_physical:
                continue  # symlink to an already-loaded rule file, not a second rule set
            seen_physical.add(physical)
            item = describe(p, root, layer, scope, ".", "project-level rule", RANK_PROJECT)
            text = p.read_text(encoding="utf-8", errors="replace")
            confirmed = "[待确认]" not in text and "approved: false" not in text
            item["confirmed"] = confirmed
            if not confirmed:
                unconfirmed.append(rel(root, p))
                item["reason"] = "generated skeleton, NOT approved"
            loaded.append(item)
        else:
            missing.append(name)

    # L3 repository-level rules inherited from ancestor dirs up to the git root
    for p, kind, distance in ancestor_rule_files(root):
        physical = str(p.resolve())
        if physical in seen_physical:
            continue
        seen_physical.add(physical)
        text = p.read_text(encoding="utf-8", errors="replace")
        confirmed = "[待确认]" not in text and "approved: false" not in text
        if kind == "project":
            item = describe(p, root, "L3", "project", ".", "repository-level rule (inherited from git root)",
                            RANK_ANCESTOR_PROJECT)
        else:
            item = describe(p, root, "L2", "directory", rel(root, p.parent),
                            "nested rule in ancestor directory (inherited)", RANK_ANCESTOR_DIR + distance)
        item["inherited"] = True
        item["confirmed"] = confirmed
        if not confirmed:
            unconfirmed.append(rel(root, p))
            item["reason"] = "generated skeleton, NOT approved"
        loaded.append(item)

    # L3 user level (opt-in for reproducibility across machines)
    if include_user:
        p = Path.home() / ".claude" / "CLAUDE.md"
        if p.is_file():
            loaded.append(describe(p, root, "L3", "user", ".", "user-level rule", RANK_USER))

    # L2 rule directories
    for dirname, pattern, layer in RULE_DIRS:
        d = root / dirname
        if not d.is_dir():
            missing.append(dirname + "/")
            continue
        files = sorted(d.glob(pattern))
        if not files:
            missing.append(dirname + "/ (empty)")
        for p in files:
            meta = frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            patterns = list(meta.get("paths") or []) + list(meta.get("globs") or [])
            always = meta["alwaysApply"] if "alwaysApply" in meta else (not patterns)
            if paths and not always:
                matched = False
                for t in paths:
                    is_dir = (root / t).is_dir()
                    for g in patterns:
                        if glob_match(t, g) or (is_dir and glob_dir_may_match(t, g)):
                            matched = True
                            break
                    if matched:
                        break
                if not matched:
                    continue
            reason = "alwaysApply" if always else "frontmatter paths/globs matched --paths"
            item = describe(p, root, layer, "directory", ".", reason,
                            RANK_ALWAYS if always else RANK_PATH_SCOPED, patterns or None)
            if meta.get("frontmatter_invalid"):
                item["frontmatter_invalid"] = meta["frontmatter_invalid"]
                print(f"warning: {rel(root, p)} has invalid frontmatter "
                      f"({item['frontmatter_invalid']}); loaded as alwaysApply", file=sys.stderr)
            loaded.append(item)

    # L2 nested AGENTS.md / CLAUDE.md along the ancestor chain of --paths
    if paths:
        seen: set[str] = set()
        dirs: list[Path] = []
        for t in paths:
            target = (root / t).resolve()
            base = target if target.is_dir() else target.parent
            try:
                base.relative_to(root.resolve())
            except ValueError:
                continue
            chain = [base] + list(base.parents)
            for d in chain:
                if d == root.resolve() or str(d) in seen:
                    continue
                try:
                    d.relative_to(root.resolve())
                except ValueError:
                    continue
                seen.add(str(d))
                dirs.append(d)
        for d in sorted(dirs, key=lambda x: len(x.parts)):
            for name in NESTED_NAMES:
                p = d / name
                if p.is_file():
                    physical = str(p.resolve())
                    if physical in seen_physical:
                        continue
                    seen_physical.add(physical)
                    applies_to = rel(root, d)
                    depth = len(PurePosixPath(applies_to).parts)
                    loaded.append(describe(p, root, "L2", "directory",
                                           applies_to, "nested rule on --paths ancestor chain",
                                           RANK_NESTED + depth))

    # order = priority chain: local L3 -> inherited repo L3 -> alwaysApply -> path-scoped
    #         -> nested / ancestor nested (deeper or closer wins)
    loaded.sort(key=lambda x: (x["specificity"], x["path"]))
    for i, item in enumerate(loaded, 1):
        item["order"] = i
    facts = {group: [c for c in candidates if (root / c).exists()]
             for group, candidates in FACT_SOURCES.items()}
    return loaded, missing, facts, unconfirmed


def structural_conflicts(loaded: list[dict]) -> list[str]:
    notes: list[str] = []
    # Project-level rules are grouped by directory: several files at the same
    # directory with DIFFERENT content are a conflict; identical copies (or a
    # symlink, already deduplicated) are not. Repo-root rules inherited by a
    # sub-package live in another directory and layer instead of conflicting.
    groups: dict[tuple[str, str], list[dict]] = {}
    for x in loaded:
        if x["scope"] == "project" and x.get("confirmed", True):
            groups.setdefault(("project", str(PurePosixPath(x["path"]).parent)), []).append(x)
        elif x["scope"] == "directory" and x["applies_to"] != ".":
            groups.setdefault(("directory", x["applies_to"]), []).append(x)
    for (kind, scope_key), items in sorted(groups.items()):
        if len(items) < 2 or len({x.get("sha256") for x in items}) < 2:
            continue
        paths = ", ".join(x["path"] for x in items)
        if kind == "project":
            where = "项目根目录" if scope_key == "." else f"目录 {scope_key}"
            notes.append(f"{where}存在多份内容不同的项目级规范：{paths}"
                         + "；可能重复或互相矛盾，需人工确认优先级，不得静默合并")
        else:
            notes.append(f"同一目录 {scope_key} 有多份内容不同的嵌套规则：{paths}"
                         + "；按 order 靠后（更具体）优先并人工确认")
    return notes


def conflicts_signature(report: dict) -> str:
    """Stable signature of the structural conflicts + the rule files they came from.

    grade_task.py persists a human acknowledgement keyed by this signature, so
    the acknowledgement expires automatically when any rule file changes.
    """
    payload = {
        "root": report.get("root"),
        "conflicts": sorted(report.get("conflicts") or []),
        "project_files": report.get("project_files") or {},
        "rule_files": report.get("rule_files") or {},
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def build_report(root: Path, paths: list[str], include_user: bool,
                 include_content: bool, max_bytes: int) -> dict:
    loaded, missing, facts, unconfirmed = collect(root, paths, include_user)
    if include_content:
        for item in loaded:
            raw = (root / item["path"]).read_bytes()
            item["content"] = raw[:max_bytes].decode("utf-8", errors="ignore")
            item["truncated"] = len(raw) > max_bytes

    confirmed_project = [x for x in loaded if x["scope"] == "project" and x.get("confirmed", True)]
    dir_found = [x for x in loaded if x["scope"] == "directory"]
    no_project_rules = not confirmed_project
    hashes = project_file_hashes(root)
    rule_hashes = rule_file_hashes(root)
    reasons = (["未发现任何已批准的项目级规范（AGENTS.md / CLAUDE.md / .claude/CLAUDE.md / "
                ".github/copilot-instructions.md）：隐性历史约束不可考"]
               if no_project_rules else [])
    if unconfirmed:
        reasons.append("以下骨架文件尚未确认，不能视为已批准规范：" + ", ".join(unconfirmed))
    # Rule dirs that exist at the git root but are NOT auto-loaded (their
    # frontmatter paths are repo-relative and cannot be matched against
    # package-relative --paths). Surfaced so a human/agent can read them.
    repo_rule_dirs = []
    top = repo_toplevel(root)
    if top is not None and top != root:
        for dirname, pattern, _ in RULE_DIRS:
            d = top / dirname
            if d.is_dir():
                files = [rel(root, f) for f in sorted(d.glob(pattern))]
                if files:
                    repo_rule_dirs.append({"dir": dirname, "files": files})
    report = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root": str(root.resolve()),
        "fingerprint": fingerprint(root, hashes, paths, rule_hashes),
        "project_files": hashes,
        "rule_files": rule_hashes,
        "paths": paths,
        "loaded": loaded,
        "loaded_count": len(loaded),
        "missing": missing,
        "unconfirmed": unconfirmed,
        "conflicts": structural_conflicts(loaded),
        "repo_rule_dirs": repo_rule_dirs,
        "fact_sources": facts,
        "risk": {
            "bump": no_project_rules,
            "suggested_min_risk": "R2" if no_project_rules else None,
            "reasons": reasons,
            "notes": (["存在已批准项目级规范但缺少目录级 rules；跨模块改动需人工确认模块约束"]
                      if confirmed_project and not dir_found else []),
        },
    }
    if no_project_rules or not dir_found:
        report["fallback"] = {
            "minimum_baseline": MINIMUM_BASELINE if no_project_rules else [],
            "actions": [a for a in FALLBACK_ACTIONS
                        if no_project_rules or "init_layout" in a or "fact_sources" in a],
        }
    return report


def print_text(report: dict) -> None:
    print(f"root: {report['root']}")
    print(f"schema: {report['schema']}  fingerprint: {report['fingerprint']}  "
          f"generated_at: {report['generated_at']}")
    print(f"paths: {', '.join(report['paths']) or '(none -> full inventory)'}")
    if report["unconfirmed"]:
        print("unconfirmed (不能视为已批准规范): " + ", ".join(report["unconfirmed"]))
    if report["loaded"]:
        print(f"\nloaded ({report['loaded_count']}) — order 越大越具体，冲突时优先：")
        for x in report["loaded"]:
            extra = f"  patterns={','.join(x['paths_patterns'])}" if x.get("paths_patterns") else ""
            flags = ""
            if x.get("inherited"):
                flags += " [inherited]"
            if x.get("confirmed") is False:
                flags += " [unconfirmed]"
            print(f"  [{x['order']:02d}] {x['layer']} {x['scope']:<9} {x['path']}"
                  f"  ({x['lines']} lines, {x['reason']}){flags}{extra}")
    else:
        print("\nloaded: (none)")
    if report["missing"]:
        print("\nmissing:")
        for m in report["missing"]:
            print(f"  - {m}")
    if report.get("repo_rule_dirs"):
        print("\nrepo_rule_dirs (git root rule dirs NOT auto-loaded; paths are repo-relative, read manually):")
        for item in report["repo_rule_dirs"]:
            print(f"  * {item['dir']}: {', '.join(item['files'])}")
    if report["conflicts"]:
        print("\nconflicts (structural only; semantic conflicts need human review):")
        for c in report["conflicts"]:
            print(f"  ! {c}")
    facts = {k: v for k, v in report["fact_sources"].items() if v}
    if facts:
        print("\nfact_sources (可核查事实来源，不是规则):")
        for k, v in facts.items():
            print(f"  {k}: {', '.join(v)}")
    risk = report["risk"]
    if risk["bump"]:
        print(f"\nrisk: BUMP -> {risk['suggested_min_risk']} (无项目级规范)")
        for r in risk["reasons"]:
            print(f"  ! {r}")
    for n in risk["notes"]:
        print(f"  note: {n}")
    if "fallback" in report:
        print("\nfallback:")
        for b in report["fallback"]["minimum_baseline"]:
            print(f"  * {b}")
        for a in report["fallback"]["actions"]:
            print(f"  > {a}")
    print("\nnext: 读取 loaded 中与本次任务相关的文件；"
          "python scripts/grade_task.py -c C? -r R? --rules-report <report.json>")


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover Brownfield engineering rules")
    parser.add_argument("--root", default=".", help="project root (default: cwd)")
    parser.add_argument("--paths", nargs="*", default=[],
                        help="files/dirs this task touches; enables relevance filtering")
    parser.add_argument("--json", action="store_true", help="emit JSON to stdout")
    parser.add_argument("--out", default=None, help="also write JSON report to this path")
    parser.add_argument("--include-content", action="store_true",
                        help="embed file contents (default: paths only, progressive disclosure)")
    parser.add_argument("--max-bytes", type=int, default=20000,
                        help="per-file content cap when --include-content (default 20000)")
    parser.add_argument("--include-user", action="store_true",
                        help="include ~/.claude/CLAUDE.md (off by default for reproducibility)")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    if args.max_bytes <= 0:
        print("error: --max-bytes must be > 0", file=sys.stderr)
        return 2
    paths: list[str] = []
    for p in args.paths:
        raw = p.replace("\\", "/")
        target = (root / raw).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            # Git Bash/MSYS absolute style (/d/dir/file) maps to a Windows drive;
            # try that before rejecting the path as outside the project.
            m = re.match(r"^/([a-zA-Z])/(.+)$", raw)
            if m:
                try:
                    candidate = Path(f"{m.group(1).upper()}:/{m.group(2)}").resolve()
                    candidate.relative_to(root)
                    target = candidate
                except ValueError:
                    pass
        try:
            relp = target.relative_to(root).as_posix()
        except ValueError:
            print(f"warning: --paths outside project root, skipped: {p}", file=sys.stderr)
            continue
        if relp not in paths:
            paths.append(relp)
    report = build_report(root, paths, args.include_user, args.include_content, args.max_bytes)

    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = root / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"report written to {out}", file=sys.stderr)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif not args.out:
        print_text(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
