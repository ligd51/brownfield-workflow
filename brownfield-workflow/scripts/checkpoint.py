#!/usr/bin/env python3
"""Isolated worktrees and staged checkpoints for Brownfield development.

State file: <root>.brownfield/checkpoints.json, a SIBLING of the repository
(kept outside so the working tree stays clean). Baselines and config stay in
the repository's .brownfield/ directory and should be version-controlled.

Git only restores code: data migrations, production data and external system
state need independent backups before using 'restore'.

Exit codes: 0 = ok, 1 = git/state failure, 2 = invalid input or unsafe state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {(proc.stderr or proc.stdout).strip()}")
    return proc


def git_toplevel(root: Path) -> Path | None:
    """Repository root for root (root itself, or the enclosing repo for a sub-directory)."""
    try:
        proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root,
                              capture_output=True, text=True)
    except OSError:
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    top = Path(proc.stdout.strip()).resolve()
    if top == root or top in root.parents:
        return top
    return None


def main_root(root: Path) -> Path:
    """Resolve the primary repo root even when root is a linked worktree."""
    if (root / ".git").is_dir():
        return root
    proc = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=root,
                          capture_output=True, text=True)
    if proc.returncode == 0 and proc.stdout.strip():
        common = Path(proc.stdout.strip())
        if not common.is_absolute():
            common = (root / common).resolve()
        return common.parent.resolve() if common.name == ".git" else common.resolve()
    return root


def state_path(root: Path) -> Path:
    base = main_root(root)
    return base.parent / f"{base.name}.brownfield" / "checkpoints.json"


def read_state(root: Path) -> dict:
    path = state_path(root)
    if not path.is_file():
        return {"schema": 1, "worktrees": [], "checkpoints": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("worktrees"), list) \
            or not isinstance(data.get("checkpoints"), list):
        raise RuntimeError(f"invalid state schema in {path}: expected worktrees/checkpoints arrays")
    return data


def write_state(root: Path, state: dict) -> None:
    path = state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cmd_worktree(root: Path, args: argparse.Namespace) -> int:
    name = args.name
    if not name or not all(c.isalnum() or c in "-_" for c in name):
        print("error: --name must be alphanumeric with - or _ only", file=sys.stderr)
        return 2
    # Keep worktrees OUTSIDE the main repository, otherwise they show up as
    # untracked content and make the working tree permanently dirty.
    target = root.parent / f"{root.name}-worktrees" / name
    branch = f"brownfield/{name}"
    if target.exists():
        print(f"worktree already exists: {target}")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    # Reuse an existing branch (e.g. the worktree folder was deleted earlier)
    # instead of failing with "branch already exists".
    branch_exists = git(root, "rev-parse", "--verify", f"refs/heads/{branch}", check=False)
    if branch_exists.returncode == 0:
        git(root, "worktree", "add", str(target), branch)
    else:
        git(root, "worktree", "add", "-b", branch, str(target))
    state = read_state(root)
    state["worktrees"] = [w for w in state["worktrees"] if w.get("name") != name]
    state["worktrees"].append({"name": name, "path": str(target), "branch": branch, "created_at": now()})
    write_state(root, state)
    print(f"worktree ready: {target} (branch {branch})")
    print("next: run every subsequent command with this worktree as --root, e.g.")
    print(f'  python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "{target}" --out .brownfield/baseline-vN.json')
    print(f'  python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "{target}" commit --label V1 --gate-passed --gate-evidence .brownfield/gates/V1.json')
    return 0


def cmd_commit(root: Path, args: argparse.Namespace) -> int:
    label = args.label
    if not label:
        print("error: --label is required", file=sys.stderr)
        return 2
    evidence_path = None
    if args.gate_passed:
        if not args.gate_evidence:
            print("error: --gate-passed requires --gate-evidence "
                  "(check_regression.py --out <file>)", file=sys.stderr)
            return 2
        evidence_path = Path(args.gate_evidence)
        if not evidence_path.is_absolute():
            evidence_path = root / evidence_path
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read gate evidence: {exc}", file=sys.stderr)
            return 2
        if not isinstance(evidence, dict):
            print("error: gate evidence must be a JSON object", file=sys.stderr)
            return 2
        required = ("verdict", "generated_at", "before", "after", "git_head",
                    "checks_compared", "regressions")
        missing = [k for k in required if k not in evidence]
        if missing:
            print(f"error: gate evidence missing fields: {', '.join(missing)}; "
                  "generate it with check_regression.py --out", file=sys.stderr)
            return 2
        if evidence["verdict"] != "PASS" or evidence["regressions"]:
            print("error: gate evidence is not a clean PASS", file=sys.stderr)
            return 2
        for side in ("before", "after"):
            info = evidence[side]
            if not isinstance(info, dict) or not info.get("path") or not info.get("sha256"):
                print(f"error: gate evidence.{side} is incomplete", file=sys.stderr)
                return 2
            p = Path(info["path"])
            if not p.is_file():
                print(f"error: gate evidence baseline file missing: {p}", file=sys.stderr)
                return 2
            actual = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
            if actual != info["sha256"]:
                print(f"error: gate evidence {side} baseline changed since the gate ran; rerun it",
                      file=sys.stderr)
                return 2
        current_head = git(root, "rev-parse", "HEAD").stdout.strip()
        if evidence["git_head"] != current_head:
            print("error: gate evidence was captured at a different git HEAD; rerun the gate",
                  file=sys.stderr)
            return 2

    status = git(root, "status", "--porcelain", check=False)
    if not status.stdout.strip():
        head = git(root, "rev-parse", "HEAD").stdout.strip()
        state = read_state(root)
        state["checkpoints"].append({
            "label": label, "commit": head, "gate_passed": False,
            "created_at": now(), "no_commit": True,
            "gate_evidence": str(evidence_path) if evidence_path else None,
        })
        write_state(root, state)
        print(f"checkpoint '{label}' -> {head[:12]} (clean tree, HEAD recorded; "
              "no new commit so no gate-passed claim)")
        return 0
    git(root, "add", "-A")
    message = f"checkpoint: {label}"
    if args.gate_passed:
        message += " [gate-passed]"
    git(root, "commit", "-m", message)
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    state = read_state(root)
    state["checkpoints"].append({
        "label": label, "commit": head, "gate_passed": bool(args.gate_passed),
        "created_at": now(), "gate_evidence": str(evidence_path) if evidence_path else None,
    })
    write_state(root, state)
    print(f"checkpoint '{label}' -> {head[:12]} (gate_passed={bool(args.gate_passed)})")
    return 0


def cmd_list(root: Path, args: argparse.Namespace) -> int:
    state = read_state(root)
    if args.json:
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    print("worktrees:")
    for item in state["worktrees"]:
        print(f"  {item['name']:24s} {item['branch']:28s} {item['path']}")
    print("checkpoints:")
    for item in state["checkpoints"]:
        flag = "gate-passed" if item.get("gate_passed") else "unverified"
        print(f"  {item.get('label', ''):24s} {str(item.get('commit', ''))[:12]}  "
              f"{flag}  {item.get('created_at', '')}")
    if not state["checkpoints"]:
        print("  (none)")
    return 0


def cmd_restore(root: Path, args: argparse.Namespace) -> int:
    label = args.label
    state = read_state(root)
    matches = [c for c in state["checkpoints"] if c["label"] == label]
    if not matches:
        print(f"error: no checkpoint labelled {label!r}", file=sys.stderr)
        return 2
    target = matches[-1]
    commit = target.get("commit")
    if not commit:
        print(f"error: checkpoint {label!r} has no commit hash", file=sys.stderr)
        return 2
    if args.gate_passed_only and not target.get("gate_passed"):
        print("error: target checkpoint is not gate-passed", file=sys.stderr)
        return 2
    print("WARNING: git reset --hard only restores code. Verify DB migrations, production data")
    print("         and external system state have their own backups before continuing.")
    if not args.yes:
        print("refusing to reset without --yes", file=sys.stderr)
        return 2
    status = git(root, "status", "--porcelain", check=False).stdout.strip()
    if status and not args.force:
        print("error: working tree has uncommitted changes; commit/stash first or pass --force",
              file=sys.stderr)
        print(status, file=sys.stderr)
        return 2
    if status and args.force:
        tag = f"brownfield-restore-{label}-{now()}"
        stash = git(root, "stash", "push", "-u", "-m", tag, check=False)
        if stash.returncode == 0:
            print(f"pre-restore changes saved to git stash ('{tag}'); recover with: git stash list")
        else:
            print("warning: git stash failed; uncommitted changes may be lost", file=sys.stderr)
    print("note: untracked files are removed only via the stash above; external state is untouched.")
    git(root, "reset", "--hard", commit)
    print(f"restored to '{label}' ({commit[:12]})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Brownfield worktree / checkpoint manager")
    parser.add_argument("--root", default=".", help="project root (default: cwd)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("worktree", help="create an isolated git worktree")
    p.add_argument("--name", required=True)

    p = sub.add_parser("commit", help="commit current state as a checkpoint")
    p.add_argument("--label", required=True)
    p.add_argument("--gate-passed", action="store_true", help="mark only when regression gate passed")
    p.add_argument("--gate-evidence", default=None,
                   help="check_regression.py --out JSON; required to claim --gate-passed")

    p = sub.add_parser("list", help="list worktrees and checkpoints")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("restore", help="restore code to a checkpoint")
    p.add_argument("--label", required=True)
    p.add_argument("--gate-passed-only", action="store_true")
    p.add_argument("--force", action="store_true", help="allow restoring with uncommitted changes")
    p.add_argument("--yes", action="store_true", help="required confirmation for destructive reset")

    args = parser.parse_args()
    requested = Path(args.root).resolve()
    top = git_toplevel(requested)
    if top is None:
        print(f"error: {requested} is not inside a git repository", file=sys.stderr)
        return 2
    if top != requested:
        print(f"note: --root is a sub-directory of the repository; operating on git root {top}",
              file=sys.stderr)
    root = top
    handlers = {"worktree": cmd_worktree, "commit": cmd_commit,
                "list": cmd_list, "restore": cmd_restore}
    try:
        return handlers[args.command](root, args)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
