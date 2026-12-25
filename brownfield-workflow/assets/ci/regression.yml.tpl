# L1 工具强制约束：回归工作流。按实际安装位置调整 BROWNFIELD_SCRIPTS。
# 配合分支保护与必需状态检查，使全局工程约束无法被随意绕过。
# 首次接管须把两处 TODO 替换为项目真实命令，否则该步骤会失败（不假装成功）。
name: regression

on:
  pull_request:
  workflow_dispatch:

env:
  BROWNFIELD_SCRIPTS: .workbuddy/skills/brownfield-workflow/scripts

jobs:
  regression:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Guard protected baselines and config
        run: |
          BASE="${{ github.event.pull_request.base.sha || 'HEAD~1' }}"
          git diff --exit-code "$BASE" HEAD -- .brownfield/baseline-v0.json .brownfield/config.json
      - name: Install dependencies
        run: echo "TODO: project-specific install command"; exit 1
      - name: L4 Regression + L5 E2E
        run: echo "TODO: project-specific regression/e2e commands"; exit 1
      - name: Load engineering rules
        run: python "$BROWNFIELD_SCRIPTS/load_rules.py" --root . --out .brownfield/rules-report.json
      - name: Grade task (fail-closed on missing or unapproved rules)
        run: |
          python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root . \
            --rules-report .brownfield/rules-report.json --json
      - name: Capture final baseline
        run: python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --out .brownfield/baseline-final.json
      - name: Non-regression gate (blocks merge on failure)
        run: |
          python "$BROWNFIELD_SCRIPTS/check_regression.py" \
            --before .brownfield/baseline-v0.json \
            --after .brownfield/baseline-final.json \
            --out .brownfield/gates/final.json
