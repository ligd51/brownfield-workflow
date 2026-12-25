# L1 工具强制约束：基础 CI。按实际安装位置调整 BROWNFIELD_SCRIPTS。
# scripts 必须随仓库落地（项目级安装）；用户级安装路径在 CI runner 上不存在。
# 首次接管须把两处 TODO 替换为项目真实命令，否则该步骤会失败（不假装成功）。
name: ci

on:
  pull_request:
  push:
    branches: [main]

env:
  BROWNFIELD_SCRIPTS: .workbuddy/skills/brownfield-workflow/scripts

jobs:
  static-and-tests:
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
      - name: Lint / Type Check / Build / Unit Test
        run: echo "TODO: project-specific commands"; exit 1
      - name: Load engineering rules
        run: python "$BROWNFIELD_SCRIPTS/load_rules.py" --root . --out .brownfield/rules-report.json
      - name: Grade task (fail-closed on missing or unapproved rules)
        run: |
          python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root . \
            --rules-report .brownfield/rules-report.json --json
      - name: Capture baseline
        run: python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --out .brownfield/baseline-pr.json
      - name: Non-regression gate
        run: |
          python "$BROWNFIELD_SCRIPTS/check_regression.py" \
            --before .brownfield/baseline-v0.json \
            --after .brownfield/baseline-pr.json \
            --out .brownfield/gates/pr.json
